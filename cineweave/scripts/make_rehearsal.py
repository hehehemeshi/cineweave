"""Build the files for a rehearsal run: one author's training pairs, the held-out cards, and the
reference texts that `memory.py compare` needs afterwards. Standard library only.

  python3 scripts/make_rehearsal.py data/gutenberg3-medieval/cards_with_text.jsonl data/rehearsal-morris \
      --author "William Morris" --hold "Wood_Beyond" --drop "Old French Romances" --others Cabell Pyle

For Colab (upload to Google Drive):
  train_pairs.jsonl     {"input": card, "output": passage}     the author's books minus the held-out one,
                                                               optional card fields dropped at random (--dropout)
  val_pairs.jsonl       same shape, full cards                 a share of the training books (--val), for the loss
  heldout_cards.jsonl   {"id", "input": card}                  cards of the held-out book (no text)
  manifest.json         settings, counts, sha256 of each file, leakage check
For the local measurement (stay on this machine):
  heldout_reference.jsonl  {"id", "text"}                      the real passages of the held-out book
  ref_<name>.txt            the author's training text, and each other author's text
"""
import argparse
import json
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from authormem import train_card  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("cards")
    ap.add_argument("out")
    ap.add_argument("--author", required=True)
    ap.add_argument("--hold", required=True, help="part of the held-out book's source name")
    ap.add_argument("--drop", nargs="*", default=[], help="books of the author to leave out entirely")
    ap.add_argument("--others", nargs="*", default=[], help="other authors for the comparison groups")
    ap.add_argument("--lang", default="en")
    ap.add_argument("--val", type=float, default=0.1, help="share of training pairs kept for validation loss")
    ap.add_argument("--dropout", type=float, default=0.3, help="chance to drop each optional card field in training")
    ap.add_argument("--seed", type=int, default=13)
    ap.add_argument("--general", action="store_true",
                    help="also write general_pairs.jsonl: every other author's pairs, minus the --others comparison groups "
                         "(stage 1 of training teaches following the card; the comparison authors stay unseen)")
    a = ap.parse_args()
    import hashlib
    import random
    rnd = random.Random(a.seed)
    rnd_gen = random.Random(a.seed + 1)      # separate stream: adding --general leaves the author's files unchanged
    OPTIONAL = ["before", "time", "pov", "extras", "mood", "value", "uses", "known"]

    norm = lambda s: s.replace("_", " ")
    rows = [json.loads(l) for l in open(a.cards, encoding="utf-8") if l.strip()]
    out = Path(a.out)
    out.mkdir(parents=True, exist_ok=True)
    train, held, ref, author_text, general = [], [], [], [], []
    others = {o: [] for o in a.others}
    for r in rows:
        src = norm(r["source"])
        if norm(a.author) in src:
            if any(norm(d) in src for d in a.drop):
                continue
            pair, probs, _ = train_card.make_pair(r["card"], r["text"], a.lang)
            if probs:
                print("bỏ qua (lỗi thẻ):", r.get("row"), probs)
                continue
            if norm(a.hold) in src:
                rid = f"{r['row']}-{r['seg']}"
                held.append({"id": rid, "input": pair["input"]})
                ref.append({"id": rid, "text": r["text"]})
            else:
                train.append((r, pair))
                author_text.append(r["text"])
        else:
            hit = [o for o in others if o in src]
            for o in hit:
                others[o].append(r["text"])
            if a.general and not hit:
                card = {k: v for k, v in r["card"].items() if not (k in OPTIONAL and rnd_gen.random() < a.dropout)}
                q, probs, _ = train_card.make_pair(card, r["text"], a.lang)
                if not probs:
                    general.append(q)

    def dump(name, items):
        with open(out / name, "w", encoding="utf-8") as f:
            for x in items:
                f.write(json.dumps(x, ensure_ascii=False) + "\n")

    # validation: whole passages (all segments of a row), so no text is shared with training
    rows_ = sorted({r["row"] for r, _ in train})
    rnd.shuffle(rows_)
    val_rows = set(rows_[:max(1, round(len(rows_) * a.val))]) if a.val else set()
    val = [p for r, p in train if r["row"] in val_rows]
    tr = []
    for r, p in train:
        if r["row"] in val_rows:
            continue
        card = {k: v for k, v in r["card"].items() if not (k in OPTIONAL and rnd.random() < a.dropout)}
        q, probs, _ = train_card.make_pair(card, r["text"], a.lang)
        tr.append(q)
    train = tr
    # leakage: no run of 10 words of the held-out book may occur in the training or validation text
    from authormem import measure
    ix = measure.ngram_index([(f"t{i}", p["output"]) for i, p in enumerate(train + val + general)], 10)
    leak = measure.copying("\n\n".join(x["text"] for x in ref), [], n=10, index=ix) if ref else {"share": 0}
    if leak["share"] > 0:
        print(f"LỖI: {leak['share']:.2%} văn của cuốn để riêng có trong dữ liệu train")
    dump("train_pairs.jsonl", train)
    dump("val_pairs.jsonl", val)
    dump("heldout_cards.jsonl", held)
    if a.general:
        dump("general_pairs.jsonl", general)
    dump("heldout_reference.jsonl", ref)
    (out / f"ref_{norm(a.author).split()[-1]}.txt").write_text("\n\n".join(author_text), encoding="utf-8")
    for o, ts in others.items():
        (out / f"ref_{o}.txt").write_text("\n\n".join(ts), encoding="utf-8")
    words = sum(len(p["output"].split()) for p in train)
    sha = {f: hashlib.sha256((out / f).read_bytes()).hexdigest()[:16]
           for f in ("train_pairs.jsonl", "val_pairs.jsonl", "heldout_cards.jsonl", "general_pairs.jsonl") if (out / f).exists()}
    (out / "manifest.json").write_text(json.dumps({
        "source": a.cards, "author": a.author, "held_out": a.hold, "dropped_books": a.drop, "lang": a.lang,
        "val_share": a.val, "field_dropout": a.dropout, "seed": a.seed,
        "counts": {"train": len(train), "val": len(val), "heldout": len(held), "train_words": words,
                   "general": len(general), "general_words": sum(len(p["output"].split()) for p in general)},
        "leakage_10gram_share": leak["share"], "sha256_16": sha}, indent=1), encoding="utf-8")
    print(f"train: {len(train)} cặp, {words} chữ | val: {len(val)} | held-out: {len(held)} thẻ | rò rỉ: {leak['share']:.2%} | "
          + ", ".join(f"{o}: {sum(len(t.split()) for t in ts)} chữ" for o, ts in others.items()))


if __name__ == "__main__":
    main()
