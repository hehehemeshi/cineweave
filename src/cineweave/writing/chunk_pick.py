"""Pick the best of n drafts of one chunk of a scene by code only (no model, no tokens). Standard library.
The same file is pasted into colab/cup_writer.ipynb, so the notebook picks while it writes.

A chunk is a few events of a scene card; drafts continue the text already picked for that scene.
Score (higher is better):
  + 3.0 x event coverage  (share of each event's telling words found in the draft, crudely stemmed, averaged)
  - 1.0 per invented name (a capitalised word not at a sentence start, unknown to memory and to the prefix)
  - 3.0 if told in the first person outside quotes when the card asks for third
  - 4.0 x repetition      (share of 6-grams seen earlier in the draft or in the prefix)
  - 0.5 per modern word
  - length penalty        (outside 0.6-1.6 of the asked length)
  + 0.3 x archaic rate    (thee/thou/ye/-eth/quoth/... per 100 words, capped at 1)

  python3 -I scripts/chunk_pick.py validate RUN_DIR CARDS.jsonl   # agreement with the old Claude judges
"""
import json
import re
import sys

STOP = set("""which their there these those where after about other every until within shall would could never
before again being under more with will take takes left become anyone cannot only from that this then when what
they upon into them have hath once also some such than must made make makes over even most much very just said
says come comes came goes went back down while still both each""".split())
MODERN = re.compile(r"\b(okay|ok|minutes?|seconds?|hours?|o'clock|percent|alright|guy|guys|kid|kids|mom|dad|"
                    r"weird|stupid|anyway|maybe|really|actually|basically|totally|sorry)\b", re.I)
ARCHAIC = re.compile(r"\b(thee|thou|thy|thine|ye|quoth|wherefore|whereas|therewith|thereof|nought|naught|"
                     r"trow|wot|ere|anigh|withal|\w+eth|\w+est)\b", re.I)
SAFE_CAPS = {"I", "God", "Lord", "Lady", "Sir", "Dame", "Keeper", "Christ", "Mary", "O", "Nay", "Yea", "Now",
             "Then", "And", "But", "So", "Yet", "For", "Thus", "Lo", "Ah", "Alas", "Hearken", "Come", "Go",
             "Well", "Here", "There", "Yes", "No", "Aye", "What", "Why", "How", "Who", "Thou", "Ye", "Thee", "Thy"}


def stem(w):
    for suf in ("eth", "ing", "ed", "es", "en", "s"):
        if w.endswith(suf) and len(w) - len(suf) >= 4:
            return w[: -len(suf)]
    return w


def telling(text):
    return {stem(w) for w in re.findall(r"[a-z]{4,}", text.lower()) if w not in STOP}


def tidy(text):
    """Cut a trailing half sentence; drop anything after a stray heading."""
    text = re.split(r"\n\s*###", text)[0].strip()
    m = list(re.finditer(r"[.!?;:][\"'”’)]?(\s|$)", text))
    if m and m[-1].end() < len(text) - 1:
        text = text[: m[-1].end()].strip()
    return text


def coverage(text, events):
    have = telling(text)
    vals = []
    for e in events:
        ew = telling(e)
        if ew:
            vals.append(len(ew & have) / len(ew))
    return sum(vals) / len(vals) if vals else 1.0


def invented(text, known):
    out = set()
    for m in re.finditer(r"(?<![.!?\"“‘'\n]\s)(?<!^)\b([A-Z][a-z]{2,})\b", text):
        w = m.group(1)
        start = text.rfind("\n", 0, m.start())
        before = text[max(start, m.start() - 3):m.start()]
        if re.search(r"[.!?\"“‘:]\s*$", before) or w in SAFE_CAPS or w.lower() in known:
            continue
        out.add(w)
    return out


def first_person(text):
    outside = re.sub(r"[\"“][^\"”]*[\"”]", " ", text)
    return len(re.findall(r"\b(I|me|my|myself)\b", outside)) >= 3


def ngrams(words, n=6):
    return [" ".join(words[i:i + n]) for i in range(len(words) - n + 1)]


def repetition(text, prefix=""):
    w = re.findall(r"[a-z']+", text.lower())
    seen = set(ngrams(re.findall(r"[a-z']+", prefix.lower())))
    grams = ngrams(w)
    if not grams:
        return 0.0
    rep = 0
    for g in grams:
        if g in seen:
            rep += 1
        seen.add(g)
    return rep / len(grams)


def score(text, chunk, prefix="", known=frozenset(), third=True):
    t = tidy(text)
    n = len(t.split())
    cov = coverage(t, chunk["events"])
    inv = invented(t, set(known) | {x.lower() for x in re.findall(r"[A-Z][a-z]+", prefix)})
    fp = third and first_person(t)
    rep = repetition(t, prefix)
    mod = len(MODERN.findall(t))
    want = chunk.get("length", 300)
    r = n / want if want else 1
    lp = 0 if 0.6 <= r <= 1.6 else (0.6 - r if r < 0.6 else r - 1.6) * 3
    arc = min(1.0, len(ARCHAIC.findall(t)) / max(1, n) * 100 / 4)
    s = 3 * cov - 1.0 * len(inv) - (3 if fp else 0) - 4 * rep - 0.5 * mod - lp + 0.3 * arc
    return {"score": round(s, 3), "coverage": round(cov, 3), "invented": sorted(inv), "first_person": fp,
            "repetition": round(rep, 3), "modern": mod, "words": n, "text": t}


def pick(drafts, chunk, prefix="", known=frozenset(), third=True):
    rows = [dict(score(d, chunk, prefix, known, third), k=i) for i, d in enumerate(drafts)]
    rows.sort(key=lambda r: (-r["score"], r["k"]))
    return rows[0], rows


def _validate(run, cards_file):
    """How far does this code score agree with the old Claude judges on the 96 drafts of 2026-12-14?"""
    cards = {json.loads(l)["id"]: json.loads(l) for l in open(cards_file)}
    key = json.load(open(f"{run}/w8_KEY.json"))
    texts = {}
    for l in open(f"{run}/write8_out.jsonl"):
        x = json.loads(l)
        texts[(x["id"], x["k"])] = x["text"]
    fid, coh = {}, {}
    for i in range(1, 5):
        for l in open(f"{run}/w8_fid_out{i}.jsonl"):
            x = json.loads(l)
            fid[x["id"]] = x
        for l in open(f"{run}/w8_coh_out{i}.jsonl"):
            x = json.loads(l)
            coh[x["id"]] = x
    rows = []
    for wid, k in key.items():
        if wid not in fid or wid not in coh:
            continue
        card = cards[k["id"]]["input"]
        evs = re.findall(r"^\d+\. (.+)$", card.split("Events:")[1].split("\n\n")[0] if "Events:" in card else "", re.M)
        text = texts.get((f"{k['id']}|{k['temp']}", k["k"]))
        if text is None or not evs:
            continue
        known = {w.lower() for w in re.findall(r"[A-Z][a-z]+", card)}
        sc = score(text, {"events": evs, "length": 600}, "", known)
        done = sum(1 for e in fid[wid]["events"] if e == "done") / max(1, len(fid[wid]["events"]))
        serious = sum(1 for i in fid[wid].get("issues", []) if i["type"] in ("contradicts", "invented")) + \
            sum(1 for i in coh[wid].get("issues", []) if i.get("severity") == "major")
        rows.append((k["id"], wid, sc, done, serious))

    def rank(v):
        o = sorted(range(len(v)), key=lambda i: v[i])
        r = [0] * len(v)
        for p, i in enumerate(o):
            r[i] = p
        return r

    def spear(a, b):
        ra, rb = rank(a), rank(b)
        n = len(a)
        ma, mb = sum(ra) / n, sum(rb) / n
        num = sum((x - ma) * (y - mb) for x, y in zip(ra, rb))
        den = (sum((x - ma) ** 2 for x in ra) * sum((y - mb) ** 2 for y in rb)) ** 0.5
        return num / den if den else 0
    print(f"{len(rows)} drafts judged by Claude (fidelity + coherence) in {run}")
    print(f"Spearman, code coverage vs judge events done: {spear([r[2]['coverage'] for r in rows], [r[3] for r in rows]):.2f}")
    print(f"Spearman, code score vs judge events done:    {spear([r[2]['score'] for r in rows], [r[3] for r in rows]):.2f}")
    print(f"Spearman, code score vs judge serious faults: {spear([r[2]['score'] for r in rows], [r[4] for r in rows]):.2f} (negative is good)")
    by = {}
    for r in rows:
        by.setdefault(r[0], []).append(r)
    got, rnd, best = [], [], []
    for cid, rs in by.items():
        top = max(rs, key=lambda r: r[2]["score"])
        got.append((top[3], top[4]))
        rnd.append((sum(r[3] for r in rs) / len(rs), sum(r[4] for r in rs) / len(rs)))
        best.append((max(r[3] for r in rs), min(r[4] for r in rs)))
    f = lambda v, i: sum(x[i] for x in v) / len(v)
    print(f"cards: {len(by)}; per card, the draft code picks vs an average draft vs the best any judge could pick:")
    print(f"  events done   {f(got, 0):.2f}  vs {f(rnd, 0):.2f}  (best {f(best, 0):.2f})")
    print(f"  serious faults {f(got, 1):.2f}  vs {f(rnd, 1):.2f}  (fewest {f(best, 1):.2f})")


if __name__ == "__main__":
    if len(sys.argv) == 4 and sys.argv[1] == "validate":
        _validate(sys.argv[2], sys.argv[3])
    else:
        sys.exit(__doc__)
