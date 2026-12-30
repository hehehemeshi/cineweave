"""Động tác của người lớn (character.upper.Grown): thân, đầu, chân đi như puppet_actions, hai tay viết theo xương thật vai, khuỷu, cổ tay.

Mỗi động tác là một hàm nhận pha t trong [0, 1) và trả về một tư thế, lặp vòng được. Mọi góc đi bằng sóng hoặc bằng flow() nên không khựng ở mốc
nào; khuỷu đi trễ hơn vai, cổ tay trễ hơn khuỷu. Người lớn vẫy tay bằng cẳng tay dựng đứng, nhảy thấp hơn trẻ em.
"""
from cineweave.animation.character.upper import REST
from cineweave.animation.motion import puppet_actions as kids
from cineweave.animation.motion.puppet_actions import _s, flow

AKIMBO = dict(up=50.0, elbow=-92.0, hand=-14.0, palm="hip", front=True)
OUT = -0.012                                                                # tay phải đi lệch tay trái một chút cho đỡ như máy


def _hang(t, much=1.0):
    """Tay buông: nhích theo nhịp thở, cẳng tay và bàn tay theo sau."""
    return dict(REST, up=REST["up"] + 1.3 * much * _s(t, 1, -0.05), elbow=REST["elbow"] + 1.6 * much * _s(t, 1, -0.17), hand=REST["hand"] + 2.4 * much * _s(t, 1, -0.28))


def idle(t):
    return dict(kids.idle(t), arm_l=_hang(t), arm_r=_hang(t + OUT))


def wave(t):
    """Vẫy tay: khuỷu hạ thấp cạnh thân, bắp tay gần như đứng yên, cẳng tay dựng lên lắc ở khuỷu, bàn tay xoè đi trễ ở cổ tay. Bắp tay nằm ngang rồi bẻ vuông lên thì nhìn như ống nước."""
    return dict(arm_r=dict(up=52.0 + 2.0 * _s(t, 2, 0.06), elbow=104.0 + 13.0 * _s(t, 2), hand=12.0 * _s(t, 2, -0.13), palm="up"),
                arm_l=_hang(t, 0.8), head=(2.6 * _s(t, 1, -0.03), 0.0, 0.0), body=(0.0, 0.9 * _s(t, 2, 0.05), 0.7 * _s(t)))


WIDE, LOW = 36.0, 27.0                                                      # nhảy reo dùng bàn tay xoè suốt vòng: tay thấp nhất vẫn mở ra khỏi thân như đang mời, không buông sát đùi mà ngửa lòng bàn tay
UP = ((0.0, WIDE), (0.12, 33.0), (0.41, 121.0), (0.54, 114.0), (0.84, WIDE), (1.0, WIDE))
FORE = ((0.0, LOW), (0.12, 21.0), (0.42, 142.0), (0.53, 130.0), (0.80, LOW), (1.0, LOW))
RISE = ((0.0, 0.0), (0.16, -7.0), (0.40, 27.0), (0.65, -6.0), (0.82, 0.0), (1.0, 0.0))


def cheer(t):
    """Nhảy reo: khuỵu lấy đà, tay đưa qua ngang vai tới giơ cao thành chữ V, chạm đất thì hạ xuống."""
    def arm(t):
        up, fore, palm = flow(t, UP), flow(t - 0.02, FORE), flow(t - 0.045, FORE)
        return dict(up=up, elbow=fore - up, hand=0.55 * (palm - fore), palm="up")
    return dict(kids.leap(t, RISE), arm_l=arm(t), arm_r=arm(t + OUT))


def hips(t):
    """Chống hông: hai bàn tay đặt trên eo, vai thở, người lắc nhẹ, đầu nghiêng theo."""
    arm = dict(AKIMBO, up=AKIMBO["up"] + 1.0 * _s(t, 2, -0.1), elbow=AKIMBO["elbow"] - 1.6 * _s(t, 2, -0.1))
    return dict(kids.hips(t), body_art="body", arm_l=dict(arm), arm_r=dict(arm))


# nhảy reo của người lớn dài hơn: tay dài hơn hẳn tay trẻ em, quét cùng một góc trong cùng thời gian thì bàn tay đi nhanh quá, mắt thấy giật
ACTIONS = {n: (kids.ACTIONS[n][0], 2.4 if n == "cheer" else kids.ACTIONS[n][1], fn) for n, fn in (("idle", idle), ("wave", wave), ("cheer", cheer), ("hips", hips))}
