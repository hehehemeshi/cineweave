"""Nghiên cứu hình: thiết kế phẳng, nhân vật ghép từ bộ phận, vẽ bằng mã (SVG), không dùng model ảnh.

    python design/draw.py        -> design/out/*.svg   (rồi node design/shot.js để ra PNG)

Mỗi nhân vật là một hàm; mọi dáng chỉ là cùng các bộ phận đó với góc khớp khác nhau.
Góc: 0 = chỉ xuống, dương = lệch sang phải màn hình. Đơn vị nhân vật: chân ở (0,0), cao khoảng 100.
"""
import math, random, os

W, H = 1920, 1080
COL = dict(
    paper="#efe5cc", ink="#2b2622", skin="#e9c3a0", skin2="#d9a987", blush="#d98f7a",
    e_dress="#7f9460", e_dress2="#6a7f50", e_hair="#2a2422", belt="#8a5a3a", cupc="#c9a24a",
    g_tunic="#e4dcc6", g_tunic2="#cfc6ae", g_cloak="#4f7396", g_cloak2="#3f5f80", g_hair="#e2b64e",
    g_mail="#9aa0a0", g_hose="#7a5f44", g_boot="#4f3c2c", steel="#c8ccc8",
    w_gown="#9a6f4a", w_gown2="#83593a", w_ker="#f3ecdc", c_shirt="#f4ecd8", c_hair="#b98a4e",
    dog="#d9d6cc", dog2="#b9b6ac", collar="#b5483a",
)
SIL = {k: "#1b1512" for k in COL}
P = dict(COL)
FACE = True


def pt(x, y, a, l):
    r = math.radians(a)
    return x + l * math.sin(r), y + l * math.cos(r)


def seg(x, y, a, l, w, c):
    x2, y2 = pt(x, y, a, l)
    return f'<path d="M{x:.1f} {y:.1f}L{x2:.1f} {y2:.1f}" stroke="{c}" stroke-width="{w}" stroke-linecap="round" fill="none"/>', x2, y2


def arm(x, y, a1, a2, c1, c2, w=5.2, l1=16, l2=15, hand=None):
    s1, ex, ey = seg(x, y, a1, l1, w, c1)
    s2, hx, hy = seg(ex, ey, a2, l2, w * 0.82, c2)
    return s1 + s2 + f'<circle cx="{hx:.1f}" cy="{hy:.1f}" r="{w*0.56:.1f}" fill="{hand or P["skin"]}"/>', hx, hy


def face(cx, cy, d, mouth="closed", eyes="open", r=7.5, brow=0):
    if not FACE:
        return f'<circle cx="{cx + d*r*0.98:.1f}" cy="{cy+1:.1f}" r="1.5" fill="{P["skin"]}"/>'
    o = d * 1.7
    s = f'<circle cx="{cx + d*r*0.98:.1f}" cy="{cy+1:.1f}" r="1.5" fill="{P["skin"]}"/>'          # mũi
    s += f'<circle cx="{cx+o-d*3.6:.1f}" cy="{cy+2.6:.1f}" r="1.9" fill="{P["blush"]}" opacity=".45"/>'
    for ex in (-2.6, 2.6):
        x = cx + o + ex
        if eyes == "open":
            s += f'<ellipse cx="{x:.1f}" cy="{cy-0.4:.1f}" rx="0.95" ry="1.35" fill="{P["ink"]}"/>'
        else:
            s += f'<path d="M{x-1.3:.1f} {cy-0.2:.1f}q1.3 1.3 2.6 0" stroke="{P["ink"]}" stroke-width=".6" fill="none" stroke-linecap="round"/>'
        s += f'<path d="M{x-1.5:.1f} {cy-3.1-brow*ex*0.12:.1f}l3 {brow*ex*0.24:.1f}" stroke="{P["ink"]}" stroke-width=".55" stroke-linecap="round"/>'
    mx, my = cx + o, cy + 3.7
    if mouth == "closed":
        s += f'<path d="M{mx-1.5:.1f} {my:.1f}q1.5 .9 3 0" stroke="{P["ink"]}" stroke-width=".6" fill="none" stroke-linecap="round"/>'
    elif mouth == "smile":
        s += f'<path d="M{mx-2:.1f} {my-.3:.1f}q2 2.2 4 0" stroke="{P["ink"]}" stroke-width=".65" fill="none" stroke-linecap="round"/>'
    elif mouth == "half":
        s += f'<ellipse cx="{mx:.1f}" cy="{my+.2:.1f}" rx="1.3" ry=".8" fill="#6b2f2a"/>'
    else:
        s += f'<ellipse cx="{mx:.1f}" cy="{my+.5:.1f}" rx="1.5" ry="1.6" fill="#6b2f2a"/>'
    return s


def ermyn(x, y, s, d=1, pose="stand", la=(-8, -4), ra=(8, 4), lean=0, tilt=0, mouth="closed", eyes="open", cup=False, brow=0):
    Wy = dict(stand=-58, sit=-44, kneel=-37, bed=-58)[pose]
    o = f'<g transform="translate({x} {y}) scale({s})">'
    # váy
    if pose == "stand":
        o += f'<path d="M-6.5 {Wy}L6.5 {Wy}Q12 -30 17 -3Q0 2 -17 -3Q-12 -30 -6.5 {Wy}Z" fill="{P["e_dress"]}"/>'
        o += f'<path d="M3 {Wy}Q8 -30 9 -1Q14 -1 17 -3Q12 -30 6.5 {Wy}Z" fill="{P["e_dress2"]}"/>'
        o += f'<ellipse cx="-5" cy="-1" rx="4" ry="1.8" fill="{P["belt"]}"/><ellipse cx="5" cy="-1" rx="4" ry="1.8" fill="{P["belt"]}"/>'
    elif pose == "sit":
        o += f'<g transform="scale({d} 1)"><path d="M-7 {Wy}L7 {Wy}Q22 {Wy-1} 25 {Wy+9}L24 -3Q15 1 5 -3L5 {Wy+16}L-9 {Wy+16}Z" fill="{P["e_dress"]}"/>'
        o += f'<path d="M5 {Wy+16}L5 -3Q9 0 12 -1L11 {Wy+14}Z" fill="{P["e_dress2"]}"/>'
        o += f'<ellipse cx="13" cy="-1" rx="4.2" ry="1.8" fill="{P["skin"]}"/><ellipse cx="21" cy="-1" rx="4.2" ry="1.8" fill="{P["skin"]}"/></g>'
    elif pose == "kneel":
        o += f'<g transform="scale({d} 1)"><path d="M-7 {Wy}L7 {Wy}Q17 {Wy+6} 19 -2L-24 -2Q-27 -10 -9 {Wy+9}Z" fill="{P["e_dress"]}"/>'
        o += f'<path d="M-9 {Wy+9}Q-25 -10 -24 -2L-12 -2Q-14 -14 -6 {Wy+12}Z" fill="{P["e_dress2"]}"/></g>'
    o += f'<g transform="translate(0 {Wy+58}) rotate({lean} 0 -58)">'
    back, front = (la, -9), (ra, 9)
    if d < 0:
        back, front = front, back
    a, _, _ = arm(back[1], -75, back[0][0], back[0][1], P["e_dress2"], P["skin2"], hand=P["skin2"])
    o += a
    o += f'<path d="M-9 -78Q-10 -66 -6.5 -57L6.5 -57Q10 -66 9 -78Q0 -82 -9 -78Z" fill="{P["e_dress"]}"/>'
    o += f'<rect x="-7" y="-60.5" width="14" height="4" rx="1.5" fill="{P["belt"]}"/>'
    o += f'<path d="M-3.2 -79.5Q0 -74.5 3.2 -79.5L2.6 -84L-2.6 -84Z" fill="{P["skin"]}"/>'
    o += f'<g transform="rotate({tilt} 0 -82)">'
    o += f'<circle cx="{-d*1.2}" cy="-91" r="8.4" fill="{P["e_hair"]}"/>'
    bx = -d * 6.5                                                        # bím tóc
    o += f'<path d="M{bx} -88Q{bx-d*4} -78 {bx+d*1} -70Q{bx+d*3.5} -63 {bx+d*1.5} -57" stroke="{P["e_hair"]}" stroke-width="3.6" fill="none" stroke-linecap="round"/>'
    o += f'<circle cx="{bx+d*1.5}" cy="-56" r="1.5" fill="{P["collar"]}"/>'
    o += f'<circle cx="0" cy="-90" r="7.5" fill="{P["skin"]}"/>'
    o += f'<path transform="scale({d} 1)" d="M-7.7 -87Q-8.2 -98 0 -98Q8.2 -98 7.7 -91Q4 -95.5 1 -95Q-4.5 -94.5 -7.7 -87Z" fill="{P["e_hair"]}"/>'
    o += face(0, -90, d, mouth, eyes, brow=brow) + '</g>'
    a, hx, hy = arm(front[1], -75, front[0][0], front[0][1], P["e_dress"], P["skin"])
    o += a
    if cup:
        o += f'<g transform="translate({hx:.1f} {hy-2:.1f})"><path d="M-4 -4L4 -4Q4 2 0 2.6Q-4 2 -4 -4Z" fill="{P["cupc"]}"/><rect x="-1" y="2.2" width="2" height="2.6" fill="{P["cupc"]}"/><ellipse cx="0" cy="5" rx="2.8" ry=".9" fill="{P["cupc"]}"/><ellipse cx="0" cy="-4" rx="4" ry="1" fill="#f2dc8e"/></g>'
    return o + '</g></g>'


def gerwin(x, y, s, d=1, la=(-6, -3), ra=(6, 3), ll=(-4, -2), rl=(4, 2), lean=0, tilt=0, mouth="closed", eyes="open", knife=False, brow=0):
    o = f'<g transform="translate({x} {y}) scale({s})"><g transform="rotate({lean} 0 -4)">'
    hip = -50
    ends = [pt(*pt(hx, hip, a[0], 24), a[1], 24) for hx, a in ((-4.5, ll), (4.5, rl))]
    lift = -max(e[1] for e in ends) - 2                                   # chân thấp nhất chạm đất
    o += f'<g transform="translate(0 {lift:.1f})">'
    o += f'<path d="M-10 -92Q-19 -60 -17 -14L-12 -19L-8 -12L-3 -18L2 -12L7 -18L12 -12L17 -16Q19 -60 10 -92Z" fill="{P["g_cloak2"]}"/>'
    for hx, a in ((-4.5, ll), (4.5, rl)):
        s1, kx, ky = seg(hx, hip, a[0], 24, 6.4, P["g_hose"])
        s2, fx, fy = seg(kx, ky, a[1], 24, 5.6, P["g_boot"])
        o += s1 + s2 + f'<ellipse cx="{fx + d*2.5:.1f}" cy="{fy+1:.1f}" rx="5" ry="2.3" fill="{P["g_boot"]}"/>'
    back, front = (la, -10), (ra, 10)
    if d < 0:
        back, front = front, back
    a, _, _ = arm(back[1], -87, back[0][0], back[0][1], P["g_mail"], P["g_mail"], l1=17, l2=16, hand=P["skin2"])
    o += a
    o += f'<path d="M{-d*7} -62L{-d*17} -30" stroke="{P["g_boot"]}" stroke-width="3.2" stroke-linecap="round"/>'     # kiếm trong vỏ
    o += f'<path d="M{-d*5.5} -66L{-d*8.5} -58" stroke="{P["steel"]}" stroke-width="2.2" stroke-linecap="round"/>'
    o += f'<path d="M-10 -90Q-11 -64 -12.5 -43Q0 -40 12.5 -43Q11 -64 10 -90Q0 -94 -10 -90Z" fill="{P["g_tunic"]}"/>'
    o += f'<path d="M4 -90Q6 -64 6 -42Q10 -42 12.5 -43Q11 -64 10 -90Z" fill="{P["g_tunic2"]}"/>'
    o += f'<rect x="-11.5" y="-65" width="23" height="3.6" rx="1.4" fill="{P["belt"]}"/><rect x="-1.8" y="-65.6" width="3.6" height="4.8" rx=".8" fill="{P["cupc"]}"/>'
    o += f'<path d="M-12 -86Q0 -98 12 -86Q13 -80 5 -81Q0 -78 -5 -81Q-13 -80 -12 -86Z" fill="{P["g_cloak"]}"/>'
    o += f'<path d="M-3 -92L3 -92L2.6 -97L-2.6 -97Z" fill="{P["skin"]}"/>'
    o += f'<g transform="rotate({tilt} 0 -95)">'
    o += f'<path d="M-9 -103Q-11 -112 -4 -113Q-2 -116 2 -113Q8 -115 9 -108Q11 -104 8.5 -100L-8.5 -99Z" fill="{P["g_hair"]}"/>'
    o += f'<circle cx="0" cy="-103" r="7.5" fill="{P["skin"]}"/>'
    o += f'<path transform="scale({d} 1)" d="M-7.8 -100Q-8.4 -111.5 0 -111.5Q8.4 -111.5 7.8 -104Q5 -108 .5 -107.5Q-4 -107.5 -7.8 -100Z" fill="{P["g_hair"]}"/>'
    o += face(0, -103, d, mouth, eyes, brow=brow) + '</g>'
    a, hx, hy = arm(front[1], -87, front[0][0], front[0][1], P["g_mail"], P["g_mail"], l1=17, l2=16)
    o += f'<circle cx="{front[1]}" cy="-88" r="5" fill="{P["steel"]}"/>' + a
    if knife:
        o += f'<path d="M{hx:.1f} {hy:.1f}l{d*7} -5" stroke="{P["steel"]}" stroke-width="1.8" stroke-linecap="round"/>'
    return o + '</g></g></g>'


def child(s=1.0, d=1, mouth="closed", eyes="open", la=(-10, -5), ra=(10, 5), sitting=False):
    o = f'<g transform="scale({s})">'
    if not sitting:
        for hx in (-3, 3):
            o += f'<path d="M{hx} -18L{hx} -2" stroke="{P["skin"]}" stroke-width="3.6" stroke-linecap="round"/>'
    else:
        o += f'<path d="M0 -17L{d*11} -15L{d*12} -6" stroke="{P["skin"]}" stroke-width="3.6" stroke-linecap="round" fill="none"/>'
    o += f'<path d="M-6 -38Q-8 -25 -7.5 -15L7.5 -15Q8 -25 6 -38Q0 -41 -6 -38Z" fill="{P["c_shirt"]}"/>'
    for (a, hx) in ((la, -6), (ra, 6)):
        o += arm(hx, -36, a[0], a[1], P["c_shirt"], P["skin"], w=3.6, l1=9, l2=8)[0]
    o += f'<circle cx="0" cy="-47" r="7.3" fill="{P["skin"]}"/><path d="M-7.4 -47Q-8 -55.5 0 -55.5Q8 -55.5 7.4 -47Q{d*4} -52.5 0 -52Q{-d*4} -52 {-d*7.4} -45.5Z" fill="{P["c_hair"]}"/>'
    return o + face(0, -47, d, mouth, eyes, r=7.3) + '</g>'


def wife(x, y, s, d=1, pose="stand", lean=0, tilt=0, mouth="closed", eyes="open", baby=True, la=(-6, -3), ra=(6, 3), brow=0):
    Wy = dict(stand=-56, kneel=-36)[pose]
    o = f'<g transform="translate({x} {y}) scale({s})">'
    if pose == "stand":
        o += f'<path d="M-7 {Wy}L7 {Wy}Q13 -30 18 -3Q0 2 -18 -3Q-13 -30 -7 {Wy}Z" fill="{P["w_gown"]}"/><path d="M-7 {Wy}Q-13 -30 -18 -3Q-13 -1 -9 -1Q-8 -30 -3 {Wy}Z" fill="{P["w_gown2"]}"/>'
    else:
        o += f'<g transform="scale({d} 1)"><path d="M-7 {Wy}L7 {Wy}Q18 {Wy+6} 20 -2L-25 -2Q-28 -10 -9 {Wy+9}Z" fill="{P["w_gown"]}"/><path d="M-9 {Wy+9}Q-26 -10 -25 -2L-13 -2Q-15 -14 -6 {Wy+12}Z" fill="{P["w_gown2"]}"/></g>'
    o += f'<g transform="translate(0 {Wy+56}) rotate({lean} 0 -56)">'
    o += f'<path d="M-9.5 -76Q-10.5 -64 -7 -55L7 -55Q10.5 -64 9.5 -76Q0 -80 -9.5 -76Z" fill="{P["w_gown"]}"/>'
    o += f'<g transform="rotate({tilt} 0 -80)">'
    o += f'<path d="M-9 -90Q-9.5 -99 0 -99Q9.5 -99 9 -90Q10 -80 12 -74Q0 -70 -12 -74Q-10 -80 -9 -90Z" fill="{P["w_ker"]}"/>'
    o += f'<circle cx="0" cy="-88.5" r="7.2" fill="{P["skin"]}"/><path d="M-7.4 -89Q-7.5 -96.5 0 -96.5Q7.5 -96.5 7.4 -89Q0 -93.5 -7.4 -89Z" fill="{P["w_ker"]}"/>'
    o += face(0, -88.5, d, mouth, eyes, r=7.2, brow=brow) + '</g>'
    if baby:                                                              # đứa bé ốm, quấn khăn trong tay mẹ
        o += arm(-d * 9.5, -73, d * 10, d * 80, P["w_gown2"], P["skin2"], hand=P["skin2"])[0]
        o += f'<g transform="translate({d*6} -63) rotate({d*-20})"><ellipse cx="0" cy="0" rx="12" ry="6.2" fill="{P["c_shirt"]}"/><circle cx="{d*10}" cy="-3" r="5.2" fill="{P["skin"]}"/><path d="M{d*6} -6.5Q{d*10} -10.5 {d*14.5} -6" stroke="{P["c_hair"]}" stroke-width="2.6" fill="none" stroke-linecap="round"/></g>'
        o += arm(d * 9.5, -73, -d * 2, -d * 82, P["w_gown"], P["skin"], l2=13)[0]
    else:
        o += arm(-9.5, -73, la[0], la[1], P["w_gown2"], P["skin"])[0] + arm(9.5, -73, ra[0], ra[1], P["w_gown"], P["skin"])[0]
    return o + '</g></g>'


def fell(x, y, s, d=1, head=0, tail=0):
    o = f'<g transform="translate({x} {y}) scale({s*d} {s})">'
    o += f'<path d="M-16 -8Q-26 -10 -24 -22" stroke="{P["dog2"]}" stroke-width="3" fill="none" stroke-linecap="round" transform="rotate({tail} -16 -8)"/>'
    o += f'<path d="M-18 -1Q-22 -22 -6 -34Q6 -40 10 -30Q13 -16 9 -1Z" fill="{P["dog"]}"/>'
    o += f'<path d="M-18 -1Q-21 -14 -12 -20Q-4 -14 -6 -1Z" fill="{P["dog2"]}"/>'
    o += f'<path d="M5 -28L6 -2M10 -28L11 -2" stroke="{P["dog"]}" stroke-width="4.2" stroke-linecap="round"/><ellipse cx="8" cy="-1" rx="4" ry="1.8" fill="{P["dog"]}"/><ellipse cx="13" cy="-1" rx="4" ry="1.8" fill="{P["dog"]}"/>'
    o += f'<g transform="rotate({head} 6 -36)"><path d="M0 -36Q2 -48 12 -49Q20 -49 26 -44Q28 -41 25 -39L14 -37Q10 -31 3 -31Z" fill="{P["dog"]}"/>'
    o += f'<path d="M3 -47Q-2 -44 -1 -35Q4 -37 6 -45Z" fill="{P["dog2"]}"/><path d="M12 -38Q13 -34 16 -34" stroke="{P["dog2"]}" stroke-width="2" fill="none" stroke-linecap="round"/>'
    if FACE:
        o += f'<circle cx="13" cy="-44" r="1.1" fill="{P["ink"]}"/><circle cx="26" cy="-42.5" r="1.5" fill="{P["ink"]}"/>'
    o += f'</g><path d="M0 -33Q5 -29 10 -31" stroke="{P["collar"]}" stroke-width="2.4" fill="none" stroke-linecap="round"/>'
    return o + '</g>'


# ---------------------------------------------------------------- phông nền
DEFS = '''<defs>
<filter id="paper" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" baseFrequency=".8" numOctaves="3" seed="7"/><feColorMatrix values="0 0 0 0 .35  0 0 0 0 .28  0 0 0 0 .18  0 0 0 .22 0"/></filter>
<filter id="wash" x="0" y="0" width="100%%" height="100%%"><feTurbulence type="fractalNoise" baseFrequency=".006 .012" numOctaves="3" seed="3"/><feColorMatrix values="0 0 0 0 1  0 0 0 0 .97  0 0 0 0 .86  0 0 0 .32 -.12"/></filter>
<radialGradient id="vig" cx=".5" cy=".5" r=".75"><stop offset=".6" stop-color="#3a2a18" stop-opacity="0"/><stop offset="1" stop-color="#3a2a18" stop-opacity=".28"/></radialGradient>
%s</defs>'''
FINISH = f'<rect width="{W}" height="{H}" filter="url(#wash)"/><rect width="{W}" height="{H}" filter="url(#paper)"/><rect width="{W}" height="{H}" fill="url(#vig)"/>'


DARK = f'<rect width="{W}" height="{H}" filter="url(#paper)"/><rect width="{W}" height="{H}" fill="url(#vig)"/>'


def fir(x, y, h, c):
    w = h * 0.36
    return f'<path d="M{x} {y-h}L{x+w*.5} {y-h*.55}L{x+w*.3} {y-h*.55}L{x+w*.75} {y-h*.2}L{x+w*.45} {y-h*.2}L{x+w} {y}L{x-w} {y}L{x-w*.45} {y-h*.2}L{x-w*.75} {y-h*.2}L{x-w*.3} {y-h*.55}L{x-w*.5} {y-h*.55}Z" fill="{c}"/>'


def birch(x, y, h, c1, c2, trunk):
    o = f'<path d="M{x-5} {y}Q{x-2} {y-h*.5} {x} {y-h*.72}Q{x+3} {y-h*.5} {x+6} {y}Z" fill="{trunk}"/>'
    for dx, dy, r, c in ((0, .78, .26, c1), (-.2, .66, .2, c1), (.2, .64, .21, c2), (.05, .92, .17, c2), (-.12, .86, .15, c1)):
        o += f'<circle cx="{x+dx*h:.0f}" cy="{y-dy*h:.0f}" r="{r*h:.0f}" fill="{c}"/>'
    return o


def cottage(x, y, s, wall, wall2, turf, turf2, door, post, lit=None):
    """Nhà đá mái cỏ; (x, y) là chân tường giữa nhà."""
    R = random.Random(11)
    o = f'<g transform="translate({x} {y}) scale({s})">'
    o += f'<rect x="-150" y="-110" width="300" height="110" fill="{wall}"/>'
    for i in range(34):
        sx, sy = R.uniform(-146, 120), R.uniform(-106, -14)
        o += f'<rect x="{sx:.0f}" y="{sy:.0f}" width="{R.uniform(18,34):.0f}" height="{R.uniform(9,15):.0f}" rx="5" fill="{wall2}" opacity="{R.uniform(.35,.8):.2f}"/>'
    o += f'<path d="M-172 -104Q-120 -196 0 -206Q120 -196 172 -104Q0 -122 -172 -104Z" fill="{turf}"/>'
    o += f'<path d="M-172 -104Q-120 -150 0 -158Q120 -150 172 -104Q0 -122 -172 -104Z" fill="{turf2}"/>'
    for i in range(40):
        gx = R.uniform(-150, 150); gy = -200 + abs(gx) * 0.5 + R.uniform(0, 26)
        o += f'<path d="M{gx:.0f} {gy:.0f}l-3 -9M{gx:.0f} {gy:.0f}l3 -10" stroke="{turf2}" stroke-width="2" stroke-linecap="round"/>'
    o += f'<rect x="20" y="-90" width="56" height="90" fill="{door}"/><rect x="8" y="-96" width="13" height="96" fill="{post}"/><rect x="8" y="-100" width="80" height="9" fill="{post}"/>'
    o += f'<rect x="-104" y="-74" width="30" height="26" rx="3" fill="{lit or door}"/>'
    o += f'<rect x="96" y="-222" width="26" height="40" fill="{wall}"/>'
    return o + '</g>'


def tufts(n, y0, y1, c, seed, flowers=None):
    R = random.Random(seed); o = ""
    for i in range(n):
        x, y = R.uniform(0, W), R.uniform(y0, y1); k = 0.6 + (y - y0) / (y1 - y0) * 0.9
        o += f'<path d="M{x:.0f} {y:.0f}l{-5*k:.0f} {-13*k:.0f}M{x:.0f} {y:.0f}l0 {-17*k:.0f}M{x:.0f} {y:.0f}l{6*k:.0f} {-12*k:.0f}" stroke="{c}" stroke-width="{2.2*k:.1f}" stroke-linecap="round"/>'
        if flowers and i % 3 == 0:
            o += f'<circle cx="{x+14*k:.0f}" cy="{y-8*k:.0f}" r="{3.2*k:.1f}" fill="{flowers[i % len(flowers)]}"/>'
    return o


def yard(mood="day"):
    """Sân nhà Ermyn nhìn về phía đông: núi và tháp Greyhallow, rừng thẫm, nhà đá mái cỏ, giếng, ghế đá."""
    M = dict(
        day=dict(s0="#cfe0d6", s1="#f1e8cc", mt="#a9b9bd", mt2="#bcc9c8", wood="#3f5d57", wood2="#4f7064", hill="#9db37a", hill2="#b4c488", grd="#c5cf8f", grd2="#a9b877",
                 wall="#b9b3a3", wall2="#9b9585", turf="#86a062", turf2="#6f8a52", door="#4a3a2c", post="#d8c9a3", stone="#aaa69a", stone2="#8d897e", water="#42606a", trunk="#e8e2d2", leaf="#8fae6a", leaf2="#7a9a5a", sun=None, lit=None, fl=["#f3ecdc", "#e8c95a", "#d98f7a"]),
        dusk=dict(s0="#e58f5c", s1="#f6d893", mt="#7d5a6e", mt2="#96697a", wood="#3a2a3a", wood2="#4b3446", hill="#8f7a4e", hill2="#a98f56", grd="#b89a5c", grd2="#96783f",
                  wall="#a38a78", wall2="#866f60", turf="#7a7a48", turf2="#63633a", door="#33241f", post="#c9a982", stone="#9a8474", stone2="#7c685b", water="#5a4a52", trunk="#d9c4a8", leaf="#8c8648", leaf2="#766f3a", sun="#fbe7a6", lit="#f4b85a", fl=["#f3dcb0", "#e8b34a"]),
        sil=dict(s0="#e9884f", s1="#f8dc9a", mt="#b56a5a", mt2="#c98263", wood="#6a3a3c", wood2="#864a42", hill="#a5563f", hill2="#b9684a", grd="#cf8250", grd2="#b96c42",
                 wall="#1b1512", wall2="#241816", turf="#1b1512", turf2="#241816", door="#1b1512", post="#1b1512", stone="#1b1512", stone2="#241816", water="#f1b060", trunk="#1b1512", leaf="#241816", leaf2="#1b1512", sun="#fdf0bd", lit="#f8c460", fl=None),
    )[mood]
    R = random.Random(5)
    g = f'<linearGradient id="sky" x1="0" y1="0" x2="0" y2="1"><stop offset="0" stop-color="{M["s0"]}"/><stop offset="1" stop-color="{M["s1"]}"/></linearGradient>'
    o = DEFS % g + f'<rect width="{W}" height="{H}" fill="url(#sky)"/>'
    if M["sun"]:
        o += f'<circle cx="420" cy="430" r="78" fill="{M["sun"]}"/>'
    o += f'<path d="M900 560L1180 300L1290 390L1420 250L1700 480L1920 420L1920 600L900 600Z" fill="{M["mt"]}"/>'
    o += f'<path d="M1180 300L1290 390L1240 420L1160 360Z M1420 250L1700 480L1560 470L1400 330Z" fill="{M["mt2"]}"/>'
    o += f'<path d="M1404 252L1404 206L1412 206L1412 196L1420 196L1420 206L1428 206L1428 196L1436 196L1436 252Z" fill="{M["mt"]}"/>'      # tháp Greyhallow
    for i in range(64):
        x = 760 + i * 19 + R.uniform(-6, 6)
        o += fir(x, 610, R.uniform(70, 150), M["wood"] if i % 2 else M["wood2"])
    o += f'<path d="M0 560Q400 470 900 560Q1400 610 1920 560L1920 1080L0 1080Z" fill="{M["hill"]}"/>'
    o += f'<path d="M0 640Q500 580 1000 640Q1500 680 1920 630L1920 1080L0 1080Z" fill="{M["hill2"]}"/>'
    o += birch(150, 700, 330, M["leaf"], M["leaf2"], M["trunk"]) + birch(1790, 720, 280, M["leaf2"], M["leaf"], M["trunk"])
    o += cottage(520, 720, 1.35, M["wall"], M["wall2"], M["turf"], M["turf2"], M["door"], M["post"], M["lit"])
    o += f'<path d="M0 720Q600 690 1100 720Q1500 740 1920 705L1920 1080L0 1080Z" fill="{M["grd"]}"/>'
    o += f'<path d="M0 930Q700 880 1200 930Q1600 960 1920 920L1920 1080L0 1080Z" fill="{M["grd2"]}"/>'
    o += f'<path d="M560 735Q700 800 620 1080L760 1080Q800 820 640 735Z" fill="{M["hill2"]}" opacity=".7"/>'                       # lối mòn
    # giếng: vòng đá, nước thẫm
    o += f'<ellipse cx="960" cy="905" rx="118" ry="34" fill="{M["stone2"]}"/><ellipse cx="960" cy="897" rx="118" ry="34" fill="{M["stone"]}"/><ellipse cx="960" cy="897" rx="88" ry="22" fill="{M["water"]}"/>'
    for i in range(9):
        a = i / 9 * math.pi
        o += f'<ellipse cx="{960 + 103*math.cos(a):.0f}" cy="{903 + 27*math.sin(a):.0f}" rx="17" ry="9" fill="{M["stone2"]}" opacity=".6"/>'
    # ghế đá
    o += f'<path d="M1270 870L1470 870L1484 892L1256 892Z" fill="{M["stone"]}"/><rect x="1272" y="892" width="34" height="46" fill="{M["stone2"]}"/><rect x="1434" y="892" width="34" height="46" fill="{M["stone2"]}"/>'
    o += tufts(70, 740, 1060, M["grd2"] if mood != "sil" else "#1b1512", 9, M["fl"])
    return o


def room():
    """Trong nhà ban đêm: bếp lửa giữa nền đất, giường hộp, ghế kéo sợi, hốc tường."""
    R = random.Random(4)
    g = '<radialGradient id="fire" cx=".33" cy=".8" r=".7"><stop offset="0" stop-color="#f6b25a" stop-opacity=".85"/><stop offset=".45" stop-color="#c9683a" stop-opacity=".35"/><stop offset="1" stop-color="#2a1c1e" stop-opacity="0"/></radialGradient>'
    o = DEFS % g + f'<rect width="{W}" height="{H}" fill="#4b3f48"/>'
    for i in range(120):
        x, y = R.uniform(-20, W), R.uniform(120, 760)
        o += f'<rect x="{x:.0f}" y="{y:.0f}" width="{R.uniform(70,130):.0f}" height="{R.uniform(34,56):.0f}" rx="18" fill="#5d4f58" opacity="{R.uniform(.4,.9):.2f}"/>'
    o += f'<path d="M0 0L{W} 0L{W} 150L0 150Z" fill="#241a1c"/>'
    for x in (160, 620, 1080, 1540):
        o += f'<path d="M{x} 0L{x+70} 0L{x+150} 160L{x+80} 160Z" fill="#32262a"/>'
    o += f'<rect x="1500" y="330" width="130" height="110" rx="8" fill="#241a1c"/><path d="M1540 440L1546 392Q1565 376 1584 392L1590 440Z" fill="#c9a24a"/>'   # hốc tường, Chén
    o += f'<path d="M0 760Q960 720 {W} 760L{W} 1080L0 1080Z" fill="#5a4436"/><path d="M0 900Q960 860 {W} 900L{W} 1080L0 1080Z" fill="#4c392e"/>'
    # giường hộp
    o += f'<rect x="1040" y="640" width="640" height="190" fill="#6b4a34"/><rect x="1040" y="600" width="26" height="250" fill="#553a29"/><rect x="1654" y="520" width="26" height="330" fill="#553a29"/><rect x="1066" y="630" width="590" height="36" fill="#d9ccb0"/>'
    # ghế kéo sợi
    o += f'<ellipse cx="830" cy="800" rx="62" ry="15" fill="#7a573c"/><path d="M790 804L776 884M870 804L884 884M830 812L830 892" stroke="#5f422d" stroke-width="10" stroke-linecap="round"/><circle cx="834" cy="778" r="26" fill="#e6dcc4"/>'
    # bếp lửa
    o += f'<ellipse cx="640" cy="930" rx="170" ry="40" fill="#2e2224"/>'
    for i in range(11):
        a = i / 11 * 2 * math.pi
        o += f'<ellipse cx="{640+160*math.cos(a):.0f}" cy="{930+36*math.sin(a):.0f}" rx="30" ry="17" fill="#6c6064"/>'
    o += '<path d="M560 925L720 905M570 900L715 930" stroke="#3f2a20" stroke-width="20" stroke-linecap="round"/>'
    o += '<path d="M640 925Q570 860 620 800Q630 840 650 820Q640 760 690 730Q680 800 720 830Q750 880 640 925Z" fill="#e8743a"/><path d="M645 922Q600 880 632 840Q645 870 660 850Q668 810 690 800Q690 850 705 866Q715 900 645 922Z" fill="#f6c95a"/>'
    return o


def svg(name, body, w=W, h=H):
    open(os.path.join(os.path.dirname(os.path.abspath(__file__)), "out", name + ".svg"), "w").write(
        f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {w} {h}" width="{w}" height="{h}">{body}</svg>')


def guides():
    """Hình dẫn cho model ảnh: mỗi nhân vật một tấm 768x1152 trên nền giấy (dáng và màu lấy từ đây, nét do model vẽ)."""
    bg = f'<rect width="768" height="1152" fill="{P["paper"]}"/>'
    k = 9.0
    G = dict(
        ermyn_stand=ermyn(384, 1060, k, d=1),
        ermyn_sit_cup=f'<path d="M150 760L520 760L540 800L130 800Z" fill="#aaa69a"/><rect x="160" y="800" width="60" height="250" fill="#8d897e"/><rect x="450" y="800" width="60" height="250" fill="#8d897e"/>'
                      + ermyn(330, 1060, k, d=1, pose="sit", la=(-8, 20), ra=(55, 105), cup=True, tilt=-4),
        gerwin_stand=gerwin(384, 1090, k * 0.92, d=1),
        gerwin_carve=gerwin(330, 1090, k * 0.92, d=1, la=(-6, -3), ra=(115, 150), knife=True, tilt=-8),
        wife_stand=wife(384, 1060, k, d=1, baby=False, la=(-8, -4), ra=(8, 4)),
        fell_sit=fell(330, 900, 10.5, d=1),
    )
    for n, body in G.items():
        svg("guide_" + n, bg + body, 768, 1152)
    svg("guide_child_stand", bg + f'<g transform="translate(384 1000)">{child(15, d=1, la=(-10, -5), ra=(10, 5))}</g>', 768, 1152)
    svg("guide_bg_yard", yard("day") + FINISH)


def cast_shot5(k):
    o = wife(640, 985, k, d=1, pose="kneel", lean=8, tilt=-10, mouth="smile", baby=False, la=(40, 80), ra=(50, 95))
    o += f'<g transform="translate(870 985)">{child(k, d=1, mouth="smile", la=(-12, -6), ra=(70, 95))}</g>'
    o += ermyn(1400, 992, k, d=-1, pose="sit", la=(-50, -95), ra=(10, -25), lean=-8, tilt=6, eyes="closed", mouth="half", cup=True, brow=4)
    o += gerwin(1660, 1000, k, d=-1, la=(-10, -18), ra=(8, 2), tilt=-6, mouth="half", brow=4)
    return o + fell(1150, 1040, k * 0.95, d=1, head=-10)


def main():
    global P, FACE
    k = 4.3
    # 1. ban ngày, shot 5: đứa bé khoẻ lại, cơn sốt sang Ermyn
    svg("01_san-nha_ban-ngay", yard("day") + cast_shot5(k) + FINISH)
    # 2. hoàng hôn, shot 9: người mẹ dắt con đi, Ermyn ngồi nhìn về phía rừng
    o = yard("dusk") + wife(330, 900, 3.0, d=-1, baby=False, la=(-30, -40), ra=(10, 5), tilt=4)
    o += f'<g transform="translate(240 902)">{child(3.0, d=-1, la=(-10, -5), ra=(40, 120))}</g>'
    o += ermyn(1340, 992, k, d=1, pose="sit", la=(-8, 30), ra=(14, 50), lean=6, tilt=-10, mouth="closed", brow=3)
    o += gerwin(1090, 1010, k, d=1, la=(-6, -3), ra=(6, 3), tilt=-4) + fell(1580, 1012, k * 0.95, d=-1, head=-10)
    svg("02_san-nha_hoang-hon", o + f'<rect width="{W}" height="{H}" fill="#f2a468" opacity=".55" style="mix-blend-mode:multiply"/>' + FINISH)
    # 3. trong nhà, shot 10
    o = room()
    o += '<path d="M1500 560Q1640 540 1650 640L1500 650Z" fill="#e6dcc4"/>'
    o += ermyn(1470, 905, k, d=-1, pose="bed", la=(-30, -70), ra=(14, -40), lean=10, tilt=-4, mouth="open", brow=-5)
    o += '<path d="M1066 668Q1200 600 1330 640Q1420 610 1560 648L1656 668L1656 830L1066 830Z" fill="#9a9c92"/><path d="M1066 705Q1250 665 1656 710L1656 830L1066 830Z" fill="#84867d"/><rect x="1040" y="760" width="640" height="90" fill="#6b4a34"/>'
    o += gerwin(360, 1010, k * 1.1, d=1, la=(-4, -2), ra=(10, 30), tilt=-3, brow=2)
    o += f'<rect width="{W}" height="{H}" fill="url(#fire)" style="mix-blend-mode:soft-light"/><rect width="{W}" height="{H}" fill="url(#fire)" opacity=".35"/>'
    svg("03_trong-nha_dem", o + DARK)
    # 4. bảng nhân vật
    o = DEFS % "" + f'<rect width="{W}" height="{H}" fill="{P["paper"]}"/>'
    o += ermyn(150, 520, 4.0, d=1) + ermyn(390, 520, 4.0, d=1, la=(-10, -5), ra=(60, 110), cup=True, mouth="smile")
    o += ermyn(640, 520, 4.0, d=-1, pose="sit", la=(-50, -95), ra=(10, -20), lean=-6) + ermyn(900, 520, 4.0, d=-1, pose="kneel", la=(-70, -100), ra=(-30, -80), lean=-22, tilt=6)
    o += gerwin(1130, 520, 4.0, d=1) + gerwin(1370, 520, 4.0, d=1, ll=(-22, -6), rl=(24, 8), la=(20, 10), ra=(-22, -34))
    o += gerwin(1640, 520, 4.0, d=1, la=(-6, -3), ra=(120, 150), knife=True, tilt=-8)
    o += wife(150, 1040, 4.0, d=1) + wife(410, 1040, 4.0, d=1, pose="kneel", lean=10, tilt=-12, mouth="open", brow=4)
    o += f'<g transform="translate(610 1040)">{child(4.0, d=1, mouth="smile", la=(-14, -8), ra=(30, 110))}</g>'
    o += fell(800, 1040, 4.0, d=1) + fell(1010, 1040, 4.0, d=-1, head=-18)
    for i, (m, e) in enumerate((("closed", "open"), ("half", "open"), ("open", "open"), ("smile", "open"), ("closed", "closed"))):   # miệng và mắt
        x = 1260 + i * 130
        o += f'<g transform="translate({x} 1200) scale(4.6)"><circle cx="{-1.2}" cy="-91" r="8.4" fill="{P["e_hair"]}"/><circle cx="0" cy="-90" r="7.5" fill="{P["skin"]}"/><path d="M-7.6 -90A7.6 7.6 0 0 1 7.6 -90Q4 -95.5 1 -95Q-5 -94.5 -7.6 -88Z" fill="{P["e_hair"]}"/>{face(0, -90, 1, m, e)}</g>'
        o += f'<g transform="translate({x} 1390) scale(4.6)"><path d="M-9 -103Q-11 -112 -4 -113Q-2 -116 2 -113Q8 -115 9 -108Q11 -104 8.5 -100L-8.5 -99Z" fill="{P["g_hair"]}"/><circle cx="0" cy="-103" r="7.5" fill="{P["skin"]}"/><path d="M-7.8 -103Q-8 -111 0 -111.5Q8 -111 7.8 -103Q5 -108 .5 -107Q-4 -107.5 -7.8 -101Z" fill="{P["g_hair"]}"/>{face(0, -103, 1, m, e)}</g>'
    svg("04_bang-nhan-vat", o + f'<rect width="{W}" height="{H}" filter="url(#paper)"/>')
    # 5. cùng bộ phận, tô đen: kiểu bóng cắt giấy
    P, FACE = dict(SIL), False
    svg("05_bong-cat-giay", yard("sil") + cast_shot5(k) + DARK)
    P, FACE = dict(COL), True
    guides()


main()
