"""Phép đo mỹ thuật cho con rối cắt hình: những lỗi mắt người thấy ngay mà máy đo được, khỏi phải tranh cãi.

    r = scan(puppet, actions)        đo mọi khung của mọi động tác và dáng đứng yên -> dict số liệu
    rows = judge(r, standard, kind)  so số liệu với tiêu chuẩn -> [dict(id, ok, value, limit, why)]

Tệp này chỉ cần một đối tượng có `layers(pose)`, `k`, `margin`, `meta` nên đo được cả bản mã cũ (để hiệu chuẩn trên những bản
người dùng đã duyệt hoặc đã bác). Độ dài tính bằng điểm ảnh của hình gốc. Thứ máy không đo được (nét có duyên không, vật
có đọc ra đúng con gì không, dáng có tự nhiên không) là việc của agent soi hình, xem .claude/agents/art-critic.md.
"""
import numpy as np
from PIL import Image
from scipy import ndimage

SMALL = 8                                                                   # so khung liền nhau trên bóng thu nhỏ 8 lần


def _disk(r):
    y, x = np.mgrid[-int(r):int(r) + 1, -int(r):int(r) + 1]
    return x * x + y * y <= r * r


def _blobs(mask):
    lab, n = ndimage.label(mask)
    return lab, (ndimage.sum_labels(np.ones_like(lab), lab, np.arange(1, n + 1)) if n else np.zeros(0))


def _solid(layer):
    return np.asarray(layer)[..., 3] > 127


def _turn(q, c, deg):
    t = np.radians(deg)
    d = np.asarray(q, float) - c
    return c + np.array([d[0] * np.cos(t) + d[1] * np.sin(t), -d[0] * np.sin(t) + d[1] * np.cos(t)])


def place(p, pose, q):
    """Một điểm của thân trên (toạ độ tờ mẫu) nằm ở đâu trên khung hình sau khi thân dời, nghiêng, co giãn."""
    root, neck = (np.array(p.meta["joints"][n], float) for n in ("root", "neck"))
    dx, dy, rot = pose.get("body", (0.0, 0.0, 0.0))
    if pose.get("bend") or pose.get("breath"):                              # thân mềm: vai lệch và ngực nhô, hông đứng yên (cùng phép tính với Puppet.world)
        w = min(1.0, max(0.0, (root[1] - q[1]) / (root[1] - neck[1])))
        w = w * w * (3.0 - 2.0 * w)
        q = np.asarray(q, float) + (pose.get("bend", 0.0) * w, -pose.get("breath", 0.0) * w)
    ground = np.array([root[0], p.meta["ground_y"]])
    return ground + (_turn(q, root, rot) + (dx, dy) - ground) * np.array(pose.get("squash", (1.0, 1.0)), float) + np.array(pose.get("offset", (0.0, 0.0)), float)


def points(p, pose):
    """Chỗ của đầu và hai bàn tay (con vật: đầu và chóp đuôi) trong một tư thế, tính từ khung xương nên nhanh gấp trăm lần vẽ hình.

    Trả về None cho bộ phận không có xương riêng ở tư thế đó (ví dụ hai tay chống hông vẽ liền trên thân của trẻ em)."""
    if "pet" in p.meta:
        b = p.bones(pose)
        return {"head": np.array(b["chin"], float)}
    m, ax, k = p.meta, p.meta["axis_x"], p.k
    neck = np.array(m["joints"]["neck"], float)
    hr, hx, hy = pose.get("head", (0.0, 0.0, 0.0))
    out = {"head": place(p, pose, _turn(neck + (0.0, -60.0), neck, hr) + (hx, hy))}
    for side, sign in (("l", -1), ("r", 1)):
        arm = pose.get(f"arm_{side}", {})
        if arm is None or not hasattr(p, "arm" if not hasattr(p, "bones") else "bones"):        # bộ máy bản cũ nhất chưa có phép tính tay riêng
            continue
        if hasattr(p, "bones"):
            q = p.bones(**arm)["tip"] * (sign, 1) + (ax, 0)
        else:
            q = p.arm(side, **arm)["hand_dst"].reshape(-1, 2).mean(0) / k - p.margin
        out[f"hand_{side}"] = place(p, pose, q)
    return out


def flow(p, acts, fps):
    """Độ mượt của từng động tác, đo trên khung xương: ở nhịp phát thật mỗi khung tay và đầu đi bao xa, và có mốc nào gia tốc đổi đột ngột
    (người xem thấy khựng) không. step: điểm ảnh tờ mẫu mỗi khung. kink: bước nhảy gia tốc lớn nhất so với gia tốc lớn nhất, lấy mẫu 240 lần mỗi giây.
    soft: tóc, váy, dây áo... lay theo người nhiều nhất mấy điểm (người mà mọi thứ dính cứng thì 0)."""
    out = {}
    for name, (_, seconds, fn) in acts.items():
        track = lambda rate: [points(p, fn(i / round(seconds * rate))) for i in range(round(seconds * rate))]
        show, fine = track(fps), track(240)
        step, kink = [0.0, 0], 0.0
        for key in set.intersection(*(set(q) for q in fine)):
            a = np.array([q[key] for q in show])
            d = np.linalg.norm(np.roll(a, -1, 0) - a, axis=1)
            if d.max() > step[0]:
                step = [round(float(d.max()), 1), int(d.argmax())]
            v = np.array([q[key] for q in fine]) * 1.0
            acc = np.roll(v, -1, 0) - 2 * v + np.roll(v, 1, 0)
            jump, most = np.linalg.norm(np.roll(acc, -1, 0) - acc, axis=1).max(), np.linalg.norm(acc, axis=1).max()
            if most * 240 ** 2 > 60.0:                                      # đung đưa rất nhẹ thì không có gì để khựng
                kink = max(kink, float(jump / most))
        out[name] = dict(fps=fps, step=step, kink=round(kink, 2))
        if "pet" not in p.meta:
            sway = [float(np.hypot(*v)) for i in range(len(show)) for v in (fn(i / len(show)).get("sway") or {}).values()]
            out[name]["soft"] = round(max(sway, default=0.0), 1)
    return out


def hand_wide(hand, sleeve, k):
    """Bề ngang bàn tay buông, đo vuông góc với hướng từ cổ tay ra đầu ngón, phần lộ ra khỏi tay áo."""
    seen = hand & ~sleeve
    ys, xs = np.nonzero(ndimage.binary_dilation(sleeve, iterations=3) & seen)
    q = np.argwhere(seen)[:, ::-1].astype(float)
    if len(xs) < 5 or len(q) < 50:
        return None
    q = q - (xs.mean(), ys.mean())
    way = q.mean(0) / np.linalg.norm(q.mean(0))
    y, x = q @ way, q @ np.array([-way[1], way[0]])
    return float(max(np.ptp(x[np.abs(y - f * y.max()) < k / 2]) for f in np.linspace(0.08, 0.6, 10))) / k


def fingers(layer):
    """Bề dày từng ngón thấy được trên ảnh một bàn tay (phần da, không tính nét), và diện tích bàn tay. Lòng bàn tay là phần còn lại sau khi mài bằng đĩa,
    các mảnh rơi ra là ngón; hai ngón khép lại mà có nét ngăn giữa thì vẫn là hai mảnh."""
    a = np.asarray(layer.crop(layer.getbbox())).astype(np.float32)
    lab, size = _blobs(a[..., 3] > 127)
    if not len(size):
        return [], 0.0
    hand = lab == 1 + int(np.argmax(size))
    skin = np.pad(hand & (a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32) > 130), 2)
    deep = ndimage.distance_transform_edt(skin)
    r = 0.62 * deep.max()
    lab, size = _blobs(skin & (ndimage.distance_transform_edt(~(deep > r)) > r))
    return [2.0 * float(deep[lab == i + 1].max()) for i, z in enumerate(size) if z > 0.015 * hand.sum()], float(hand.sum())


def finger_fat(layer):
    """Độ mập của ngón khi bàn tay xoè: bề dày giữa của các ngón chia cho căn diện tích bàn tay."""
    wide, area = fingers(layer)
    return float(np.median(wide)) / area ** 0.5 if wide else None


def corner(mask, at, k, r=10.0, near=26.0):
    """Góc lõm gần điểm `at` (điểm ảnh của khung) gọn hay loe: lấp hình bằng đĩa bán kính r rồi đo phần được lấp, chia cho r bình phương. Góc nhọn thì lấp được
    nhiều; góc bo tròn rộng hơn đĩa (nách cánh dơi, khuỷu ống cao su) thì không lấp được gì."""
    n = max(1, round(k / 2))                                                # hai điểm lưới mỗi đơn vị là đủ mịn
    x, y = (int(v) for v in at)
    w = int((near + 2.2 * r) * k)
    m = np.pad(mask, w)[y:y + 2 * w + 1, x:x + 2 * w + 1][::n, ::n]
    q, e = k / n, ndimage.distance_transform_edt
    fill = (e(~(e(~m) > r * q)) > r * q) & ~m
    yy, xx = np.mgrid[:m.shape[0], :m.shape[1]] - (w // n)
    lab, size = _blobs(fill & (np.hypot(xx, yy) < near * q))
    return float(size.max()) / (r * q) ** 2 if len(size) else 0.0


def anatomy(p, poses):
    """Cánh tay có ra cánh tay người không. poses: {tên: tư thế}, trong đó "idle" là dáng đứng buông tay.

    shoulder  bề ngang áo và tay ngay dưới cổ so với giữa ngực: dốc tuột từ cổ xuống như tay trẻ em thì khoảng 0,75, có vai thì từ 0,81
    wavy      trục tay uốn ngược chiều bao nhiêu độ: tay người chỉ gập một chiều ở khuỷu, uốn cả hai chiều là ống mềm
    unseen    số lần không đo được tay (tay vẽ dính vào thân): không đo được thì không được coi là đạt
    paw       bàn tay buông rộng gấp mấy bề dày cánh tay áo: rộng hơn hẳn thì đọc ra là bàn chân thú hay găng tay
    pit       góc nách lúc vẫy tay gọn bao nhiêu, xem corner(): áo loe thẳng vào tay áo như cánh dơi thì gần 0, mất luôn chỗ tay nối vào thân
    elbow     góc trong của khuỷu gập (vẫy tay, chống hông) gọn bao nhiêu: cong tròn như ống cao su thì gần 0
    fat       ngón tay xoè mập bao nhiêu, xem finger_fat(): ngón xúc xích thì bàn tay trông dị tật
    chest, under, leg_part, wrist    tỷ lệ thân, chân, tay, xem proportion()"""
    out, k = {}, p.k
    for name, pose in poses.items():
        by = {}
        for n, layer in p.layers(pose):
            by[n] = by.get(n, False) | _solid(layer)
        if name == "idle":                                                  # vai: bề ngang của áo và tay ngay dưới cổ so với bề ngang ở giữa ngực
            shape = np.any([m for n, m in by.items() if n.startswith(("body", "sleeve"))], axis=0) & ~by["head"]
            neck = p.meta["joints"]["neck"][1]
            wide = lambda y: (lambda c: (c[-1] - c[0] + 1) / k if len(c) else 0.0)(np.where(shape[int((y + p.margin) * k)])[0])
            deep = p.meta["joints"].get("shoulder_l", (0.0, neck + 28.0))[1] - neck       # cổ tới khớp vai: người to thì mốc đo cũng xuống theo (bản rất cũ chưa ghi khớp vai: 28)
            out["shoulder"] = wide(neck + 0.6 * deep) / max(wide(neck + 1.57 * deep), 1e-6)
            out.update(proportion(p, pose, by))
        for side in ("l", "r"):
            m = by.get(f"sleeve_{side}")
            if m is None or not m.any():
                out.setdefault("unseen", []).append(f"{name} {side}")
                continue
            hand = by.get(f"hand_{side}")
            if hand is not None and hand.any():
                if name == "idle":
                    wide = hand_wide(hand, m, k)
                    if wide:
                        out.setdefault("paw", []).append(wide / frame(p, pose)[f"thick_{side}"])
                elif name.startswith("wave") and side == "r":
                    fat = finger_fat(next(im for n, im in p.layers(pose) if n == "hand_r"))
                    if fat:
                        out.setdefault("fat", []).append(fat)
            crook = p.bones(**(pose.get(f"arm_{side}") or {})) if hasattr(p, "bones") else None
            if crook and abs(crook["pose"]["elbow"]) > 45.0:
                S, E, fore = crook["S"], crook["E"], crook["fore"]
                into = (S - E) / np.linalg.norm(S - E) + fore
                half = np.radians(abs(crook["pose"]["elbow"])) / 2
                q = E + into / np.linalg.norm(into) * frame(p, pose)[f"thick_{side}"] / 2 / np.cos(half)
                q = place(p, pose, q * (-1 if side == "l" else 1, 1) + (p.meta["axis_x"], 0))
                out.setdefault("elbow", []).append(corner(m, (q + p.margin) * k, k, near=14.0))
            if name == "hips":
                continue
            if name.startswith("wave") and side == "r" and "shoulder_l" in p.meta["joints"]:
                x, y = p.meta["joints"]["shoulder_l"]
                cloth = np.any([v for n, v in by.items() if n.startswith(("body", "sleeve"))], axis=0)
                out.setdefault("pit", []).append(corner(cloth, (place(p, pose, (2 * p.meta["axis_x"] - x + 4.0, y + 24.0)) + p.margin) * k, k, near=22.0))
            if crook and abs(crook["pose"]["elbow"]) > 80.0:                   # tay gập quá nửa thì khoảng cách tới vai không còn tăng dần, không cắt lát được
                continue
            c = np.array(p.meta["joints"]["shoulder_l"], float)
            c = c if side == "l" else np.array([2 * p.meta["axis_x"] - c[0], c[1]])
            path = _spine(m, (c + p.margin) * k, k)
            if path is None:
                continue
            seg = np.diff(path, axis=0)
            turn = np.degrees(np.diff(np.unwrap(np.arctan2(seg[:, 1], seg[:, 0]))))
            out.setdefault("wavy", []).append(float(min(turn[turn > 0].sum(), -turn[turn < 0].sum())))
    out["wavy"] = max(out.get("wavy", [0.0]))
    for key in ("paw", "fat"):
        if key in out:
            out[key] = max(out[key])
    for key in ("pit", "elbow"):
        if key in out:
            out[key] = min(out[key])
    out["unseen"] = len(out.get("unseen", []))
    return out


def proportion(p, pose, by):
    """Tỷ lệ của một người đứng buông tay, đo theo mốc cơ thể chứ không theo số đầu (đầu to nhỏ là phong cách, mốc cơ thể thì không).

    chest     bề ngang áo ở ngực; tiêu chuẩn đem chia cho ngực của ba bé gốc: bố mẹ mà hẹp như con thì đọc ra là đứa trẻ bị kéo dài
    under     từ cằm xuống đất; cũng chia cho ba bé gốc
    leg_part  phần chân (khớp hông xuống đất) trong quãng từ cằm xuống đất: khớp hông người lớn nằm giữa người, tính ra khoảng 0,58
    wrist     cổ tay buông xuống tới đâu trên quãng từ cằm tới khớp hông: người lớn thì ngang hông (1), tay cụt thì chỉ tới 0,6 - 0,7"""
    k, m = p.k, p.meta
    row = lambda y: int((y + p.margin) * k)
    width = lambda y: (lambda c: (c[-1] - c[0] + 1) / k if len(c) else 0.0)(np.flatnonzero(by["body"][row(y)]))
    chin, ground = np.flatnonzero(by["head"].any(1))[-1] / k - p.margin, float(m["ground_y"])
    neck, hip = m["joints"]["neck"][1], float(m["joints"]["hip_l"][1])
    out = dict(chest=float(np.median([width(neck + f * (hip - neck)) for f in np.linspace(0.35, 0.6, 9)])), under=ground - chin, leg_part=(ground - hip) / (ground - chin))
    if hasattr(p, "bones") and "pet" not in m:
        out["wrist"] = float(np.mean([(p.bones(**(pose.get(f"arm_{s}") or {}))["W"][1] - chin) / (hip - chin) for s in "lr"]))
    return out


def _spine(mask, c, k):
    """Trục của ống tay từ vai tới cổ tay: trung điểm của từng lát theo khoảng cách tới vai, vuốt nhẹ. Tay gập đôi (chống hông) thì không cắt lát kiểu này được."""
    ys, xs = np.nonzero(mask)
    d = np.hypot(xs - c[0], ys - c[1])
    edges = np.linspace(0.30, 0.95, 12) * np.percentile(d, 98)
    mid = [(xs[q].mean(), ys[q].mean()) for a, b in zip(edges, edges[1:]) for q in [(d >= a) & (d < b)] if q.sum() > 20]
    return ndimage.gaussian_filter1d(np.array(mid), 0.8, axis=0, mode="nearest") / k if len(mid) > 7 else None


def _boned(p, pose, side, sleeve, hand):
    """Số đo của cánh tay vẽ theo xương, lấy trên hình đã vẽ: bề dày ở giữa bắp tay và giữa cẳng tay, độ dài hai đốt, độ dài bàn tay từ cổ tay."""
    k, sign, ax = p.k, -1 if side == "l" else 1, p.meta["axis_x"]
    b = p.bones(**(pose.get(f"arm_{side}") or {}))
    J = {n: place(p, pose, b[n] * (sign, 1) + (ax, 0)) for n in ("S", "E", "W", "tip")}
    px = lambda q: (q + p.margin) * k
    unit = lambda v: v / np.linalg.norm(v)
    ys, xs = np.nonzero(sleeve)
    box = np.s_[max(ys.min() - 1, 0):ys.max() + 2, max(xs.min() - 1, 0):xs.max() + 2]
    deep = ndimage.distance_transform_edt(sleeve[box])

    def thick(q):
        x, y = (px(q) - (box[1].start, box[0].start)).astype(int)
        r = 4 * k
        return 2.0 * float(deep[max(y - r, 0):y + r, max(x - r, 0):x + r].max()) / k

    def along(mask, a, way):
        ys, xs = np.nonzero(mask)
        return float(np.percentile((np.stack([xs, ys], 1) - px(a)) @ way, 99.8)) / k
    out = dict(thick=(thick(J["S"] + (J["E"] - J["S"]) * 0.6) + thick(J["E"] + (J["W"] - J["E"]) * 0.45)) / 2,
               reach=float(np.linalg.norm(J["E"] - J["S"])) + along(sleeve, J["E"], unit(J["W"] - J["E"])))
    if hand is not None and hand.any():
        out["hand"] = along(hand, J["W"], unit(J["tip"] - J["W"]))
    return out


def frame(p, pose):
    """Số liệu của một khung."""
    k = p.k
    layers = p.layers(pose)
    im = Image.new("RGBA", layers[0][1].size, (0, 0, 0, 0))
    for _, layer in layers:
        im.alpha_composite(layer)
    M = np.asarray(im)[..., 3] > 127
    by = {}
    for n, layer in layers:
        by[n] = by.get(n, False) | _solid(layer)
    out = {}
    _, sizes = _blobs(M)
    out["detached"] = [round(float(s) / k ** 2, 2) for s in np.sort(sizes)[:-1] if s > 0.3 * k ** 2]
    lab, _ = ndimage.label(~M)
    rim = set(np.unique(np.concatenate([lab[0], lab[-1], lab[:, 0], lab[:, -1]])))
    ids, cnt = np.unique(lab, return_counts=True)
    out["pinholes"] = [round(float(c) / k ** 2, 2) for i, c in zip(ids, cnt) if i and i not in rim and 0.2 * k ** 2 < c < 14 * k ** 2]
    head = ndimage.binary_dilation(by["head"], iterations=2) if "head" in by else np.zeros_like(M)
    small = M[::2, ::2]                                                     # gai nhọn: phần mất đi khi mài bằng đĩa bán kính 1,1 điểm
    thin = small & ~ndimage.binary_opening(small, _disk(1.1 * k / 2)) & ~head[::2, ::2]
    lab, _ = ndimage.label(thin)
    out["spikes"] = [round(float(max(s[0].stop - s[0].start, s[1].stop - s[1].start)) * 2 / k, 1) for s in ndimage.find_objects(lab)
                     if max(s[0].stop - s[0].start, s[1].stop - s[1].start) * 2 > 2.6 * k]
    rows, cols = np.where(M.any(1))[0], np.where(M.any(0))[0]
    out["box"] = [float(v) / k for v in (cols[0], rows[0], cols[-1], rows[-1])]
    out["edge_gap"] = float(min(cols[0], rows[0], M.shape[1] - 1 - cols[-1], M.shape[0] - 1 - rows[-1])) / k
    tread = by["leg_l"] | by["leg_r"] if "tail" in by else M                # đuôi quét trên đất không phải bàn chân
    low = np.where(tread.any(1))[0][-1]
    foot = np.where(tread[max(0, low - 6 * k):low + 1].any(0))[0]
    out["feet"] = [float(foot[0]) / k, float(foot[-1]) / k, float(low) / k]
    for side in ("l", "r"):
        sleeve = by.get(f"sleeve_{side}", by.get(f"arm_{side}"))
        if sleeve is None or not sleeve.any():
            continue
        J = p.meta["joints"]                                                # khớp vai trái là đủ, bên phải lấy đối xứng; bản cũ chưa ghi khớp vai thì suy từ cổ
        cx, cy = J["shoulder_l"] if "shoulder_l" in J else (J["neck"][0] - 36, J["neck"][1] + 21)
        c = (np.array([cx if side == "l" else 2 * p.meta["axis_x"] - cx, cy], float) + p.margin) * k
        c = c + np.asarray(pose.get("offset", (0, 0)), float) * k + np.asarray(pose.get("body", (0, 0, 0))[:2], float) * k
        hand = by.get(f"hand_{side}")
        if hand is not None and 0.0 < (pose.get(f"arm_{side}") or {}).get("morph", 0.0) < 1.0:                   # đang đổi bàn tay: khung nào cũng phải đếm được ngón
            out[f"fingers_{side}"] = len(fingers(next(im for n, im in layers if n == f"hand_{side}"))[0])
        if hasattr(p, "bones") and "pet" not in p.meta:                     # tay có khuỷu thật: đo dọc theo xương, không đo theo khoảng cách tới vai
            out.update({f"{n}_{side}": v for n, v in _boned(p, pose, side, sleeve, hand).items()})
            continue
        ys, xs = np.nonzero(sleeve)
        d = np.hypot(ys - c[1], xs - c[0])
        far = np.percentile(d, 98)
        edt = ndimage.distance_transform_edt(sleeve[ys.min() - 1:ys.max() + 2, xs.min() - 1:xs.max() + 2])[ys - ys.min() + 1, xs - xs.min() + 1]
        bins = [edt[(d >= a * far) & (d < (a + 0.08) * far)] for a in (0.55, 0.63, 0.71, 0.79)]
        out[f"thick_{side}"] = float(np.median([2 * b.max() for b in bins if len(b)])) / k
        out[f"reach_{side}"] = float(far) / k
        if hand is not None:
            out[f"hand_{side}"] = float(hand.sum()) / k ** 2
    out["_mask"] = M[SMALL // 2::SMALL, SMALL // 2::SMALL]
    return out


def still(p, pose):
    """Dáng đứng yên: tỷ lệ cơ thể, độ cân hai bên, bề dày và màu nét viền theo từng vùng."""
    k = p.k
    layers = p.layers(pose)
    im = Image.new("RGBA", layers[0][1].size, (0, 0, 0, 0))
    by = {}
    for n, layer in layers:
        im.alpha_composite(layer)
        by[n] = by.get(n, False) | _solid(layer)
    a = np.asarray(im).astype(np.float32)
    M = a[..., 3] > 127
    span = lambda m, ax: (lambda v: (v[-1] - v[0] + 1) / k)(np.where(m.any(ax))[0])
    top = lambda m: np.where(m.any(1))[0][0] / k
    low = lambda m: np.where(m.any(1))[0][-1] / k
    legs = by["leg_l"] | by["leg_r"]
    total = low(M) - top(M)
    skull = np.any([m for n, m in by.items() if n.startswith("head")], axis=0)      # tính cả búi tóc
    out = dict(total=total, head_h=low(skull) - top(skull), head_w=span(by["head"], 0), body_w=span(by["body"], 0))
    out["heads_tall"] = total / out["head_h"]
    out["body_to_head_w"] = out["body_w"] / out["head_w"]
    out["leg_share"] = (low(M) - low(by["body"])) / total
    arm = [by.get(f"hand_{s}", by.get(f"arm_{s}")) for s in ("l", "r")]
    arm = [m for m in arm if m is not None]
    if arm:
        out["hand_low"] = (max(low(m) for m in arm) - top(by["body"])) / (low(M) - top(by["body"]))         # 0 = cổ, 1 = đất: tay buông tới đâu
    ax = (p.meta["axis_x"] + p.margin) * k
    core = by["body"] | legs
    cols = np.arange(M.shape[1])
    mir = np.clip(np.round(2 * ax - cols).astype(int), 0, M.shape[1] - 1)
    out["symmetry"] = float((core & core[:, mir]).sum() / (core | core[:, mir]).sum())
    # nét viền: từ mép bóng đi vào trong theo pháp tuyến, đếm quãng tối
    lum = a[..., :3] @ np.array([0.299, 0.587, 0.114], np.float32)
    sm = ndimage.gaussian_filter(M.astype(np.float32), 1.5 * k / 4)
    gy, gx = np.gradient(sm)
    edge = M & ~ndimage.binary_erosion(M)
    ys, xs = np.nonzero(edge)
    pick = np.linspace(0, len(ys) - 1, min(6000, len(ys))).astype(int)
    ys, xs = ys[pick], xs[pick]
    n = np.stack([gy[ys, xs], gx[ys, xs]], -1)
    n /= np.linalg.norm(n, axis=1)[:, None] + 1e-9
    steps = np.arange(0, 12 * k)
    yy, xx = ys[:, None] + n[:, :1] * steps, xs[:, None] + n[:, 1:] * steps
    prof = ndimage.map_coordinates(lum, [yy, xx], order=1, mode="nearest")
    tint = np.maximum(a[..., 1], a[..., 2]) - a[..., 0]                     # mực là nâu ấm; bóng đậm của áo xanh, quần bò thì xanh hơn đỏ, không được đếm thành nét
    cool = ndimage.map_coordinates(tint, [yy, xx], order=1, mode="nearest") > 14
    dark = (prof < 58) | ((prof < 100) & ~cool)
    first = np.argmax(dark, axis=1)
    run = np.array([np.argmin(np.append(q[f:], False)) for q, f in zip(dark, first)]) / k
    ok = dark.any(1) & (first < 2 * k)
    regions = {"head": by["head"], "body": by["body"] & ~by["head"], "legs": legs & ~by["body"], "arms": np.any([by[n] for n in by if n.startswith(("sleeve", "hand", "arm"))], axis=0) & ~by["body"] & ~by["head"]}
    out["line"], out["ink"], out["bare_edge"] = {}, {}, {}
    for name, reg in regions.items():
        here = reg[ys, xs]
        good = here & ok & (run < 8)
        if here.sum() < 40:
            continue
        out["bare_edge"][name] = float(1 - ok[here].mean())                 # phần mép không có nét viền tối
        if good.sum() > 30:
            out["line"][name] = float(np.median(run[good]))
            mid = np.clip(np.round(ys + n[:, 0] * run * k / 2).astype(int), 0, M.shape[0] - 1), np.clip(np.round(xs + n[:, 1] * run * k / 2).astype(int), 0, M.shape[1] - 1)
            out["ink"][name] = [int(v) for v in np.median(a[mid][good][:, :3], axis=0)]
    return out


def swap(masks):
    """Trong một dãy khung liền nhau ở đúng nhịp phát của video, khung nào đổi hình đột ngột nhất, gấp mấy lần các khung quanh nó.

    combine() chỉ lấy 12 khung mỗi giây nên một cú rơi nhanh cũng trông như nhảy hình. Ở nhịp phát thật thì cú rơi mịn ra, còn đổi hình thật
    vẫn dồn hết vào một khung."""
    d = np.array([float(np.logical_xor(a, b).sum()) for a, b in zip(masks, masks[1:])])
    near = [np.median([d[j] for j in (i - 2, i - 1, i + 1, i + 2) if 0 <= j < len(d)]) for i in range(len(d))]
    return round(float((d / (np.array(near) + 12.0)).max()), 2)


def combine(actions, frames, smooth=None):
    """Gộp số liệu từng khung thành số liệu của từng động tác. frames: {tên: [frame(...)]}, smooth: kết quả của flow()."""
    out = {}
    for name, fs in frames.items():
        d = np.array([float(np.logical_xor(a["_mask"], b["_mask"]).sum()) for a, b in zip(fs, fs[1:] + fs[:1])])
        at = np.array([f.get("_t", i / 12.0) for i, f in enumerate(fs)])    # màn diễn liền chỉ có khung quanh các chỗ nối: hai khung cách quãng thì không so với nhau
        apart = np.diff(at) > 1.5 * np.min(np.diff(at), initial=1.0)
        part = np.r_[0, np.cumsum(apart)]
        if apart.any():
            d[np.r_[apart, True]] = np.nan
        about = lambda i: [d[j] for j in (np.array([i - 2, i - 1, i + 1, i + 2]) % len(d)) if part[j] == part[i] and d[j] == d[j]]
        near = np.array([np.median(q) if len(q := about(i)) >= (4 if apart.any() else 1) else np.inf for i in range(len(d))])       # phải thấy được cả trước lẫn sau mới nói là nhảy hình
        jump = np.nan_to_num(d / (near + 12.0))                             # 12 ô: nền để động tác chậm không bị chia cho gần 0
        rng = lambda key: [f[key] for f in fs if key in f]
        both = lambda key: (lambda v: round(max(v), 3) if v else None)([float(max(q) / min(q)) for q in (rng(f"{key}_{s}") for s in "lr") if q])     # không có tay để đo thì để trống, không ghi là đạt
        ground = max(f["feet"][2] for f in fs)
        on = [f for f in fs if ground - f["feet"][2] < 1.0]
        out[name] = dict(
            frames=len(fs), detached=max(([round(sum(f["detached"]), 2), i] for i, f in enumerate(fs)), default=[0, 0]),
            pinholes=max([round(sum(f["pinholes"]), 2), i] for i, f in enumerate(fs)),
            spikes=max([max(f["spikes"], default=0.0), i] for i, f in enumerate(fs)),
            pop=[round(float(jump.max()), 2), int(jump.argmax())], jumps=[round(float(v), 2) for v in jump], loop=round(float(jump[-1]), 2),
            edge_gap=min([round(f["edge_gap"], 1), i] for i, f in enumerate(fs)),
            slide=round(max(max(f["feet"][j] for f in on) - min(f["feet"][j] for f in on) for j in (0, 1)), 1),
            thick=both("thick"), reach=both("reach"), hand=both("hand"),
            fingers=min(([f[q], i] for i, f in enumerate(fs) for q in ("fingers_l", "fingers_r") if q in f), default=None),
            thick_px=[round(v, 1) for s in "lr" for v in rng(f"thick_{s}")[:1] + rng(f"thick_{s}")[-1:]])
    every = [f[f"thick_{s}"] for fs in frames.values() for f in fs for s in "lr" if f"thick_{s}" in f]
    whole = round(float(max(every) / min(every)), 3) if every else None     # cùng một cánh tay, so giữa mọi động tác và hai bên
    for name, r in out.items():
        r.update((smooth or {}).get(name, {}), thick_all=whole)
    return out


def judge(result, standard, kind="tre_em"):
    """So số liệu với tiêu chuẩn. Trả về danh sách phép kiểm, mỗi phép có đạt hay không, trị số, giới hạn, và vì sao có luật đó."""
    known = {k for rule in standard["measured"] for k in rule.get("by_kind", {})}
    if known and kind not in known:
        raise ValueError(f"loại nhân vật lạ: {kind}; tiêu chuẩn có {sorted(known)}")
    rows = []

    def add(rule, where, value, ok, limit):
        rows.append(dict(id=rule["id"], region=rule.get("region"), where=where, value=value, limit=limit, ok=bool(ok), level=rule["level"], why=rule["why"]))

    for rule in standard["measured"]:
        if rule["scope"] == "action":
            for name, r in result["actions"].items():
                if name in rule.get("skip", []) + rule.get("skip_by_kind", {}).get(kind, []) or name not in rule.get("only", [name]):
                    continue
                v = r.get(rule["key"])
                if v is None:
                    continue
                num, rule = v[0] if isinstance(v, list) else v, dict(rule, **({"max": rule["max_by_kind"][kind]} if kind in rule.get("max_by_kind", {}) else {}))
                where = f"{name}, khung {v[1]}" if isinstance(v, list) else name
                add(rule, where, num, (num >= rule["min"]) if "min" in rule else (num <= rule["max"]), rule.get("max", rule.get("min")))
        elif rule["scope"] == "still":
            lim = rule["by_kind"].get(kind, rule["by_kind"].get("khac")) if "by_kind" in rule else [rule.get("min", -1e9), rule.get("max", 1e9)]
            v = result["still"].get(rule["key"])
            v = v / standard["base"][rule["per"]] if v is not None and "per" in rule else v          # so với ba bé gốc
            if v is not None and lim is not None:
                add(rule, "dáng đứng", round(v, 3), lim[0] <= v <= lim[1], lim)
        elif rule["scope"] == "region":
            for name, v in result["still"][rule["key"]].items():
                if rule["key"] == "ink":
                    v = float(np.linalg.norm(np.array(v) - standard["base"]["ink"]))
                    add(rule, name, round(v, 1), v <= rule["max"], rule["max"])
                else:
                    add(rule, name, round(v, 2), rule.get("min", -1e9) <= v <= rule["max"], [rule.get("min"), rule["max"]])
    return rows
