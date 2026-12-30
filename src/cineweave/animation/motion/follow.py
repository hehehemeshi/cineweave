"""Chuyển động theo sau: làm cho người và vật mềm ra, và nối các động tác thành một mạch liền.

    acts = limber(who, ACTIONS)                          mọi động tác của một nhân vật, đã mềm; dùng y như ACTIONS
    label, seconds, fn = perform(who, ACTIONS, plan, 12) diễn liền: plan = [(giây bắt đầu, tên động tác)...], chuyển tiếp êm giữa hai động tác

60 khung mỗi giây mà nhìn vẫn cứng là vì mọi thứ trên người dính liền nhau và đi cùng một lúc. Ở đây có ba việc, đều tính bằng con lắc lò xo:
    1. khớp sau đi trễ hơn khớp trước (LAG): vai kéo khuỷu, khuỷu kéo cổ tay, thân kéo đầu; dừng lại thì vượt quá một chút rồi về;
    2. phần mềm lay theo người: tóc bím, búi tóc, gấu váy, dây áo, tai, đuôi. Hồ sơ của nhân vật ghi phần nào mềm ("sway", xem Puppet.soft);
    3. lồng ngực nhún theo cú nhảy và cú đáp.
Mọi đường đi là hàm tuần hoàn của thời gian nên lọc bằng biến đổi Fourier: lặp vòng khép kín tuyệt đối, vị trí, vận tốc, gia tốc đều liền.
"""
import math

import numpy as np

RATE = 240                                                                  # mẫu mỗi giây khi tính con lắc
# khớp: (nhịp riêng Hz, độ tắt). Trễ = độ tắt / (pi * nhịp): vai 0,07 giây, khuỷu 0,09, bàn tay 0,11; độ tắt dưới 1 thì vượt quá một chút rồi mới về
LAG = {"up": (4.2, 0.9), "elbow": (2.8, 0.8), "swing": (4.2, 0.95), "rot": (4.0, 0.9), "bend": (2.8, 0.8), "hand": (1.9, 0.64), "head": (2.7, 0.75)}
CHEST = (3.2, 0.42, 0.45, 2.4)                                              # ngực: nhịp, độ tắt, mức, nhiều nhất mấy điểm
PET = {"ears": (3.0, 0.35, 0.9, 11.0), "tail": (1.9, 0.38, 0.8, 13.0)}          # tai và đuôi con vật: độ xoay cho mỗi điểm lệch


def smoother(t):
    """0 -> 1, vận tốc và gia tốc bằng 0 ở hai đầu."""
    t = min(1.0, max(0.0, t))
    return t * t * t * (10.0 + t * (6.0 * t - 15.0))


def mix(a, b, t):
    """Trộn hai tư thế: khoá nào thiếu thì coi như bằng 0 (co giãn thì bằng 1). Hai bàn tay khác hình thì xoay cổ tay rồi hoá dần, không bật."""
    if isinstance(a, dict) or isinstance(b, dict):
        a, b = a or {}, b or {}
        out = {k: mix(a.get(k, (1.0, 1.0) if k == "squash" else None), b.get(k, (1.0, 1.0) if k == "squash" else None), t) for k in {**a, **b}}
        q = smoother((t - 0.25) / 0.5)                                      # đổi bàn tay ở khúc giữa, lúc tay đi nhanh nhất
        if "swing" in a or "up" in a:                                       # bàn tay hoá dần từ hình này sang hình kia (hands.between)
            old, new = (v.get("palm") or ("up" if v.get("swing", 0.0) >= 0.5 else "down") for v in (a, b))
            if old != new:
                out.update(palm=new if q >= 1.0 else old, to=new, morph=q % 1.0)
            else:
                out["palm"] = old
        if "front" in a and "front" in b:                                   # tay buông không chạm thân, nên đưa ra trước thân sớm hay muộn cũng không thấy bật
            out["front"] = a["front"] or b["front"]
        if any(k in q for q in (a, b) for k in ("feet", "sit")):            # con vật: chân nào phải đổi chỗ thì nhấc lên bước, không trượt
            out.update(_tread(a, b, t))
        return out
    if isinstance(a, (tuple, list)) or isinstance(b, (tuple, list)):
        a, b = a or (0.0,) * len(b), b or (0.0,) * len(a)
        return tuple(mix(x, y, t) for x, y in zip(a, b))
    if isinstance(a, (str, bool)) or isinstance(b, (str, bool)):
        return a if t < 0.5 else b
    return (a or 0.0) * (1 - t) + (b or 0.0) * t


TURN = {"hn": 0.0, "ff": 0.0, "hf": 0.5, "fn": 0.5}                         # lúc đổi tư thế bước từng cặp chéo, mỗi cặp nửa thời gian: lúc nào cũng còn hai chân trụ
UP = 8.0                                                                    # nhấc cao nhất


def _tread(a, b, t):
    """Bốn bàn chân lúc hoà từ tư thế a sang b: từng chân một bước tới chỗ mới. plant: chân đó đã theo chỗ đứng lúc ngồi bao nhiêu phần."""
    out = dict(feet={}, plant={})
    old, new = 1.0 - smoother(t / 0.4), smoother((t - 0.4) / 0.6)           # chân còn nhấc dở của động tác cũ thì đặt xuống trước, động tác mới nhấc sau
    for n, late in TURN.items():
        (xa, ha, ra), (xb, hb, rb) = (q.get("feet", {}).get(n, (0.0, 0.0, 0.0)) for q in (a, b))
        pa, pb = (q.get("plant", {}).get(n, q.get("sit", 0.0)) for q in (a, b))
        late, step = (0.25 + 0.7 * late, 0.4) if pb < pa else (0.5 - late, 0.5) if pb > pa else (late, 0.5)
        #                                 đứng dậy: nhổm mông trước rồi mới lùi chân. Ngồi xuống: chân sau bên kia đi trước, nấp sau chân bên này trước khi mông hạ
        v = min(1.0, max(0.0, (t - late) / step))
        u = smoother((v - 0.12) / 0.76)                                     # nhấc lên rồi mới đi, hạ xuống thẳng: không quệt trên đất
        far = abs(xb - xa) + (45.0 * abs(pb - pa) if n[0] == "h" else 0.0)  # ngồi xuống thì hai chân sau bước lên, hai chân trước đứng yên
        hop = np.sin(np.pi * v) ** 2 * min(1.0, far / 16.0)
        out["feet"][n] = (xa + (xb - xa) * u, ha * old + hb * new + UP * hop, ra * old + rb * new + 16.0 * hop)
        out["plant"][n] = pa + (pb - pa) * u
    return out


def span(blend, plan, i):
    """Chỗ nối thứ i hoà trong bao lâu. blend: một số, hoặc {động tác: giây, "": giây cho mọi động tác khác}; nối hai động tác thì lấy số dài hơn."""
    if not isinstance(blend, dict):
        return blend
    return max(blend.get(plan[j][1], blend[""]) for j in (i - 1, i) if j >= 0)


def play(acts, plan, s, blend=0.55):
    """Tư thế ở giây s theo lịch [(giây bắt đầu, động tác, pha lúc bắt đầu = 0)...], hoà với động tác trước trong blend giây (xem span)."""
    j = max(i for i, (at, *_) in enumerate(plan) if s >= at)
    pose = lambda i: acts[plan[i][1]][2](((s - plan[i][0]) / acts[plan[i][1]][1] + sum(plan[i][2:])) % 1.0)

    def state(i):                                                           # động tác trước còn đang hoà dở thì hoà tiếp trên chính chỗ dở đó, không nhảy cóc
        t = (s - plan[i][0]) / span(blend, plan, i)
        return pose(i) if i == 0 or t >= 1.0 else mix(state(i - 1), pose(i), smoother(t))
    return state(j)


# ------------------------------------------------ con lắc, tính trên một vòng lặp
def _filter(x, seconds, gain):
    w = 2.0 * np.pi * np.fft.rfftfreq(len(x), seconds / len(x))
    return np.fft.irfft(np.fft.rfft(x, axis=0) * gain(w).reshape(-1, *[1] * (x.ndim - 1)), len(x), axis=0)


def lag(x, seconds, hz, damp):
    """Đi theo x như bị kéo bằng lò xo."""
    o = 2.0 * np.pi * hz
    return _filter(x, seconds, lambda w: o * o / (o * o - w * w + 2j * damp * o * w))


def trail(x, seconds, hz, damp, drag=3.0):
    """Ngọn lệch bao nhiêu so với gốc khi gốc đi theo x: quán tính cộng sức cản của không khí (drag, càng lớn càng bay)."""
    o = 2.0 * np.pi * hz
    return _filter(x, seconds, lambda w: (w * w - 1j * drag * w) / (o * o - w * w + 2j * damp * o * w))


def limit(x, most):
    return most * np.tanh(x / most)


# ------------------------------------------------ gắn vào tư thế
def _get(pose, path):
    for k in path:
        pose = pose.get(k) if isinstance(pose, dict) else pose
    return pose


class Limber:
    """Một động tác đã mềm: gọi như hàm tư thế, pha t trong [0, 1). Tính một lần cho cả vòng ở lần gọi đầu."""

    def __init__(self, who, seconds, fn, tail=0.0):
        self.who, self.seconds, self.fn, self.n = who, seconds, fn, round(seconds * RATE)
        self.tracks = None

    def _build(self):
        who, T = self.who, self.seconds
        raw = [self.fn(i / self.n) for i in range(self.n)]
        out = {}
        track = lambda path: np.array([_get(p, path) if _get(p, path) is not None else 0.0 for p in raw], float)
        if "pet" in who.meta:
            q = np.array([who.bones(p)["chin"] for p in raw], float)
            hz, damp, much, most = PET["ears"]
            r = limit(much * trail(q[:, 1], T, hz, damp), most)             # đầu rơi thì tai bay lên, đầu bật lên thì tai cụp xuống
            out[("ears",)] = track(("ears",)) + r[:, None] if any("ears" in p for p in raw) else np.stack([r, r], -1)
            b = np.array([who.bones(p)["spine"][0, :2] for p in raw], float)
            hz, damp, much, most = PET["tail"]
            r = limit(much * (trail(b[:, 1], T, hz, damp) - 0.6 * trail(b[:, 0], T, hz, damp)), most)
            out[("tail",)] = track(("tail",)) + np.stack([0.4 * r, r], -1)
        else:
            for side in ("arm_l", "arm_r"):
                if any(p.get(side, {}) is None for p in raw):
                    continue
                for key in LAG:
                    if any(key in (p.get(side) or {}) for p in raw):
                        out[(side, key)] = lag(track((side, key)), T, *LAG[key])
            out[("head",)] = np.column_stack([lag(track(("head",)) if any("head" in p for p in raw) else np.zeros((self.n, 3)), T, *LAG["head"])])
            y = np.array([p.get("offset", (0.0, 0.0))[1] + p.get("body", (0.0, 0.0, 0.0))[1] for p in raw])
            hz, damp, much, most = CHEST
            out[("breath",)] = track(("breath",)) - limit(much * trail(y, T, hz, damp, 0.0), most)
        out = {k: v for k, v in out.items() if np.ptp(v, axis=0).max() > 1e-9 or np.abs(v).max() > 1e-9}
        self.tracks = out
        soft = getattr(who, "soft", [])
        if soft:
            poses = [self._pose(i / self.n) for i in range(self.n)]
            sway = {q["name"]: self._sway(q, poses) for q in soft}
            self.sway = sway
        else:
            self.sway = {}

    def _sway(self, q, poses):
        """Đường đi của ngọn một phần mềm, trong hệ của phần nó mọc ra."""
        who, T = self.who, self.seconds
        ax = who.meta["axis_x"]
        at = q.get("at") or (ax, q["rows"][0])
        a = np.array([who.world(p, at, q["on"]) for p in poses])
        r = q.get("much", 1.0) * trail(a, T, q["hz"], q["damp"], q.get("drag", 3.0))
        if "tip" in q:                                                      # đầu nghiêng thì lọn tóc vẫn muốn buông thẳng xuống đất
            tilt = np.array([p.get("head", (0.0,))[0] * (q["on"] == "head") + p.get("body", (0.0, 0.0, 0.0))[2] for p in poses])
            r[:, 0] -= q.get("hang", 0.0) * (q["tip"][1] - at[1]) * np.sin(np.radians(lag(tilt, T, q["hz"], q["damp"])))
            r[:, 0] -= q.get("out", 0.0) * r[:, 1]                          # bốc lên thì bay ra ngoài, rơi xuống thì khép lại
        else:
            tilt = np.array([p.get("body", (0.0, 0.0, 0.0))[2] for p in poses])
            r[:, 0] -= q.get("hang", 0.0) * (q["rows"][1] - q["rows"][0]) * np.sin(np.radians(lag(tilt, T, q["hz"], q["damp"])))
        most = q.get("most", 9.0)
        size = np.linalg.norm(r, axis=1)[:, None]
        return r * np.where(size > 1e-6, limit(size, most) / np.maximum(size, 1e-6), 1.0)

    def _at(self, v, t):
        x = (t % 1.0) * self.n
        i = int(x)
        f, i = x - i, i % self.n
        return v[i] + (v[(i + 1) % self.n] - v[i]) * f if f > 1e-9 else v[i]

    def _pose(self, t):
        pose = dict(self.fn(t))
        for path, v in self.tracks.items():
            got = self._at(v, t)
            got = tuple(float(x) for x in got) if np.ndim(got) else float(got)
            if len(path) == 2:
                pose[path[0]] = dict(pose.get(path[0]) or {}, **{path[1]: got})
            else:
                pose[path[0]] = got
        return pose

    def __call__(self, t):
        if self.tracks is None:
            self._build()
        pose = self._pose(t)
        if self.sway:
            pose["sway"] = {n: tuple(float(x) for x in self._at(v, t)) for n, v in self.sway.items()}
        return pose


def limber(who, acts):
    return {n: (label, seconds, Limber(who, seconds, fn)) for n, (label, seconds, fn) in acts.items()}


def perform(who, acts, plan, seconds, label="Diễn liền mạch", loop=False, blend=0.55):
    """Một màn diễn: lịch động tác nối liền rồi mới cho mềm, nên không có chỗ nối nào khựng. acts: bảng động tác gốc (chưa limber).

    loop=False: đoạn diễn không cần khép vòng; phần đệm 1,5 giây quay về tư thế đầu được thêm vào để tính con lắc, người dùng không thấy (pha t vẫn chạy 0..1
    trên đúng `seconds` giây). loop=True: động tác cuối phải trùng động tác đầu, pha của nó được canh cho khép vòng."""
    if loop:
        at, name = plan[-1][:2]
        assert name == plan[0][1], "màn diễn lặp vòng phải kết thúc bằng động tác đầu"
        plan = (*plan[:-1], (at, name, (-(seconds - at) / acts[name][1]) % 1.0))
    pad = 0.0 if loop else 1.5
    whole = seconds + pad

    def raw(t):
        s = (t % 1.0) * whole
        pose = play(acts, plan, min(s, seconds), blend)
        return pose if s <= seconds - 1e-9 or loop else mix(play(acts, plan, s, blend), play(acts, plan, 0.0, blend), smoother((s - seconds) / pad))
    full = Limber(who, whole, raw)

    def at(t):
        return full(t * seconds / whole)
    at.joins = [(plan[i][0], span(blend, plan, i)) for i in range(1, len(plan))]                           # các chỗ nối (giây bắt đầu hoà, hoà trong bao lâu), để tờ soi phóng to đúng chỗ
    return label, seconds, at
