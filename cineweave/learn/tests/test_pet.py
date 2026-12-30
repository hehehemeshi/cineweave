"""Con vật bốn chân: bước đi không trượt, chân không dài ra, lặp vòng liền. Không cần Blender, không cần hình mẫu."""
import json
import sys
import unittest
from pathlib import Path

import numpy as np
from scipy import ndimage

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT.parents[1] / "src"))
from cineweave.animation.character import ink, pet                          # noqa: E402
from cineweave.animation.motion import pet_actions                          # noqa: E402

RECORDS = {r["id"]: r for r in (json.loads(f.read_text()) for f in sorted((ROOT / "memory/cast/puppet").glob("*.json"))) if "pet" in r}


class TestPet(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.pets = {n: pet.Pet(r) for n, r in RECORDS.items()}

    def test_planted_foot_goes_back_at_one_speed(self):
        n = 200
        x, lift, tilt = np.array([pet_actions.step(i / n) for i in range(n)]).T
        down = np.arange(n) / n < pet_actions.STANCE - 1e-9
        self.assertTrue((lift[down] == 0).all() and (tilt[down] == 0).all(), "bàn chân chạm đất phải phẳng")
        self.assertTrue((lift[~down][1:] > 0).all(), "đưa chân lên trước thì phải nhấc")
        v = np.diff(x[down])
        self.assertLess(np.ptp(v), 1e-9, "bàn chân chạm đất lùi lúc nhanh lúc chậm là trượt trên nền")
        self.assertLess(abs(pet_actions.step(0.0)[0] - pet_actions.step(1.0 - 1e-6)[0]), 0.01)

    def test_walk_always_has_two_feet_down_in_the_right_order(self):
        for i in range(48):
            feet = pet_actions.walk(i / 48)["feet"]
            self.assertGreaterEqual(sum(f[1] < 1e-9 for f in feet.values()), 2, i)
        touch = {}
        for k in ("hn", "fn", "hf", "ff"):                                 # lúc chạm đất: đang nằm trên đất và ở xa phía trước nhất
            down = {i: pet_actions.walk(i / 100)["feet"][k][0] for i in range(100) if pet_actions.walk(i / 100)["feet"][k][1] == 0}
            touch[k] = max(down, key=down.get)
        order = sorted(touch, key=lambda k: (touch[k] - touch["hn"]) % 100)
        self.assertEqual(order, ["hn", "fn", "hf", "ff"], "chó mèo đi: chân sau rồi chân trước cùng bên")

    def test_walk_keeps_the_far_legs_in_sight(self):
        """Hai chân cùng cặp đi ngang qua nhau thì che nhau một khung là thường; lâu hơn thì con vật trông như mất chân."""
        yy, xx = np.mgrid[330:425:0.5, 40:240:0.5]                          # hai điểm mỗi đơn vị, nên khoảng cách tới mép = bề rộng thật
        cover = lambda discs, grow: np.any([(xx - x) ** 2 + (yy - y) ** 2 < (r + grow) ** 2 for x, y, r in discs[::2]], axis=0)
        for name, p in self.pets.items():
            seen = {"hf": [], "ff": []}
            for i in range(24):
                b = p.bones(pet_actions.walk(i / 24))
                legs = {k: np.vstack(p.leg_discs(v)) for k, v in b["legs"].items()}
                front = cover(np.vstack([ink.chain(b["spine"][:, :2], b["spine"][:, 2])[::3], legs["hn"], legs["fn"]]), 1.6)
                for k in seen:
                    seen[k].append(ndimage.distance_transform_edt(cover(legs[k], -1.6) & ~front).max())
            for k, w in seen.items():
                self.assertLessEqual(sum(v < 3.6 for v in w), 1, f"{name} {k}: chân bên kia biến mất quá một khung trong 24")

    def test_legs_keep_their_length_and_reach_the_ground(self):
        """Chân được co giãn nhẹ cho mềm, quá 8% thì nhìn ra là chân dài ra."""
        for name, p in self.pets.items():
            for act, (_, _, fn) in pet_actions.ACTIONS.items():
                for i in range(12):
                    for key, leg in p.bones(fn(i / 12))["legs"].items():
                        limb, paw = p.leg_discs(leg)
                        l1, l2 = p.d[leg["kind"]]["bones"]
                        g = p.d[leg["kind"]].get("ankle", -2.0)
                        ankle = pet._turn(leg["foot"] + np.array([g, -18.0]), leg["foot"] + (9.0, 0.0), leg["tilt"])
                        self.assertLessEqual(np.hypot(*(ankle - leg["top"])), 1.08 * (l1 + l2), f"{name} {act} {i} {key}: chân bị kéo dài quá xương")
                        self.assertLess(np.hypot(*np.diff(np.vstack([limb, paw])[:, :2], axis=0).T).max(), 5.0, f"{name} {act} {i} {key}: chân đứt đoạn")

    def test_actions_loop(self):
        flat = lambda v: np.concatenate([flat(x) for x in (v.values() if isinstance(v, dict) else v)]) if isinstance(v, (dict, tuple, list)) else np.array([float(v)])
        for act, (_, _, fn) in pet_actions.ACTIONS.items():
            a, b = fn(0.0), fn(1.0 - 1e-6)
            self.assertEqual(set(a), set(b), act)
            self.assertLess(np.abs(flat(a) - flat(b)).max(), 0.05, act)

    def test_render_is_a_real_animal_on_the_shared_ground(self):
        for name, p in self.pets.items():
            self.assertFalse({"clothes", "body", "sleeve"} & set(p.d), "con vật không mặc đồ")
            for pose in ({}, {"sit": 1.0}):
                rows = np.where(np.asarray(p.render(pose, height=512))[..., 3].max(1) > 127)[0]
                self.assertLess(abs(rows[-1] - (pet.GROUND + p.margin)), 4, f"{name}: bàn chân phải chạm đúng mặt đất chung")
            eyes = [np.asarray(p.render({"blink": b}, height=512)) for b in (False, True)]
            self.assertGreater(np.abs(eyes[0].astype(int) - eyes[1]).sum(), 1000, f"{name}: chớp mắt phải thấy được")

    def test_pen_keeps_limb_width(self):
        d = ink.chain([[30, 20], [30, 60]], [10, 10])
        s = ink.Sheet((0, 0, 60, 80), 4, 30)
        a = s.blob(d, (200, 160, 100), line=3.0) or s.rgba()
        row = np.where(a[40 * 4, :, 3] > 127)[0]
        self.assertAlmostEqual((row[-1] - row[0] + 1) / 4, 23.0, delta=0.6)

    def test_sitting_down_steps_and_keeps_one_belly_line(self):
        """Critic: "a round lump hangs behind the front leg", "the paws slide flat along the ground". Đang ngồi xuống: chân nào đổi chỗ phải nhấc lên, bụng là một đường liền."""
        from cineweave.animation.motion import follow
        plan = ((0.0, "idle"), (1.0, "sit"), (4.0, "idle"))
        for cid, p in self.pets.items():
            last, lump = None, 0.0
            for i in range(300, 1600):
                b = p.bones(follow.play(pet_actions.ACTIONS, plan, i / 300.0, pet_actions.BLEND))
                feet = {n: (leg["foot"][0], leg["lift"]) for n, leg in b["legs"].items()}
                self.assertGreaterEqual(sum(h < 1.0 for _, h in feet.values()), 2, f"{cid} chỉ còn một chân trụ ở giây {i / 300:.2f}")
                for n, (x, h) in feet.items():
                    if last and min(h, last[n][1]) < 0.4:                                                      # sát đất thì không được đi ngang
                        self.assertLess(abs(x - last[n][0]), 0.35, f"{cid} {n} trượt ở giây {i / 300:.2f}")
                last = feet
                if i % 10 == 0:
                    whole = np.vstack([ink.chain(b["spine"][:, :2], b["spine"][:, 2]), p._sag(b)])
                    y, x = np.mgrid[280:420, 60:240]
                    body = np.zeros(x.shape, bool)
                    for u, v, r in whole[::4]:
                        body |= np.hypot(x - u, y - v) < r
                    near = ndimage.distance_transform_edt(~np.pad(body, 20)) <= 14.0                         # chỗ lõm hẹp hơn đĩa 14: khe giữa cục bụng và thân
                    dent = (ndimage.distance_transform_edt(near) > 14.0) & ~np.pad(body, 20)
                    lump = max(lump, float(dent.sum()))
            self.assertLess(lump, 30.0, f"{cid}: đường bụng bị khấc")


if __name__ == "__main__":
    unittest.main()
