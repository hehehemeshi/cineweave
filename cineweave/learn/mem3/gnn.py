"""GNN trên đồ thị memory: học vector cho mỗi mục từ chữ của nó VÀ từ những mục nối với nó.

Vì sao cần: embedder chỉ thấy chữ. Hai mục có thể liên quan mà chữ không giống nhau: một bước vẽ và nguyên lý
đứng sau nó, một kỹ năng và kỹ năng phải biết trước, một điều quan sát trong video và thẻ kỹ năng rút ra từ đó.
Các quan hệ này nằm trong cạnh của đồ thị (store.RELATIONS).

Mạng: R-GCN 2 lớp, mỗi quan hệ (và chiều ngược của nó) một ma trận, gộp hàng xóm bằng trung bình, có nhánh tắt
từ vector chữ. Viết bằng torch thuần, chạy cả đồ thị một lần (đồ thị nhỏ).

Học tự giám sát bằng dự đoán cạnh (InfoNCE): hai mục có cạnh nối phải gần nhau hơn các mục khác.
Mỗi vòng lặp chia cạnh làm hai phần: 80% để truyền tin, 20% để làm đích, nên mạng không được nhìn thấy cạnh nó
phải đoán.

Câu hỏi không phải nút của đồ thị. Để đưa câu hỏi vào cùng không gian, mạng còn được dạy một cách nhìn thứ hai:
mã hoá một nút khi **không cho xem hàng xóm** (chỉ có chữ) rồi vẫn phải tìm ra các nút nối với nó.
Lúc truy vấn, câu hỏi được mã hoá đúng theo cách đó.
"""
from __future__ import annotations

import json
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

from .store import INDEX, RELATIONS, Memory

KINDS = ["source", "episode", "practice", "skill", "concept", "playbook", "asset"]


class RGCN(nn.Module):
    def __init__(self, d_in: int, n_rel: int, d_hid: int = 256, d_out: int = 128, drop: float = 0.2):
        super().__init__()
        self.n_rel = n_rel
        self.inp = nn.Linear(d_in, d_hid)
        self.self1 = nn.Linear(d_hid, d_hid)
        self.rel1 = nn.ModuleList(nn.Linear(d_hid, d_hid, bias=False) for _ in range(n_rel))
        self.self2 = nn.Linear(d_hid, d_out)
        self.rel2 = nn.ModuleList(nn.Linear(d_hid, d_out, bias=False) for _ in range(n_rel))
        self.skip = nn.Linear(d_in, d_out, bias=False)
        self.drop = drop

    @staticmethod
    def _agg(h, edges, lin, n):
        """Trung bình của lin(h[j]) trên các hàng xóm j của mỗi nút, cho một quan hệ."""
        if edges.numel() == 0:
            return 0
        src, dst = edges
        out = torch.zeros(n, lin.out_features, device=h.device)
        out.index_add_(0, dst, lin(h[src]))
        deg = torch.zeros(n, device=h.device).index_add_(0, dst, torch.ones(len(dst), device=h.device))
        return out / deg.clamp(min=1).unsqueeze(1)

    def forward(self, x, rel_edges: list[torch.Tensor] | None):
        """rel_edges[r] = tensor (2, E_r) [nguồn, đích]. None = không cho xem hàng xóm."""
        n = x.shape[0]
        h0 = F.relu(self.inp(F.dropout(x, self.drop, self.training)))
        h1 = self.self1(h0)
        if rel_edges is not None:
            for r in range(self.n_rel):
                h1 = h1 + self._agg(h0, rel_edges[r], self.rel1[r], n)
        h1 = F.dropout(F.relu(h1), self.drop, self.training)
        h2 = self.self2(h1)
        if rel_edges is not None:
            for r in range(self.n_rel):
                h2 = h2 + self._agg(h1, rel_edges[r], self.rel2[r], n)
        return F.normalize(h2 + self.skip(x), dim=1)


def features(mem: Memory) -> torch.Tensor:
    """Vector chữ (embedder) ghép với loại mục (one-hot)."""
    kind = np.zeros((len(mem.items), len(KINDS)), np.float32)
    for i, it in enumerate(mem.items):
        kind[i, KINDS.index(it.kind)] = 1
    return torch.from_numpy(np.concatenate([mem.emb, kind], axis=1))


def edge_arrays(mem: Memory) -> np.ndarray:
    """(E, 3): [đầu, quan hệ, cuối] theo chỉ số."""
    rows = [(mem.pos[a], RELATIONS.index(r), mem.pos[b]) for a, r, b in mem.edges]
    return np.array(rows, dtype=np.int64).reshape(-1, 3)


def to_rel_edges(e: np.ndarray) -> list[torch.Tensor]:
    """Mỗi quan hệ r cho hai danh sách cạnh: xuôi (r) và ngược (r + R)."""
    R = len(RELATIONS)
    out = []
    for r in range(2 * R):
        if r < R:
            m = e[e[:, 1] == r]
            pair = np.stack([m[:, 0], m[:, 2]]) if len(m) else np.zeros((2, 0), np.int64)
        else:
            m = e[e[:, 1] == r - R]
            pair = np.stack([m[:, 2], m[:, 0]]) if len(m) else np.zeros((2, 0), np.int64)
        out.append(torch.from_numpy(pair))
    return out


def info_nce(a, b, temp: float = 0.07):
    """a[i] phải gần b[i] hơn mọi b[j] khác trong lô, và ngược lại."""
    logits = a @ b.T / temp
    y = torch.arange(len(a))
    return (F.cross_entropy(logits, y) + F.cross_entropy(logits.T, y)) / 2


def rank_metrics(scores: np.ndarray, pos: list[tuple[int, int]], known: set[tuple[int, int]]):
    """Với mỗi cạnh đích (u, v): hạng của v trong mọi nút xếp theo điểm với u, bỏ qua các cạnh đã biết khác."""
    rr, h10 = [], []
    for u, v in pos:
        s = scores[u].copy()
        s[u] = -1e9
        for (a, b) in known:
            if a == u and b != v:
                s[b] = -1e9
            if b == u and a != v:
                s[a] = -1e9
        rank = 1 + int((s > s[v]).sum())
        rr.append(1 / rank)
        h10.append(rank <= 10)
    return float(np.mean(rr)), float(np.mean(h10))


def train(mem: Memory, epochs: int = 300, lr: float = 3e-3, seed: int = 0, val_frac: float = 0.1, verbose: bool = True) -> dict:
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    x = features(mem)
    e = edge_arrays(mem)
    perm = rng.permutation(len(e))
    n_val = max(1, int(len(e) * val_frac))
    val, tr = e[perm[:n_val]], e[perm[n_val:]]
    model = RGCN(x.shape[1], 2 * len(RELATIONS))
    opt = torch.optim.AdamW(model.parameters(), lr=lr, weight_decay=1e-4)
    for ep in range(epochs):
        model.train()
        p = rng.permutation(len(tr))
        cut = int(0.8 * len(tr))
        msg, sup = tr[p[:cut]], tr[p[cut:]]
        # mỗi nút chỉ làm đầu của một cạnh đích trong lô, để "âm trong lô" không vô tình là cạnh thật
        _, first = np.unique(sup[:, 0], return_index=True)
        sup = sup[first]
        _, first = np.unique(sup[:, 2], return_index=True)
        sup = sup[first]
        re = to_rel_edges(msg)
        h = model(x, re)
        h_iso = model(x, None)
        u, v = torch.from_numpy(sup[:, 0]), torch.from_numpy(sup[:, 2])
        loss = info_nce(h[u], h[v]) + 0.5 * (info_nce(h_iso[u], h[v]) + info_nce(h_iso[v], h[u]))
        opt.zero_grad()
        loss.backward()
        opt.step()
        if verbose and (ep + 1) % 100 == 0:
            print(f"  vòng {ep + 1}: loss {loss.item():.3f}")

    # đánh giá trên cạnh chưa từng dùng để truyền tin: GNN so với vector chữ thuần
    model.eval()
    with torch.no_grad():
        re_tr = to_rel_edges(tr)
        h = model(x, re_tr).numpy()
        h_iso = model(x, None).numpy()
    known = {(int(a), int(b)) for a, _, b in e}
    pos = [(int(a), int(b)) for a, _, b in val]
    report = {"nodes": len(mem.items), "edges": int(len(e)), "val_edges": len(pos)}
    for name, sc in (("text_only", mem.emb @ mem.emb.T), ("gnn", h @ h.T), ("gnn_query_view", h_iso @ h.T)):
        mrr, h10 = rank_metrics(sc, pos, known)
        report[name] = {"mrr": round(mrr, 3), "hits@10": round(h10, 3)}

    # mô hình dùng thật: học lại trên toàn bộ cạnh (đánh giá ở trên đã xong)
    torch.manual_seed(seed)
    final = RGCN(x.shape[1], 2 * len(RELATIONS))
    opt = torch.optim.AdamW(final.parameters(), lr=lr, weight_decay=1e-4)
    for ep in range(epochs):
        final.train()
        p = rng.permutation(len(e))
        cut = int(0.8 * len(e))
        msg, sup = e[p[:cut]], e[p[cut:]]
        _, first = np.unique(sup[:, 0], return_index=True); sup = sup[first]
        _, first = np.unique(sup[:, 2], return_index=True); sup = sup[first]
        hh = final(x, to_rel_edges(msg)); hi = final(x, None)
        u, v = torch.from_numpy(sup[:, 0]), torch.from_numpy(sup[:, 2])
        loss = info_nce(hh[u], hh[v]) + 0.5 * (info_nce(hi[u], hh[v]) + info_nce(hi[v], hh[u]))
        opt.zero_grad(); loss.backward(); opt.step()
    final.eval()
    with torch.no_grad():
        H = final(x, to_rel_edges(e)).numpy()
    INDEX.mkdir(parents=True, exist_ok=True)
    torch.save(final.state_dict(), INDEX / "gnn.pt")
    np.save(INDEX / "gnn_emb.npy", H)
    (INDEX / "gnn_report.json").write_text(json.dumps(report, indent=1))
    return report


class GraphIndex:
    """Vector GNN của mọi mục + cách mã hoá câu hỏi vào cùng không gian."""

    def __init__(self, mem: Memory):
        self.mem = mem
        self.H = np.load(INDEX / "gnn_emb.npy")
        self.model = RGCN(mem.emb.shape[1] + len(KINDS), 2 * len(RELATIONS))
        self.model.load_state_dict(torch.load(INDEX / "gnn.pt"))
        self.model.eval()

    @staticmethod
    def available() -> bool:
        return (INDEX / "gnn.pt").exists() and (INDEX / "gnn_emb.npy").exists()

    def encode_query(self, qv: np.ndarray, kind: str = "skill") -> np.ndarray:
        k = np.zeros(len(KINDS), np.float32)
        k[KINDS.index(kind)] = 1
        x = torch.from_numpy(np.concatenate([qv, k])[None])
        with torch.no_grad():
            return self.model(x, None).numpy()[0]

    def scores(self, qv: np.ndarray) -> np.ndarray:
        return self.H @ self.encode_query(qv)
