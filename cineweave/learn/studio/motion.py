"""Chuyển động cho diễn viên của cast.py: chu kỳ đi và chạy, phần mềm bám theo (đuôi khăn, quả bông), phép đo trượt chân.

Bước đi được sinh từ pha chứ không vẽ tay từng dáng: mỗi bàn chân có pha phi trong [0, 1); phần đầu của pha là chân
trụ (bàn chân đứng yên trên đất, tức lùi đều so với thân), phần còn lại là chân vung. Thân tiến với đúng tốc độ mà
bàn chân trụ lùi, nên chân không trượt. Số liệu lấy từ playbook `walk-cycle-contacts-to-loop` trong memory:
đi 12 khung mỗi bước, chân trụ khoảng 60% vòng, hông thấp nhất ở dáng "xuống" và cao nhất ở dáng "lên"; chạy 8 khung
mỗi bước, mỗi bước có ít nhất 2 khung không chân nào chạm đất, khuỷu gập khoảng 90 độ, tay vung trễ hơn chân.
"""
import math

import numpy as np

from char import rot

# T: số khung một vòng (hai bước). stance: phần của vòng mà một bàn chân ở trên đất. reach: quãng bàn chân trụ lùi so
# với thân. crouch + bob: hông hạ trung bình và biên độ nhấp nhô; low: pha của bước (0 = chạm đất) lúc hông thấp nhất.
GAITS = {
    "walk": dict(T=24, stance=0.60, reach=0.70, crouch=0.10, bob=0.04, low=0.25, lift=0.15, peak=0.50, lean=-3.0, sway=1.0,
                 arm=28.0, arm_mid=-92.0, elbow=(10.0, 38.0), shoulder=2.5, toe_strike=-16.0, toe_off=28.0),
    "run": dict(T=16, stance=0.32, reach=0.78, crouch=0.17, bob=0.07, low=0.32, lift=0.42, peak=0.38, lean=-11.0, sway=1.5,
                arm=46.0, arm_mid=-86.0, elbow=(60.0, 92.0), shoulder=4.0, toe_strike=-8.0, toe_off=42.0),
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


def foot(kind, phi):
    """(dời ngang, nhấc lên, chúc mũi chân, đang trụ?) của một bàn chân ở pha phi."""
    g = params(kind)
    s = g["stance"]
    phi %= 1.0
    if phi < s:                                   # chân trụ: gót chạm, bàn chân áp đất, rồi gót nhấc, mũi đạp
        u = phi / s
        dx = g["reach"] * (0.5 - u)
        if u < 0.18:
            toe = g["toe_strike"] * (1 - u / 0.18)
        elif u < 0.62:
            toe = 0.0
        else:
            toe = g["toe_off"] * _smooth((u - 0.62) / 0.38)
        return dx, sole_lift(toe), toe, True
    u = (phi - s) / (1 - s)                       # chân vung: nhấc, đưa ra trước, duỗi mũi chân lên đón đất
    e = 0.35 * u + 0.65 * (0.5 - 0.5 * math.cos(math.pi * u))
    dx = g["reach"] * (-0.5 + e)
    k = math.log(0.5) / math.log(g["peak"])       # đỉnh nhấc chân rơi vào u = peak
    lift = g["lift"] * math.sin(math.pi * u ** k) ** 0.9
    toe = g["toe_off"] * (1 - u / 0.4) if u < 0.4 else g["toe_strike"] * _smooth((u - 0.4) / 0.6)
    return dx, lift + sole_lift(toe) * (1 - _smooth(u * 4)) + sole_lift(g["toe_strike"]) * _smooth((u - 0.8) * 5), toe, False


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

    def arm(sign, lag0=1.5, lag1=3.5):            # cẳng tay trễ thêm 2 khung so với cánh tay
        a0 = g["arm_mid"] + sign * swing(lag0)
        t1 = sign * swing(lag1)
        bend = (g["elbow"][0] + (g["elbow"][1] - g["elbow"][0]) * (t1 / (g["arm"] + 1e-9) + 1) / 2) * (0.25 + 0.75 * amount)
        return (a0, g["arm_mid"] + t1 + bend)

    tilt = g["shoulder"] * amount * math.sin(two_pi * (phi - 2.0 / T))
    return dict(
        turn=1.0, knees=1,
        crouch=g["crouch"] * amount + g["bob"] * amount * math.cos(two_pi * (psi - g["low"])),
        lean=g["lean"] * amount + g["sway"] * amount * math.sin(two_pi * (psi - g["low"] - 0.1)),
        shoulder_tilt=tilt, head_tilt=-0.6 * tilt + 1.2 * amount * math.sin(two_pi * (psi - g["low"] - 0.2)),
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
                if u < 0.18:
                    toe = g["toe_strike"] * (1 - u / 0.18)
                elif u < 0.62:
                    toe = 0.0
                else:
                    toe = g["toe_off"] * _smooth((u - 0.62) / 0.38)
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
                e = 0.35 * u + 0.65 * (0.5 - 0.5 * math.cos(math.pi * u))
                ft["x"] = ft["lift_x"] + (target - ft["lift_x"]) * e
                k = math.log(0.5) / math.log(g["peak"])
                toe = (g["toe_off"] * (1 - u / 0.4) if u < 0.4 else g["toe_strike"] * _smooth((u - 0.4) / 0.6)) * sc
                lift = (g["lift"] * math.sin(math.pi * u ** k) ** 0.9 + sole_lift(g["toe_off"] * sc) * (1 - _smooth(u * 4))
                        + sole_lift(g["toe_strike"] * sc) * _smooth((u - 0.8) * 5)) * sc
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
        out.append(dict(p, tail=pts - g, pom=pom - g))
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
