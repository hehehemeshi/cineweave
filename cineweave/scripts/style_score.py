"""Score how much each draft reads like the author on the surface (common words, sentence length,
punctuation), for picking among drafts. Higher = more like the author.

  python3 -I scripts/style_score.py DATA_DIR OUT.json TRAIN_FAKE.jsonl [...] -- SCORE.jsonl

It is trained on text that is NOT the held-out book: the author side is DATA_DIR/ref_<author>.txt
(other books), the machine side is older model drafts (TRAIN_FAKE files). It then scores each row
of SCORE.jsonl (rows with id, k, text) by the mean over its 150-word windows. As a check it prints
the AUC of held-out real windows against the scored drafts' windows (both unseen in training).
Caution: the final machine blind test uses the same kind of features, so after picking with this
score that test is no longer independent; the reader test is.
"""
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from discriminate import auc, clean_output, common_words, features, fit, load, score, standardise, windows  # noqa: E402

SIZE = 150


def train(author_text, fake_texts, vocab, cap=700, seed=0):
    rnd = random.Random(seed)
    real = windows(author_text, SIZE)
    fake = [w for t in fake_texts for w in windows(t, SIZE)]
    real = rnd.sample(real, min(cap, len(real)))
    fake = rnd.sample(fake, min(cap, len(fake)))
    X = [features(w, vocab) for w in real + fake]
    y = [1] * len(real) + [0] * len(fake)
    Xz, _ = standardise(X, X[:1])
    model = fit(Xz, y)
    d = len(X[0])
    mu = [sum(x[j] for x in X) / len(X) for j in range(d)]
    sd = [(sum((x[j] - mu[j]) ** 2 for x in X) / len(X)) ** 0.5 or 1.0 for j in range(d)]
    return model, mu, sd, len(real), len(fake)


def text_score(text, vocab, model, mu, sd):
    ws = windows(text, SIZE)
    if not ws:
        return None
    zs = [score(model, [(v - m) / s for v, m, s in zip(features(w, vocab), mu, sd)]) for w in ws]
    return sum(zs) / len(zs)


def main(argv):
    if "--" not in argv or len(argv) < 5:
        sys.exit(__doc__)
    cut = argv.index("--")
    data, out, fakes, to_score = Path(argv[0]), argv[1], argv[2:cut], argv[cut + 1]
    author_text = (data / "ref_Morris.txt").read_text(encoding="utf-8")
    vocab = common_words(author_text)
    fake_texts = [clean_output(x["text"]) for f in fakes for x in load(f)]
    model, mu, sd, nr, nf = train(author_text, fake_texts, vocab)
    rows = load(to_score)
    res = {}
    for x in rows:
        res[f"{x['id']}#{x['k']}"] = text_score(clean_output(x["text"]), vocab, model, mu, sd)
    Path(out).write_text(json.dumps(res, indent=1), encoding="utf-8")
    real = [r["text"] for r in load(data / "heldout_reference.jsonl")]
    zr = lambda w: score(model, [(v - m) / s for v, m, s in zip(features(w, vocab), mu, sd)])
    pos = [zr(w) for t in real for w in windows(t, SIZE)]
    neg = [zr(w) for x in rows for w in windows(clean_output(x["text"]), SIZE)]
    print(f"trained on {nr} author + {nf} machine windows; scored {len(res)} drafts -> {out}")
    print(f"check on unseen text: AUC held-out real vs scored drafts = {auc(pos, neg):.2f} (0.5 = no signal)")


if __name__ == "__main__":
    main(sys.argv[1:])
