"""Chuyển động cho diễn viên của cast.py: chu kỳ đi và chạy, phần mềm bám theo (đuôi khăn, quả bông), phép đo trượt chân.

Bước đi được sinh từ pha chứ không vẽ tay từng dáng: mỗi bàn chân có pha phi trong [0, 1); phần đầu của pha là chân
trụ (bàn chân đứng yên trên đất, tức lùi đều so với thân), phần còn lại là chân vung. Thân tiến với đúng tốc độ mà
bàn chân trụ lùi, nên chân không trượt. Số liệu lấy từ playbook `walk-cycle-contacts-to-loop` trong memory:
đi 12 khung mỗi bước, chân trụ khoảng 60% vòng, hông thấp nhất ở dáng "xuống" và cao nhất ở dáng "lên"; chạy 8 khung
mỗi bước, mỗi bước có ít nhất 2 khung không chân nào chạm đất, khuỷu gập khoảng 90 độ, tay vung trễ hơn chân. Riêng nhịp chạy đã đổi từ 8 xuống 6 khung mỗi bước sau khi bản đầu bị
chê chậm.
"""
import math

import numpy as np

from cineweave.animation.core.char import rot

# T: số khung một vòng (hai bước). stance: phần của vòng mà một bàn chân ở trên đất. reach: quãng bàn chân trụ lùi so
# với thân. crouch + bob: hông hạ trung bình và biên độ nhấp nhô; low: pha của bước (0 = chạm đất) lúc hông thấp nhất.
GAITS = {
    "walk": dict(T=24, stance=0.60, reach=0.70, crouch=0.10, bob=0.04, low=0.25, lift=0.15, peak=0.50, lean=-3.0, sway=1.0,
                 arm=28.0, arm_mid=-92.0, elbow=(10.0, 38.0), shoulder=2.5, toe_strike=-16.0, toe_off=28.0,
                 glide=0.0, air=0.0, head=0.0),
    # Chạy, bản 2 (bản 1 bị chê: chân sai, máy móc, chậm): 6 khung mỗi bước thay cho 8; hông đi theo đường đạn đạo
    # (nén nhanh khi chạm, bay lâu) thay cho sóng sin; bàn chân vung trơn trong toạ độ thế giới nên rời đất và chạm
    # đất không giật; gót đá cao ra sau rồi gối đưa lên trước. glide: 0 = cách vung của bước đi, 1 = cách vung này.
    "run": dict(T=12, stance=0.30, reach=0.84, crouch=0.12, bob=0.0, low=0.30, lift=0.42, peak=0.27, lean=-14.0, sway=1.0,
                arm=46.0, arm_mid=-96.0, elbow=(60.0, 78.0), shoulder=4.0, toe_strike=-6.0, toe_off=50.0,
                glide=1.0, air=0.04, head=6.0),
}
SOLE = np.array([(-0.25, -0.28), (-0.10, -0.36), (0.34, -0.36), (0.47, -0.26)])    # đế giày so với mắt cá


def params(kind):
    """Bộ số của một kiểu bước: tên ('walk', 'run'), số r trong 0..1 (0 đi, 1 chạy, giữa là pha trộn), hoặc dict."""
    if isinstance(kind, dict):
        return kind
    if isinstance(kind, str):
        return GAITS[kind]
    a, b = GAITS["walk"], GAITS["run"]
    r = min(max(float(kind), 0.0), 1.0)
    return {k: tuple(u + (v - u) * r for u, v in zip(a[k], b[k])) if isinstance(a[k], tuple) else a[k] + (b[k] - a[k]) * r
            for k in a}


def speed(kind):
    """Quãng thân tiến mỗi khung: bằng đúng tốc độ bàn chân trụ lùi so với thân."""
    g = params(kind)
    return g["reach"] / (g["stance"] * g["T"])


def sole_lift(toe):
    """Mắt cá phải nhấc bao nhiêu để đế giày (đã xoay `toe` độ quanh mắt cá) vừa chạm mặt đất."""
    return max(0.0, -float(rot(SOLE, -toe)[:, 1].min()) - 0.36)


def _smooth(u):
    u = min(max(u, 0.0), 1.0)
    return u * u * (3 - 2 * u)


def _stance_toe(g, u):
    """Chân trụ: gót chạm (mũi hếch), bàn chân áp đất, rồi gót nhấc và mũi đạp."""
    if u < 0.18:
        return g["toe_strike"] * (1 - u / 0.18)
    if u < 0.62:
        return 0.0
    return g["toe_off"] * _smooth((u - 0.62) / 0.38)


def _swing(g, u, sc=1.0):
    """Chân vung ở phần u (0 nhấc, 1 đặt): (phần quãng đã đi trong toạ độ thế giới, nhấc mắt cá, chúc mũi chân).

    Kiểu đi: nhấc rồi đưa ra trước. Kiểu chạy (glide): rời đất và chạm đất với vận tốc bằng mặt đất (đường cong S),
    gót đá lên cao khi chân còn ở sau, giữ cao lúc gối đưa qua dưới hông, duỗi ra đón đất ở cuối."""
    gl = g["glide"]
    e = (1 - gl) * (0.35 * u + 0.65 * (0.5 - 0.5 * math.cos(math.pi * u))) + gl * _smooth(u)
    k = math.log(0.5) / math.log(g["peak"]) if gl < 1 else 1.0
    arc = (1 - gl) * math.sin(math.pi * u ** k) ** 0.9
    if gl > 0:
        a, b = 1.3, 1.3 * (1 - g["peak"]) / g["peak"]             # u^a (1-u)^b: đỉnh ở u = peak, hai đầu tiếp đất êm
        arc += gl * (u ** a * (1 - u) ** b) / (g["peak"] ** a * (1 - g["peak"]) ** b)
    toe_walk = g["toe_off"] * (1 - u / 0.4) if u < 0.4 else g["toe_strike"] * _smooth((u - 0.4) / 0.6)
    w = _smooth((u - 0.3) / 0.5)
    toe_run = g["toe_off"] * (1 + 0.35 * math.sin(math.pi * min(u / 0.3, 1.0))) * (1 - w) + g["toe_strike"] * w
    toe = ((1 - gl) * toe_walk + gl * toe_run) * sc
    lift = (g["lift"] * arc + sole_lift(g["toe_off"] * sc) * (1 - _smooth(u * 4))
            + sole_lift(g["toe_strike"] * sc) * _smooth((u - 0.8) * 5)) * sc
    return e, lift, toe


def foot(kind, phi):
    """(dời ngang, nhấc lên, chúc mũi chân, đang trụ?) của một bàn chân ở pha phi."""
    g = params(kind)
    s, R = g["stance"], g["reach"]
    phi %= 1.0
    if phi < s:
        u = phi / s
        toe = _stance_toe(g, u)
        return R * (0.5 - u), sole_lift(toe), toe, True
    u = (phi - s) / (1 - s)
    e, lift, toe = _swing(g, u)
    # trong toạ độ thế giới bàn chân đi một quãng R/s từ chỗ nhấc tới chỗ đặt, còn thân đi R(1-s)/s
    return -R / 2 + (R / s) * e - R * (1 - s) / s * u, lift, toe, False


def gait(kind, frame, x0=0.0, phase=0.0, amount=1.0):
    """Tham số dáng của chu kỳ `kind` ở khung `frame` (khung có thể lẻ). Trả về (dict tham số cho ch.pose, thông tin).

    amount 0..1 thu nhỏ biên độ (dùng khi vào bước, dừng bước). Chân gần ("n") chạm đất ở pha 0."""
    g = params(kind)
    phi = (frame / g["T"] + phase) % 1.0
    fn, ff = foot(g, phi), foot(g, phi + 0.5)
    p = upper(g, phi, amount)
    p.update(foot_n=(fn[0] * amount, fn[1] * amount, fn[2] * amount), foot_f=(ff[0] * amount, ff[1] * amount, ff[2] * amount))
    return p, dict(phi=phi, psi=(2 * phi) % 1.0, stance_n=fn[3], stance_f=ff[3], x=x0 + speed(g) * amount * frame)


def upper(g, phi, amount=1.0):
    """Phần thân trên của bước ở pha phi: hông nhấp nhô, thân đổ, vai, đầu, hai tay. Chưa có bàn chân."""
    T = g["T"]
    psi = (2 * phi) % 1.0                         # pha của một bước: 0 chạm, 0.25 xuống, 0.5 qua, 0.75 lên
    two_pi = 2 * math.pi
    A = g["arm"] * amount

    def swing(lag):                               # tay gần ra sau khi chân gần ra trước; key trễ hơn chân
        return -A * math.cos(two_pi * (phi - lag / T))

    def arm(sign, lag0=1.5 * T / 24, lag1=3.5 * T / 24):      # cẳng tay trễ sau cánh tay (2 khung ở bước đi)
        a0 = g["arm_mid"] + sign * swing(lag0)
        t1 = sign * swing(lag1)
        bend = (g["elbow"][0] + (g["elbow"][1] - g["elbow"][0]) * (t1 / (g["arm"] + 1e-9) + 1) / 2) * (0.25 + 0.75 * amount)
        return (a0, g["arm_mid"] + t1 + bend)

    tilt = g["shoulder"] * amount * math.sin(two_pi * (phi - 1.0 / 12))   # vai trễ 2 khung ở bước đi
    crouch = g["crouch"] + g["bob"] * math.cos(two_pi * (psi - g["low"]))
    ts = 2 * g["stance"]                          # phần của một bước mà có chân chạm đất
    if g["glide"] > 0 and ts < 1:                 # chạy: nén theo nửa sóng sin khi chạm đất, bay theo parabol;
        if psi < ts:                              # biên độ nén chọn sao cho vận tốc liền nhau ở lúc rời và lúc chạm
            ballistic = g["crouch"] + 4 * g["air"] * ts / (math.pi * (1 - ts)) * math.sin(math.pi * psi / ts)
        else:
            u = (psi - ts) / (1 - ts)
            ballistic = g["crouch"] - g["air"] * 4 * u * (1 - u)
        crouch += g["glide"] * (ballistic - crouch)
    return dict(
        turn=1.0, knees=1,
        crouch=crouch * amount,
        lean=g["lean"] * amount + g["sway"] * amount * math.sin(two_pi * (psi - g["low"] - 0.1)),
        shoulder_tilt=tilt,
        head_tilt=-0.6 * tilt + (g["head"] + 1.2 * (1 - g["glide"]) * math.sin(two_pi * (psi - g["low"] - 0.2))) * amount,
        arm_n=arm(+1), arm_f=arm(-1),
    )


def travel(n, plan, x0=0.0, phase=0.0):
    """Nhân vật tự đi trong cảnh: vào bước, đổi tốc độ, dừng lại, với bàn chân trụ khoá trong toạ độ thế giới.

    plan(f) -> (r, a): r trong 0..1 là kiểu bước (0 đi, 1 chạy), a trong 0..1 là cường độ (0 đứng yên, 1 đủ sải).
    Mỗi bàn chân nhớ chỗ nó đặt xuống và ở yên đó suốt thời gian trụ, dù tốc độ hay kiểu bước đang đổi; khi vung, nó
    đi từ chỗ nhấc tới chỗ sẽ đặt (thân lúc đó + nửa sải). Thân đổ thêm theo gia tốc: ngả ra sau khi hãm, chúi khi
    tăng tốc. Trả về (danh sách tham số dáng có sẵn 'x', danh sách thông tin) dài n khung."""
    x, phi, v_prev, lean_acc = x0, phase, 0.0, 0.0
    feet = {k: dict(x=x0, on=True, lift_x=x0) for k in "nf"}
    poses, infos = [], []
    for f in range(n):
        r, a = plan(f)
        g = params(r)
        T, s = g["T"], g["stance"]
        v = g["reach"] * a / (s * T)
        lean_acc = 0.7 * lean_acc + 0.3 * max(-9.0, min(9.0, -(v - v_prev) * 700.0))
        v_prev = v
        p = upper(g, phi % 1.0, a)
        p["lean"] += lean_acc
        p["crouch"] += 0.014 * abs(lean_acc)                        # gối nhún để nhận lực khi tăng tốc và khi hãm
        info = dict(phi=phi % 1.0, x=x, v=v)
        for key, off in (("n", 0.0), ("f", 0.5)):
            ph = (phi + off) % 1.0
            ft = feet[key]
            if ph < s:                                              # trụ: ở yên chỗ đã đặt
                u = ph / s
                if not ft["on"]:
                    ft.update(on=True, x=x + g["reach"] * a * (0.5 - u))
                toe = _stance_toe(g, u)
                behind = min(1.0, max(0.0, (x - ft["x"]) / (0.5 * g["reach"])))    # gót chỉ nhấc khi chân đã ở sau thân
                toe *= a if toe < 0 else behind
                lift = sole_lift(toe)
            else:                                                   # vung: từ chỗ nhấc tới chỗ sẽ đặt
                if ft["on"]:
                    ft.update(on=False, lift_x=ft["x"])
                u = (ph - s) / (1 - s)
                target = x + v * (1 - ph) * T + g["reach"] * a / 2
                dist = abs(target - ft["lift_x"])
                sc = min(1.0, dist / g["reach"]) ** 0.5 if dist > 0.02 else 0.0     # bước ngắn thì nhấc thấp
                e, lift, toe = _swing(g, u, sc)
                ft["x"] = ft["lift_x"] + (target - ft["lift_x"]) * e
            p["foot_" + key] = (ft["x"] - x, lift, toe)
            info["stance_" + key] = ft["on"]
        p["x"] = x
        poses.append(p)
        infos.append(info)
        x += v
        phi += 1.0 / T
    return poses, infos


def soften(ch, poses, substeps=2):
    """Phần mềm bám theo thân: đuôi khăn là chuỗi 3 đoạn (Verlet) treo ở nút khăn, quả bông là lò xo bám đỉnh mũ.
    poses: danh sách dáng theo thứ tự khung (đã có x, y). Trả về bản sao có thêm 'tail' và 'pom'."""
    seg, n = 0.30, 4
    pts = prev = pom = pv = None
    drag = {}                                     # tóc bám theo đầu, vạt áo váy bám theo hông: lò xo có giảm chấn
    out = []
    for f, p in enumerate(poses):
        sk = ch.skeleton(p)
        g = np.array([p["x"], p["y"]])
        knot, tip = sk["knot"] + g, sk["tip"] + g
        if pts is None:
            pts = np.array([knot + (-0.03 * i, -seg * i) for i in range(n)])
            prev = pts.copy()
            pom, pv = tip.copy(), np.zeros(2)
        for _ in range(substeps):
            vel = (pts - prev) * 0.90             # 0.90: sức cản không khí, nhờ nó khăn bay ra sau khi thân tiến
            prev = pts.copy()
            pts = pts + vel + np.array([0.0, -0.016])
            pts[0] = knot
            for _ in range(8):
                for i in range(1, n):
                    dv = pts[i] - pts[i - 1]
                    pts[i] = pts[i - 1] + dv / (np.linalg.norm(dv) + 1e-9) * seg
            pts[1:, 0] = np.minimum(pts[1:, 0], knot[0] + 0.25)
        pv = pv * 0.78 + (tip - pom) * 0.30
        pom = pom + pv
        off = pom - tip
        if np.linalg.norm(off) > 0.22:
            pom = tip + off / np.linalg.norm(off) * 0.22
        offs = {}
        for key, anchor, lim in (("hair", sk["head_c"] + g, 0.17), ("hem", sk["body"]((0.0, 0.0)) + g, 0.13)):
            st = drag.setdefault(key, dict(pos=anchor.copy(), vel=np.zeros(2)))
            st["vel"] = st["vel"] * 0.72 + (anchor - st["pos"]) * 0.32
            st["pos"] = st["pos"] + st["vel"]
            off = st["pos"] - anchor
            m = np.linalg.norm(off) + 1e-9
            offs[key] = off / m * lim * math.tanh(m / lim)          # trễ càng nhiều càng bão hoà, không văng xa
        out.append(dict(p, tail=pts - g, pom=pom - g, drag_hair=tuple(offs["hair"]), drag_hem=tuple(offs["hem"])))
    return out


def foot_slide(ch, poses, stances):
    """Bàn chân trụ có đứng yên trên đất không: độ xê dịch lớn nhất của mắt cá (toạ độ thế giới) trong một lần trụ.
    stances: danh sách (trụ_gần, trụ_xa) theo khung. Trả về (xê dịch ngang lớn nhất, số lần trụ đã đo)."""
    worst, count = 0.0, 0
    for i, key in enumerate(("n", "f")):
        start = None
        for p, st in zip(poses, stances):
            x = ch.skeleton(p)["limbs"][key]["ankle"][0] + p["x"]
            if st[i]:
                if start is None:
                    start, count = x, count + 1
                worst = max(worst, abs(x - start))
            else:
                start = None
    return worst, count
