"""Thư viện động tác cho con rối cắt hình (cineweave.animation.character.puppet).

Mỗi động tác là một hàm nhận pha t trong [0, 1) và trả về một tư thế; động tác nào cũng lặp vòng được (t = 0 nối với t = 1).
Tư thế chỉ dùng các tên chung cho mọi nhân vật cắt theo cùng quy ước: tay "down" (buông), tay "up" (giơ, bàn tay xoè),
thân "body_hips" (thân vẽ sẵn dáng chống hông). Góc dương = ngược chiều kim đồng hồ khi nhìn hình.
"""
import math


def _s(t, n=1.0, ph=0.0):
    return math.sin(2.0 * math.pi * (n * t + ph))


def _bump(t, a, b):
    """0 ngoài [a, b], lên 1 ở giữa rồi về 0 (nửa hình sin)."""
    return math.sin(math.pi * (t - a) / (b - a)) if a < t < b else 0.0


def idle(t):
    """Đứng thở: vai nhô nhẹ, đầu đung đưa rất ít."""
    b = _s(t)
    return dict(body=(0.0, 0.9 * b, 0.0), head=(1.2 * _s(t, 1, 0.1), 0.0, 0.5 * _s(t, 1, -0.08)),
                arm_l=dict(rot=-1.5 - 1.5 * b), arm_r=dict(rot=1.5 + 1.5 * b))


def wave(t):
    """Vẫy tay: hai nhịp vẫy mỗi vòng; khuỷu và cổ tay đi trễ hơn vai một chút nên bàn tay lắc mềm."""
    return dict(arm_r=dict(art="up", rot=3.0 + 8.0 * _s(t, 2), bend=10.0 * _s(t, 2, -0.08), hand=16.0 * _s(t, 2, -0.16)),
                arm_l=dict(rot=-2.0 + 2.0 * _s(t, 1, 0.2)),
                head=(2.5 * _s(t), 0.0, 0.0), body=(0.0, 0.8 * _s(t, 2), 0.6 * _s(t)))


def walk(t):
    """Bước tại chỗ nhìn từ phía trước: hai chân thay nhau nhấc, thân nhún và lắc nhẹ, hai tay đánh so le."""
    s = _s(t)
    up_l, up_r = max(0.0, s), max(0.0, -s)
    return dict(leg_l=dict(lift=11.0 * up_l, rot=-3.0 * up_l), leg_r=dict(lift=11.0 * up_r, rot=3.0 * up_r),
                body=(1.2 * s, 1.0 - 2.4 * abs(s), 1.2 * s), head=(-1.6 * s, 0.0, 0.6 * abs(s)),
                arm_l=dict(rot=-4.0 - 8.0 * up_l + 3.0 * up_r), arm_r=dict(rot=4.0 + 8.0 * up_r - 3.0 * up_l))


def cheer(t):
    """Nhảy reo: nhún lấy đà, bật lên giơ hai tay, chạm đất nhún lại."""
    crouch = _bump(t, 0.0, 0.28) + _bump(t, 0.70, 0.92)
    air = _bump(t, 0.28, 0.70)
    pose = dict(offset=(0.0, -30.0 * air), squash=(1.0 + 0.06 * crouch - 0.03 * air, 1.0 - 0.08 * crouch + 0.04 * air),
                head=(0.0, 0.0, 1.5 * crouch - 1.5 * air), leg_l=-8.0 * air, leg_r=8.0 * air)
    if 0.24 < t < 0.76:
        pose.update(arm_l=dict(art="up", rot=10.0 - 18.0 * air), arm_r=dict(art="up", rot=-10.0 + 18.0 * air))
    else:
        pose.update(arm_l=dict(rot=-6.0 - 10.0 * crouch), arm_r=dict(rot=6.0 + 10.0 * crouch))
    return pose


def hips(t):
    """Chống hông: dùng thân vẽ sẵn, người lắc nhẹ, đầu nghiêng theo."""
    return dict(body_art="body_hips", arm_l=dict(art=None), arm_r=dict(art=None),
                body=(0.0, 0.8 * _s(t, 2), 1.5 * _s(t)), head=(3.5 * _s(t, 1, -0.1), 0.0, 0.0))


# tên: (nhãn, thời lượng một vòng tính bằng giây, hàm tư thế)
ACTIONS = {
    "idle": ("Đứng thở", 2.0, idle),
    "wave": ("Vẫy tay", 1.6, wave),
    "walk": ("Bước tại chỗ", 0.8, walk),
    "cheer": ("Nhảy reo", 1.2, cheer),
    "hips": ("Chống hông", 2.0, hips),
}
