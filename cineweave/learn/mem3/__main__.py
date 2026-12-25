"""Dòng lệnh của memory 3 tầng. Chạy từ cineweave/learn:  python -m mem3 <lệnh>

  build                      dựng lại tầng 1 và 2 từ notes/, nạp playbook tầng 3 và sổ luyện tập
  train [--epochs 300]       học GNN trên đồ thị; in so sánh dự đoán cạnh: chữ thuần / GNN
  query "<câu hỏi>" [-k 6]   truy hồi: playbook, kỹ năng, bằng chứng từ video
  search "<câu hỏi>"         danh sách phẳng có hạng ở từng chặng (dense, bm25, gnn)
  eval [evalset.json]        bảng so sánh các chặng trên bộ câu hỏi có đáp án
  cluster                    đề xuất playbook từ cụm kỹ năng (GNN) -> memory/tier3/_proposals.json
  links                      cặp kỹ năng GNN cho là liên quan mà chưa nối
  practice --task .. --used sk:a,pb:b --outcome win|fail|mixed --note ..
  stats                      đếm mục từng tầng, cạnh từng loại
"""
from __future__ import annotations

import argparse
import json
import sys
from collections import Counter
from pathlib import Path

from . import consolidate, store


def cmd_eval(path: Path, k: int = 10):
    import numpy as np
    from .retrieve import Retriever
    mem = store.load()
    R = Retriever(mem)
    qs = json.loads(path.read_text())
    setups = [("dense (embedder)", dict(use_bm25=False, use_gnn=False, use_rerank=False)),
              ("bm25", dict(use_dense=False, use_gnn=False, use_rerank=False)),
              ("dense + bm25", dict(use_gnn=False, use_rerank=False)),
              ("dense + bm25 + gnn", dict(use_rerank=False)),
              ("dense + bm25 + rerank", dict(use_gnn=False)),
              ("dense + bm25 + gnn + rerank", dict())]
    if R.graph is None:
        setups = [s for s in setups if "gnn" not in s[0]]
    rows = []
    for name, kw in setups:
        r5, r10, mrr, ndcg = [], [], [], []
        for q in qs:
            gold = set(q["gold"])
            got = [h["id"] for h in R.search(q["q"], k=k, tiers=(2, 3), **kw)]
            rel = [1 if g in gold else 0 for g in got]
            r5.append(sum(rel[:5]) / min(len(gold), 5))
            r10.append(sum(rel[:10]) / min(len(gold), 10))
            first = next((i for i, x in enumerate(rel) if x), None)
            mrr.append(0 if first is None else 1 / (first + 1))
            dcg = sum(x / np.log2(i + 2) for i, x in enumerate(rel))
            idcg = sum(1 / np.log2(i + 2) for i in range(min(len(gold), k)))
            ndcg.append(dcg / idcg)
        rows.append({"setup": name, "recall@5": round(float(np.mean(r5)), 3), "recall@10": round(float(np.mean(r10)), 3),
                     "mrr@10": round(float(np.mean(mrr)), 3), "ndcg@10": round(float(np.mean(ndcg)), 3)})
    print(f"{len(qs)} câu hỏi, {sum(1 for it in mem.items if it.tier in (2, 3))} mục tầng 2-3")
    print(f"{'cấu hình':32s} recall@5  recall@10  mrr@10  ndcg@10")
    for r in rows:
        print(f"{r['setup']:32s} {r['recall@5']:8.3f}  {r['recall@10']:9.3f}  {r['mrr@10']:6.3f}  {r['ndcg@10']:7.3f}")
    (store.INDEX / "eval_report.json").write_text(json.dumps({"n_queries": len(qs), "rows": rows}, ensure_ascii=False, indent=1))


def main():
    ap = argparse.ArgumentParser(prog="mem3", description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("build")
    s = sub.add_parser("train"); s.add_argument("--epochs", type=int, default=300)
    s = sub.add_parser("query"); s.add_argument("q"); s.add_argument("-k", type=int, default=6); s.add_argument("--full", action="store_true")
    s = sub.add_parser("search"); s.add_argument("q"); s.add_argument("-k", type=int, default=10)
    s = sub.add_parser("eval"); s.add_argument("path", nargs="?", default=str(store.MEM / "evalset.json"))
    sub.add_parser("cluster")
    sub.add_parser("links")
    s = sub.add_parser("practice"); s.add_argument("--task", required=True); s.add_argument("--used", default="")
    s.add_argument("--outcome", required=True, choices=["win", "fail", "mixed"]); s.add_argument("--note", required=True)
    s.add_argument("--artifact", default="")
    sub.add_parser("stats")
    a = ap.parse_args()

    if a.cmd == "build":
        mem = store.build()
        print(f"đã dựng: {len(mem.items)} mục, {len(mem.edges)} cạnh")
        a.cmd = "stats"
    if a.cmd == "stats":
        mem = store.load()
        c = Counter((it.tier, it.kind) for it in mem.items)
        for (tier, kind), n in sorted(c.items()):
            print(f"  tầng {tier}  {kind:9s} {n}")
        for r, n in Counter(r for _, r, _ in mem.edges).most_common():
            print(f"  cạnh  {r:12s} {n}")
    elif a.cmd == "train":
        from . import gnn
        rep = gnn.train(store.load(), epochs=a.epochs)
        print(json.dumps(rep, indent=1))
    elif a.cmd == "query":
        from .retrieve import Retriever, render
        mem = store.load()
        print(render(Retriever(mem).recall(a.q, a.k), mem, a.full))
    elif a.cmd == "search":
        from .retrieve import Retriever
        for h in Retriever(store.load()).search(a.q, k=a.k):
            print(f"{h['score']:7.3f}  t{h['tier']}  {h['id']:42s} {h['why']}  {h['item'].text[:90]}")
    elif a.cmd == "eval":
        cmd_eval(Path(a.path))
    elif a.cmd == "cluster":
        for c in consolidate.cluster(store.load()):
            print(f"cụm {c['cluster']} ({c['n_sources']} nguồn, {'/'.join(c['areas'])}):")
            for s in c["skills"]:
                print(f"   {s['id']}  {s['title']}")
    elif a.cmd == "links":
        for l in consolidate.suggest_links(store.load()):
            print(f"gnn {l['gnn']:.2f}  chữ {l['text']:.2f}  {l['a']}  <->  {l['b']}")
    elif a.cmd == "practice":
        used = [u.strip() for u in a.used.split(",") if u.strip()]
        print(json.dumps(consolidate.practice(a.task, used, a.outcome, a.note, a.artifact), ensure_ascii=False))


if __name__ == "__main__":
    sys.exit(main())
