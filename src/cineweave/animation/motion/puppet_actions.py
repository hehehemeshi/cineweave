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
    """Đứng thở: thân nhô lên hạ xuống thấy được, đầu đung đưa theo; tay giữ nguyên dáng vẽ."""
    b = _s(t)
    return dict(body=(0.0, 1.6 * b, 0.0), squash=(1.0 - 0.008 * b, 1.0 + 0.010 * b),
                head=(1.8 * _s(t, 1, 0.12), 0.0, 0.8 * _s(t, 1, -0.1)))


def wave(t):
    """Vẫy tay: bắp tay gần như đứng yên, cẳng tay lắc ở khuỷu, bàn tay đi trễ ở cổ tay; hai nhịp vẫy mỗi vòng."""
    s = _s(t, 2)
    return dict(arm_r=dict(art="up", rot=5.0 + 3.0 * s, bend=-6.0 + 16.0 * s, hand=14.0 * _s(t, 2, -0.12)),
                head=(2.5 * _s(t), 0.0, 0.0), body=(0.0, 0.8 * _s(t, 2), 0.6 * _s(t)))


def walk(t):
    """Giậm chân tại chỗ nhìn từ phía trước: người dồn sang chân trụ, chân kia co lên dưới váy, hai tay đánh ngược nhau.

    Chưa nằm trong bộ mặc định: hình chỉ có dáng nhìn thẳng nên không vẽ được đầu gối đưa ra trước, nhìn như lắc người.
    Muốn có bước đi thật cần thêm một hình nhân vật nhìn nghiêng.
    """
    s = _s(t)
    up_l, up_r = max(0.0, s) ** 0.8, max(0.0, -s) ** 0.8
    return dict(leg_l=dict(lift=15.0 * up_l, rot=-5.0 * up_l), leg_r=dict(lift=15.0 * up_r, rot=5.0 * up_r),
                body=(2.6 * s, 1.2 - 3.0 * abs(s), 1.6 * s), head=(-2.2 * s, 0.0, 0.8 * abs(s)),
                arm_l=dict(rot=-4.0 - 8.0 * s), arm_r=dict(rot=4.0 - 8.0 * s))


def cheer(t):
    """Nhảy reo: khuỵu gối lấy đà (thân hạ xuống, váy che gối), bật lên giơ hai tay, co chân trên không, chạm đất khuỵu lại."""
    crouch = _bump(t, 0.0, 0.30) + 0.8 * _bump(t, 0.70, 0.94)
    air = _bump(t, 0.30, 0.70)
    pose = dict(offset=(0.0, -34.0 * air), body=(0.0, 7.0 * crouch - 2.0 * air, 0.0),
                squash=(1.0 + 0.02 * crouch - 0.015 * air, 1.0 - 0.025 * crouch + 0.02 * air),
                head=(0.0, 0.0, 1.5 * crouch - 1.0 * air),
                leg_l=dict(rot=-10.0 * air, lift=6.0 * air), leg_r=dict(rot=10.0 * air, lift=6.0 * air))
    if 0.26 < t < 0.74:
        pose.update(arm_l=dict(art="up", rot=-2.0 - 8.0 * air), arm_r=dict(art="up", rot=2.0 + 8.0 * air))    # tay giơ chỉ xoay lên thêm
    else:
        pose.update(arm_l=dict(rot=-8.0 - 12.0 * crouch), arm_r=dict(rot=8.0 + 12.0 * crouch))
    return pose


def hips(t):
    """Chống hông: dùng thân vẽ sẵn, người lắc nhẹ, đầu nghiêng theo."""
    return dict(body_art="body_hips", arm_l=dict(art=None), arm_r=dict(art=None),
                body=(1.5 * _s(t), 1.2 * _s(t, 2), 2.4 * _s(t)), head=(4.5 * _s(t, 1, -0.1), 0.0, 0.6 * _s(t, 2, -0.1)))


# tên: (nhãn, thời lượng một vòng tính bằng giây, hàm tư thế). Thời lượng chọn sao cho ở 24 hình/giây số khung là số chẵn
# đẹp (48, 36, 24): các vòng lặp ghép cạnh nhau khép kín sau 6 giây.
ACTIONS = {
    "idle": ("Đứng thở", 2.0, idle),
    "wave": ("Vẫy tay", 1.5, wave),
    "cheer": ("Nhảy reo", 1.0, cheer),
    "hips": ("Chống hông", 2.0, hips),
}
# động tác thử nghiệm: chỉ xuất khi gọi đích danh (--only walk)
EXTRA = {
    "walk": ("Bước tại chỗ", 0.75, walk),
}
