"""Động tác cho con vật bốn chân (cineweave.animation.character.pet). Mỗi động tác là hàm pha t trong [0, 1) -> tư thế, lặp vòng được.

Bốn chân: fn, hn = trước, sau bên này; ff, hf = trước, sau bên kia. Bước đi theo nhịp thật của chó mèo: chân sau rồi chân trước cùng bên,
hai bên lệch nhau nửa vòng; lúc chạm đất bàn chân lùi đều (đi tại chỗ), nên khi nền chạy cùng tốc độ thì chân không trượt.
"""
import math

STRIDE, STANCE = 17.0, 0.64                                                 # nửa bước dài; phần vòng mà một chân chạm đất
LAG = 0.18                                                                  # chân trước chạm đất sau chân sau cùng bên bao nhiêu vòng
LIFT = {"h": 11.0, "f": 11.0}                                               # nhấc cao: lúc hai chân đi ngang nhau vẫn thấy bàn chân bên kia ở dưới
BACK = {"h": -11.0, "f": -10.0}                                             # hai chân bên kia lùi lại so với lúc đứng; bốn số này chọn cùng nhau để
                                                                            # chân bên kia không khuất quá một khung trong 24 (bài kiểm test_pet)


def _s(t, n=1.0, ph=0.0):
    return math.sin(2.0 * math.pi * (n * t + ph))


def _ease(x):
    return x * x * (3.0 - 2.0 * x)


def _blink(t, at, width=0.05):
    return abs(t - at) < width / 2


def step(t, half=STRIDE, lift=9.0):
    """Đường đi của một bàn chân: (dời ngang, nhấc, nghiêng)."""
    t %= 1.0
    if t < STANCE:
        return half * (1.0 - 2.0 * t / STANCE), 0.0, 0.0
    u = (t - STANCE) / (1.0 - STANCE)
    return half * (2.0 * _ease(u) - 1.0), lift * math.sin(math.pi * u) ** 1.2, _keys(u, [(0.0, 0.0), (0.32, 34.0), (0.55, 26.0), (0.86, -12.0), (1.0, 0.0)])     # cổ chân buông, mũi chúc xuống, tới lúc sắp đặt mới ngửa lên


def _keys(u, keys):
    """Đi êm qua các mốc [(u, giá trị)...]."""
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if u <= b:
            return x + (y - x) * _ease(max(0.0, (u - a) / (b - a)))
    return keys[-1][1]


def stand(t):
    return dict(body=(0.0, 0.9 * _s(t), 0.0), head=(2.0 * _s(t, 1, 0.1), 0.0, 1.2 * _s(t, 1, -0.08)), ears=(2.5 * _s(t, 1, 0.3), 2.5 * _s(t, 1, 0.3)),
                tail=(9.0 * _s(t, 2, 0.1), 5.0 * _s(t, 2, 0.0)), blink=_blink(t, 0.6))


def walk(t):
    feet = {n: step(t + ph, lift=LIFT[n[0]]) for n, ph in (("hn", 0.0), ("fn", -LAG), ("hf", 0.5), ("ff", 0.5 - LAG))}
    for n in ("hf", "ff"):
        feet[n] = (feet[n][0] + BACK[n[0]], *feet[n][1:])
    return dict(feet=feet, body=(0.0, -1.3 * _s(t, 2, 0.12), 1.1 * _s(t, 2, 0.3)), head=(1.8 * _s(t, 1), 0.6 * _s(t, 2, 0.2), 1.3 * _s(t, 2, 0.0)),
                ears=(4.0 * _s(t, 2, 0.05), 4.0 * _s(t, 2, 0.05)), tail=(8.0 * _s(t, 1, 0.1), 6.0 * _s(t, 1, 0.0)))


def sit(t):
    tilt = 9.0 * _s(t)
    return dict(sit=1.0, body=(0.0, 0.7 * _s(t, 2), 0.0), head=(tilt, 0.0, 0.8 * _s(t, 2, -0.1)), ears=(-0.35 * tilt, 0.35 * tilt),
                tail=(10.0 * _s(t, 2, 0.1), 8.0 * _s(t, 2)), blink=_blink(t, 0.5))


def happy(t):
    """Nhún rồi nhảy cẫng: khuỵu bốn chân, bật lên, chân buông trong không khí, đáp êm."""
    if t < 0.24:                                                            # khuỵu lấy đà
        dip, air = math.sin(math.pi * t / 0.24) ** 2, 0.0
    elif t < 0.70:
        dip, air = 0.0, math.sin(math.pi * (t - 0.24) / 0.46)
    else:
        dip, air = 0.8 * math.sin(math.pi * (t - 0.70) / 0.30) ** 2, 0.0
    u = min(max((t - 0.24) / 0.46, 0.0), 1.0)
    pitch = 9.0 * math.sin(2.0 * math.pi * u) * math.sin(math.pi * u) if air else 0.0
    push = _keys(u, [(0.0, 0.0), (0.24, 1.0), (0.52, 0.0), (1.0, 0.0)]) if air else 0.0                       # chân sau đạp duỗi về sau lúc bật lên
    tuck = _keys(u, [(0.0, 0.0), (0.24, 0.0), (0.52, 1.0), (0.80, 0.55), (1.0, 0.0)]) if air else 0.0         # rồi co lên dưới bụng ở chỗ cao nhất, thả xuống để đáp
    front, back = (10.0 * air, 11.0 * air, 20.0 * tuck - 16.0 * push), (-15.0 * push + 4.0 * tuck, 10.0 * tuck - 5.0 * push, 32.0 * push + 14.0 * tuck)
    feet = dict(fn=front, ff=front, hn=back, hf=back)
    ear = air * (4.0 - 8.0 * math.cos(math.pi * u))                        # tai trễ hơn đầu: lên thì cụp vào một chút, xuống thì bay ra
    return dict(offset=(0.0, -34.0 * air), body=(0.0, 9.0 * dip, pitch), feet=feet, head=(-2.0 * air * math.cos(math.pi * u), 0.0, 2.5 * dip), ears=(ear, ear),
                tail=(11.0 * _s(t, 2), 5.0 * _s(t, 2, -0.1)))


ACTIONS = {
    "idle": ("Đứng", 2.0, stand),
    "walk": ("Đi", 1.0, walk),
    "sit": ("Ngồi nghiêng đầu", 2.0, sit),
    "happy": ("Nhảy cẫng", 0.9, happy),
}
