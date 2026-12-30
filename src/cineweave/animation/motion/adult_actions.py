"""Động tác của người lớn (character.upper.Grown): thân, đầu, chân đi như puppet_actions, hai tay viết theo xương thật vai, khuỷu, cổ tay.

Mỗi động tác là một hàm nhận pha t trong [0, 1) và trả về một tư thế, lặp vòng được. Mọi góc đi bằng sóng hoặc bằng flow() nên không khựng ở mốc
nào; motion/follow.py cho khuỷu đi trễ hơn vai, cổ tay trễ hơn khuỷu. Người lớn vẫy tay bằng cẳng tay dựng đứng, nhảy thấp hơn trẻ em.
"""
from cineweave.animation.character.upper import REST
from cineweave.animation.motion import puppet_actions as kids
from cineweave.animation.motion.puppet_actions import _s, flow

AKIMBO = dict(up=50.0, elbow=-92.0, hand=-14.0, palm="hip", front=True)
OUT = -0.012                                                                # tay phải đi lệch tay trái một chút cho đỡ như máy


def _hang(t, much=1.0, n=1):
    """Tay buông: nhích theo nhịp thở, cẳng tay và bàn tay theo sau. n: số nhịp mỗi vòng."""
    return dict(REST, up=REST["up"] + 1.3 * much * _s(t, n), elbow=REST["elbow"] + 1.6 * much * _s(t, n, -0.06), hand=REST["hand"] + 2.6 * much * _s(t, n, -0.12))


def idle(t):
    return dict(kids.idle(t), arm_l=_hang(t, n=2), arm_r=_hang(t + OUT, n=2))


def wave(t):
    """Vẫy tay: khuỷu hạ thấp cạnh thân, bắp tay gần như đứng yên, cẳng tay dựng lên lắc ở khuỷu, bàn tay xoè đi trễ ở cổ tay. Bắp tay nằm ngang rồi bẻ vuông lên thì nhìn như ống nước."""
    s = _s(t, 2)
    return dict(arm_r=dict(up=52.0 + 2.5 * s, elbow=104.0 + 14.0 * s, hand=11.0 * s, palm="up", front=False), arm_l=_hang(t, 0.8),
                head=(1.0 + 2.8 * _s(t, 1), 0.0, 0.0), body=(-0.8, 0.5 - 0.5 * _s(t, 2, 0.1), 0.4 + 0.6 * _s(t)), bend=-1.6 + 0.9 * _s(t, 2, -0.08), breath=0.7 * _s(t, 1))


WIDE, LOW = 36.0, 27.0                                                      # nhảy reo dùng bàn tay xoè suốt vòng: tay thấp nhất vẫn mở ra khỏi thân như đang mời, không buông sát đùi mà ngửa lòng bàn tay
CHEER_S = 3.0
JUMP = kids.hop(CHEER_S, 27.0, 7.0, start=0.16, down=0.46, back=0.50)
UP = tuple((v / CHEER_S, a) for v, a in ((0.0, WIDE), (0.16, WIDE), (0.36, 32.0), (1.10, 121.0), (1.30, 116.0), (2.10, WIDE), (CHEER_S, WIDE)))
FORE = tuple((v / CHEER_S, a) for v, a in ((0.0, LOW), (0.16, LOW), (0.36, 20.0), (1.12, 142.0), (1.32, 134.0), (2.08, LOW), (CHEER_S, LOW)))


def cheer(t):
    """Nhảy reo: khuỵu lấy đà, tay đưa qua ngang vai tới giơ cao thành chữ V, chạm đất nhún gối rồi tay mới hạ, đứng lại một nhịp."""
    def arm(t):
        up, fore, palm = flow(t, UP, 0.02), flow(t - 0.008, FORE, 0.02), flow(t - 0.02, FORE, 0.02)
        return dict(up=up, elbow=fore - up, hand=0.55 * (palm - fore), palm="up", front=False)
    return dict(kids.leap(t, CHEER_S, JUMP, spread=6.5), arm_l=arm(t), arm_r=arm(t + OUT / 2))


def hips(t):
    """Chống hông: hai bàn tay đặt trên eo, vai thở, người dồn từ chân này sang chân kia, đầu nghiêng theo."""
    arm = dict(AKIMBO, up=AKIMBO["up"] + 1.0 * _s(t, 2, -0.05), elbow=AKIMBO["elbow"] - 1.6 * _s(t, 2, -0.05))
    return dict(kids.hips(t), body_art="body", arm_l=dict(arm), arm_r=dict(arm))


# người lớn vẫy và nhảy chậm hơn trẻ em: tay dài hơn hẳn, quét cùng một góc trong cùng thời gian thì bàn tay đi nhanh quá, mắt thấy giật
ACTIONS = {n: (kids.ACTIONS[n][0], seconds, fn) for n, seconds, fn in (("idle", 4.0, idle), ("wave", 2.0, wave), ("cheer", CHEER_S, cheer), ("hips", 3.0, hips))}
BLEND = 0.85                                                                # giây hoà giữa hai động tác: tay dài hơn thì cần lâu hơn
SHOW = ((0.0, "idle"), (1.6, "wave"), (5.7, "idle"), (6.6, "cheer"), (9.2, "hips"), (11.1, "idle"))                    # diễn liền mạch 12 giây
