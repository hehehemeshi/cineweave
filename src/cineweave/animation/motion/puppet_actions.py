"""Thư viện động tác cho con rối cắt hình (cineweave.animation.character.puppet).

Mỗi động tác là một hàm nhận pha t trong [0, 1) và trả về một tư thế; động tác nào cũng lặp vòng được (t = 0 nối với t = 1).
Tư thế chỉ dùng các tên chung cho mọi nhân vật cắt theo cùng quy ước: tay có "swing" từ 0 (buông) tới 1 (giơ), góc thêm ở
vai, khuỷu, cổ tay dương là đưa lên (người lớn có xương tay riêng, xem adult_actions.py); thân "body_hips" là thân vẽ sẵn dáng chống hông (khi đó arm_l = arm_r = None); "tail" là góc vẫy đuôi, nhân vật không có đuôi thì bỏ qua.
"""
import cmath
import math
from functools import lru_cache

FPS = 60                                                                    # mọi video và mọi phép kiểm chuyển động chạy ở nhịp này (người dùng: "nâng lên 60fps luôn nhé")


def _s(t, n=1.0, ph=0.0):
    return math.sin(2.0 * math.pi * (n * t + ph))


def _bump(t, a, b):
    """0 ngoài [a, b], lên 1 ở giữa rồi về 0 (nửa hình sin)."""
    return math.sin(math.pi * (t - a) / (b - a)) if a < t < b else 0.0


def _keys(t, keys):
    """Đi êm qua các mốc (thời điểm, giá trị): chậm lại ở mỗi mốc, nhanh ở giữa hai mốc."""
    for (t0, a), (t1, b) in zip(keys, keys[1:]):
        if t0 <= t <= t1:
            return a + (b - a) * 0.5 * (1.0 - math.cos(math.pi * (t - t0) / (t1 - t0)))
    return keys[-1][1]


@lru_cache(maxsize=None)
def _waves(keys, soft, n=720, top=40):
    """Đường đi qua các mốc, vuốt trơn rồi viết thành tổng các sóng: vị trí, vận tốc, gia tốc đều liền ở mọi thời điểm, kể cả chỗ nối vòng."""
    y = [_keys(i / n, keys) for i in range(n)]
    return [sum(v * cmath.exp(-2j * math.pi * h * i / n) for i, v in enumerate(y)) / n * math.exp(-2.0 * (math.pi * soft * h) ** 2) * (2 if h else 1) for h in range(top)]


def flow(t, keys, soft=0.035):
    """Đi qua (sát) các mốc (thời điểm, giá trị) của một vòng lặp mà không khựng lại ở mốc nào. soft: càng lớn càng mềm, tính theo phần của vòng."""
    return sum((c * cmath.exp(2j * math.pi * h * t)).real for h, c in enumerate(_waves(tuple(keys), soft)))


HANG = 0.08                                                                 # tay buông hơi rời thân: bàn tay không chạm váy, và mọi động tác dùng chung một hình ống tay


def idle(t):
    """Đứng thở: thân nhô lên hạ xuống thấy được, đầu đung đưa theo; tay buông nhích nhẹ theo nhịp thở."""
    b = _s(t)
    arm = dict(swing=HANG + 0.012 * _s(t, 1, -0.1))
    return dict(body=(0.0, 1.6 * b, 0.0), squash=(1.0 - 0.008 * b, 1.0 + 0.010 * b),
                head=(1.8 * _s(t, 1, 0.12), 0.0, 0.8 * _s(t, 1, -0.1)), arm_l=dict(arm), arm_r=dict(arm), tail=7.0 * _s(t, 1, 0.15))


def wave(t):
    """Vẫy tay: bắp tay gần như đứng yên, cẳng tay lắc ở khuỷu, bàn tay đi trễ ở cổ tay; hai nhịp vẫy mỗi vòng."""
    s = _s(t, 2)
    return dict(arm_r=dict(swing=1.0, rot=1.0 + 2.5 * s, bend=-3.0 + 12.0 * s, hand=9.0 * _s(t, 2, -0.12)),
                arm_l=dict(swing=HANG + 0.01 * _s(t)), head=(2.5 * _s(t), 0.0, 0.0), body=(0.0, 0.8 * _s(t, 2), 0.6 * _s(t)), tail=11.0 * _s(t, 2, 0.1))


def walk(t):
    """Giậm chân tại chỗ nhìn từ phía trước: người dồn sang chân trụ, chân kia co lên dưới váy, hai tay đánh ngược nhau.

    Chưa nằm trong bộ mặc định: hình chỉ có dáng nhìn thẳng nên không vẽ được đầu gối đưa ra trước, nhìn như lắc người.
    Muốn có bước đi thật cần thêm một hình nhân vật nhìn nghiêng.
    """
    s = _s(t)
    up_l, up_r = max(0.0, s) ** 0.8, max(0.0, -s) ** 0.8
    return dict(leg_l=dict(lift=15.0 * up_l, rot=-5.0 * up_l), leg_r=dict(lift=15.0 * up_r, rot=5.0 * up_r),
                body=(2.6 * s, 1.2 - 3.0 * abs(s), 1.6 * s), head=(-2.2 * s, 0.0, 0.8 * abs(s)),
                arm_l=dict(swing=0.12 + 0.08 * s), arm_r=dict(swing=0.12 - 0.08 * s))


# tay không về hẳn 0: cả vòng chỉ dùng một hình ống tay (Puppet.SLEEVE_SPLIT), không có khung nào đổi hình giữa lúc tay đi chậm
CHEER_ARMS = ((0.0, HANG), (0.15, 0.10), (0.43, 1.10), (0.57, 1.0), (0.84, HANG), (1.0, HANG))
CHEER_RISE = ((0.0, 0.0), (0.16, -8.5), (0.46, 36.0), (0.75, -7.5), (0.93, 0.0), (1.0, 0.0))        # độ cao của thân: âm = khuỵu gối, dương = rời đất


def leap(t, rise=CHEER_RISE):
    """Thân, đầu, chân của cú nhảy: thân đi một đường liền từ khuỵu lấy đà, bật lên, rơi xuống tới nhún chân. rise: các mốc độ cao."""
    h, top = flow(t, rise), max(v for _, v in rise)
    crouch, air = (flow(t, tuple((u, max(0.0, sign * v) / size) for u, v in rise)) for sign, size in ((-1.0, 8.5), (1.0, top)))
    v = min(1.0, max(0.0, h) / top)                                         # chân chỉ dang ra khi đã rời đất
    legs = v * v * v * (10.0 - 15.0 * v + 6.0 * v * v)
    return dict(offset=(0.0, -max(h, 0.0)), body=(0.0, max(-h, 0.0) - 2.0 * air, 0.0),
                squash=(1.0 + 0.02 * crouch - 0.015 * air, 1.0 - 0.025 * crouch + 0.02 * air),
                head=(0.0, 0.0, 0.22 * (flow(t - 0.035, rise) - flow(t, rise))),
                leg_l=dict(rot=-10.0 * legs, lift=6.0 * legs), leg_r=dict(rot=10.0 * legs, lift=6.0 * legs), tail=12.0 * _s(t, 2, 0.1))


def cheer(t):
    """Nhảy reo: khuỵu gối lấy đà (thân hạ xuống, váy che gối), bật lên đưa hai tay qua ngang vai tới giơ cao, chạm đất hạ tay.

    Tay đi liền một mạch từ buông tới giơ, bàn tay xoè suốt vòng (không đổi hình giữa chừng nên không to nhỏ); cẳng tay và bàn tay kéo trễ theo tốc độ của bắp tay,
    đầu đi trễ hơn thân một nhịp ngắn.
    """
    speed = (flow(t, CHEER_ARMS) - flow(t - 0.03, CHEER_ARMS)) / 0.03
    arm = dict(swing=flow(t, CHEER_ARMS), bend=-(0.75 + 0.25 * math.tanh(speed)) * speed, hand=-1.0 * speed, palm="up")
    return dict(leap(t), arm_l=dict(arm), arm_r=dict(arm))


def hips(t):
    """Chống hông: dùng thân vẽ sẵn, người lắc nhẹ, đầu nghiêng theo."""
    return dict(body_art="body_hips", arm_l=None, arm_r=None,
                body=(1.5 * _s(t), 1.2 * _s(t, 2), 2.4 * _s(t)), head=(4.5 * _s(t, 1, -0.1), 0.0, 0.6 * _s(t, 2, -0.1)), tail=9.0 * _s(t, 2, 0.1))


# tên: (nhãn, thời lượng một vòng tính bằng giây, hàm tư thế). Các vòng lặp ghép cạnh nhau khép kín sau 6 giây.
ACTIONS = {
    "idle": ("Đứng thở", 2.0, idle),
    "wave": ("Vẫy tay", 1.5, wave),
    "cheer": ("Nhảy reo", 1.5, cheer),
    "hips": ("Chống hông", 2.0, hips),
}
# động tác thử nghiệm: chỉ xuất khi gọi đích danh (--only walk)
EXTRA = {
    "walk": ("Bước tại chỗ", 0.75, walk),
}
