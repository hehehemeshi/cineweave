"""Xuất hình KHUNG XƯƠNG (chuẩn OpenPose) từ bộ khung 3D, để model ảnh vẽ nhân vật đúng dáng.

    python pose_guides.py     ->  art/pose/<tên dáng>.png  (768x1152, nền đen) và <tên dáng>.json (toạ độ các khớp)

Mỗi dáng = tư thế các khớp (độ, như trong scenes/s1_1.py) + hướng quay người so với máy.
heading 0 = nhìn thẳng vào máy; âm = quay về bên trái khung hình.
"""
import json
import math
import sys
from pathlib import Path

import bpy
import cv2
import numpy as np
from bpy_extras.object_utils import world_to_camera_view
from mathutils import Vector

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
from cwb import stage  # noqa: E402

W, H = 768, 1152
KNEEL = dict(knee_L=(95, 0, 0), knee_R=(95, 0, 0))
POSES = {
    # tên: (heading, drop, tư thế, điểm với tay phải tính từ gốc nhân vật hoặc None)
    "walk_front_cup": (0, 0, dict(hip_L=(-22, 0, 0), knee_L=(10, 0, 0), hip_R=(16, 0, 0), knee_R=(22, 0, 0),
                                  shoulder_L=(-20, -8, 0), elbow_L=(-85, 0, 0), shoulder_R=(12, 6, 0),
                                  elbow_R=(-15, 0, 0)), None),
    "beckon_front": (0, 0, dict(hip_L=(14, 0, 0), knee_L=(20, 0, 0), hip_R=(-20, 0, 0), knee_R=(8, 0, 0),
                                shoulder_L=(-20, -8, 0), elbow_L=(-85, 0, 0), shoulder_R=(-20, 150, 0),
                                elbow_R=(-55, 0, 0)), None),
    "kneel_reach_left": (-62, 0.40, dict(spine=(22, 0, 0), neck=(18, 0, 0), shoulder_L=(-18, -6, 0),
                                         elbow_L=(-70, 0, 0), **KNEEL), (-0.10, -0.62, 0.72)),
    "stand_3q_left_relaxed": (-38, 0, dict(shoulder_L=(0, -7, 0), shoulder_R=(0, 7, 0), elbow_L=(-8, 0, 0),
                                           elbow_R=(-8, 0, 0), hip_L=(0, -4, 0), hip_R=(0, 4, 0)), None),
    "stand_3q_left_look": (-38, 0, dict(neck=(-6, 0, -40), shoulder_L=(0, -7, 0), shoulder_R=(0, 7, 0),
                                        elbow_L=(-8, 0, 0), elbow_R=(-8, 0, 0), hip_L=(0, -4, 0), hip_R=(0, 4, 0)),
                           None),
    "carry_walk_right": (62, 0, dict(spine=(6, 0, 0), neck=(14, 0, 0), hip_L=(-20, 0, 0), knee_L=(8, 0, 0),
                                     hip_R=(14, 0, 0), knee_R=(20, 0, 0), shoulder_L=(-32, -10, 0),
                                     shoulder_R=(-38, 10, 0), elbow_L=(-88, 0, 0), elbow_R=(-80, 0, 0)), None),
    # --- các shot 5-10 ---
    "sit_3q_left_cup": (-35, 0.42, dict(spine=(6, 0, 0), neck=(8, 0, 0), hip_L=(-85, 0, 0), hip_R=(-85, 0, 0),
                                        knee_L=(85, 0, 0), knee_R=(85, 0, 0), shoulder_R=(-35, 8, 0),
                                        elbow_R=(-70, 0, 0), shoulder_L=(-10, -10, 0), elbow_L=(-30, 0, 0)), None),
    "stand_3q_left_hold": (-30, 0, dict(shoulder_L=(-15, -8, 0), shoulder_R=(-20, 8, 0), elbow_L=(-95, 0, 0),
                                        elbow_R=(-95, 0, 0), hip_L=(0, -4, 0), hip_R=(0, 4, 0)), None),
    "carve_right": (60, 0, dict(spine=(5, 0, 0), neck=(6, 0, 0), shoulder_R=(-95, 6, 0), elbow_R=(-35, 0, 0),
                                shoulder_L=(-40, -6, 0), elbow_L=(-60, 0, 0), hip_L=(-10, 0, 0), hip_R=(8, 0, 0)), None),
    "carry_3q_left": (-30, 0, dict(spine=(-4, 0, 0), shoulder_L=(-30, -10, 0), shoulder_R=(-30, 10, 0),
                                   elbow_L=(-85, 0, 0), elbow_R=(-85, 0, 0), hip_L=(-14, 0, 0), knee_L=(10, 0, 0),
                                   hip_R=(10, 0, 0), knee_R=(14, 0, 0)), None),
}
NAMES = ["nose", "neck", "shoulder_R", "elbow_R", "hand_R", "shoulder_L", "elbow_L", "hand_L", "hip_R", "knee_R",
         "foot_R", "hip_L", "knee_L", "foot_L", "eye_R", "eye_L", "ear_R", "ear_L"]
PAIRS = [(1, 2), (1, 5), (2, 3), (3, 4), (5, 6), (6, 7), (1, 8), (8, 9), (9, 10), (1, 11), (11, 12), (12, 13),
         (1, 0), (0, 14), (14, 16), (0, 15), (15, 17)]
COL = [(255, 0, 0), (255, 85, 0), (255, 170, 0), (255, 255, 0), (170, 255, 0), (85, 255, 0), (0, 255, 0),
       (0, 255, 85), (0, 255, 170), (0, 255, 255), (0, 170, 255), (0, 85, 255), (0, 0, 255), (85, 0, 255),
       (170, 0, 255), (255, 0, 255), (255, 0, 170), (255, 0, 85)]


def keypoints(a):
    o = a.o
    head = o["head"].matrix_world

    def w(n):
        return o[n].matrix_world.translation

    ear = lambda s: head @ Vector((0.95 * s, 0.15, 0.0))
    # mắt đặt cao và sát nhau hơn mắt hoạt hình của bộ khung, cho giống tỉ lệ người thật
    eye = lambda s: head @ Vector((0.33 * s, -0.9, 0.18))
    nose = head @ Vector((0, -1.0, -0.1))
    return [nose, w("neck"), w("shoulder.R"), w("elbow.R"), w("hand.R"), w("shoulder.L"), w("elbow.L"), w("hand.L"),
            w("hip.R"), w("knee.R"), w("foot.R"), w("hip.L"), w("knee.L"), w("foot.L"), eye(-1), eye(1), ear(-1), ear(1)]


def draw(pts, hidden=()):
    im = np.zeros((H, W, 3), np.uint8)
    sw = 9
    for i, (a, b) in enumerate(PAIRS):
        if a in hidden or b in hidden:
            continue
        (x0, y0), (x1, y1) = pts[a], pts[b]
        ln = math.hypot(x1 - x0, y1 - y0)
        ang = math.degrees(math.atan2(y1 - y0, x1 - x0))
        poly = cv2.ellipse2Poly((int((x0 + x1) / 2), int((y0 + y1) / 2)), (int(ln / 2), sw), int(ang), 0, 360, 1)
        cv2.fillConvexPoly(im, poly, tuple(int(c * 0.6) for c in COL[i][::-1]))
    for i, (x, y) in enumerate(pts):
        if i not in hidden:
            cv2.circle(im, (int(x), int(y)), sw + 1, COL[i][::-1], -1)
    return im


def main(only=None):
    out = HERE / "art" / "pose"
    out.mkdir(parents=True, exist_ok=True)
    for name, (heading, drop, pose, reach) in POSES.items():
        if only and name not in only:
            continue
        sc = stage.new_scene(res=(W, H))
        a = stage.Actor(sc, "ermyn-1")
        # thu nhỏ đầu hoạt hình về tỉ lệ người thật (khoảng 7 đầu) để khung xương hợp với model ảnh
        a.o["head"].scale = [v * 0.78 for v in a.o["head"].scale]
        a.o["head"].location.z *= 0.86
        a.key(1, loc=(0, 0, 0), heading=heading, drop=drop, **pose)
        if reach:
            m = a.root.matrix_world
            bpy.context.view_layer.update()
            a.reach("R", a.root.matrix_world @ Vector(reach)).key(1)
        cam = bpy.data.objects.new("c", bpy.data.cameras.new("c"))
        cam.data.type, cam.data.ortho_scale = "ORTHO", 2.15
        cam.location, cam.rotation_euler = (0, -8, 0.93 - drop * 0.35), (math.radians(90), 0, 0)
        sc.collection.objects.link(cam)
        sc.camera = cam
        sc.frame_set(1)
        bpy.context.view_layer.update()
        pts = []
        for p in keypoints(a):
            v = world_to_camera_view(sc, cam, p)
            pts.append((v.x * W, (1 - v.y) * H))
        # tai ở phía khuất máy thì bỏ (chuẩn OpenPose)
        hidden = set()
        if heading < -25:
            hidden.add(17)
        if heading > 25:
            hidden.add(16)
        cv2.imwrite(str(out / f"{name}.png"), draw(pts, hidden))
        (out / f"{name}.json").write_text(json.dumps({"size": [W, H], "kp": {n: [round(x, 1), round(y, 1)] for n, (x, y)
                                                                             in zip(NAMES, pts)}}))
        print(name)


if __name__ == "__main__":
    main(sys.argv[1:])
