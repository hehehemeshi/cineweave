"""Động tác cho con vật bốn chân (cineweave.animation.character.pet). Mỗi động tác là hàm pha t trong [0, 1) -> tư thế, lặp vòng được.

Bốn chân: fn, hn = trước, sau bên này; ff, hf = trước, sau bên kia. Bước đi theo nhịp thật của chó mèo: chân sau rồi chân trước cùng bên,
hai bên lệch nhau nửa vòng; lúc chạm đất bàn chân lùi đều (đi tại chỗ), nên khi nền chạy cùng tốc độ thì chân không trượt.
"""
import math

from cineweave.animation.motion.puppet_actions import hop

STRIDE, STANCE = 17.0, 0.64                                                 # nửa bước dài; phần vòng mà một chân chạm đất
LAG = 0.18                                                                  # chân trước chạm đất sau chân sau cùng bên bao nhiêu vòng
LIFT = {"h": 11.0, "f": 8.0}                                               # nhấc cao: lúc hai chân đi ngang nhau vẫn thấy bàn chân bên kia ở dưới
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
    v = -2.0 * half * (1.0 - STANCE) / STANCE                               # rời đất và chạm đất với đúng tốc độ lùi của bàn chân đang trụ: không thì chân khựng ở hai mốc đó
    x = half * (2.0 * _ease(u) - 1.0) + v * u * (1.0 - u) * (1.0 - 2.0 * u)
    return x, lift * math.sin(math.pi * u) ** 1.5, _keys(u, [(0.0, 0.0), (0.32, 34.0), (0.55, 26.0), (0.86, -12.0), (1.0, 0.0)])     # cổ chân buông, mũi chúc xuống, tới lúc sắp đặt mới ngửa lên


def _keys(u, keys):
    """Đi êm qua các mốc [(u, giá trị)...]."""
    for (a, x), (b, y) in zip(keys, keys[1:]):
        if u <= b:
            return x + (y - x) * _ease(max(0.0, (u - a) / (b - a)))
    return keys[-1][1]


def stand(t):
    return dict(body=(0.0, 0.9 * _s(t, 2), 0.0), head=(2.4 * _s(t, 1, 0.05), 0.0, 1.2 * _s(t, 2, -0.08)), ears=(2.5 * _s(t, 1, -0.05), 2.5 * _s(t, 1, -0.05)),
                tail=(9.0 * _s(t, 4, 0.1), 5.0 * _s(t, 4, 0.0)), blink=_blink(t, 0.6, 0.03))


def walk(t):
    feet = {n: step(t + ph, lift=LIFT[n[0]]) for n, ph in (("hn", 0.0), ("fn", -LAG), ("hf", 0.5), ("ff", 0.5 - LAG))}
    for n in ("hf", "ff"):
        feet[n] = (feet[n][0] + BACK[n[0]], *feet[n][1:])
    return dict(feet=feet, body=(0.0, -1.3 * _s(t, 2, 0.12), 1.1 * _s(t, 2, 0.3)), head=(1.8 * _s(t, 1), 0.6 * _s(t, 2, 0.2), 1.3 * _s(t, 2, 0.0)),
                ears=(4.0 * _s(t, 2, 0.05), 4.0 * _s(t, 2, 0.05)), tail=(8.0 * _s(t, 1, 0.1), 6.0 * _s(t, 1, 0.0)))


def come_in(seconds, slow=1.1):
    """Đi vào rồi dừng: (tư thế ở giây s, còn cách chỗ dừng bao xa ở giây s). Nhịp bước tính theo quãng đường đã đi nên bàn chân không trượt cả lúc chậm dần;
    càng chậm càng nhấc chân thấp, dừng thì bốn chân đều ở trên đất."""
    pace = 2.0 * STRIDE / STANCE                                            # đơn vị tờ mẫu mỗi vòng bước (một giây)
    end = min((i / 100.0 for i in range(100)), key=lambda t: sum(abs(x) + 9.0 * up for x, up, _ in walk(t)["feet"].values()))

    def left(s):
        x = min(1.0, max(0.0, (s - (seconds - slow)) / slow))
        return pace * (max(0.0, seconds - slow - s) + slow * ((1.0 - x) - (0.5 - x ** 4 * (2.5 - 3.0 * x + x * x))))

    def gait(s):
        x = min(1.0, max(0.0, (s - (seconds - slow)) / slow))
        pose, up = walk(end - left(s) / pace), _ease(min(1.0, 2.5 * (1.0 - _ease(x))))
        return dict(pose, feet={n: (dx, h * up, tilt * up) for n, (dx, h, tilt) in pose["feet"].items()})
    return gait, left


def sit(t):
    tilt = 9.0 * _s(t)
    return dict(sit=1.0, body=(0.0, 0.7 * _s(t, 2), 0.0), head=(tilt, 0.0, 0.8 * _s(t, 2, -0.1)), ears=(-0.35 * 9.0 * _s(t, 1, -0.05), 0.35 * 9.0 * _s(t, 1, -0.05)),
                tail=(10.0 * _s(t, 3, 0.1), 8.0 * _s(t, 3)), blink=_blink(t, 0.5, 0.035))


HAPPY_S = 1.5
JUMP = hop(HAPPY_S, 34.0, 9.0, start=0.06, down=0.28, back=0.34)


def happy(t):
    """Nhún rồi nhảy cẫng: khuỵu bốn chân, bật lên, chân buông trong không khí, đáp êm, đứng lại một nhịp."""
    height, at = JUMP                                                       # thân đi một đường liền: khuỵu, bật, rơi, nhún; không khựng ở lúc rời đất
    s = (t % 1.0) * HAPPY_S
    h = height(s)
    dip, fly = max(-h, 0.0), max(h, 0.0)
    v = min(1.0, fly / 30.0)
    air = v * v * v * (10.0 - 15.0 * v + 6.0 * v * v)
    u = min(max((s - at["off"]) / (at["land"] - at["off"]), 0.0), 1.0)
    pitch = 0.018 * (height(s + 0.01) - height(s - 0.01)) / 0.02            # mũi ngẩng khi bay lên, chúc xuống khi rơi: theo đúng vận tốc nên êm
    push = _keys(u, [(0.0, 0.0), (0.24, 1.0), (0.52, 0.0), (1.0, 0.0)]) if air else 0.0                       # chân sau đạp duỗi về sau lúc bật lên
    tuck = _keys(u, [(0.0, 0.0), (0.24, 0.0), (0.52, 1.0), (0.80, 0.55), (1.0, 0.0)]) if air else 0.0         # rồi co lên dưới bụng ở chỗ cao nhất, thả xuống để đáp
    front, back = (10.0 * air, 4.0 * air, 10.0 * tuck - 16.0 * push), (-15.0 * push + 4.0 * tuck, 10.0 * tuck - 5.0 * push, 32.0 * push + 14.0 * tuck)
    feet = dict(fn=front, ff=front, hn=back, hf=back)
    return dict(offset=(0.0, -fly), body=(0.0, dip, pitch), feet=feet, head=(-2.0 * air * math.cos(math.pi * u), 0.0, 0.28 * dip), ears=(0.0, 0.0),
                tail=(11.0 * _s(t, 3), 5.0 * _s(t, 3, -0.1)))


ACTIONS = {
    "idle": ("Đứng", 4.0, stand),
    "walk": ("Đi", 1.0, walk),
    "sit": ("Ngồi nghiêng đầu", 3.0, sit),
    "happy": ("Nhảy cẫng", HAPPY_S, happy),
}
BLEND = {"": 0.6, "sit": 1.2}                                               # giây hoà giữa hai động tác; ngồi xuống, đứng lên thì hai chân sau còn phải bước nên lâu hơn
SHOW = ((0.0, "idle"), (1.8, "walk"), (4.8, "sit"), (7.8, "idle"), (8.8, "happy"), (10.3, "idle"))             # diễn liền mạch 12 giây
