"""Truy hồi từ memory 3 tầng.

Một câu hỏi đi qua bốn chặng:
  1. dense   - embedder: câu hỏi gần nghĩa với mục nào
  2. lexical - BM25: trùng từ khoá (tên công cụ, phím tắt, thuật ngữ)
  3. graph   - GNN: mục nào nối với thứ câu hỏi đang chạm tới (kỹ năng cần trước, nguyên lý, bằng chứng)
  4. rerank  - cross-encoder đọc lại từng cặp (câu hỏi, mục) trong nhóm ứng viên đã gộp
Ba danh sách đầu gộp bằng RRF (cộng 1/(k+hạng)). Điểm cuối cộng thêm một chút cho mục đã luyện tập thành công.
Mỗi chặng tắt được (dùng cho bảng so sánh trong eval).
"""
from __future__ import annotations

import math
import re
from collections import Counter

import numpy as np

from . import models
from .gnn import GraphIndex
from .store import Memory

TOKEN = re.compile(r"[a-zA-ZÀ-ỹ0-9]+")


def tokens(s: str) -> list[str]:
    return [t.lower() for t in TOKEN.findall(s)]


class BM25:
    def __init__(self, docs: list[str], k1: float = 1.4, b: float = 0.7):
        self.tf = [Counter(tokens(d)) for d in docs]
        self.len = np.array([sum(c.values()) for c in self.tf], dtype=np.float32)
        self.avg = float(self.len.mean()) if len(docs) else 1.0
        df = Counter(t for c in self.tf for t in c)
        n = len(docs)
        self.idf = {t: math.log(1 + (n - f + 0.5) / (f + 0.5)) for t, f in df.items()}
        self.k1, self.b = k1, b

    def scores(self, q: str) -> np.ndarray:
        out = np.zeros(len(self.tf), np.float32)
        for t in set(tokens(q)):
            idf = self.idf.get(t)
            if not idf:
                continue
            for i, c in enumerate(self.tf):
                f = c.get(t, 0)
                if f:
                    out[i] += idf * f * (self.k1 + 1) / (f + self.k1 * (1 - self.b + self.b * self.len[i] / self.avg))
        return out


def rrf(rankings: list[np.ndarray], k: int = 60) -> np.ndarray:
    """rankings: mỗi cái là mảng chỉ số đã xếp từ tốt tới kém. Trả về điểm gộp cho mọi mục."""
    n = max(int(r.max()) for r in rankings if len(r)) + 1
    out = np.zeros(n, np.float64)
    for r in rankings:
        out[r] += 1.0 / (k + 1 + np.arange(len(r)))
    return out


class Retriever:
    def __init__(self, mem: Memory):
        self.mem = mem
        self.bm25 = BM25([it.text for it in mem.items])
        self.graph = None
        if GraphIndex.available():
            g = GraphIndex(mem)
            if g.H.shape[0] == len(mem.items):
                self.graph = g
        # không trả về nút "nguồn" (video): nó chỉ để nối đồ thị
        self.mask = np.array([it.kind != "source" for it in mem.items])

    def prior(self, i: int) -> float:
        """Mục đã luyện tập thành công được cộng điểm; thất bại nhiều bị trừ. Trung bình Beta(1,1)."""
        p = self.mem.items[i].data.get("practice") or {}
        w, f = p.get("win", 0), p.get("fail", 0)
        return ((w + 1) / (w + f + 2) - 0.5) * min(1.0, (w + f) / 3)

    def search(self, query: str, k: int = 8, tiers: tuple[int, ...] = (1, 2, 3), use_dense: bool = True,
               use_bm25: bool = True, use_gnn: bool = True, use_rerank: bool = True, pool: int = 30, depth: int = 50):
        mem = self.mem
        ok = self.mask & np.array([it.tier in tiers for it in mem.items])
        qv = models.embed_query(query)
        lists, parts = [], {}
        if use_dense:
            s = mem.emb @ qv
            s[~ok] = -1e9
            lists.append(np.argsort(-s)[:depth]); parts["dense"] = s
        if use_bm25:
            s = self.bm25.scores(query)
            s[~ok] = -1e9
            top = np.argsort(-s)[:depth]
            lists.append(top[s[top] > 0]); parts["bm25"] = s
        if use_gnn and self.graph is not None:
            s = self.graph.scores(qv).copy()
            s[~ok] = -1e9
            lists.append(np.argsort(-s)[:depth]); parts["gnn"] = s
        lists = [l[ok[l]] for l in lists]   # ít mục hơn depth thì argsort kéo theo cả mục đã loại
        lists = [l for l in lists if len(l)]
        if not lists:
            return []
        fused = rrf(lists)
        cand = np.argsort(-fused)[:pool]
        cand = cand[fused[cand] > 0]
        if use_rerank:
            rs = models.rerank(query, [mem.items[i].text[:1500] for i in cand])
            final = rs + 0.15 * np.array([self.prior(i) for i in cand])
        else:
            final = fused[cand] + 0.002 * np.array([self.prior(i) for i in cand])
        order = np.argsort(-final)[:k]
        out = []
        for j in order:
            i = int(cand[j])
            out.append({"id": mem.items[i].id, "tier": mem.items[i].tier, "kind": mem.items[i].kind,
                        "score": float(final[j]), "item": mem.items[i],
                        "why": {n: int(np.where(l == i)[0][0]) + 1 for n, l in zip(parts, lists) if i in l}})
        return out

    def recall(self, query: str, k: int = 6) -> dict:
        """Thứ một người vẽ cần khi bắt tay vào việc: playbook và kỹ năng hợp nhất, kèm bằng chứng tầng 1."""
        hits = self.search(query, k=k, tiers=(2, 3))
        out = {"query": query, "procedural": [], "semantic": [], "episodic": []}
        seen = set()
        for h in hits:
            (out["procedural"] if h["tier"] == 3 else out["semantic"]).append(h)
            for rel, nb in self.mem.neighbors(h["id"]):
                if rel == "evidence_of~" and nb not in seen and len(out["episodic"]) < 2 * k:
                    seen.add(nb)
                    out["episodic"].append({"id": nb, "for": h["id"], "item": self.mem.get(nb)})
        return out


def fmt_time(t) -> str:
    return f"{int(t) // 60:02d}:{int(t) % 60:02d}" if t is not None else "--:--"


def render(rec: dict, mem: Memory, full: bool = False) -> str:
    """In kết quả recall thành chữ để đọc (hoặc để dán vào brief của người vẽ)."""
    L = [f"# Memory cho: {rec['query']}", ""]
    for name, key in (("Tầng 3 - quy trình (playbook)", "procedural"), ("Tầng 2 - kỹ năng và khái niệm", "semantic")):
        if not rec[key]:
            continue
        L.append(f"## {name}")
        for h in rec[key]:
            it = h["item"]
            d = it.data
            if it.kind == "playbook":
                L.append(f"### {it.id}  {d.get('title', '')}   (điểm {h['score']:.2f})")
                L.append(d.get("body", "") if full else d.get("body", "")[:700])
            elif it.kind == "asset":
                L.append(f"### {it.id}  {d.get('name', '')}   (điểm {h['score']:.2f})")
                L.append(f"- {d.get('summary', '')}")
                L.append(f"- Hồ sơ: {d.get('_path', '')} (vẽ bằng studio/cast.py)")
                if d.get("outfits"):
                    L.append("- Trang phục: " + ", ".join(d["outfits"]))
                if d.get("presets"):
                    L.append("- Biểu cảm: " + ", ".join(d["presets"]))
                for rule in d.get("rules", []):
                    L.append(f"- Luật: {rule}")
            elif it.kind == "skill":
                pr = d.get("practice", {})
                tag = f"  · luyện: {pr.get('win', 0)} đạt / {pr.get('fail', 0)} hỏng" if pr.get("win") or pr.get("fail") else ""
                L.append(f"### {it.id}  {d.get('title', '')} ({d.get('vi', '')})   (điểm {h['score']:.2f}{tag})")
                L.append(f"- Mục đích: {d.get('goal', '')}")
                for n, s in enumerate(d.get("steps", []), 1):
                    L.append(f"  {n}. {s}")
                if d.get("why"):
                    L.append(f"- Vì sao: {d['why']}")
                for p in d.get("pitfalls", []):
                    L.append(f"- Tránh: {p}")
                if d.get("params"):
                    L.append("- Tham số: " + "; ".join(f"{k} = {v}" for k, v in d["params"].items()))
                if d.get("tools"):
                    L.append("- Công cụ: " + ", ".join(d["tools"]))
                L.append("- Nguồn: " + ", ".join(d.get("sources", [])))
            else:
                L.append(f"### {it.id}  {it.text}")
            L.append("")
    if rec["episodic"]:
        L.append("## Tầng 1 - đã thấy trong video (bằng chứng)")
        for e in rec["episodic"]:
            d = e["item"].data
            L.append(f"- [{d.get('source', '')} @ {fmt_time(d.get('t0'))}] {e['item'].text}  → {e['for']}")
    return "\n".join(L)
