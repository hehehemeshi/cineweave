"""Cổng kiểm mỹ thuật, bút vẽ vector và cách dựng nhân vật mới từ nhân vật gốc. Không cần Blender, không cần hình mẫu."""
import importlib.util
import json
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
REPO = ROOT.parents[1]
sys.path[:0] = [str(REPO / "src"), str(Path(__file__).resolve().parent)]
STANDARD = json.loads((ROOT / "memory" / "art_standard.json").read_text())


def _tool(name):
    spec = importlib.util.spec_from_file_location(name, REPO / "tools" / "animation" / f"{name}.py")
    mod = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(mod)
    return mod


class TestGate(unittest.TestCase):
    def report(self, *defects, bad=()):
        return dict(fingerprint="a", defects=[dict(region="mat", severity=s, what=s) for s in defects],
                    regions={r: dict(saw="x", verdict="khong_dat" if r in bad else "dat") for r in STANDARD["regions"]})

    def why(self, checks=(), report=None, now="a", measured_at="a"):
        rows = [dict(id="thu", where="wave", value=2, limit=1, ok=ok, level=level) for ok, level in checks]
        return _tool("art_eval").decide(STANDARD, dict(fingerprint=measured_at, checks=rows), report, now)

    def test_opens_only_when_both_judges_agree(self):
        self.assertEqual(self.why([(True, "chan"), (False, "luu_y")], self.report("minor", "noticeable", "noticeable")), [])
        self.assertTrue(self.why([(False, "chan")], self.report()), "phép đo chặn hỏng thì cổng phải đóng")
        self.assertTrue(self.why([], None), "chưa có phiếu soi thì cổng phải đóng")
        self.assertTrue(self.why([], self.report("blocker")))
        self.assertTrue(self.why([], self.report("noticeable", "noticeable", "noticeable")))
        self.assertTrue(self.why([], self.report(bad=("co_vai",))))

    def test_any_change_closes_it_again(self):
        self.assertTrue(self.why([], self.report(), now="b", measured_at="b"), "phiếu cũ không được dùng cho bản mới")
        self.assertTrue(self.why([], self.report(), now="a", measured_at="cu"), "số đo cũ không được dùng cho bản mới")

    def test_standard_cases_and_cast_agree_on_names(self):
        self.assertEqual(set(STANDARD["judged"]), set(STANDARD["regions"]))
        kinds = {k for r in STANDARD["measured"] for k in r.get("by_kind", {})}
        for r in STANDARD["measured"]:
            self.assertIn(r["level"], ("chan", "luu_y"))
            self.assertTrue(r["why"], r["id"])
        for c in json.loads((ROOT / "memory" / "art_cases.json").read_text())["cases"]:
            self.assertIn(c["verdict"], ("dat", "chua_dat"), c["id"])
            self.assertLessEqual(set(c["aspect"]), set(STANDARD["regions"]), c["id"])
        for f in (ROOT / "memory" / "cast" / "puppet").glob("*.json"):
            self.assertIn(json.loads(f.read_text())["loai"], kinds, f.name)

    def test_unknown_kind_is_refused(self):
        from cineweave.animation.character import art_checks
        with self.assertRaises(ValueError):
            art_checks.judge(dict(actions={}, still={}), STANDARD, "puppet_character")


class TestInk(unittest.TestCase):
    def test_line_weight_stays_when_the_head_shrinks(self):
        import numpy as np
        from cineweave.animation.character import ink
        for zoom in (1.0, 0.85):
            s = ink.Sheet((0, 0, 200, 200), 4, 100.0, zoom, (100.0, 180.0))
            s.draw([dict(op="ellipse", c=[100, 100], r=[60, 60], fill=[250, 210, 170])], {})
            a = s.rgba()
            row = a[round((180 - 80 * zoom) * 4)]
            solid = np.nonzero(row[:, 3] > 127)[0]
            self.assertAlmostEqual((solid[-1] - solid[0] + 1) / 4, 120 * zoom + ink.LINE, delta=1.0)
            dark = (row[:, 3] > 127) & (row[:, :3].sum(-1) < 300)
            self.assertAlmostEqual(dark[:400].sum() / 4, ink.LINE, delta=0.5, msg="nét không được mỏng đi theo đầu")


class TestDerive(unittest.TestCase):
    INK, BLUE, WHITE = (57, 30, 24), (126, 178, 212), (250, 250, 250)

    def test_recolour_keeps_ink_shade_and_white(self):
        import numpy as np
        from cineweave.animation.character import derive
        shade = tuple(v * 0.75 for v in self.BLUE)
        a = np.zeros((40, 160, 4), np.uint8)
        for i, c in enumerate((self.INK, self.BLUE, shade, self.WHITE)):
            a[:, i * 40:(i + 1) * 40] = [round(v) for v in c] + [255]
        out = derive.recolour(a, self.BLUE, (244, 196, 80))[20, [20, 60, 100, 140], :3].astype(int)
        for got, want, name in zip(out, (self.INK, (244, 196, 80), (183, 147, 60), self.WHITE), ("mực", "vải", "bóng", "dây trắng")):
            self.assertLess(np.abs(got - np.array(want)).max(), 8, f"{name}: {got}")

    HEAD = dict(head=[dict(op="ellipse", c=[70, 40], r=[28, 28], fill=[252, 212, 178])], head_back=[dict(op="ellipse", c=[70, 14], r=[12, 8], fill=[90, 60, 40])])

    def test_friend_keeps_the_body_and_rig_of_the_base_child(self):
        import numpy as np
        from cineweave.animation.character import derive, puppet
        from cineweave.animation.motion.puppet_actions import ACTIONS
        import test_learn
        toy = test_learn.TestPuppet()
        base = puppet.build(toy.spec(), dict(d=toy.drawing("down"), u=toy.drawing("up")))
        rec = dict(id="ban", loai="tre_em", derive=dict(self.HEAD, body="thu", recolour=[{"from": list(toy.PINK), "to": [84, 118, 168], "parts": ["body*", "sleeve*"]}]))
        pack = derive.derive(rec, lambda cid: base)
        self.assertEqual(pack["meta"]["order"][0], "head_back", "búi tóc sau đầu nằm sau cùng")
        mid = pack["parts"]["body"][int((112 + 30) * 4), int((70 + 30) * 4), :3].astype(int)
        self.assertLess(np.abs(mid - [84, 118, 168]).max(), 12)
        p = puppet.Puppet(pack)
        frames = [np.asarray(p.render(ACTIONS[n][2](t))) for n, t in (("idle", 0.0), ("wave", 0.3))]
        self.assertTrue(all((f[..., 3] > 127).sum() > 20000 for f in frames))
        self.assertFalse(np.array_equal(*frames))

    def test_adult_is_drawn_by_the_pen_and_borrows_nothing(self):
        """Tay trẻ em kéo dài ra thì "bị tật", ống quần kéo dài ra thì vải bị sọc: người lớn không được lấy mảnh nào của trẻ em."""
        import numpy as np
        from cineweave.animation.character import derive, ink
        for f in sorted((ROOT / "memory" / "cast" / "puppet").glob("*.json")):
            rec = json.loads(f.read_text())
            if "upper" not in rec.get("derive", {}):
                continue
            pack = derive.derive(rec, lambda cid: self.fail(f"{f.name} mượn hình của {cid}"))
            m, k = pack["meta"]["margin"], pack["meta"]["scale"]
            mirrored = pack["parts"]["leg_r"][:, ::-1]
            self.assertEqual(int((np.abs(mirrored.astype(int) - pack["parts"]["leg_l"]).max(-1) * (mirrored[..., 3] > 0) > 8).sum()), 0, "hai chân phải là hình lật gương của nhau")
            leg = pack["parts"]["leg_l"]
            low = np.where((leg[..., 3] > 127).any(1))[0][-1] / k - m
            self.assertAlmostEqual(low, pack["meta"]["ground_y"], delta=1.5, msg=f"{f.name}: giày phải chạm đúng mặt đất")
            thick = []
            for up in range(50, 130, 8):                                    # nhiều độ cao, vì một hàng có thể trúng nếp gấp vải nối vào viền
                row = leg[int((pack["meta"]["ground_y"] - up + m) * k)]
                run = np.flatnonzero((row[:, 3] > 127) & (row[:, :3].astype(int).sum(-1) < 150))
                thick.append(int((run < run[0] + 30).sum()) / k)
            self.assertAlmostEqual(float(np.median(thick)), ink.LIMB, delta=0.3, msg=f"{f.name}: nét chân phải dày như nét tay {thick}")


class TestGrown(unittest.TestCase):
    """Thân trên của người lớn: vai, hai đốt tay, bàn tay thật ở mọi động tác. Dùng số đo của bố và mẹ, không cần hình mẫu."""

    @classmethod
    def setUpClass(cls):
        cls.people = {}
        for f in sorted((ROOT / "memory" / "cast" / "puppet").glob("*.json")):
            rec = json.loads(f.read_text())
            if "upper" in rec.get("derive", {}):
                cls.people[f.stem] = cls.build(rec)
        assert cls.people

    @staticmethod
    def build(rec):
        """Người lớn dựng từ hồ sơ, đầu thay bằng một ô chữ nhật cho nhanh (cằm vẫn đúng chỗ)."""
        import numpy as np
        from cineweave.animation.character import derive, upper
        meta, parts = derive._adult(rec)
        k, m = meta["scale"], meta["margin"]
        parts["head"] = np.zeros((meta["size"][1], meta["size"][0], 4), np.uint8)
        parts["head"][int((110 + m) * k):int((derive.CHIN + m) * k), int((100 + m) * k):int((173 + m) * k)] = 255
        meta["parts"] = {n: {} for n in parts}
        return upper.figure(dict(meta=meta, parts=parts))

    def test_adult_has_the_landmarks_of_an_adult(self):
        """Bố và mẹ từng lọt cổng với thân hẹp bằng con, tay cụt tới eo, chân ngắn: "tỷ lệ của bố và mẹ nó cứ sai sai thế nào ấy"."""
        import copy
        from cineweave.animation.character import art_checks
        from cineweave.animation.motion.adult_actions import idle
        std = json.loads((ROOT / "memory" / "art_standard.json").read_text())
        rules = {r["id"]: r for r in std["measured"] if r["id"] in ("nguc_nguoi_lon", "cao_hon_tre", "khop_hong_giua_nguoi", "co_tay_ngang_hong")}
        self.assertEqual(len(rules), 4)

        def broken(p):
            a = art_checks.anatomy(p, dict(idle=idle(0.0)))
            value = {n: a[r["key"]] / (std["base"][r["per"]] if "per" in r else 1.0) for n, r in rules.items()}
            return {n for n, v in value.items() if not rules[n]["by_kind"]["nguoi_lon"][0] <= v <= rules[n]["by_kind"]["nguoi_lon"][1]}

        for name, p in self.people.items():
            self.assertEqual(broken(p), set(), name)
        for name in sorted(self.people)[:1]:                                # làm hỏng từng mốc của một người là đủ biết phép đo có bắt được không
            rec = json.loads((ROOT / "memory" / "cast" / "puppet" / f"{name}.json").read_text())
            short = copy.deepcopy(rec)
            short["derive"]["upper"]["bones"] = [0.7 * b for b in rec["derive"]["upper"]["bones"]]
            self.assertIn("co_tay_ngang_hong", broken(self.build(short)), f"{name}: tay cụt phải bị chặn")
            narrow = copy.deepcopy(rec)
            narrow["derive"]["upper"]["torso"] = [[0.75 * q[0], *q[1:]] for q in rec["derive"]["upper"]["torso"]]
            self.assertIn("nguc_nguoi_lon", broken(self.build(narrow)), f"{name}: thân hẹp như trẻ em phải bị chặn")
            low = copy.deepcopy(rec)
            low["derive"]["lower"]["hip"] = [rec["derive"]["lower"]["hip"][0], rec["derive"]["lower"]["hip"][1] + 40]
            self.assertIn("khop_hong_giua_nguoi", broken(self.build(low)), f"{name}: chân ngắn phải bị chặn")

    def test_arm_is_a_human_arm_in_every_action(self):
        from cineweave.animation.character import art_checks
        from cineweave.animation.motion.adult_actions import ACTIONS
        for name, p in self.people.items():
            a = art_checks.anatomy(p, dict(idle=ACTIONS["idle"][2](0.0), wave=ACTIONS["wave"][2](0.1), wave2=ACTIONS["wave"][2](0.6), hips=ACTIONS["hips"][2](0.25)))
            self.assertGreaterEqual(a["shoulder"], 0.79, f"{name}: không có vai")
            self.assertLessEqual(a["wavy"], 4.0, f"{name}: tay uốn như ống mềm")
            self.assertEqual(a["unseen"], 0, name)

    def test_hand_is_a_hand_and_not_a_paw(self):
        """Người dùng: "bàn tay bị dị tật à". Bàn tay buông không rộng hơn tay áo, ngón xoè phải thon; bàn tay vẽ to, ngón mập thì cổng phải chặn."""
        from unittest import mock

        from cineweave.animation.character import art_checks, upper
        from cineweave.animation.motion.adult_actions import ACTIONS
        rules = {r["key"]: r["by_kind"]["nguoi_lon"] for r in STANDARD["measured"] if r["key"] in ("paw", "fat")}
        self.assertEqual(len(rules), 2)
        poses = dict(idle=ACTIONS["idle"][2](0.0), wave=ACTIONS["wave"][2](0.1))

        def broken(p):
            a = art_checks.anatomy(p, poses)
            return {k for k, (lo, hi) in rules.items() if not lo <= a[k] <= hi}

        for name, p in self.people.items():
            self.assertEqual(broken(p), set(), name)
        p = next(iter(self.people.values()))
        with mock.patch.dict(p.u, hand=1.35 * p.u["hand"]):
            self.assertIn("paw", broken(p), "bàn tay to hơn ống tay áo phải bị chặn")
        short = [dict(f, long=tuple(0.8 * v for v in f["long"])) for f in upper.HAND["fingers"]]
        with mock.patch.dict(upper.HAND, thick=((5.0, 5.0), (5.0, 5.0)), fingers=short):
            self.assertIn("fat", broken(p), "ngón xúc xích phải bị chặn")

    def test_finger_tips_follow_an_arc_and_the_thumb_starts_low(self):
        import math

        from cineweave.animation.character.upper import HAND
        for op in (0, 1):                                                   # khép, xoè
            tip = [f["root"][1] + f["long"][op] * math.cos(math.radians(f["fan"][op])) for f in HAND["fingers"]]
            self.assertEqual(tip.index(max(tip)), 1, "ngón giữa dài nhất")
            self.assertLess(tip[3], min(tip[:3]), "ngón út ngắn nhất")
            out = [f["root"][0] + f["long"][op] * math.sin(math.radians(f["fan"][op])) for f in HAND["fingers"]]
            wide = [f["root"][0] for f in HAND["fingers"]]
            self.assertGreaterEqual(out[0] - out[3], 0.9 * (wide[0] - wide[3]), "đầu ngón không túm lại thành mũi nhọn")
            self.assertLess(HAND["thumb"][0][op][1], 0.25 * max(tip), "ngón cái mọc từ gốc bàn tay")

    def test_sleeve_keeps_one_thickness_and_length(self):
        from cineweave.animation.character import art_checks
        from cineweave.animation.motion.adult_actions import ACTIONS
        for name, p in self.people.items():
            rows = [art_checks.frame(p, ACTIONS[n][2](t)) for n, t in (("idle", 0.0), ("wave", 0.1), ("cheer", 0.45), ("hips", 0.25))]
            for key, most in (("thick_r", 1.1), ("reach_r", 1.12)):
                v = [r[key] for r in rows]
                self.assertLess(max(v) / min(v), most, f"{name} {key}: {v}")

    def test_elbow_bends_one_way_and_hand_stays_on_the_wrist(self):
        import numpy as np
        for name, p in self.people.items():
            rest = p.bones()
            for up in (0.0, 45.0, 90.0, 135.0):
                b = p.bones(up=up, elbow=40.0)
                for x, y in (("S", "E"), ("E", "W")):
                    self.assertAlmostEqual(np.linalg.norm(b[y] - b[x]), np.linalg.norm(rest[y] - rest[x]), delta=0.5, msg=f"{name} {x}{y} dài ngắn theo góc")


class TestSmooth(unittest.TestCase):
    """Người dùng: "chưa mượt", "nâng lên 60fps luôn nhé"."""

    RULES = {r["key"]: r for r in STANDARD["measured"] if r["key"] in ("fps", "step", "kink")}

    class Dot:
        """Con rối một điểm: tay ở đúng chỗ động tác bảo."""
        meta, k, margin = dict(axis_x=0.0, ground_y=100.0, joints=dict(root=[0, 0], neck=[0, 0])), 1, 0

        def bones(self, up=0.0):
            import numpy as np
            return dict(tip=np.array([0.0, up]))

    def flow(self, fn, fps=60):
        from cineweave.animation.character import art_checks
        return art_checks.flow(self.Dot(), dict(x=("x", 1.0, lambda t: dict(arm_l=dict(up=fn(t)), arm_r=dict(up=fn(t))))), fps)["x"]

    def test_a_hand_that_stops_and_starts_is_caught(self):
        import math
        from cineweave.animation.motion.puppet_actions import flow
        smooth = self.flow(lambda t: flow(t, ((0.0, 0.0), (0.3, 80.0), (0.6, 60.0), (1.0, 0.0))))
        jerky = self.flow(lambda t: 80.0 * abs(math.sin(math.pi * t)))
        self.assertLessEqual(smooth["kink"], self.RULES["kink"]["max"])
        self.assertGreater(jerky["kink"], self.RULES["kink"]["max"])

    def test_big_jumps_between_frames_and_slow_playback_are_caught(self):
        import math
        swing = lambda t: 120.0 * math.sin(2 * math.pi * t)
        self.assertLess(self.flow(swing)["step"][0], self.RULES["step"]["max"])
        self.assertGreater(self.flow(swing, 24)["step"][0], self.RULES["step"]["max"])
        self.assertGreaterEqual(self.RULES["fps"]["min"], 60)

    def test_every_action_is_smooth_and_loops(self):
        from cineweave.animation.motion import adult_actions, pet_actions, puppet_actions
        import numpy as np
        flat = lambda v: np.concatenate([flat(x) for x in (v.values() if isinstance(v, dict) else v)]) if isinstance(v, (dict, tuple, list)) else np.array([0.0 if v is None or isinstance(v, str) else float(v)])
        self.assertGreaterEqual(puppet_actions.FPS, 60)
        for mod in (adult_actions, puppet_actions, pet_actions):
            for act, (_, _, fn) in mod.ACTIONS.items():
                self.assertLess(np.abs(flat(fn(0.0)) - flat(fn(1.0 - 1e-6))).max(), 0.05, f"{mod.__name__} {act}: chỗ nối vòng bị nhảy")


class TestCalibrate(unittest.TestCase):
    def test_words_are_compared_only_with_their_own_region(self):
        agrees = _tool("art_eval").agrees
        slow, noodle = dict(id="nhip_60", region="chuyen_dong"), dict(id="tay_khong_uon_nhu_ong", region="tay_ban_tay")
        self.assertTrue(agrees(dict(verdict="dat", aspect=["tay_ban_tay"]), [slow])[0], "lời khen tay không nói gì về nhịp khung")
        self.assertFalse(agrees(dict(verdict="dat", aspect=["tay_ban_tay"]), [noodle])[0])
        self.assertTrue(agrees(dict(verdict="chua_dat", aspect=["tay_ban_tay"]), [noodle])[0])
        self.assertFalse(agrees(dict(verdict="chua_dat", aspect=["tay_ban_tay"]), [slow])[0], "chặn vì lý do khác không tính là bắt được lỗi")

    def test_every_measured_rule_has_a_region(self):
        for r in STANDARD["measured"]:
            self.assertIn(r["region"], STANDARD["regions"], r["id"])


if __name__ == "__main__":
    unittest.main()
