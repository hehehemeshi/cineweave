"""Pipeline step 6, the part code can measure: style numbers, verbatim copying, and Burrows' Delta.
Standard library only. Plan: research/2026-12-12-dac-ta-ho-so-tac-gia.md, sections 2.2, 4 and 5.

Words are written units between spaces and punctuation; in Vietnamese that means syllables, which
is what the spec says to start with (section 6). Every number here is a description of a text,
not a verdict: thresholds and ranges come later, from the author's corpus.

Heuristics a reader should know:
  sentences   end at . ! ? … (one or more) or at a line break. Abbreviations are not handled.
  dialogue    a line that opens with a dash (- – —) is speech; inside it, a dash with spaces on both
              sides switches between speech and the narrator's tag ("- Đi thôi - hắn nói - trời sáng.").
              On other lines, text inside quotes (“ ” « » " ") is speech, and the clause just before
              "…: “" is its tag ("Anh ta nói rằng: “…”"). Tags count as narration too.
  pronouns    a raw count of words that can be narrator pronouns, outside speech; "bà" in a title
              ("bà Hương quản") is counted as well, so read it as a rough figure.
  copying     shared runs of N words (default 10), compared lower-case; punctuation ignored.
  Delta       z-scores of the most frequent words, from chunks of the reference texts; the distance
              of a text to a group is the mean absolute difference of z-scores to the group's mean.
"""
import math
import re
import statistics
from collections import Counter

WORD = re.compile(r"[^\W_]+(?:[-'’][^\W_]+)*")
SENT_END = re.compile(r"(?:[.!?…]+[\"”»’)]*)(?=\s|$)|\n+")
DASHES = "-–—"
TAG_SPLIT = re.compile(r"\s[-–—]\s")
QUOTED = re.compile(r"“[^”]*”|«[^»]*»|\"[^\"\n]*\"")
QUOTE_TAG = re.compile(r"([^.!?…“”«»\"]{1,80}):\s*[“«\"]")     # "Anh ta nói rằng: “…”" → "Anh ta nói rằng"
NARRATOR_PRONOUNS = ["hắn", "y", "gã", "chàng", "nàng", "lão", "ông", "bà", "cô", "anh", "thị", "mụ", "nó", "người"]
NARRATOR_PRONOUNS_EN = ["i", "we", "he", "she", "they", "me", "him", "her", "them"]
PRONOUNS = {"vi": NARRATOR_PRONOUNS, "en": NARRATOR_PRONOUNS_EN}
# English tags sit next to a quote: '"…," said Perion.' / '"…" he said.' / 'Robin said, "…'.
# Quotes are first replaced by a marker, so straight quotes cannot be read as tags.
QM = "\x00"
EN_TAG_AFTER = re.compile(QM + r"\s*,?\s*([^" + QM + r".!?;:,]{1,40}?)\s*(?=[,.;:!?—]|" + QM + r"|$)")
EN_TAG_BEFORE = re.compile(r"(?:^|[.!?]\s+|" + QM + r"\s+)([^" + QM + r".!?,]{1,50}?),\s*" + QM)   # "…: “" is already caught by QUOTE_TAG


def words(text):
    return [w.lower() for w in WORD.findall(text)]


def sentences(text):
    out = []
    for part in SENT_END.split(text):
        part = part.strip().lstrip(DASHES).strip()
        n = len(WORD.findall(part))
        if n:
            out.append(n)
    return out


def split_speech(text, lang="vi"):
    """(speech text, narration text, tag text) by the heuristics above. lang="en" adds English tags
    next to quotes; text before a closing quote that does not start a tag is not counted as a tag."""
    speech, narration, tags = [], [], []
    for line in text.splitlines():
        s = line.strip()
        if not s:
            continue
        if s[0] in DASHES:
            parts = TAG_SPLIT.split(" " + s.lstrip(DASHES).strip() + " ")
            for i, seg in enumerate(parts):
                (speech if i % 2 == 0 else tags).append(seg)
            narration += parts[1::2]
        else:
            q = QUOTED.findall(s)
            speech += q
            if q:
                tags += [m.group(1) for m in QUOTE_TAG.finditer(s)]
                if lang == "en":
                    m_s = QUOTED.sub(QM, s)
                    tags += [m.group(1) for m in EN_TAG_AFTER.finditer(m_s) if m.group(1).strip()]
                    tags += [m.group(1) for m in EN_TAG_BEFORE.finditer(m_s)]
            narration.append(QUOTED.sub(" ", s))
    return " ".join(speech), " ".join(narration), " ".join(tags)


def _per_k(n, total, k=1000):
    return round(n * k / total, 2) if total else 0.0


def style(text, top=30, pronouns=None, lang="vi"):
    """Style numbers of one text. lang: "vi" or "en" (pronoun list and English dialogue tags)."""
    w = words(text)
    total = len(w)
    sl = sentences(text)
    paras = [p for p in text.splitlines() if p.strip()]
    speech, narration, tags = split_speech(text, lang)
    sw, nw = words(speech), words(narration)
    nar = Counter(nw)
    plist = pronouns or PRONOUNS[lang]
    tag_words = Counter(x for x in words(tags) if x not in plist)
    return {
        "words": total,
        "sentences": len(sl),
        "sentence_len": {"median": statistics.median(sl) if sl else 0,
                         "mean": round(statistics.fmean(sl), 2) if sl else 0,
                         "sd": round(statistics.pstdev(sl), 2) if len(sl) > 1 else 0,
                         "p10": _pct(sl, 10), "p90": _pct(sl, 90)},
        "paragraphs": len(paras),
        "paragraph_len_median": statistics.median([len(WORD.findall(p)) for p in paras]) if paras else 0,
        "dialogue_share": round(len(sw) / total, 3) if total else 0.0,
        "dash_lines_share": round(sum(1 for p in paras if p.strip()[0] in DASHES) / len(paras), 3) if paras else 0.0,
        "narrator_pronouns_per_1000": {p: _per_k(nar[p], len(nw)) for p in plist if nar[p]},
        "tag_words": tag_words.most_common(10),
        "punct_per_1000": {"!": _per_k(text.count("!"), total), "?": _per_k(text.count("?"), total),
                           "…": _per_k(text.count("…") + text.count("..."), total),
                           ",": _per_k(text.count(","), total)},
        "top_words_per_1000": [(x, _per_k(n, total)) for x, n in Counter(w).most_common(top)],
    }


def _pct(xs, p):
    if not xs:
        return 0
    s = sorted(xs)
    return s[min(len(s) - 1, int(len(s) * p / 100))]


# ---------------------------------------------------------------- copying

def ngram_index(texts, n=10):
    """{hash of n-gram: (text name, word position)} for the first time each n-gram occurs."""
    ix = {}
    for name, text in texts:
        w = words(text)
        for i in range(len(w) - n + 1):
            ix.setdefault(hash(tuple(w[i:i + n])), (name, i))
    return ix


def copying(candidate, texts=None, n=10, index=None, show=5):
    """How much of the candidate repeats the reference texts word for word.
    share  = share of the candidate's words that sit inside a shared run of n or more words
    spans  = the longest shared runs, with where they are in the reference texts"""
    ix = index if index is not None else ngram_index(texts, n)
    w = words(candidate)
    covered = [False] * len(w)
    hits = {}
    for i in range(len(w) - n + 1):
        h = ix.get(hash(tuple(w[i:i + n])))
        if h:
            hits[i] = h
            for j in range(i, i + n):
                covered[j] = True
    spans, i = [], 0
    while i < len(w):
        if covered[i]:
            j = i
            while j < len(w) and covered[j]:
                j += 1
            src = hits.get(i)
            spans.append({"words": j - i, "text": " ".join(w[i:j]),
                          "source": f"{src[0]}, từ thứ {src[1] + 1}" if src else None})
            i = j
        else:
            i += 1
    spans.sort(key=lambda s: -s["words"])
    return {"n": n, "words": len(w), "copied_words": sum(covered),
            "share": round(sum(covered) / len(w), 4) if w else 0.0,
            "longest": spans[0]["words"] if spans else 0, "spans": spans[:show]}


# ---------------------------------------------------------------- Delta

def chunks(text, size):
    w = words(text)
    return [w[i:i + size] for i in range(0, len(w) - size + 1, size)]


def _freqs(ws, vocab):
    c, total = Counter(ws), len(ws)
    return [c[v] / total for v in vocab]


def delta(candidate, groups, mfw=300, chunk=5000):
    """groups: {"A": [text, ...], "B": [...], ...}; the first group is the author to imitate.
    Every text is cut into chunks of `chunk` words; the most frequent `mfw` words over all chunks
    are the features; z-scores use the mean and spread over all chunks.
    Returns the candidate's distance to each group's mean, and for the first group the distances
    of its own chunks when each is left out in turn (the author's distance from himself)."""
    # join each group first: short files (passages, chapters) would otherwise give no chunk at all
    gch = {g: chunks("\n".join(texts), chunk) for g, texts in groups.items()}
    allch = [c for cs in gch.values() for c in cs]
    first = next(iter(groups))
    if len(gch[first]) < 3:
        raise ValueError(f"nhóm {first} cần ít nhất 3 đoạn {chunk} chữ (đang có {len(gch[first])})")
    vocab = [v for v, _ in Counter(x for c in allch for x in c).most_common(mfw)]
    F = {g: [_freqs(c, vocab) for c in cs] for g, cs in gch.items()}
    allF = [f for fs in F.values() for f in fs]

    def stats(rows):
        mu = [statistics.fmean(col) for col in zip(*rows)]
        sd = [statistics.pstdev(col) or 1e-9 for col in zip(*rows)]
        return mu, sd

    def z(f, mu, sd):
        return [(a - m) / s for a, m, s in zip(f, mu, sd)]

    def dist(za, zb):
        return statistics.fmean(abs(a - b) for a, b in zip(za, zb))

    mu, sd = stats(allF)
    Z = {g: [z(f, mu, sd) for f in fs] for g, fs in F.items()}
    cent = {g: [statistics.fmean(col) for col in zip(*zs)] for g, zs in Z.items() if zs}
    cw = words(candidate)
    zc = z(_freqs(cw, vocab), mu, sd)
    own = []
    for i in range(len(Z[first])):
        rest = Z[first][:i] + Z[first][i + 1:]
        c_rest = [statistics.fmean(col) for col in zip(*rest)]
        own.append(round(dist(Z[first][i], c_rest), 3))
    return {"mfw": len(vocab), "chunk": chunk, "candidate_words": len(cw),
            "short": len(cw) < 2000,
            "to_groups": {g: round(dist(zc, c), 3) for g, c in cent.items()},
            "chunks": {g: len(cs) for g, cs in gch.items()},
            "own_band": {"min": min(own), "median": statistics.median(own), "max": max(own)}}


# ---------------------------------------------------------------- text report

def render_style(name, s):
    sl = s["sentence_len"]
    out = [f"## {name}",
           f"- Số chữ: {s['words']}; số câu: {s['sentences']}; số đoạn: {s['paragraphs']} "
           f"(trung vị {s['paragraph_len_median']} chữ/đoạn)",
           f"- Độ dài câu (chữ): trung vị {sl['median']}, trung bình {sl['mean']}, độ lệch {sl['sd']}, "
           f"10% ngắn nhất ≤ {sl['p10']}, 10% dài nhất ≥ {sl['p90']}",
           f"- Lời thoại: {round(s['dialogue_share'] * 100, 1)}% số chữ; "
           f"{round(s['dash_lines_share'] * 100, 1)}% số đoạn mở bằng gạch ngang",
           "- Chữ có thể là đại từ người kể, ngoài thoại, trên 1.000 chữ (đếm thô, gồm cả danh xưng như \"bà Hương\"): "
           + (", ".join(f"{p} {v}" for p, v in s["narrator_pronouns_per_1000"].items()) or "không có"),
           "- Chữ hay gặp trong lời dẫn thoại, trừ đại từ (\"hắn nói\", \"anh ta nói rằng:\"): "
           + (", ".join(f"{w} ({n})" for w, n in s["tag_words"]) or "không có"),
           "- Dấu câu trên 1.000 chữ: " + ", ".join(f"{k} {v}" for k, v in s["punct_per_1000"].items()),
           "- Chữ hay gặp nhất (trên 1.000 chữ): " + ", ".join(f"{w} {v}" for w, v in s["top_words_per_1000"][:20])]
    return "\n".join(out)


def render_copying(c):
    out = [f"## Chép nguyên văn (chuỗi chung từ {c['n']} chữ trở lên)",
           f"- {c['copied_words']}/{c['words']} chữ nằm trong chuỗi chung ({round(c['share'] * 100, 2)}%); "
           f"chuỗi dài nhất {c['longest']} chữ"]
    out += [f"- {s['words']} chữ: \"{s['text'][:160]}\" ({s['source']})" for s in c["spans"]]
    return "\n".join(out)


def render_delta(d):
    g = d["to_groups"]
    first = next(iter(g))
    out = [f"## Delta ({d['mfw']} chữ hay gặp nhất, đoạn {d['chunk']} chữ)",
           "- Số đoạn mỗi nhóm: " + ", ".join(f"{k} {v}" for k, v in d["chunks"].items()),
           "- Khoảng cách của bài tới từng nhóm (nhỏ hơn là gần hơn): " + ", ".join(f"{k} {v}" for k, v in g.items()),
           f"- Chính các đoạn của {first}, bỏ ra lần lượt, cách phần còn lại: thấp nhất {d['own_band']['min']}, "
           f"trung vị {d['own_band']['median']}, cao nhất {d['own_band']['max']}"]
    if d["short"]:
        out.append(f"- CHÚ Ý: bài chỉ có {d['candidate_words']} chữ. Dưới khoảng 2.000 chữ, Delta không đáng tin "
                   "(đặc tả mục 4.3); chỉ xem các số đo đơn giản ở trên.")
    if len(g) == 1:
        out.append("- Chỉ có một nhóm, nên chưa nói được bài gần tác giả hơn ai. Thêm nhóm B hoặc R bằng --other.")
    return "\n".join(out)
