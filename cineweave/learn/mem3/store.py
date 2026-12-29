"""Memory 3 tầng: dựng từ ghi chú, lưu ra file, nạp lại.

Tầng 1 - episodic (đã thấy gì): từng điều quan sát được trong một video, có mốc giờ, và từng lần luyện tập.
         memory/tier1_episodic.jsonl, memory/practice.jsonl
Tầng 2 - semantic (biết gì): thẻ kỹ năng, khái niệm, và đồ thị nối chúng với nhau và với tầng 1.
         memory/tier2_semantic.json
Tầng 3 - procedural (làm thế nào): playbook, tức quy trình đã gộp từ nhiều kỹ năng và đã qua luyện tập.
         memory/tier3/<id>.md

Mục chỉ đi lên: ghi chú của người xem -> tầng 1 và 2 (build); cụm kỹ năng -> playbook (consolidate);
kết quả luyện tập -> điểm tin cậy của kỹ năng và playbook (practice).
"""
from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from pathlib import Path

import numpy as np

from . import models

ROOT = Path(__file__).resolve().parent.parent
NOTES = ROOT / "notes"
MEM = ROOT / "memory"
INDEX = MEM / "index"

RELATIONS = ["has_episode", "next", "evidence_of", "requires", "mentions", "similar", "uses", "practiced"]


def slug(s: str) -> str:
    return re.sub(r"[^a-z0-9]+", "-", s.lower()).strip("-")


@dataclass
class Item:
    id: str
    tier: int          # 1, 2, 3; 0 = nguồn (video)
    kind: str          # source | episode | practice | skill | concept | playbook | asset
    text: str          # chữ đem đi nhúng và rerank
    data: dict = field(default_factory=dict)


@dataclass
class Memory:
    items: list[Item]
    edges: list[tuple[str, str, str]]   # (đầu, quan hệ, cuối)
    emb: np.ndarray | None = None

    def __post_init__(self):
        self.pos = {it.id: i for i, it in enumerate(self.items)}

    def get(self, id_: str) -> Item:
        return self.items[self.pos[id_]]

    def neighbors(self, id_: str, rel: str | None = None) -> list[tuple[str, str]]:
        out = []
        for a, r, b in self.edges:
            if rel and r != rel:
                continue
            if a == id_:
                out.append((r, b))
            elif b == id_:
                out.append((r + "~", a))
        return out


def skill_text(s: dict) -> str:
    parts = [s.get("title", ""), s.get("vi", ""), s.get("goal", ""), " ".join(s.get("steps", [])),
             s.get("why", ""), " ".join(s.get("pitfalls", [])), " ".join(s.get("tools", []))]
    params = s.get("params") or {}
    parts.append(" ".join(f"{k}: {v}" for k, v in params.items()))
    return " ".join(p for p in parts if p)


def load_notes() -> list[dict]:
    return [json.loads(p.read_text()) for p in sorted(NOTES.glob("*.json"))]


def read_playbooks() -> list[dict]:
    out = []
    for p in sorted((MEM / "tier3").glob("*.md")):
        if p.name.startswith("_"):
            continue
        raw = p.read_text()
        m = re.match(r"---\n(.*?)\n---\n(.*)", raw, re.S)
        if not m:
            continue
        head = {}
        for line in m.group(1).splitlines():
            k, _, v = line.partition(":")
            v = v.strip()
            head[k.strip()] = [x.strip() for x in v.strip("[]").split(",") if x.strip()] if v.startswith("[") else v
        head["body"] = m.group(2).strip()
        out.append(head)
    return out


def read_assets() -> list[dict]:
    """Hồ sơ diễn viên ở memory/cast/: nhân vật, trang phục, đạo cụ, bảng biểu cảm. Đây là dữ liệu studio/cast.py dùng để vẽ;
    nạp vào memory (tầng 3, loại "asset") để hỏi "nhân vật nào, mặc gì, biểu cảm gì" là ra đúng hồ sơ."""
    out = []
    cast = MEM / "cast"
    for p in sorted(cast.glob("*/*.json")) + sorted(cast.glob("*.json")):
        d = json.loads(p.read_text())
        d["_id"] = f"as:{d['kind']}:{d['id']}" if d["kind"] != "emotions" else "as:emotions"
        d["_path"] = str(p.relative_to(MEM.parent))
        out.append(d)
    return out


def asset_text(d: dict) -> str:
    parts = [f"{d.get('name', '')}. {d.get('summary', '')}", d.get("keywords", "")]
    if d["kind"] == "character":
        parts += d.get("rules", []) + ["Trang phục: " + ", ".join(d.get("outfits", []))]
    if d["kind"] == "prop":
        parts += d.get("rules", []) + [f"{k}: {v}" for k, v in d.get("states", {}).items()]
    if d["kind"] == "emotions":
        parts.append("Biểu cảm: " + ", ".join(f"{k} ({v.get('vi', '')})" for k, v in d.get("presets", {}).items()))
    return " ".join(x for x in parts if x)[:3000]


def read_practice() -> list[dict]:
    p = MEM / "practice.jsonl"
    return [json.loads(l) for l in p.read_text().splitlines() if l.strip()] if p.exists() else []


def _referenced_ids() -> set[str]:
    """Id tầng 2 đã được nơi khác gọi tên: playbook (uses), nhật ký thực hành (used), bộ đề đánh giá (gold)."""
    ids: set[str] = set()
    for pb in read_playbooks():
        ids.update(pb.get("uses", []))
    for p in read_practice():
        ids.update(p.get("used", []))
    ev = MEM / "evalset.json"
    if ev.exists():
        for q in json.loads(ev.read_text()):
            ids.update(q.get("gold", []))
    return ids


def build(merge_at: float = 0.93, knn: int = 4, knn_min: float = 0.86) -> Memory:
    """Dựng lại toàn bộ memory từ notes/, memory/tier3/ và memory/practice.jsonl."""
    notes = load_notes()
    items: list[Item] = []
    edges: list[tuple[str, str, str]] = []
    raw_skills: list[tuple[str, dict]] = []

    for n in notes:
        src = n["source"]
        sid = src["id"]
        items.append(Item(sid, 0, "source", f"{src.get('title', '')}. {n.get('summary', '')}", dict(src, summary=n.get("summary", ""))))
        prev = None
        for i, o in enumerate(n.get("observations", [])):
            eid = f"ep:{sid.split(':', 1)[-1]}:{i:03d}"
            items.append(Item(eid, 1, "episode", o["text"], {"source": sid, "t0": o.get("t0"), "t1": o.get("t1"),
                                                           "mode": o.get("mode"), "frame": o.get("frame"), "n": i}))
            edges.append((sid, "has_episode", eid))
            if prev:
                edges.append((prev, "next", eid))
            prev = eid
        for s in n.get("skills", []):
            raw_skills.append((sid, s))
        for i, rule in enumerate(n.get("apply_to_code", [])):
            # quy tắc "khi vẽ bằng mã" cũng là điều đã ghi nhận từ nguồn này: giữ ở tầng 1, đánh dấu riêng
            eid = f"ep:{sid.split(':', 1)[-1]}:code{i:02d}"
            items.append(Item(eid, 1, "episode", "When drawing by code: " + rule, {"source": sid, "mode": "derived", "n": 900 + i}))
            edges.append((sid, "has_episode", eid))

    # ---- tầng 2: gộp kỹ năng trùng ý giữa các nguồn (embedder), rồi nối đồ thị
    texts = [skill_text(s) for _, s in raw_skills]
    cache = INDEX / "emb_cache.npz"
    sv = models.embed_passages(texts, cache) if texts else np.zeros((0, 384), np.float32)
    group = list(range(len(raw_skills)))
    for i in range(len(raw_skills)):
        for j in range(i):
            same_area = raw_skills[i][1].get("area") == raw_skills[j][1].get("area")
            if group[j] == j and same_area and raw_skills[i][0] != raw_skills[j][0] and float(sv[i] @ sv[j]) >= merge_at:
                group[i] = j
                break
    # Id của nhóm gộp phải đứng yên khi thêm nguồn mới: nếu playbook, nhật ký thực hành hay bộ đề đã gọi tên một
    # thành viên thì thành viên đó làm đại diện; không thì lấy thành viên đầu tiên như cũ.
    pinned = _referenced_ids()
    members: dict[int, list[int]] = {}
    for i, g in enumerate(group):
        members.setdefault(g, []).append(i)
    order: list[int] = []
    for g, mem in members.items():
        is_pinned = lambda i: "sk:" + slug(raw_skills[i][1].get("name") or "") in pinned
        lead = next((i for i in mem if is_pinned(i)), mem[0])
        # Hai kỹ năng cũ có thể cùng giống một kỹ năng của nguồn mới và bị kéo vào chung một nhóm. Thành viên nào đã
        # được gọi tên ở nơi khác (ngoài đại diện), hoặc cùng nguồn với đại diện, thì tách ra đứng riêng: id của nó
        # không được biến mất, và một nguồn đã cố ý tách hai kỹ năng thì không gộp chúng lại.
        apart = [i for i in mem if i != lead and (is_pinned(i) or raw_skills[i][0] == raw_skills[lead][0])]
        for i in [lead] + [i for i in mem if i != lead and i not in apart]:
            group[i] = lead
            order.append(i)
        for i in apart:
            group[i] = i
            order.append(i)
    skills: dict[str, dict] = {}
    rep_of: dict[int, str] = {}
    alias: dict[str, str] = {}                            # tên thành viên bị gộp -> id đại diện
    for i in order:
        sid, s = raw_skills[i]
        g = group[i]
        if g == i:
            name = slug(s.get("name") or s.get("title", f"skill-{i}"))
            while "sk:" + name in skills:
                name += "-2"
            kid = "sk:" + name
            rep_of[i] = kid
            skills[kid] = dict(s, sources=[sid], evidence=[dict(e, source=sid) for e in s.get("evidence", [])])
        else:
            kid = rep_of[g]
            k = skills[kid]
            k["sources"] = sorted(set(k["sources"]) | {sid})
            k["evidence"] += [dict(e, source=sid) for e in s.get("evidence", [])]
            for f in ("steps", "pitfalls", "tools", "requires"):
                k[f] = list(dict.fromkeys((k.get(f) or []) + (s.get(f) or [])))
            k.setdefault("merged_from", []).append({"source": sid, "name": s.get("name"), "title": s.get("title")})
            alias[slug(s.get("name") or "")] = kid
    practice = read_practice()
    stats: dict[str, list[int]] = {}
    for p in practice:
        for u in p.get("used", []):
            w = stats.setdefault(u, [0, 0])
            w[0 if p.get("outcome") == "win" else 1] += 1
    for kid, s in skills.items():
        w = stats.get(kid, [0, 0])
        s["practice"] = {"win": w[0], "fail": w[1]}
        items.append(Item(kid, 2, "skill", skill_text(s), s))

    concepts: dict[str, dict] = {}
    for n in notes:
        for c in n.get("concepts", []):
            cid = "co:" + slug(c["name"])
            concepts.setdefault(cid, {"name": c["name"], "def": c.get("def", ""), "sources": []})["sources"].append(n["source"]["id"])
    for cid, c in concepts.items():
        items.append(Item(cid, 2, "concept", f"{c['name']}: {c['def']}", c))

    # evidence_of: điều quan sát nào (tầng 1) đỡ cho kỹ năng nào (tầng 2), theo mốc giờ
    eps_by_src: dict[str, list[Item]] = {}
    for it in items:
        if it.kind == "episode" and it.data.get("t0") is not None:
            eps_by_src.setdefault(it.data["source"], []).append(it)
    for kid, s in skills.items():
        for e in s.get("evidence", []):
            t = e.get("t")
            if t is None and e.get("obs") is not None:
                # nguồn không có mốc giờ (tài liệu): bằng chứng chỉ thẳng tới số thứ tự của điều quan sát
                eid = f"ep:{e['source'].split(':', 1)[-1]}:{int(e['obs']):03d}"
                edges.append((eid, "evidence_of", kid))
                continue
            cands = eps_by_src.get(e.get("source"), [])
            if t is None or not cands:
                continue
            hit = [c for c in cands if c.data["t0"] - 3 <= t <= (c.data["t1"] or c.data["t0"]) + 3]
            if not hit:
                hit = [min(cands, key=lambda c: abs(c.data["t0"] - t))]
            for h in hit[:2]:
                edges.append((h.id, "evidence_of", kid))

    # requires / mentions: nối theo tên, tên không khớp thì nối theo nghĩa (embedder)
    t2 = [it for it in items if it.tier == 2]
    t2_names = dict(alias)
    t2_names.update({it.id.split(":", 1)[1]: it.id for it in t2})
    t2_vec = models.embed_passages([it.text for it in t2], cache) if t2 else None
    for kid, s in skills.items():
        for r in s.get("requires") or []:
            key = slug(r)
            tgt = t2_names.get(key)
            if not tgt and t2:
                qv = models.embed_passages([r], cache)[0]
                sims = t2_vec @ qv
                j = int(np.argmax(sims))
                if sims[j] >= 0.88 and t2[j].id != kid:
                    tgt = t2[j].id
            if tgt and tgt != kid:
                edges.append((kid, "requires", tgt))
        low = skill_text(s).lower()
        for cid, c in concepts.items():
            nm = c["name"].lower().replace("-", " ")
            if len(nm) > 3 and nm in low.replace("-", " "):
                edges.append((kid, "mentions", cid))

    # similar: kNN giữa các kỹ năng khác nguồn
    sk = [it for it in items if it.kind == "skill"]
    if len(sk) > 1:
        v = models.embed_passages([it.text for it in sk], cache)
        sim = v @ v.T
        np.fill_diagonal(sim, -1)
        for i, a in enumerate(sk):
            for j in np.argsort(-sim[i])[:knn]:
                if sim[i, j] >= knn_min and a.id < sk[j].id:
                    edges.append((a.id, "similar", sk[j].id))

    # ---- tầng 3: playbook
    for pb in read_playbooks():
        pid = "pb:" + pb["id"]
        w = stats.get(pid, [0, 0])
        pb["practice"] = {"win": w[0], "fail": w[1]}
        items.append(Item(pid, 3, "playbook", f"{pb.get('title', '')}. {pb['body']}"[:3000], pb))
        for u in pb.get("uses", []):
            u = u if u.startswith(("sk:", "co:")) else "sk:" + u
            if u in skills or u in concepts:
                edges.append((pid, "uses", u))

    # ---- tầng 3: hồ sơ diễn viên (nhân vật dùng trang phục và bảng biểu cảm; "built_with" trỏ tới kỹ năng đã dùng)
    assets = read_assets()
    for d in assets:
        items.append(Item(d["_id"], 3, "asset", asset_text(d), d))
        if d["kind"] == "character":
            for o in d.get("outfits", []):
                edges.append((d["_id"], "uses", f"as:outfit:{o}"))
            edges.append((d["_id"], "uses", "as:emotions"))
        for u in d.get("built_with", []):
            edges.append((d["_id"], "uses", u))

    # ---- lần luyện tập: tầng 1, nối tới thứ đã dùng
    for i, p in enumerate(practice):
        pid = f"pr:{i:03d}"
        items.append(Item(pid, 1, "practice", f"Practice ({p.get('outcome')}): {p.get('task', '')}. {p.get('note', '')}", p))
        for u in p.get("used", []):
            edges.append((pid, "practiced", u))

    ids = {it.id for it in items}
    edges = sorted({e for e in edges if e[0] in ids and e[2] in ids})
    mem = Memory(items, edges)
    mem.emb = models.embed_passages([it.text for it in items], cache)
    save(mem)
    return mem


def save(mem: Memory):
    MEM.mkdir(exist_ok=True)
    INDEX.mkdir(exist_ok=True)
    with (MEM / "tier1_episodic.jsonl").open("w") as f:
        for it in mem.items:
            if it.kind == "episode":
                f.write(json.dumps({"id": it.id, "text": it.text, **it.data}, ensure_ascii=False) + "\n")
    t2 = {"sources": [dict(id=it.id, **{k: v for k, v in it.data.items() if k != "id"}) for it in mem.items if it.kind == "source"],
          "skills": [dict(id=it.id, **it.data) for it in mem.items if it.kind == "skill"],
          "concepts": [dict(id=it.id, **it.data) for it in mem.items if it.kind == "concept"],
          "edges": [list(e) for e in mem.edges]}
    (MEM / "tier2_semantic.json").write_text(json.dumps(t2, ensure_ascii=False, indent=1))
    (INDEX / "items.json").write_text(json.dumps([{"id": it.id, "tier": it.tier, "kind": it.kind, "text": it.text} for it in mem.items], ensure_ascii=False))
    np.save(INDEX / "emb.npy", mem.emb)


def load() -> Memory:
    """Nạp memory đã dựng (không tính lại gì)."""
    meta = json.loads((INDEX / "items.json").read_text())
    t2 = json.loads((MEM / "tier2_semantic.json").read_text())
    data = {x["id"]: x for x in t2["sources"] + t2["skills"] + t2["concepts"]}
    p = MEM / "tier1_episodic.jsonl"
    for line in p.read_text().splitlines():
        if line.strip():
            x = json.loads(line)
            data[x["id"]] = x
    for pb in read_playbooks():
        data["pb:" + pb["id"]] = pb
    for i, pr in enumerate(read_practice()):
        data[f"pr:{i:03d}"] = pr
    for d in read_assets():
        data[d["_id"]] = d
    items = [Item(m["id"], m["tier"], m["kind"], m["text"], data.get(m["id"], {})) for m in meta]
    mem = Memory(items, [tuple(e) for e in t2["edges"]])
    mem.emb = np.load(INDEX / "emb.npy")
    return mem
