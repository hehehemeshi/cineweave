"""Thư viện động tác cho con rối cắt hình (cineweave.animation.character.puppet).

Mỗi động tác là một hàm nhận pha t trong [0, 1) và trả về một tư thế; động tác nào cũng lặp vòng được (t = 0 nối với t = 1).
Tư thế chỉ dùng các tên chung cho mọi nhân vật cắt theo cùng quy ước: tay có "swing" từ 0 (buông) tới 1 (giơ), góc thêm ở
vai, khuỷu, cổ tay dương là đưa lên (người lớn có xương tay riêng, xem adult_actions.py); "bend", "breath" là lưng uốn và ngực nâng; thân "body_hips" là thân vẽ sẵn dáng chống hông (khi đó arm_l = arm_r = None); "tail" là góc vẫy đuôi, nhân vật không có đuôi thì bỏ qua.

Các hàm ở đây là động tác gốc, viết gọn theo nhịp chính. Khớp đi trễ, tóc và váy lay, nối động tác là việc của motion/follow.py; puppet_build.character
trả về bản đã qua follow.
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
    """Đứng thở: hai nhịp thở mỗi vòng, ngực nâng lên chứ không phải cả người phồng ra; người dồn nhẹ từ chân này sang chân kia, vai và đầu theo sau."""
    b, w = _s(t, 2), _s(t)
    arm = dict(swing=HANG + 0.012 * _s(t, 2, -0.05))
    return dict(body=(1.7 * w, 0.25 * (1.0 - _s(t, 2, 0.25)), 0.5 * w), bend=-1.5 * _s(t, 1, -0.05), breath=0.9 * b,
                head=(2.4 * _s(t, 1, 0.02), 0.0, 0.0), arm_l=dict(arm), arm_r=dict(arm), tail=7.0 * _s(t, 2, 0.15))


def wave(t):
    """Vẫy tay: bắp tay gần như đứng yên, cẳng tay lắc ở khuỷu, bàn tay đi trễ ở cổ tay (motion.follow kéo trễ); hai nhịp vẫy mỗi vòng. Người ngả về phía tay kia, đầu nghiêng theo."""
    s = _s(t, 2)
    return dict(arm_r=dict(swing=1.0, rot=1.0 + 3.0 * s, bend=-3.0 + 13.0 * s, hand=11.0 * s),
                arm_l=dict(swing=HANG + 0.012 * _s(t, 1)), head=(1.5 + 2.6 * _s(t, 1), 0.0, 0.0), body=(-0.8, 0.5 - 0.5 * _s(t, 2, 0.1), 0.5 + 0.5 * _s(t, 1)),
                bend=-1.4 + 0.8 * _s(t, 2, -0.08), breath=0.6 * _s(t, 1), tail=11.0 * _s(t, 2, 0.1))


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


GRAVITY = 1150.0                                                            # điểm mỗi giây bình phương: ai cũng rơi như nhau, người nhảy thấp thì ở trên không ngắn hơn


@lru_cache(maxsize=None)
def hop(seconds, top, dip, start, down, back, n=960, soft=0.024):
    """Đường lên xuống của một cú nhảy trong một vòng `seconds` giây: đứng yên tới `start`, khuỵu `down` giây, bật lên tới độ cao `top` rồi rơi đúng như
    vật thật (thời gian ở trên không suy ra từ độ cao), nhún xuống khi chạm đất, đứng thẳng lại trong `back` giây rồi nghỉ tới hết vòng.

    Trả về (lấy h theo giây, các mốc): h dương là rời đất, âm là khuỵu gối."""
    fly = math.sqrt(8.0 * top / GRAVITY)
    push = 2.0 * dip / (GRAVITY * fly / 2.0)                                # đạp đất: từ đứng yên ở đáy tới đúng tốc độ rời đất
    ease = lambda u: 0.5 * (1.0 - math.cos(math.pi * min(1.0, max(0.0, u))))
    off = start + down + 0.05 + push
    land = off + fly
    low = land + push

    def at(s):
        if s < off - push:
            return -dip * ease((s - start) / down)
        if s < off:
            return -dip * (1.0 - ((s - off + push) / push) ** 2)
        if s < land:
            return top * (1.0 - (2.0 * (s - off) / fly - 1.0) ** 2)
        if s < low:
            return -dip * (1.0 - (1.0 - (s - land) / push) ** 2)
        return -dip * (1.0 - ease((s - low) / back))
    y = [at(i / n * seconds) for i in range(n)]
    waves = [sum(v * cmath.exp(-2j * math.pi * h * i / n) for i, v in enumerate(y)) / n * math.exp(-2.0 * (math.pi * soft / seconds * h) ** 2) * (2 if h else 1) for h in range(60)]
    return (lambda s: sum((c * cmath.exp(2j * math.pi * h * s / seconds)).real for h, c in enumerate(waves))), dict(bottom=off - push, off=off, apex=off + fly / 2, land=land, low=low, still=low + back)


def leap(t, seconds, jump, spread=10.0):
    """Thân, đầu, chân của cú nhảy. jump: kết quả của hop(). Chân chỉ dang ra khi đã rời đất; người dãn ra lúc đi nhanh, lùn lại lúc nhún."""
    height, marks = jump
    s = (t % 1.0) * seconds
    h, dt = height(s), 1.0 / 240.0
    top, dip = 36.0, 8.5
    speed = (height(s + dt) - height(s - dt)) / (2.0 * dt) / 290.0
    # chân mở dần tới đỉnh rồi khép dần suốt lúc rơi, theo thời gian ở trên không chứ không theo độ cao: gần đất là lúc rơi nhanh nhất, khép theo độ
    # cao thì chân sập lại trong một phần mười giây. sqrt(1 - h / đỉnh) là phần thời gian tính từ đỉnh; cos bình phương êm ở cả đỉnh lẫn hai đầu
    legs = math.cos(0.5 * math.pi * math.sqrt(1.0 - min(1.0, max(0.0, h) / height(marks["apex"])))) ** 2
    crouch = (3.0 * math.log1p(math.exp(-h / 3.0)) - 2.08) / (dip - 2.0)       # 0 lúc đứng, 1 ở đáy, đi qua mặt đất không gãy góc
    tall = 0.018 * speed * speed - 0.022 * crouch
    return dict(offset=(0.0, -max(h, 0.0)), body=(0.0, max(-h, 0.0) / (1.0 + tall), 0.0), squash=(1.0 - 0.7 * tall, 1.0 + tall), breath=1.2 * crouch * -1.0,
                head=(0.0, 0.0, 1.6 * crouch), leg_l=dict(rot=-spread * legs, lift=6.0 * legs), leg_r=dict(rot=spread * legs, lift=6.0 * legs), tail=12.0 * _s(t, 3, 0.1))


CHEER_S = 2.4
JUMP = hop(CHEER_S, 36.0, 8.5, start=0.12, down=0.36, back=0.42)
# tay không về hẳn 0: cả vòng chỉ dùng một hình ống tay (Puppet.SLEEVE_SPLIT), không có khung nào đổi hình giữa lúc tay đi chậm. Tay đánh lên cùng lúc chân đạp đất, tới đỉnh thì giữ,
# người chạm đất rồi tay mới hạ
CHEER_ARMS = tuple((v / CHEER_S, a) for v, a in ((0.0, HANG), (0.14, HANG), (0.36, 0.06), (0.82, 1.09), (1.06, 1.05), (1.60, HANG), (CHEER_S, HANG)))


def cheer(t):
    """Nhảy reo: khuỵu gối lấy đà, bật lên đưa hai tay qua ngang vai tới giơ cao, rơi xuống nhún gối rồi mới hạ tay, đứng lại một nhịp.

    Tay đi liền một mạch từ buông tới giơ, bàn tay xoè suốt vòng (không đổi hình giữa chừng nên không to nhỏ); cẳng tay và bàn tay kéo trễ theo tốc độ của bắp tay.
    """
    up = lambda t: flow(t, CHEER_ARMS, soft=0.016)
    speed = (up(t) - up(t - 0.02)) / 0.02
    arm = dict(swing=up(t), bend=-(0.75 + 0.25 * math.tanh(speed)) * speed, hand=-0.8 * speed, palm="up")
    return dict(leap(t, CHEER_S, JUMP), arm_l=dict(arm), arm_r=dict(arm))


def hips(t):
    """Chống hông: dùng thân vẽ sẵn, người dồn từ chân này sang chân kia, vai ngả ngược lại, đầu nghiêng theo sau."""
    return dict(body_art="body_hips", arm_l=None, arm_r=None, body=(1.9 * _s(t), 0.5 - 0.5 * _s(t, 2, 0.25), 1.7 * _s(t)), bend=-2.2 * _s(t, 1, -0.06), breath=0.7 * _s(t, 2, -0.1),
                head=(4.2 * _s(t, 1, -0.02), 0.0, 0.0), tail=9.0 * _s(t, 2, 0.1))


# tên: (nhãn, thời lượng một vòng tính bằng giây, hàm tư thế). Các vòng lặp ghép cạnh nhau khép kín sau 12 giây.
ACTIONS = {
    "idle": ("Đứng thở", 4.0, idle),
    "wave": ("Vẫy tay", 1.5, wave),
    "cheer": ("Nhảy reo", CHEER_S, cheer),
    "hips": ("Chống hông", 3.0, hips),
}
# diễn liền mạch 12 giây (motion.follow.perform); chống hông của trẻ em là một thân vẽ sẵn khác, không hoá dần được từ tay buông nên không có trong màn này
BLEND = 0.65                                                                # giây hoà giữa hai động tác
SHOW = ((0.0, "idle"), (1.6, "wave"), (4.7, "idle"), (6.2, "cheer"), (8.6, "cheer"), (11.0, "idle"))
# động tác thử nghiệm: chỉ xuất khi gọi đích danh (--only walk)
EXTRA = {
    "walk": ("Bước tại chỗ", 0.75, walk),
}
