"""Machine blind test: can a simple classifier tell the real held-out text from the model's text?

It has no memory of any book, so it cannot recognise the plot. It sees only the surface of the prose
in short windows: the rates of the most frequent common words (function words, thou/ye, and/but...),
sentence length and punctuation. Standard library only.

  python3 scripts/discriminate.py data/rehearsal-morris RUN_DIR[:kind] [RUN_DIR[:kind] ...] [--window 150]

kind is base, tuned, picked or revised (default: every write_<kind>.jsonl found).
Cross-validation leaves one card out at a time, so windows of the same card are never in both the
training and the test side. Accuracy 50% means the classifier cannot tell them apart; 100% means it
always can. Lower is better for the model.
"""
import json
import math
import random
import re
import sys
from collections import Counter
from pathlib import Path

WORD = re.compile(r"[A-Za-z]+(?:'[a-z]+)?")
PUNCT = [",", ";", ":", "!", "?", '"', "'", "(", "-"]


def clean_output(text):
    return re.split(r"\n\s*###", text)[0].strip()


def load(p):
    return [json.loads(l) for l in open(p, encoding="utf-8") if l.strip()]


def common_words(text, k=120):
    """The k most frequent words of a reference text, leaving out names (words mostly capitalised)."""
    cap, low = Counter(), Counter()
    for w in WORD.findall(text):
        (low if w.islower() else cap)[w.lower()] += 1
    total = low + cap
    return [w for w, _ in total.most_common(k * 3) if low[w] >= cap[w]][:k]


def windows(text, size):
    """Consecutive windows of `size` words, keeping the raw text so punctuation can be counted."""
    toks = text.split()
    return [" ".join(toks[i:i + size]) for i in range(0, len(toks) - size + 1, size)]


def features(win, vocab):
    ws = [w.lower() for w in WORD.findall(win)]
    n = max(1, len(ws))
    c = Counter(ws)
    f = [c[v] / n for v in vocab]
    sents = [s for s in re.split(r"[.!?]+[\"'’”]?\s+", win) if s.strip()]
    f.append(n / max(1, len(sents)) / 50)
    f += [win.count(p) / n for p in PUNCT]
    return f


def standardise(train, test):
    d = len(train[0])
    mu = [sum(x[j] for x in train) / len(train) for j in range(d)]
    sd = [math.sqrt(sum((x[j] - mu[j]) ** 2 for x in train) / len(train)) or 1.0 for j in range(d)]
    z = lambda xs: [[(x[j] - mu[j]) / sd[j] for j in range(d)] for x in xs]
    return z(train), z(test)


def fit(X, y, lam=1.0, steps=300, lr=0.1):
    """L2 logistic regression by full-batch gradient descent."""
    d, n = len(X[0]), len(X)
    w, b = [0.0] * d, 0.0
    for _ in range(steps):
        gw, gb = [lam * wj / n for wj in w], 0.0
        for x, t in zip(X, y):
            p = 1 / (1 + math.exp(-max(-30, min(30, sum(a * c for a, c in zip(w, x)) + b))))
            e = (p - t) / n
            gb += e
            for j in range(d):
                gw[j] += e * x[j]
        w = [wj - lr * g for wj, g in zip(w, gw)]
        b -= lr * gb
    return w, b


def score(model, x):
    w, b = model
    return sum(a * c for a, c in zip(w, x)) + b


def auc(pos, neg):
    """Probability that a random real window scores higher than a random model window."""
    if not pos or not neg:
        return float("nan")
    wins = sum((p > q) + 0.5 * (p == q) for p in pos for q in neg)
    return wins / (len(pos) * len(neg))


def cross_validate(real, fake, vocab, size):
    """real, fake: {card_id: text}. Leave one card out. Returns window accuracy, AUC, n windows."""
    rows = []                         # (card, label, features); label 1 = real
    for lab, texts in ((1, real), (0, fake)):
        for cid, t in texts.items():
            for win in windows(t, size):
                rows.append((cid, lab, features(win, vocab)))
    cards = sorted(set(real) & set(fake))
    correct = total = 0
    pos, neg = [], []
    for held in cards:
        tr = [r for r in rows if r[0] != held and r[0] in cards]
        te = [r for r in rows if r[0] == held]
        if not te or len({r[1] for r in tr}) < 2:
            continue
        Xtr, Xte = standardise([r[2] for r in tr], [r[2] for r in te])
        m = fit(Xtr, [r[1] for r in tr])
        for r, x in zip(te, Xte):
            s = score(m, x)
            correct += (s > 0) == (r[1] == 1)
            total += 1
            (pos if r[1] == 1 else neg).append(s)
    return {"accuracy": correct / max(1, total), "auc": auc(pos, neg), "windows": total,
            "real_windows": len(pos), "model_windows": len(neg)}


def main(argv):
    if len(argv) < 2:
        print(__doc__)
        return
    size = int(argv[argv.index("--window") + 1]) if "--window" in argv else 150
    argv = [a for i, a in enumerate(argv) if a != "--window" and (i == 0 or argv[i - 1] != "--window")]
    d = Path(argv[0])
    vocab = common_words((d / "ref_Morris.txt").read_text(encoding="utf-8"))
    real = {r["id"]: r["text"] for r in load(d / "heldout_reference.jsonl")}
    print(f"window={size} words, {len(vocab)} common words + sentence length + punctuation; "
          f"leave-one-card-out. 50% = cannot tell apart (good for the model), 100% = always can.\n")
    rnd = random.Random(0)
    rr = list(real.items())
    rnd.shuffle(rr)
    # control: two halves of the real book against each other should sit near 50%
    half = {cid: t for cid, t in rr}
    a = {cid: " ".join(t.split()[: len(t.split()) // 2]) for cid, t in half.items()}
    b = {cid: " ".join(t.split()[len(t.split()) // 2:]) for cid, t in half.items()}
    r = cross_validate(a, b, vocab, size)
    print(f"{'control: real first half vs real second half':48} acc={r['accuracy']:.0%}  auc={r['auc']:.2f}  windows={r['windows']}")
    for spec in argv[1:]:
        rd, _, only = spec.partition(":")
        kinds = [only] if only else ["base", "tuned", "picked", "revised"]
        for kind in kinds:
            f = Path(rd) / f"write_{kind}.jsonl"
            if not f.exists():
                continue
            fake = {x["id"]: clean_output(x["text"]) for x in load(f)}
            r = cross_validate(real, fake, vocab, size)
            print(f"{Path(rd).name + ' / ' + kind:48} acc={r['accuracy']:.0%}  auc={r['auc']:.2f}  "
                  f"windows={r['real_windows']} real + {r['model_windows']} model")


if __name__ == "__main__":
    main(sys.argv[1:])
