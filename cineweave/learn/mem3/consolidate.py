"""Đưa mục lên tầng trên, và ghi lại kết quả luyện tập.

- cluster(): gom kỹ năng tầng 2 thành cụm trong không gian GNN. Mỗi cụm là một đề xuất playbook tầng 3:
  người gộp (agent) đọc đề xuất và viết memory/tier3/<id>.md. Code không tự viết playbook.
- suggest_links(): cặp kỹ năng mà GNN cho là có liên quan nhưng chưa có cạnh; để người gộp xem có nên nối không.
- practice(): một lần luyện tập (đã dùng mục nào, kết quả, rút ra gì) -> memory/practice.jsonl.
  Lần build sau, số lần đạt/hỏng đổi điểm ưu tiên của mục khi truy hồi.
"""
from __future__ import annotations

import datetime
import json

import numpy as np

from .store import INDEX, MEM, Memory


def cluster(mem: Memory, max_size: int = 9, threshold: float = 0.55) -> list[dict]:
    from sklearn.cluster import AgglomerativeClustering
    H = np.load(INDEX / "gnn_emb.npy")
    idx = [i for i, it in enumerate(mem.items) if it.kind == "skill"]
    if len(idx) < 3:
        return []
    X = H[idx]
    lab = AgglomerativeClustering(n_clusters=None, distance_threshold=threshold, metric="cosine", linkage="average").fit_predict(X)
    out = []
    for c in sorted(set(lab)):
        members = [idx[j] for j in np.where(lab == c)[0]]
        if len(members) < 2:
            continue
        cen = H[members].mean(0)
        members.sort(key=lambda i: -float(H[i] @ cen))
        its = [mem.items[i] for i in members[:max_size]]
        areas = sorted({it.data.get("area", "") for it in its})
        srcs = sorted({s for it in its for s in it.data.get("sources", [])})
        out.append({"cluster": int(c), "areas": areas, "n_sources": len(srcs),
                    "skills": [{"id": it.id, "title": it.data.get("title"), "goal": it.data.get("goal")} for it in its]})
    out.sort(key=lambda c: (-c["n_sources"], -len(c["skills"])))
    (MEM / "tier3").mkdir(parents=True, exist_ok=True)
    (MEM / "tier3" / "_proposals.json").write_text(json.dumps(out, ensure_ascii=False, indent=1))
    return out


def suggest_links(mem: Memory, top: int = 30) -> list[dict]:
    H = np.load(INDEX / "gnn_emb.npy")
    idx = [i for i, it in enumerate(mem.items) if it.tier == 2]
    have = {(a, b) for a, _, b in mem.edges} | {(b, a) for a, _, b in mem.edges}
    S = H[idx] @ H[idx].T
    T = mem.emb[idx] @ mem.emb[idx].T
    cand = []
    for a in range(len(idx)):
        for b in range(a):
            ia, ib = mem.items[idx[a]].id, mem.items[idx[b]].id
            if (ia, ib) in have:
                continue
            # đáng chú ý nhất: đồ thị bảo gần mà chữ không giống
            cand.append((float(S[a, b] - 0.5 * T[a, b]), float(S[a, b]), float(T[a, b]), ia, ib))
    cand.sort(reverse=True)
    return [{"a": a, "b": b, "gnn": round(s, 3), "text": round(t, 3)} for _, s, t, a, b in cand[:top]]


def practice(task: str, used: list[str], outcome: str, note: str, artifact: str = "") -> dict:
    assert outcome in ("win", "fail", "mixed")
    rec = {"date": datetime.date.today().isoformat(), "task": task, "used": used, "outcome": outcome,
           "note": note, "artifact": artifact}
    MEM.mkdir(exist_ok=True)
    with (MEM / "practice.jsonl").open("a") as f:
        f.write(json.dumps(rec, ensure_ascii=False) + "\n")
    return rec
