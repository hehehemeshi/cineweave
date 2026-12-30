"""Cổng kiểm mỹ thuật: đo, xuất tờ soi, nhận phiếu của agent soi hình, rồi quyết định đã được đưa người dùng xem chưa.

    python tools/animation/art_eval.py check   <id>              đo và xuất tờ soi trong một lượt (nhanh hơn chạy riêng hai lệnh dưới)
    python tools/animation/art_eval.py measure <id>              đo mọi khung, so với memory/art_standard.json
    python tools/animation/art_eval.py sheets  <id>              xuất các tờ hình cho agent soi (.claude/agents/art-critic.md)
    python tools/animation/art_eval.py record  <id> phieu.json   nhận phiếu của agent, kiểm đủ vùng, gắn với đúng bản đang có
    python tools/animation/art_eval.py gate    <id>              mã thoát 0 khi mọi phép đo chặn đều đạt VÀ phiếu mới nhất đạt
    python tools/animation/art_eval.py verdict <id> dat|chua_dat "lời người dùng"     ghi phán xét của người dùng thành ca hiệu chuẩn
    python tools/animation/art_eval.py calibrate                 đo lại các bản người dùng đã phán, xem máy có cùng ý không

Kết quả ở studio/out/eval/<tên>/, phiếu soi ở studio/out/eval/_phieu/<tên>.json. Cổng mở chỉ nghĩa là "đáng để người dùng xem", không phải "người dùng đã duyệt".
Thêm --code <thư mục> để đo một bản mã cũ (giải nén bằng git archive), --as <tên> để đặt tên kết quả.
"""
import argparse
import datetime
import hashlib
import importlib.util
import json
import math
import os
import re
import subprocess
import sys
from concurrent.futures import ThreadPoolExecutor
from multiprocessing import get_context
from pathlib import Path

os.environ.setdefault("OMP_NUM_THREADS", "1")
HERE = Path(__file__).resolve()
REPO = HERE.parents[2]
LEARN = REPO / "cineweave" / "learn"
STANDARD = LEARN / "memory" / "art_standard.json"
CASES = LEARN / "memory" / "art_cases.json"
FPS = 12
PAPER = (246, 237, 219)
NAMES = ("idle", "wave", "cheer", "hips")                                   # cộng "show": màn diễn nối liền các động tác
_P = {}


def _checks():
    """Luôn dùng phép đo của bản hiện tại, kể cả khi đang đo mã cũ."""
    spec = importlib.util.spec_from_file_location("art_checks_now", REPO / "src/cineweave/animation/character/art_checks.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


def subject(cid, code=None):
    """Con rối và các động tác, dựng bằng mã hiện tại hoặc bằng mã cũ trong thư mục `code`."""
    if code:
        sys.path.insert(0, str(Path(code).resolve() / "src"))
    else:
        sys.path.insert(0, str(HERE.parent))
        import puppet_build
        p, acts, more = puppet_build.character(cid)
        return p, dict(acts if "pet" in p.meta else {n: acts[n] for n in NAMES}, show=more["show"])
    from PIL import Image

    from cineweave.animation.character import puppet
    from cineweave.animation.motion.puppet_actions import ACTIONS

    def old_pack(who):
        """Dựng gói bằng mã cũ, từ hồ sơ cũ; nhân vật suy ra thì dựng cả nhân vật gốc của nó."""
        spec = json.loads((Path(code) / "cineweave/learn/memory/cast/puppet" / f"{who}.json").read_text())
        if "derive" in spec:
            from cineweave.animation.character import derive
            return derive.derive(spec, old_pack)
        img = Image.open(LEARN / "cache" / spec["source"]["image"]).convert("RGB")
        src = {}
        for n, (x0, y0, x1, y1) in spec["source"]["crops"].items():
            src[n] = Image.new("RGB", (x1 - x0, y1 - y0), PAPER)
            src[n].paste(img.crop((x0, y0, min(x1, img.width), min(y1, img.height))), (0, 0))
        return puppet.build(spec, src)
    who = json.loads((Path(code) / "cineweave/learn/memory/cast/puppet" / f"{cid}.json").read_text())
    pack = None if "pet" in who else old_pack(cid)
    from cineweave.animation.motion import puppet_actions as moves
    if pack is None:                                                        # con vật vẽ hết bằng bút: không có gói cắt từ hình
        from cineweave.animation.character import pet
        from cineweave.animation.motion import pet_actions as moves
        p = pet.Pet(who)
    elif "upper" in pack["meta"]:
        from cineweave.animation.character import upper
        from cineweave.animation.motion import adult_actions as moves
        p = upper.figure(pack)
    else:
        p = puppet.Puppet(pack)
    acts = dict(moves.ACTIONS) if pack is None else {n: moves.ACTIONS[n] for n in NAMES if n in moves.ACTIONS}
    if hasattr(moves, "SHOW"):                                              # từ bản có lớp chuyển động theo sau
        from cineweave.animation.motion import follow
        acts = dict(follow.limber(p, acts), show=follow.perform(p, moves.ACTIONS, moves.SHOW, 12.0, loop=True, blend=moves.BLEND))
    return p, acts


def rate(code=None):
    """Nhịp phát của video mà người dùng xem: FPS trong puppet_actions; các bản trước khi có số này đều xuất 24 khung mỗi giây."""
    f = Path(code or REPO) / "src/cineweave/animation/motion/puppet_actions.py"
    found = re.search(r"^FPS = (\d+)", f.read_text(), re.M)
    return int(found.group(1)) if found else 24


def fingerprint(p):
    """Dấu vân tay của bản đang có: đổi một điểm ảnh, một khớp hay một dòng mã dựng hình là phiếu cũ hết hiệu lực."""
    h = hashlib.sha256(json.dumps(p.meta, sort_keys=True).encode())
    for n in sorted(p.parts):
        h.update(n.encode() + p.parts[n].tobytes())
    grown = ("character/upper.py", "character/ink.py", "motion/adult_actions.py") if "upper" in p.meta else ()
    for f in ("character/pet.py", "character/ink.py", "motion/pet_actions.py", "motion/puppet_actions.py", "motion/follow.py", "motion/tread.py") if "pet" in p.meta else (
            "character/puppet.py", "character/hands.py", "motion/puppet_actions.py", "motion/follow.py", *grown):
        h.update((REPO / "src/cineweave/animation" / f).read_bytes())
    return h.hexdigest()[:16]


def _measure(job):
    n, t = job
    return _P["ac"].frame(_P["p"], _P["acts"][n][2](t))


def _render(job):
    n, t = job
    return _P["p"].render(_P["acts"][n][2](t))


def _both(job):
    """Đo và vẽ trên cùng một lần dựng lớp: phần dựng lớp tốn gần hết thời gian."""
    n, t = job
    p = _P["p"]
    got = p.layers(_P["acts"][n][2](t))
    p.layers = lambda pose: [(name, im.copy()) for name, im in got]
    try:
        return _P["ac"].frame(p, _P["acts"][n][2](t)), p.render(_P["acts"][n][2](t))
    finally:
        del p.layers


def _run(work, jobs):
    with get_context("fork").Pool(min(4, os.cpu_count() or 1)) as pool:
        return pool.map(work, jobs, chunksize=2)


def _times(acts, fps=FPS):
    """Các khung được vẽ. Màn diễn liền chỉ vẽ quanh các chỗ nối: khúc giữa đã soi ở từng động tác, đường đi của cả màn thì flow() đo đủ mọi khung."""
    out = []
    for n, (_, seconds, fn) in acts.items():
        joins = getattr(fn, "joins", None)
        out += [(n, i / round(seconds * fps)) for i in range(round(seconds * fps)) if joins is None or any(a - 0.2 <= i / fps <= a + b + 0.2 for a, b in joins)]
    return out


def out_dir(name):
    d = LEARN / "studio" / "out" / "eval" / name
    d.mkdir(parents=True, exist_ok=True)
    return d


def slip(name):
    """Phiếu soi để ngoài thư mục tờ soi: agent soi vòng sau chỉ được đưa thư mục đó, không được thấy lời của vòng trước."""
    d = LEARN / "studio" / "out" / "eval" / "_phieu"
    d.mkdir(parents=True, exist_ok=True)
    return d / f"{name}.json"


def kind_of(cid):
    f = LEARN / "memory/cast/puppet" / f"{cid}.json"
    return json.loads(f.read_text()).get("loai", "tre_em") if f.exists() else "tre_em"


def check(cid, name, code=None, kind=None):
    """Đo và xuất tờ soi trong một lượt vẽ."""
    p, acts = subject(cid, code)
    _P.update(p=p, acts=acts, ac=_checks())
    both = _run(_both, _times(acts))
    measure(cid, name, code, kind, ready=(p, acts, [b[0] for b in both]))
    sheets(cid, name, code, ready=(p, acts, [b[1] for b in both]))


def look_closer(ac, acts, frames, actions, std, fps):
    """Khung nào bị nghi nhảy hình thì dựng lại quanh nó ở đúng nhịp phát của video rồi mới kết luận: đổi hình thật thì vẫn vọt, đi nhanh thì mịn."""
    most = next(r["max"] for r in std["measured"] if r.get("key") == "pop")
    for n, a in actions.items():
        jumps = a.pop("jumps")
        for i in [i for i, v in enumerate(jumps) if v > most]:
            at, T = frames[n][i]["_t"], acts[n][1]
            steps = range(round((at - 1.0 / FPS) * fps), round((at + 2.0 / FPS) * fps) + 1)
            jumps[i] = ac.swap([f["_mask"] for f in _run(_measure, [(n, j / fps / T % 1.0) for j in steps])])
        a["pop"] = [max(jumps), jumps.index(max(jumps))]


def measure(cid, name, code=None, kind=None, quiet=False, ready=None):
    ac = _checks()
    p, acts = ready[:2] if ready else subject(cid, code)
    _P.update(p=p, acts=acts, ac=ac)
    jobs = _times(acts)
    got = ready[2] if ready else _run(_measure, jobs)
    frames = {n: [dict(f, _t=j[1] * acts[n][1]) for f, j in zip(got, jobs) if j[0] == n] for n in acts}
    std = json.loads(STANDARD.read_text())
    kind = kind or kind_of(cid)
    still = dict(ac.still(p, acts["idle"][2](0.0)), show=int("show" in acts))
    if "pet" not in p.meta:
        pose = lambda n, t: acts[n if n in acts else "idle"][2](t)
        still.update(ac.anatomy(p, dict(idle=pose("idle", 0.0), wave=pose("wave", 0.1), wave2=pose("wave", 0.6), hips=pose("hips", 0.25))))
    res = dict(subject=cid, kind=kind, fingerprint=fingerprint(p), actions=ac.combine(acts, frames, ac.flow(p, acts, rate(code))), still=still)
    look_closer(ac, acts, frames, res["actions"], std, rate(code))
    res["checks"] = ac.judge(res, std, kind)
    res["blocked"] = [c for c in res["checks"] if not c["ok"] and c["level"] == "chan"]
    (out_dir(name) / "measure.json").write_text(json.dumps(res, ensure_ascii=False, indent=1, default=float))
    if not quiet:
        bad = [c for c in res["checks"] if not c["ok"]]
        print(f"{name}: {len(res['checks'])} phép đo, {len(res['blocked'])} lỗi chặn, {len(bad) - len(res['blocked'])} lưu ý")
        for c in bad:
            print(f"  [{'CHẶN' if c['level'] == 'chan' else 'lưu ý'}] {c['id']} ({c['where']}): {c['value']}, giới hạn {c['limit']}. {c['why']}")
    return res


# ---------------------------------------------------------------- tờ soi
def sheets(cid, name, code=None, ready=None):
    """Tờ hình cho agent soi: toàn thân, từng vùng phóng to, dải khung, bóng đen, đứng cạnh ba bé gốc. Không ghi tên hay lịch sử của bản."""
    import numpy as np
    from PIL import Image, ImageDraw
    p, acts = ready[:2] if ready else subject(cid, code)
    _P.update(p=p, acts=acts)
    d = out_dir(name)
    for f in [*d.glob("[0-9]_*.png"), *d.glob("10_*.png")]:                                         # tờ của bản cũ không được lẫn vào
        f.unlink()
    jobs = _times(acts)
    got = dict(zip(jobs, ready[2] if ready else _run(_render, jobs)))
    seq = {n: [got[j] for j in jobs if j[0] == n] for n in acts}
    k, m = p.k, p.margin

    def paper(im):
        b = Image.new("RGBA", im.size, PAPER + (255,))
        b.alpha_composite(im)
        return b.convert("RGB")

    def grid(cells, cols, path, label=True):
        w, h = cells[0][1].size
        rows = math.ceil(len(cells) / cols)
        W = Image.new("RGB", (cols * (w + 6), rows * (h + 6)), (90, 130, 120))
        dr = ImageDraw.Draw(W)
        for i, (t, im) in enumerate(cells):
            x, y = (i % cols) * (w + 6), (i // cols) * (h + 6)
            W.paste(im, (x, y))
            if label:
                dr.text((x + 6, y + 4), t, fill=(0, 0, 0))
        W.save(d / path)

    def small(im, h):
        return im.resize((round(im.width * h / im.height), h), Image.LANCZOS)

    def crop(im, x0, y0, x1, y1, z=0.75, m=m):                              # toạ độ theo hình gốc; m: lề của hình đó
        box = tuple(int((v + m) * k) for v in (x0, y0, x1, y1))
        q = Image.new("RGB", (box[2] - box[0], box[3] - box[1]), PAPER)
        q.paste(paper(im), (-box[0], -box[1]))
        return q.resize((round(q.width * z), round(q.height * z)), Image.LANCZOS)

    if "show" in acts:                                                      # chỗ nối hai động tác, nơi bàn tay đổi hình và dễ giật nhất: sáu khung giữa mỗi chỗ nối
        near = [("show", (a + b * (0.3 + 0.08 * i)) / acts["show"][1]) for a, b in acts["show"][2].joins for i in range(6)]
        top = 0.24 if "pet" in p.meta else 0.0
        cells = [(f"{t * acts['show'][1]:.2f}s", paper(im.crop((0, int(im.height * top), im.width, im.height)))) for (_, t), im in zip(near, _run(_render, near))]
        grid([(t, small(im, 520 if top else 760)) for t, im in cells], 6, "10_cho_noi.png")
    pick = lambda n, qs: [(f"{n} {int(q * len(seq[n]))}", seq[n][int(q * len(seq[n]))]) for q in qs]
    rest = seq["idle"][0]
    if "pet" in p.meta:
        _pet_sheets(p, seq, pick, grid, crop, small, paper)
    else:
        J, ax, gy = p.meta["joints"], p.meta["axis_x"], p.meta["ground_y"]
        neck, hip = J["neck"][1], J["hip_l"][1]
        poses = pick("idle", (0, .5)) + pick("wave", (.1, .35)) + pick("cheer", (.12, .3, .45, .8)) + pick("hips", (.25, .75))
        grid([(t, small(paper(im), 800)) for t, im in poses], 5, "1_toan_than.png")
        grid([("mặt", crop(rest, ax - 135, -m + 2, ax + 135, neck + 12, 1.0))], 1, "2_dau.png", False)
        grid([(t, crop(im, ax - 85, neck - 32, ax + 85, neck + 90)) for t, im in pick("idle", (.3,)) + pick("wave", (.1, .6)) + pick("cheer", (.12, .45, .7)) + pick("hips", (.25, .75, .5))], 3, "3_co_vai_nach.png")
        hands = [("l", ax - 125, neck + 40, ax - 25, neck + 140, "idle", 0.2), ("r", ax + 25, neck + 40, ax + 125, neck + 140, "idle", .2), ("r", ax + 30, neck - 90, ax + 145, neck + 25, "wave", .1),
                 ("r", ax + 30, neck - 90, ax + 145, neck + 25, "wave", .6), ("l", ax - 125, neck + 40, ax - 25, neck + 140, "hips", .2), ("r", ax + 25, neck + 40, ax + 125, neck + 140, "hips", .2)]
        if hasattr(p, "bones"):                                             # tay có xương: khung cắt đi theo bàn tay, người to nhỏ gì cũng thấy đủ
            place, size = _checks().place, 14.0 + 22.0 * p.meta["upper"]["hand"]      # sát bàn tay: để nhỏ thì tay méo cũng lọt mắt

            def around(s, a, q):
                pose = acts[a][2](int(q * len(seq[a])) / len(seq[a]))
                b, sign = p.bones(**(pose.get(f"arm_{s}") or {})), -1 if s == "l" else 1
                x, y = place(p, pose, (b["W"] * 0.5 + b["tip"] * 0.5) * (sign, 1) + (ax, 0))
                return s, x - size, y - size, x + size, y + size, a, q
            hands = [around(s, a, q) for s, *_, a, q in hands] + [around("r", "cheer", q) for q in (0.2, 0.27, 0.45, 0.7, 0.76, 0.8)]
        child = _child_arms() if hasattr(p, "bones") else []                 # tay một bé gốc đã duyệt: chuẩn để so
        cells = [(f"{a} {s}", crop(seq[a][int(q * len(seq[a]))], x0, y0, x1, y1, 1.2).resize((480, 480), Image.LANCZOS)) for s, x0, y0, x1, y1, a, q in hands]
        if child:                                                           # cùng tỉ lệ với bàn tay người lớn
            cells += [(f"be goc {a}", crop(im, x - size, y - size, x + size, y + size, 1.2, lm).resize((480, 480), Image.LANCZOS)) for a, im, (x, y), lm, _ in child]
        grid(cells, 3, "4_ban_tay.png")
        arms = [("idle", 0, -1), ("idle", .5, 1), ("wave", .1, 1), ("wave", .6, 1), ("hips", .25, -1), ("cheer", .2, 1), ("cheer", .3, 1), ("cheer", .45, 1), ("cheer", .65, 1), ("cheer", .8, 1)]
        far = min(ax + m, 250)                                              # cả cánh tay từ cổ tới đầu ngón, một hình một tay, để đi dọc từng khớp
        low, high = max(neck + 165, neck + 1.35 * (hip - neck)), neck - (165 if hasattr(p, "bones") else 120)
        cells = [(t, crop(im, *((ax - far, high, ax, low) if s < 0 else (ax, high, ax + far, low)), 0.6)) for n, q, s in arms for t, im in pick(n, (q,))]
        for a, im, _, lm, q in child:                                       # phóng to để thân bé cao bằng thân người lớn: so cách dựng, không so cỡ
            z, x, y = (hip - neck) / (q.meta["joints"]["hip_l"][1] - q.meta["joints"]["neck"][1]), q.meta["axis_x"], q.meta["joints"]["neck"][1]
            cells.append((f"be goc {a}", crop(im, x, y + (high - neck) / z, x + far / z, y + (low - neck) / z, 0.6 * z, lm).resize(cells[0][1].size, Image.LANCZOS)))
        grid(cells, 5, "4_ca_canh_tay.png")
        grid([(t, crop(im, ax - 75, hip - 20, ax + 75, gy + 18, 0.8)) for t, im in pick("idle", (0,)) + pick("cheer", (.12, .2, .45)) + pick("hips", (.25, .75))], 3, "5_chan.png")
        for i, n in enumerate(("cheer", "wave")):
            grid([(str(j), small(paper(im), 420)) for j, im in enumerate(seq[n])], 6, f"{6 + i}_dai_{n}.png")

    base = []                                                               # ba bé gốc cùng tỉ lệ, cùng mặt đất
    from cineweave.animation.character import puppet
    from cineweave.animation.motion.puppet_actions import ACTIONS as PEOPLE
    for b in json.loads(STANDARD.read_text())["base"]["characters"]:
        bd = LEARN / "cache" / "puppet" / b
        if b != cid and (bd / "pack.json").exists():
            q = puppet.Puppet(puppet.load(str(bd)))
            base.append((q, q.render(PEOPLE["idle"][2](0.0))))
    line = [(p, rest)] + base
    up = max((q.meta["ground_y"] + q.margin) * q.k for q, _ in line)
    H = int(up + 60 * k)
    def trim(im):                                                           # bỏ lề giấy hai bên để bốn người đứng gần nhau, dễ so tỷ lệ
        cols = np.flatnonzero(np.asarray(im)[..., 3].any(0))
        return im.crop((max(cols[0] - 30 * k, 0), 0, min(cols[-1] + 30 * k, im.width), im.height))
    line = [(q, trim(im)) for q, im in line]
    W = sum(im.width for _, im in line)
    for path, sil in (("8_canh_ba_be_goc.png", False), ("9_bong_den.png", True)):
        big = Image.new("RGB", (W, H), PAPER)
        x = 0
        for q, im in line:
            y = int(up - (q.meta["ground_y"] + q.margin) * q.k)
            big.paste(Image.new("RGB", im.size, (20, 20, 20)) if sil else im, (x, y), im)
            x += im.width
        s = 2200 / W
        big.resize((2200, round(H * s)), Image.LANCZOS).save(d / path)
    print(d)
    for f in sorted(d.glob("*.png")):
        print("  ", f.name)
    return d


def _child_arms():
    """Tay phải của một bé gốc lúc buông, vẫy, đưa ngang, giơ cao, chống hông: hình cả người, chỗ của bàn tay, lề, con rối."""
    from cineweave.animation.character import puppet
    from cineweave.animation.motion.puppet_actions import ACTIONS
    d = LEARN / "cache" / "puppet" / json.loads(STANDARD.read_text())["base"]["characters"][-1]
    if not (d / "pack.json").exists():
        return []
    q = puppet.Puppet(puppet.load(str(d)))
    poses = [(a, ACTIONS[a][2](t)) for a, t in (("idle", 0.0), ("wave", 0.1), ("cheer", 0.27), ("cheer", 0.45), ("hips", 0.25))]
    at = lambda pose: _checks().points(q, pose).get("hand_r", (q.meta["axis_x"] + 38.0, q.meta["joints"]["hip_l"][1] - 6.0))      # chống hông: tay vẽ liền trên thân
    return [(a, q.render(pose), at(pose), q.margin, q) for a, pose in poses]


def _pet_sheets(p, seq, pick, grid, crop, small, paper):
    """Bảy tờ đầu cho con vật bốn chân: cùng thứ tự vùng như tờ của người (đầu, cổ, bàn chân, chân), dải khung là bước đi và cú nhảy."""
    feet = lambda q, act, key: p.bones(p_pose(act, q))["legs"][key]["foot"]
    p_pose = lambda act, q: _P["acts"][act][2](int(q * len(seq[act])) / len(seq[act]))
    cut = lambda im: im.crop((0, int(im.height * 0.24), im.width, im.height))
    poses = pick("idle", (0, .5)) + pick("walk", (.1, .35, .6, .85)) + pick("sit", (0, .25)) + pick("happy", (.12, .45))
    grid([(t, small(cut(paper(im)), 560)) for t, im in poses], 4, "1_toan_than.png")
    cx, cy = p.bones()["chin"]
    grid([("mặt", crop(seq["idle"][0], cx - 82, cy - 132, cx + 82, cy + 18, 1.3))], 1, "2_dau.png", False)
    cells = []
    for act, q in (("idle", 0), ("walk", .35), ("sit", .25), ("sit", .75), ("happy", .12), ("happy", .45)):
        b = p.bones(p_pose(act, q))
        for name, (x, y) in (("cổ", b["chin"] + (-14, 10)), ("gốc đuôi", b["tail"]["at"] + (12, 6))):
            cells.append((f"{act} {name}", crop(pick(act, (q,))[0][1], x - 45, y - 45, x + 45, y + 45, 1.0)))
    grid(cells, 4, "3_co_vai_nach.png")
    cells = []
    for act, q, key in (("idle", 0, "fn"), ("idle", 0, "hn"), ("walk", .1, "fn"), ("walk", .85, "hn"), ("sit", 0, "hn"), ("happy", .45, "fn")):
        x, y = feet(q, act, key)
        cells.append((f"{act} {key}", crop(pick(act, (q,))[0][1], x - 34, y - 48, x + 46, y + 12, 1.4)))
    grid(cells, 3, "4_ban_tay.png")
    grid([(t, crop(im, 40, 290, 250, 424, 0.8)) for t, im in pick("idle", (0,)) + pick("walk", (.1, .35, .6, .85)) + pick("sit", (0,)) + pick("happy", (.12, .3, .45))], 3, "5_chan.png")
    for path, act in (("6_dai_walk.png", "walk"), ("7_dai_happy.png", "happy")):
        grid([(str(j), small(cut(paper(im)), 400)) for j, im in enumerate(seq[act])], 4, path)


# ---------------------------------------------------------------- phiếu và cổng
def record(cid, name, path):
    std = json.loads(STANDARD.read_text())
    rep = json.loads(Path(path).read_text())
    wrong = [r for r in std["regions"] if not isinstance(rep.get("regions", {}).get(r), dict) or rep["regions"][r].get("verdict") not in ("dat", "khong_dat") or not rep["regions"][r].get("saw")]
    if wrong:
        sys.exit(f"Phiếu thiếu vùng hoặc thiếu lời tả đã thấy gì: {', '.join(wrong)}")
    for f in rep.get("defects", []):
        if f.get("severity") not in std["severity"] or f.get("region") not in std["regions"] or not f.get("what"):
            sys.exit(f"Lỗi ghi sai mẫu: {f}")
    if not rep.get("reads_as"):
        sys.exit("Phiếu thiếu reads_as (nhìn vào thấy đây là ai, con gì)")
    p, _ = subject(cid)
    rep.update(subject=cid, fingerprint=fingerprint(p), recorded=datetime.datetime.now(datetime.timezone.utc).isoformat(timespec="seconds"))
    slip(name).write_text(json.dumps(rep, ensure_ascii=False, indent=1))
    n = {s: sum(f["severity"] == s for f in rep.get("defects", [])) for s in std["severity"]}
    print(f"đã nhận phiếu cho {cid}: {n}")


def decide(std, measured, report, now):
    """Danh sách lý do cổng còn đóng; rỗng là mở."""
    why = []
    if not measured:
        why.append("chưa đo (measure)")
    elif measured["fingerprint"] != now:
        why.append("bản đo cũ hơn nhân vật hiện tại, đo lại")
    else:
        why += [f"đo: {c['id']} ({c['where']}) = {c['value']}, giới hạn {c['limit']}" for c in measured["checks"] if not c["ok"] and c["level"] == "chan"]
    if not report:
        why.append("chưa có phiếu của agent soi hình (record)")
    elif report["fingerprint"] != now:
        why.append("phiếu soi cũ hơn nhân vật hiện tại, soi lại bằng agent mới")
    else:
        hard = [f for f in report.get("defects", []) if f["severity"] == "blocker"]
        mid = [f for f in report.get("defects", []) if f["severity"] == "noticeable"]
        why += [f"soi, lỗi nặng: {f['what']} ({f.get('where', '')})" for f in hard]
        if len(mid) > std["max_noticeable"]:
            why += [f"soi, {len(mid)} lỗi dễ thấy (cho phép {std['max_noticeable']}): " + "; ".join(f["what"] for f in mid)]
        why += [f"soi, vùng không đạt: {r}" for r, v in report["regions"].items() if v["verdict"] == "khong_dat"]
    return why


def gate(cid, name):
    std = json.loads(STANDARD.read_text())
    p, _ = subject(cid)
    read = lambda f: json.loads(f.read_text()) if f.exists() else None
    d = out_dir(name)
    rep = read(slip(name))
    why = decide(std, read(d / "measure.json"), rep, fingerprint(p))
    if why:
        print(f"CỔNG ĐÓNG: {cid}")
        for w in why:
            print("  -", w)
        return 1
    print(f"CỔNG MỞ: {cid} đáng để người dùng xem (chưa phải đã duyệt). Agent soi đọc ra: {rep['reads_as']}")
    for f in rep.get("defects", []):
        print(f"  còn: [{f['severity']}] {f['what']} ({f.get('where', '')})")
    return 0


def verdict(cid, value, words):
    data = json.loads(CASES.read_text())
    code = subprocess.run(["git", "rev-parse", "--short", "HEAD"], cwd=REPO, capture_output=True, text=True).stdout.strip()
    data["cases"].append(dict(id=f"{cid}@{code}", subject=cid, code=code, kind=kind_of(cid), verdict=value, aspect=[], date=str(datetime.date.today()), words=words))
    rows = ",\n".join("  " + json.dumps(c, ensure_ascii=False) for c in data["cases"])                 # mỗi ca một dòng cho dễ đọc
    CASES.write_text('{\n "what": ' + json.dumps(data["what"], ensure_ascii=False) + ',\n "cases": [\n' + rows + "\n ]\n}\n")
    print(f"đã ghi {cid}@{code}: {value}. Điền aspect (vùng mà lời nói tới) trong {CASES.name}.")


def case_code(commit):
    """Giải nén mã và hồ sơ của một bản cũ vào cache (không commit)."""
    d = LEARN / "cache/eval/src" / commit
    if not (d / "src/cineweave/animation/character/puppet.py").exists():
        d.mkdir(parents=True, exist_ok=True)
        tar = subprocess.run(["git", "archive", commit, "src/cineweave", "cineweave/learn/memory/cast/puppet"], cwd=REPO, capture_output=True, check=True).stdout
        subprocess.run(["tar", "-x", "-C", str(d)], input=tar, check=True)
    return d


def agrees(case, blocked):
    """Máy có cùng ý với người dùng không, chỉ xét những vùng mà lời của họ nói tới (aspect): "Tay đạt" không nói gì về nhịp khung.
    Bản duyệt thì không phép đo chặn nào ở vùng đó được hỏng; bản bác thì phải có ít nhất một. Trả về (khớp, các phép đo hỏng ở vùng đó)."""
    here = [b for b in blocked if not case["aspect"] or b.get("region") in case["aspect"]]
    return bool(here) == (case["verdict"] == "chua_dat"), here


def calibrate():
    """Đo lại các bản người dùng đã phán. Lệch theo chiều nào cũng phải sửa: bản được duyệt mà máy chặn, hoặc bản bị bác mà máy cho qua.
    Ca chỉ có ảnh thì dành cho agent soi hình."""
    good, seen = 0, 0
    jobs = []
    for c in json.loads(CASES.read_text())["cases"]:
        if "code" not in c:
            print(f"  (ảnh, dành cho agent soi) {c['id']}")
            continue
        jobs.append((c, "ca_" + c["id"].replace("@", "_")))
    def run(job):
        c, name = job
        return subprocess.run([sys.executable, str(HERE), "measure", c["subject"], "--code", str(case_code(c["code"])), "--as", name, "--kind", c["kind"]], capture_output=True, text=True)
    with ThreadPoolExecutor(2) as pool:
        done = list(pool.map(run, jobs))
    for (c, name), r in zip(jobs, done):
        if r.returncode:
            print(f"  LỖI {c['id']}: {r.stderr.strip().splitlines()[-1]}")
            seen += 1
            continue
        ok, here = agrees(c, json.loads((out_dir(name) / "measure.json").read_text())["blocked"])
        seen += 1
        good += ok
        print(f"  {'khớp ' if ok else 'LỆCH '} {c['id']}: người dùng {c['verdict']} ({', '.join(c['aspect'])}), máy {'chặn' if here else 'cho qua'}" + "".join(f"\n        {b['id']} ({b['where']}) {b['value']}" for b in here[:6]))
    print(f"{good}/{seen} ca đo được khớp với phán xét của người dùng")
    return 0 if good == seen else 1


def main():
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("cmd", choices=("check", "measure", "sheets", "record", "gate", "verdict", "calibrate"))
    ap.add_argument("args", nargs="*")
    ap.add_argument("--code")
    ap.add_argument("--as", dest="name")
    ap.add_argument("--kind")
    a = ap.parse_args()
    if a.cmd == "calibrate":
        return calibrate()
    cid = a.args[0]
    name = a.name or cid
    if a.cmd == "check":
        check(cid, name, a.code, a.kind)
    elif a.cmd == "measure":
        measure(cid, name, a.code, a.kind)                                  # mã thoát 0 khi đo xong; quyết định chặn nằm ở gate
    elif a.cmd == "sheets":
        sheets(cid, name, a.code)
    elif a.cmd == "record":
        record(cid, name, a.args[1])
    elif a.cmd == "gate":
        return gate(cid, name)
    elif a.cmd == "verdict":
        verdict(cid, *a.args[1:3])
    return 0


if __name__ == "__main__":
    sys.exit(main())
