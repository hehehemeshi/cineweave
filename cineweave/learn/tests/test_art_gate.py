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

        from cineweave.animation.character import art_checks, hands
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
        comb = dict(hands.HANDS["up"], skin=[(1.8 * q[0], 0.55 * q[1], *q[2:]) for q in hands.HANDS["up"]["skin"]])
        with mock.patch.dict(hands.HANDS, up=comb):
            hands._fields.cache_clear()
            self.assertIn("fat", broken(p), "ngón ngắn, mập như xúc xích phải bị chặn")
        hands._fields.cache_clear()

    def test_sleeve_meets_the_body_in_a_corner_and_the_elbow_is_an_elbow(self):
        """Người dùng: "tay nó vẫn cứ dị tật thế nào ấy". Nách loe như cánh dơi, khuỷu cong như ống cao su thì cổng phải chặn."""
        import numpy as np
        from scipy import ndimage

        from cineweave.animation.character import art_checks
        from cineweave.animation.motion.adult_actions import ACTIONS
        rules = {r["key"]: r["by_kind"]["nguoi_lon"][0] for r in STANDARD["measured"] if r["key"] in ("pit", "elbow")}
        self.assertEqual(len(rules), 2)
        poses = dict(idle=ACTIONS["idle"][2](0.0), wave=ACTIONS["wave"][2](0.1), hips=ACTIONS["hips"][2](0.25))
        for name, p in self.people.items():
            a = art_checks.anatomy(p, poses)
            for key, low in rules.items():
                self.assertGreaterEqual(a[key], low, f"{name} {key}")

        def pit(fillet, angle=60.0, k=4):
            """Thân và ống tay gặp nhau ở một góc, vuốt tròn với bán kính fillet (đơn vị hình gốc)."""
            y, x = (np.mgrid[:480, :480] - 240.0) / k
            c, s = np.cos(np.radians(angle)), np.sin(np.radians(angle))
            body, arm = -x, c * x - s * y                                   # khoảng cách tới mép trong hai phía của góc
            open_ = (body < 0) & (arm < 0)
            deep = ndimage.distance_transform_edt(open_) > fillet * k
            hole = (ndimage.distance_transform_edt(~deep) <= fillet * k) if fillet else open_
            return art_checks.corner(~(open_ & hole), (240, 240), k)

        for low in rules.values():
            self.assertGreater(pit(0.0), low, "góc gọn phải qua")
            self.assertGreater(pit(4.0), low, "góc hơi tròn như tay áo các bé phải qua")
            self.assertLess(pit(12.0), low, "góc loe như cánh dơi, như ống cao su phải bị chặn")

    def test_each_action_keeps_one_hand(self):
        """Đổi bàn tay giữa động tác là chỗ tay hay méo: mỗi động tác giữ một hình, và hình đó phải có trong hands.py."""
        from cineweave.animation.character import hands
        from cineweave.animation.motion.adult_actions import ACTIONS
        for act, (_, _, fn) in ACTIONS.items():
            for side in "lr":
                used = {fn(i / 24)[f"arm_{side}"]["palm"] for i in range(24)}
                self.assertEqual(len(used), 1, f"{act} {side}: {used}")
                self.assertLessEqual(used, set(hands.HANDS))

    def test_open_hand_has_five_digits_on_an_arc(self):
        """Đếm đầu ngón trên viền da của bàn tay xoè: năm đầu ngón, ngón giữa dài nhất, ngón cái thấp nhất và tách hẳn sang một bên."""
        import numpy as np
        from cineweave.animation.character import hands, ink
        c = ink.curve(hands.HANDS["up"]["skin"], step=0.3)
        far = np.linalg.norm(c - (0.0, 8.0), axis=1)                          # khoảng cách tới giữa lòng bàn tay
        n = len(c)
        tips = [i for i in range(n) if c[i][1] > 5 and far[i] == far[np.arange(i - 14, i + 15) % n].max() and far[i] - far[np.arange(i - 40, i + 41) % n].min() > 2.5]
        self.assertEqual(len(tips), 5, c[tips])
        long = sorted(tips, key=lambda i: c[i][1])
        self.assertEqual(c[long[0]][0], max(c[i][0] for i in tips), "ngón cái thấp nhất và ở ngoài cùng")
        self.assertLess(abs(c[long[-1]][0]), 4.0, "ngón giữa dài nhất")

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

    def test_legs_close_during_the_whole_fall(self):
        """Critic: "the spread legs close fully in one strip step just before landing". Chân mở dần tới đỉnh, khép dần suốt lúc rơi."""
        from cineweave.animation.motion import adult_actions, puppet_actions
        for mod, spread in ((puppet_actions, 10.0), (adult_actions, 6.5)):
            _, seconds, fn = mod.ACTIONS["cheer"]
            rot = [fn(i / 60 / seconds)["leg_r"]["rot"] for i in range(round(seconds * 60))]
            self.assertGreater(max(rot), 0.9 * spread)
            self.assertLess(max(a - b for a, b in zip(rot, rot[1:])), 0.13 * spread, "chân sập lại trước khi chạm đất")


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


class TestFollow(unittest.TestCase):
    """Người dùng: "Giờ cần làm chuyển động mượt mà hơn thì sao": tóc, váy lay theo người, khớp sau trễ hơn khớp trước, các động tác nối liền."""

    class Reed:
        """Người que có một lọn tóc; thân chỉ dời lên xuống."""
        meta = dict(axis_x=0.0, ground_y=100.0, joints=dict(root=[0, 50], neck=[0, 0]))
        soft = [dict(name="toc", on="head", at=[0, -40], tip=[0, 0], hz=2.4, damp=0.3)]

        def world(self, pose, p, on="body"):
            import numpy as np
            return np.asarray(p, float) + pose.get("offset", (0.0, 0.0)) + pose.get("body", (0.0, 0.0, 0.0))[:2]

    def acts(self):
        from cineweave.animation.motion import follow, puppet_actions
        return follow, follow.limber(self.Reed(), puppet_actions.ACTIONS)

    def test_hair_trails_a_jump_and_rests_when_the_body_rests(self):
        import numpy as np
        follow, acts = self.acts()
        n = 240
        y = [acts["cheer"][2](i / n)["sway"]["toc"][1] for i in range(n)]
        self.assertGreater(max(y), 3.0, "người bật lên thì ngọn tóc phải tụt lại phía dưới")
        self.assertLess(min(y), -3.0, "người rơi xuống thì ngọn tóc phải bay lên")
        still = follow.Limber(self.Reed(), 2.0, lambda t: dict(offset=(0.0, 0.0)))
        self.assertLess(np.abs(still(0.3)["sway"]["toc"]).max(), 1e-6)

    def test_the_hand_arrives_after_the_elbow(self):
        import math
        import numpy as np
        from cineweave.animation.motion import follow
        fn = follow.Limber(self.Reed(), 2.0, lambda t: {"arm_l": {k: 30.0 * math.sin(2 * math.pi * t) for k in ("up", "elbow", "hand")}})
        rows = [fn(i / 480)["arm_l"] for i in range(480)]
        when = [int(np.argmax([r[k] for r in rows])) for k in ("up", "elbow", "hand")]
        self.assertTrue(120 < when[0] < when[1] < when[2], when)

    def test_a_continuous_show_has_no_seam(self):
        import numpy as np
        from cineweave.animation.motion import adult_actions, follow, puppet_actions
        flat = lambda v: np.concatenate([flat(v[k]) if isinstance(v, dict) else flat(k) for k in (sorted(v) if isinstance(v, dict) else v)]) if isinstance(v, (dict, tuple, list)) else np.array([0.0 if v is None or isinstance(v, str) else float(v)])
        want = ("head", "arm_l", "arm_r", "sway")
        clean = lambda pose: {k: {a: b for a, b in pose[k].items() if a not in ("palm", "to", "morph", "front")} if isinstance(pose[k], dict) else pose[k] for k in want if k in pose}
        for mod in (adult_actions, puppet_actions):
            fn = follow.perform(self.Reed(), mod.ACTIONS, mod.SHOW, 12.0, loop=True, blend=mod.BLEND)[2]
            v = np.array([flat(clean(fn(i / 2880))) for i in range(2880)])
            acc = np.roll(v, -1, 0) - 2 * v + np.roll(v, 1, 0)
            jump = np.abs(np.roll(acc, -1, 0) - acc).max(0) / np.maximum(np.abs(acc).max(0), 1e-3)
            self.assertLess(jump.max(), 0.4, f"{mod.__name__}: gia tốc đổi đột ngột ở một chỗ nối")

    def test_a_hand_turns_into_another_without_claws_or_holes(self):
        import numpy as np
        from cineweave.animation.character import hands
        from scipy import ndimage
        x, y = np.meshgrid(np.arange(-20, 24, 0.125), np.arange(1, 34, 0.125))
        for a, b in (("down", "up"), ("up", "hip"), ("hip", "down")):
            size = [float((hands.hand(a, 8, b, w)(x, y)[0] < 0).sum()) for w in (0.0, 1.0)]
            last = None
            for w in np.linspace(0.0, 1.0, 17):
                skin = hands.hand(a, 8, b, w)(x, y)[0] < 0
                if 0.1 < w < 0.9:
                    self.assertEqual(ndimage.label(skin)[1], 1, f"{a}-{b} {w}: bàn tay rời mảnh")
                    self.assertTrue((ndimage.binary_fill_holes(skin) == skin).all(), f"{a}-{b} {w}: bàn tay thủng")
                    round_tip = ndimage.binary_opening(skin, np.hypot(*np.mgrid[-5:6, -5:6]) <= 5)
                    self.assertLess((skin & ~round_tip).sum() / skin.sum(), 0.03, f"{a}-{b} {w}: có mẩu nhọn")
                self.assertGreater(skin.sum(), 0.75 * min(size), f"{a}-{b} {w}: bàn tay teo lại giữa chừng")
                if last is not None:
                    self.assertLess(np.logical_xor(skin, last).sum() / min(size), 0.45, f"{a}-{b} {w}: đổi hình đột ngột")
                last = skin

    def test_a_fast_fall_is_not_a_change_of_drawing(self):
        """Rơi nhanh thì lấy 12 khung mỗi giây trông như nhảy hình, ở nhịp phát thật thì mịn; tráo bàn tay trong một khung thì nhịp nào cũng vọt."""
        import numpy as np
        from cineweave.animation.character import art_checks as ac
        y, x = np.mgrid[0:120, 0:80]
        body = lambda h, hand=0: (np.hypot(x - 40, y - h) < 14) | (np.hypot(x - 60 - hand, y - h) < 5 + hand / 3)
        fall = [body(30 + 40 * min(1.0, max(0.0, (i - 10) / 12.0)) ** 2) for i in range(40)]
        self.assertGreater(ac.swap(fall[::5]), 2.0)
        self.assertLess(ac.swap(fall), 2.8)
        self.assertGreater(ac.swap([body(30, 9 * (i >= 20)) for i in range(40)]), 2.8)

    def test_fingers_can_be_counted_while_a_hand_changes(self):
        """Critic: "the hands melt into fingerless lumps". Ngón phải đi từ chỗ này sang chỗ kia, không chảy thành một cục."""
        import numpy as np
        from cineweave.animation.character import art_checks, hands
        from PIL import Image

        def count(skin, line, q=6):
            c, e = np.clip(0.5 - skin * q, 0, 1) * np.clip(0.5 + line * q, 0, 1), np.clip(0.5 - (skin - 2.5) * q, 0, 1)
            rgb = np.array([57.0, 30, 24]) + (np.array([252.0, 212, 176]) - [57.0, 30, 24]) * c[..., None]
            return len(art_checks.fingers(Image.fromarray(np.dstack([rgb, 255 * e]).astype(np.uint8), "RGBA"))[0])
        x, y = np.meshgrid(np.arange(-24, 24, 1 / 6), np.arange(-1, 36, 1 / 6))
        for a, b in (("down", "up"), ("up", "hip"), ("hip", "down")):
            seen = [count(*hands.hand(a, 8, b, w)(x, y)[::2]) for w in np.linspace(0.1, 0.9, 9)]
            self.assertGreaterEqual(min(seen), 3, f"{a}-{b}: {seen}")
            A, B = (hands.hand(n, 8)(x, y) for n in (a, b))
            lump = [count(A[0] * (1 - w) + B[0] * w, np.full(x.shape, 99.0)) for w in np.linspace(0.3, 0.7, 5)]
            if "up" in (a, b):
                self.assertLess(min(lump), 3, f"{a}-{b}: phép đo phải nhận ra cục thịt {lump}")
        seen = [count(*hands.turned(hands.KID_BONES["down"], hands.KID_BONES["up"], w, x, y)) for w in np.linspace(0.2, 0.8, 7)]
        self.assertGreaterEqual(min(seen), 3, f"tay trẻ em: {seen}")

    def test_a_dog_that_slows_down_does_not_slide(self):
        from cineweave.animation.motion import pet_actions
        gait, left = pet_actions.come_in(3.6)
        for i in range(0, 1080):
            s, d = i / 300.0, 1 / 300.0
            one, two = gait(s)["feet"], gait(s + d)["feet"]
            for n in one:
                if one[n][1] == 0.0 and two[n][1] == 0.0:                   # chân đang trụ: đứng yên trên nền
                    self.assertAlmostEqual(one[n][0] - left(s), two[n][0] - left(s + d), delta=0.02, msg=f"{n} trượt ở giây {s:.2f}")
        self.assertAlmostEqual(left(3.6), 0.0, places=6)
        self.assertTrue(all(up < 0.5 for _, up, _ in gait(3.6)["feet"].values()), "dừng lại thì bốn chân phải ở trên đất")


if __name__ == "__main__":
    unittest.main()
