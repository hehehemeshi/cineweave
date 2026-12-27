"""Join extractor output with the passages: split each passage at the scene starts the extractor gave,
and write {"card", "text", "source", "row", "seg"} lines for `memory.py train-pairs`.

The extractor never rewrites the text. It only names the exact words where a new segment starts.
A start that is missing, not unique, or out of order is an error for that passage.
"""
import json

from cineweave.writing.train_card import BEFORE_WORDS
from cineweave.memory.corpus import clean_text, trim_fragments

MIN_WORDS = 200


def split_passage(text, starts):
    """starts: the start phrases of segments 2..n. Return (segments, problems)."""
    cuts = [0]
    probs = []
    for s in starts:
        if not isinstance(s, str) or not s.strip():
            probs.append("start rỗng")
            continue
        n = text.count(s)
        if n != 1:
            probs.append(f"start xuất hiện {n} lần (phải đúng 1): {s[:60]!r}")
            continue
        pos = text.index(s)
        if pos <= cuts[-1]:
            probs.append(f"start không theo thứ tự: {s[:60]!r}")
            continue
        cuts.append(pos)
    if probs:
        return None, probs
    cuts.append(len(text))
    segs = [text[a:b].strip() for a, b in zip(cuts, cuts[1:])]
    for i, s in enumerate(segs):
        if len(s.split()) < MIN_WORDS:
            probs.append(f"đoạn {i + 1} chỉ có {len(s.split())} chữ (tối thiểu {MIN_WORDS})")
    return segs, probs


def assemble(passages, extracted):
    """passages: {row: {"text", "source"}}; extracted: iterable of {"row", "segments"}.
    Yields (row, out_lines, problems)."""
    for ex in extracted:
        row = ex.get("row")
        if row not in passages:
            yield row, [], [f"không có đoạn văn số {row}"]
            continue
        if ex.get("skip"):
            yield row, [], []                      # extractor says: nobody on stage, leave it out
            continue
        segs_in = ex.get("segments") or []
        if not segs_in or segs_in[0].get("start") is not None:
            yield row, [], ["đoạn đầu phải có start = null"]
            continue
        texts, probs = split_passage(passages[row]["text"], [s.get("start") for s in segs_in[1:]])
        if probs:
            yield row, [], probs
            continue
        texts = [clean_text(t) for t in texts]
        if not passages[row].get("before"):         # an extract, not a contiguous corpus: may start or end mid-sentence
            texts[0] = trim_fragments(texts[0])
        texts[-1] = trim_fragments(texts[-1])
        out = []
        for i, (s, t) in enumerate(zip(segs_in, texts)):
            card = dict(s.get("card") or {})
            # "before" is filled by code, never by the extractor: the passage's own lead-in for the
            # first segment (contiguous corpus), the previous segment for the others
            before = passages[row].get("before", "") if i == 0 else texts[i - 1]
            if before:
                card["before"] = " ".join(before.split()[-BEFORE_WORDS:])
            else:
                card.pop("before", None)
            out.append({"card": card, "text": t, "source": passages[row]["source"], "row": row, "seg": i + 1})
        yield row, out, []


def main(argv):
    import argparse
    ap = argparse.ArgumentParser(prog="assemble")
    ap.add_argument("passages", help="JSONL {row, source, text}")
    ap.add_argument("extracted", nargs="+", help="JSONL {row, segments} from the extractor")
    ap.add_argument("--out", required=True)
    a = ap.parse_args(argv)
    passages = {}
    for line in open(a.passages, encoding="utf-8"):
        if line.strip():
            r = json.loads(line)
            passages[r["row"]] = r
    ok = bad = skipped = 0
    with open(a.out, "w", encoding="utf-8") as f:
        for path in a.extracted:
            for n, line in enumerate(open(path, encoding="utf-8"), 1):
                if not line.strip():
                    continue
                try:
                    ex = json.loads(line)
                except json.JSONDecodeError as e:
                    print(f"LỖI {path}:{n}: không phải JSON: {e}")
                    bad += 1
                    continue
                if isinstance(ex, dict) and ex.get("skip"):
                    print(f"BỎ đoạn {ex.get('row')}: {ex['skip']}")
                    skipped += 1
                    continue
                for row, lines, probs in assemble(passages, [ex]):
                    for p in probs:
                        print(f"LỖI đoạn {row}: {p}")
                    bad += bool(probs)
                    for x in lines:
                        f.write(json.dumps(x, ensure_ascii=False) + "\n")
                        ok += 1
    print(f"{ok} đoạn cắt xong, {skipped} đoạn văn bỏ qua, {bad} đoạn văn lỗi; đã ghi {a.out}")
    return 1 if bad else 0
