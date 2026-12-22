"""Score a rehearsal run on this machine: does the trained model write closer to the author than the
untrained one, without copying? Standard library only.

  python3 scripts/score_rehearsal.py data/rehearsal-morris RUN_DIR [RUN_DIR ...] --author Morris --others Cabell Pyle

RUN_DIR is a run folder downloaded from Drive (it holds write_base.jsonl and write_tuned.jsonl).
Also writes RUN_DIR/blind/ for a blind reading: A/B files per card and a separate key file.
"""
import argparse
import json
import random
import re
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from authormem import measure  # noqa: E402


def clean_output(text):
    """Cut what a model writes after the passage: a new '### ' section (notes, another card)."""
    return re.split(r"\n\s*###", text)[0].strip()


def load(p):
    rows = [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]
    for r in rows:
        if "text" in r and "write_" in str(p):
            r["text"] = clean_output(r["text"])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("data")
    ap.add_argument("runs", nargs="+")
    ap.add_argument("--author", required=True)
    ap.add_argument("--others", nargs="+", required=True)
    ap.add_argument("--chunk", type=int, default=2000)
    ap.add_argument("--mfw", type=int, default=150)
    ap.add_argument("--n", type=int, default=10, help="copying: shared runs of n words")
    a = ap.parse_args()
    d = Path(a.data)
    groups = {a.author: [(d / f"ref_{a.author}.txt").read_text(encoding="utf-8")]}
    for o in a.others:
        groups[o] = [(d / f"ref_{o}.txt").read_text(encoding="utf-8")]
    ref = {r["id"]: r["text"] for r in load(d / "heldout_reference.jsonl")}

    def row(name, texts):
        joined = "\n\n".join(texts)
        r = measure.delta(joined, groups, mfw=a.mfw, chunk=a.chunk)
        dist = r["to_groups"]
        near = min(dist, key=dist.get)
        cp = measure.copying(joined, [(f"ref_{a.author}.txt", groups[a.author][0])], n=a.n)
        st = measure.style(joined, lang="en")
        print(f"{name:34} words={r['candidate_words']:6}  " + "  ".join(f"{g}={v:.3f}" for g, v in dist.items())
              + f"  nearest={near}  copied={cp['share']:.3%} longest={cp['longest']}"
              + f"  sent_median={st['sentence_len']['median']} dialogue={st['dialogue_share']:.0%}"
              + ("  [SHORT: under 2000 words, Delta unreliable]" if r["short"] else ""))

    print(f"Delta (lower = closer). Own band of {a.author}: see the real held-out row for scale.\n")
    row("REAL held-out book (the target)", list(ref.values()))
    for rd in map(Path, a.runs):
        for kind in ("base", "tuned", "picked", "revised", "p8"):
            f = rd / f"write_{kind}.jsonl"
            if f.exists():
                row(f"{rd.name} / {kind}", [x["text"] for x in load(f)])
        # blind reading uses the most finished text: revised, else the judge's pick, else the first draft
        best = next((rd / f"write_{k}.jsonl" for k in ("p8", "revised", "picked", "tuned") if (rd / f"write_{k}.jsonl").exists()), None)
        tuned = {x["id"]: x["text"] for x in load(best)} if best else {}
        if tuned:
            blind = rd / "blind"
            blind.mkdir(exist_ok=True)
            rnd = random.Random(7)
            key = {}
            for i in sorted(tuned):
                if i not in ref:
                    continue
                pair = [("model", tuned[i]), ("real", ref[i])]
                rnd.shuffle(pair)
                (blind / f"{i}_A.txt").write_text(pair[0][1], encoding="utf-8")
                (blind / f"{i}_B.txt").write_text(pair[1][1], encoding="utf-8")
                key[i] = {"A": pair[0][0], "B": pair[1][0]}
            (rd / "blind_KEY.json").write_text(json.dumps(key, indent=1), encoding="utf-8")
            print(f"   blind reading: {len(key)} cards in {blind} (key kept outside, in {rd / 'blind_KEY.json'})")


if __name__ == "__main__":
    main()
