"""Test cho phần không cần model: chia đoạn lời nói, BM25, RRF, đọc ghi chú.
Chạy từ cineweave/learn:  python -m unittest discover -s tests
"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
sys.path.insert(0, str(ROOT / "tools"))

import watch  # noqa: E402
from mem3.retrieve import BM25, rrf, tokens  # noqa: E402
from mem3.store import skill_text, slug  # noqa: E402


class TestWatch(unittest.TestCase):
    def test_mmss(self):
        self.assertEqual(watch.mmss(125.4), "02:05")
        self.assertEqual(watch.parse_time("02:05"), 125)
        self.assertEqual(watch.parse_time("1:02:05"), 3725)

    def test_chunk_breaks_on_time_and_chapter(self):
        words = [(i * 0.5, f"w{i}.") for i in range(400)]   # 200 giây, câu nào cũng kết thúc
        chunks = watch.chunk_words(words, [{"start_time": 100.0, "title": "b"}])
        self.assertTrue(all(c["t1"] - c["t0"] <= 66 for c in chunks))
        self.assertIn(100.0, [c["t0"] for c in chunks])       # ranh giới chương là ranh giới đoạn
        self.assertEqual(sum(len(c["text"].split()) for c in chunks), 400)   # không mất từ nào

    def test_words_from_json3(self):
        p = ROOT / "tests" / "_tmp.json3"
        p.write_text(json.dumps({"events": [
            {"tStartMs": 1000, "dDurationMs": 2000, "segs": [{"utf8": "hello"}, {"utf8": " world", "tOffsetMs": 500}]},
            {"tStartMs": 3000, "segs": [{"utf8": "\n"}]},
            {"tStartMs": 4000, "dDurationMs": 1000, "segs": [{"utf8": "two words"}]}]}))
        try:
            w = watch.words_from_json3(p)
        finally:
            p.unlink()
        self.assertEqual([x[1] for x in w], ["hello", "world", "two", "words"])
        self.assertAlmostEqual(w[1][0], 1.5)
        self.assertAlmostEqual(w[3][0], 4.5)


class TestRetrieveParts(unittest.TestCase):
    def test_tokens_vietnamese(self):
        self.assertEqual(tokens("Tô bóng cel-shading, phím Ctrl+Tab"), ["tô", "bóng", "cel", "shading", "phím", "ctrl", "tab"])

    def test_bm25_ranks_exact_term_first(self):
        b = BM25(["fill tool closes gaps in line art", "onion skin shows neighbouring frames", "noise modifier makes line boil"])
        s = b.scores("onion skin")
        self.assertEqual(int(np.argmax(s)), 1)
        self.assertEqual(b.scores("khong co tu nao").sum(), 0)

    def test_rrf_prefers_items_ranked_high_in_both(self):
        f = rrf([np.array([2, 0, 1]), np.array([2, 1, 0])])
        self.assertEqual(int(np.argmax(f)), 2)

    def test_slug_and_skill_text(self):
        self.assertEqual(slug("Line of Action!"), "line-of-action")
        t = skill_text({"title": "A", "steps": ["b", "c"], "params": {"k": "v"}})
        self.assertIn("k: v", t)
        self.assertIn("b c", t)


class TestNotes(unittest.TestCase):
    def test_notes_follow_schema(self):
        for p in (ROOT / "notes").glob("*.json"):
            n = json.loads(p.read_text())
            self.assertTrue(n["source"]["id"].startswith(("yt:", "doc:")), p.name)
            ts = [o["t0"] for o in n["observations"] if o.get("t0") is not None]
            self.assertEqual(ts, sorted(ts), f"{p.name}: observations phải xếp theo t0")
            for s in n["skills"]:
                self.assertTrue(s.get("name") and s.get("steps"), f"{p.name}: {s.get('name')}")
                self.assertTrue(s.get("evidence"), f"{p.name}: {s.get('name')} thiếu bằng chứng")


class TestMemoryFiles(unittest.TestCase):
    """Các file do agent viết phải chỉ tới mục có thật ở tầng 2."""

    def setUp(self):
        t2 = json.loads((ROOT / "memory" / "tier2_semantic.json").read_text())
        self.ids = {s["id"] for s in t2["skills"]} | {c["id"] for c in t2["concepts"]}

    def test_playbooks_use_existing_items(self):
        from mem3.store import read_playbooks
        pbs = read_playbooks()
        self.assertTrue(pbs)
        for pb in pbs:
            self.assertTrue(pb.get("id") and pb.get("title") and pb.get("uses"), pb.get("id"))
            self.assertIn(pb.get("status"), ("draft", "practiced"), pb["id"])
            missing = [u for u in pb["uses"] if u not in self.ids]
            self.assertEqual(missing, [], f"{pb['id']}: id không có ở tầng 2")

    def test_evalset_gold_exists(self):
        qs = json.loads((ROOT / "memory" / "evalset.json").read_text())
        self.assertEqual(len({q["q"] for q in qs}), len(qs))
        for q in qs:
            self.assertTrue(q["gold"], q["q"])
            self.assertEqual([g for g in q["gold"] if g not in self.ids], [], q["q"])

    def test_cast_records_are_complete(self):
        """Hồ sơ diễn viên: nhân vật chỉ gọi trang phục có thật, trang phục chỉ dùng màu có khai, biểu cảm đủ tham số."""
        from mem3 import store
        assets = store.read_assets()
        outfits = {d["id"]: d for d in assets if d["kind"] == "outfit"}
        chars = [d for d in assets if d["kind"] == "character"]
        self.assertTrue(chars and outfits)
        for c in chars:
            self.assertIn(c["default_outfit"], outfits)
            for o in c["outfits"]:
                self.assertIn(o, outfits)
                known = set(c["palette"]) | set(outfits[o]["palette"])
                for part in ("torso", "sleeves", "hands", "legs", "feet", "neck", "head"):
                    for k, v in (outfits[o].get(part) or {}).items():
                        if k in ("colour", "trim", "cuff", "stripe", "rib", "skirt", "collar", "ribbon", "sock") and v:
                            self.assertIn(v, known, f"{o}.{part}.{k}")
            if c.get("rig") == "anime25d":                # nhân vật dựng khối, tỉ lệ thiếu niên: đo bằng đầu
                self.assertEqual(outfits[c["default_outfit"]].get("rig"), "anime25d")
                b = c["body"]
                tip = b["shoulder"][1] - b["upper_arm"] - b["forearm"] - b["hand"]["len"]
                self.assertTrue(2.0 <= tip <= 3.0, "đầu ngón tay buông thẳng phải tới khoảng giữa đùi")
                self.assertAlmostEqual(b["upper_arm"] / b["forearm"], 1.15, delta=0.12)
                self.assertLess(c["face"]["eye"]["v"], 0.5, "mắt nằm dưới nửa chiều cao đầu")
                continue
            p = c["proportions"]
            arm = p["upper_arm"] + p["forearm"] + p["hand_offset"] + p["hand_r"][0]
            self.assertLess(arm, p["neck_y"], "tay (vai -> đầu ngón) phải ngắn hơn thân (hông -> cổ)")
            self.assertGreaterEqual(p["thigh"] + p["shin"], p["hip_h"] + p["hip_joint_y"] - p["ankle_h"])
        emo = next(d for d in assets if d["kind"] == "emotions")
        for name, e in emo["presets"].items():
            for k in ("eyes", "happy", "mouth", "smile", "brow", "brow_tilt", "eye_wide", "blush"):
                self.assertIn(k, e, name)

    def test_practice_log_points_at_existing_items(self):
        from mem3.store import read_assets, read_practice
        known = set(self.ids) | {d["_id"] for d in read_assets()}
        for r in read_practice():
            self.assertIn(r["outcome"], ("win", "fail", "mixed"))
            self.assertEqual([u for u in r["used"] if u not in known and not u.startswith("pb:")], [], r["task"])


class TestMotion(unittest.TestCase):
    """Bước đi và chạy: chân trụ không trượt, xương không đổi độ dài, chạy có khung trên không."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        import cast
        import motion
        cls.motion, cls.ch = motion, cast.load("sao")

    def test_cycles_keep_feet_planted_and_bones_rigid(self):
        m, ch = self.motion, self.ch
        for kind, air_min in (("walk", 0), ("run", 4)):
            T = m.GAITS[kind]["T"]
            poses, st = [], []
            for f in range(3 * T):
                kw, info = m.gait(kind, f)
                poses.append(ch.pose(kw, x=info["x"]))
                st.append((info["stance_n"], info["stance_f"]))
            self.assertLess(m.foot_slide(ch, poses, st)[0], 0.01, kind)
            air = sum(1 for a, b in st[:T] if not a and not b)
            self.assertGreaterEqual(air, air_min, kind)
            if kind == "walk":
                self.assertEqual(air, 0)
            ref = ch.measure(poses[0])
            for p in poses:
                for k, v in ch.measure(p).items():
                    self.assertAlmostEqual(v, ref[k], places=6, msg=k)

    def test_travel_locks_feet_through_speed_changes(self):
        m, ch = self.motion, self.ch
        s = m._smooth
        kws, infos = m.travel(160, lambda f: (s((f - 60) / 12) * (1 - s((f - 110) / 14)), s((f - 10) / 10) * (1 - s((f - 116) / 14))))
        poses = [ch.pose(k) for k in kws]
        slide, n = m.foot_slide(ch, poses, [(i["stance_n"], i["stance_f"]) for i in infos])
        self.assertGreater(n, 10)
        self.assertLess(slide, 0.005)
        self.assertGreater(infos[-1]["x"], 5.0)
        self.assertEqual(infos[-1]["v"], 0.0)
        self.assertAlmostEqual(poses[-1]["foot_n"][0], 0.0, places=3)      # dừng hẳn: hai chân về dưới thân
        self.assertAlmostEqual(poses[-1]["foot_f"][0], 0.0, places=3)


class TestShortFilm(unittest.TestCase):
    """Phim ngắn: Sao có dáng ở mọi khung cần có, xương không đổi dài, đổi trang phục đúng chỗ, chân không trượt."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        import cast
        import short
        cls.short, cls.ch = short, cast.load("sao")
        cls.sao, cls.prints = short.sao_tracks()

    def test_shots_are_contiguous(self):
        s = self.short.SHOTS
        self.assertEqual(s[0][1], 1)
        for a, b in zip(s, s[1:]):
            self.assertEqual(a[2] + 1, b[1])
        self.assertTrue(30 <= self.short.END / self.short.FPS <= 60)

    def test_sao_is_posed_wherever_she_appears(self):
        absent = {"s3", "s9"}
        for name, a, b in self.short.SHOTS:
            for f in range(a, b + 1):
                self.assertEqual(f in self.sao, name not in absent, f)

    def test_same_bones_in_every_frame_and_scarf_given_away(self):
        ref = self.ch.measure(self.sao[1][0])
        for f, (p, outfit) in self.sao.items():
            for k, v in self.ch.measure(p).items():
                self.assertAlmostEqual(v, ref[k], places=6, msg=f"{k} @ {f}")
            self.assertEqual(outfit, "winter" if f < self.short.SCARF_OFF else "winter_noscarf")

    def test_arm_layers_in_three_quarter_view(self):
        """Tay xa không bao giờ vẽ đè lên thân; tay gần chỉ ra trước đầu ở đoạn nắm và tháo khăn."""
        for f, (p, _) in self.sao.items():
            self.assertLess(p["front"], 0.5, f)
            if p["near_mid"] < 0.5:
                self.assertTrue(277 + 64 <= f <= 420, f)

    def test_scarf_in_hand_keeps_its_length(self):
        ribbons = [np.asarray(p["ribbon"]) for f, (p, _) in sorted(self.sao.items()) if "ribbon" in p]
        self.assertEqual(len(ribbons), 421 - self.short.SCARF_OFF)
        seg = [np.linalg.norm(np.diff(r, axis=0), axis=1) for r in ribbons]
        self.assertLess(float(np.abs(np.array(seg) - seg[0]).max()), 1e-6)

    def test_ground_contact(self):
        for f, (p, _) in self.sao.items():
            for key in "nf":
                self.assertGreaterEqual(p["foot_" + key][1], -1e-9, f)       # bàn chân không lún dưới mặt tuyết
        self.assertGreater(len(self.prints), 20)

    def test_light_comes_from_the_lamp(self):
        s = self.short
        far = s.SceneLight(-6.0)
        self.assertEqual(far.w, 0.0)
        self.assertLess(far.dir[0], 0)                                       # ngoài quầng đèn: trăng ở trên bên trái
        left, right = s.SceneLight(s.SAO_X), s.SceneLight(s.LAMP_X + 2.0)
        self.assertEqual(left.w, 1.0)
        self.assertGreater(left.dir[0], 0)                                   # đứng bên trái cột đèn: sáng từ bên phải
        self.assertLess(right.dir[0], 0)                                     # chạy qua cột đèn: sáng từ bên trái
        self.assertGreater(s.SceneLight(s.SNOW_X).dir[1], left.dir[1])       # người tuyết gần cột đèn hơn: đèn rọi dốc hơn
        for x in (-6.0, 0.0, s.SAO_X):                                       # da trong bóng vẫn là màu da, không ngả xám xanh
            r, g, b = (int(s.SceneLight(x).shade("skin")[i:i + 2], 16) for i in (1, 3, 5))
            self.assertGreater(r, b + 12, x)
            self.assertGreater(r, g, x)

    def test_shadows_on_snow_follow_their_source(self):
        s = self.short
        box = lambda x: [np.array([[x - 0.3, 0.0], [x + 0.3, 0.0], [x + 0.3, 3.0], [x - 0.3, 3.0]])]
        moon = s.shadow_on_snow(box(1.5), 0.0, "moon")
        self.assertGreater(moon.centroid.x, 1.5)                             # bóng trăng ngả sang phải
        self.assertLess(s.shadow_on_snow(box(1.5), 0.0, "lamp").centroid.x, 1.5)      # bóng đèn ngả ra xa cột đèn
        self.assertGreater(s.shadow_on_snow(box(s.LAMP_X + 2), 0.0, "lamp").centroid.x, s.LAMP_X + 2)
        for g in (moon, s.shadow_on_snow(box(1.5), 0.0, "lamp")):            # bóng dính vào chân và nằm trên mặt đất
            self.assertAlmostEqual(g.bounds[3], -0.02, places=6)
            self.assertLess(g.bounds[3] - g.bounds[1], 0.9)
        lifted = s.shadow_on_snow([box(1.5)[0] + [0.0, 0.7]], 0.0, "lamp")   # nhảy lên: bóng rời khỏi vạch chân
        self.assertLess(lifted.bounds[3], -0.05)

    def test_contact_shadows_are_thin(self):
        import cast
        self.assertLess(cast.GAPS["arm_body"], cast.GAPS["head_body"])
        self.assertLessEqual(cast.GAPS["head_body"], 0.10)                   # bóng cằm, bóng tay là dải mảnh, không trùm áo


class TestAnimeRig(unittest.TestCase):
    """Nhân vật dựng khối 2,5D (studio/anime.py) và cảnh quay đầu (studio/turn.py). Không cần Blender."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        import anime
        import solid
        import turn
        cls.an, cls.so, cls.turn = anime, solid, turn
        cls.C = turn.character()

    def test_ik_keeps_bone_lengths(self):
        b = self.C.B
        rng = np.random.default_rng(3)
        for _ in range(50):
            root = np.array([0.5, 4.5, 0.0])
            tgt = root + rng.normal(size=3) * 0.8
            el, wr = self.so.ik2(root, tgt, b["upper_arm"], b["forearm"], (1.0, -0.2, -0.5))
            self.assertAlmostEqual(np.linalg.norm(el - root), b["upper_arm"], places=6)
            self.assertAlmostEqual(np.linalg.norm(wr - el), b["forearm"], places=6)

    def test_line_weight_follows_light_and_stays_in_budget(self):
        """Nét bao dày ở phía khuất sáng, mảnh ở phía sáng, và chênh không quá 1,8:1 (phim chuyển động)."""
        t = np.linspace(0, 2 * np.pi, 120, endpoint=False)
        ring = np.stack([np.cos(t), np.sin(t)], axis=1)
        light = np.array([0.6, 0.8])
        w = self.an.outline_weight(ring, light, 1.0)
        d = ring @ light
        self.assertGreater(w[np.argmin(d)], 1.15)
        self.assertLess(w[np.argmax(d)], 0.95)
        self.assertLess(w.max() / w.min(), 1.8)
        np.testing.assert_allclose(self.an.outline_weight(ring, light, 0.0), 1.0)

    def test_open_stroke_tapers_at_free_ends_only(self):
        w = self.an.stroke_weight(60, (0.2, 0.2))
        self.assertLess(w[0], 0.3)
        self.assertLess(w[-1], 0.3)
        self.assertAlmostEqual(w[30], 1.0, places=6)
        self.assertGreaterEqual(w.min(), 0.15)                       # đầu nét không thành chấm
        self.assertLess(np.sum(w[:30] < 0.99), np.sum(w[30:] < 0.99))  # thoát nét dài hơn vào nét
        held = self.an.stroke_weight(60, (1.0, 0.2))                 # đầu tì vào nét khác: giữ nguyên bề dày
        self.assertAlmostEqual(held[0], 1.0, places=6)

    def test_trunk_twist_turns_the_chest_and_leaves_the_hips(self):
        C = self.C
        C._tw = -15.0
        try:
            pts = np.array([[0.4, 3.0, 0.0], [0.4, 3.85, 0.0], [0.4, 4.5, 0.0]])
            q = C._twist(pts)
        finally:
            C._tw = 0.0
        ang = np.degrees(np.arctan2(-q[:, 2], q[:, 0]))
        self.assertAlmostEqual(ang[0], 0.0, places=6)
        self.assertAlmostEqual(abs(ang[2]), 15.0, places=4)
        self.assertTrue(0.0 < abs(ang[1]) < 15.0)
        np.testing.assert_allclose(np.hypot(q[:, 0], q[:, 2]), 0.4, atol=1e-9)   # xoay, không co giãn

    def test_palette_has_four_tones_and_deep_shadow_is_darker(self):
        pal = self.C.pal
        lum = lambda h: sum(int(h.lstrip("#")[i:i + 2], 16) * w for i, w in ((0, 0.30), (2, 0.59), (4, 0.11)))
        for key in ("skin", "hair", "coat", "scarf", "iris"):
            self.assertEqual(len(pal[key]), 4, key)
            self.assertLess(lum(pal[key][3]), lum(pal[key][1]), key)      # bóng tầng hai tối hơn bóng tầng một
            self.assertLess(lum(pal[key][1]), lum(pal[key][0]), key)

    def test_eye_detail_stays_inside_the_iris_and_lashes_keep_their_tufts(self):
        S = self.an.eye_shapes(self.C.H.face, dict(self.an.EXPR))
        iris = S["iris"].buffer(1e-6)
        for key in ("iris_rim", "pupil_halo", "iris_light", "iris_glow"):
            self.assertFalse(S[key].is_empty, key)
            self.assertTrue(iris.contains(S[key]), key)
        self.assertLess(S["iris_glow"].area, S["iris_light"].area)
        for ray in S["iris_rays"]:
            self.assertLess(ray[:, 1].max(), S["c"][1])                   # vân tròng chỉ ở nửa dưới
        shut = self.an.eye_shapes(self.C.H.face, dict(self.an.EXPR, open=0.0, joy=1.0))
        self.assertGreater(S["lash"].area, 0)
        self.assertGreater(shut["lash"].area, 0)
        self.assertNotIn("iris", shut)

    def test_face_proportions_follow_classical_construction(self):
        F = self.C.H.face
        E, M = F["eye"], F["mouth"]
        self.assertGreater(E["hw"], E["hh"])                              # mắt rộng hơn cao
        gap = 2 * (E["u"] - E["hw"])
        self.assertTrue(0.8 * 2 * E["hw"] <= gap <= 1.2 * 2 * E["hw"])    # giữa hai mắt vừa một con mắt
        self.assertTrue(0.55 <= M["v"] / F["nose_v"] <= 0.72)             # khe miệng ở khoảng một phần ba từ mũi xuống cằm
        self.assertGreater(F["brow"]["v"], E["v"] + E["hh"])              # mày nằm trên mí
        self.assertLess(self.an.BROW_LIFT, 0.02)                          # mày không trượt khỏi mắt khi đầu quay

    def test_three_quarter_view_shortens_the_far_side_and_projects_the_nose(self):
        import numpy as np
        art, info = self.turn.art_at(120)
        H, Xh = self.C.H, info["Xh"]
        F = H.face
        fwd = Xh.dir((0, 0, 1))
        far = 1.0 if fwd[0] >= 0 else -1.0
        d = fwd[:2] / np.linalg.norm(fwd[:2])
        hw, v, wrap = F["mouth"]["hw"], F["mouth"]["v"], F["mouth"]["wrap"]
        pt = lambda u, lift: Xh(H.feat(np.array([u]), np.array([v]), lift))[0, :2]
        mid = pt(0.0, 0.0)
        far_half = np.linalg.norm(pt(far * hw, -wrap * hw * hw) - mid)
        near_half = np.linalg.norm(pt(-far * hw, -wrap * hw * hw) - mid)
        self.assertTrue(0.35 <= far_half / near_half <= 0.8, far_half / near_half)
        nv = F["nose_v"]
        tip = Xh(H.feat(np.array([0.0]), np.array([nv]), H._bump(np.array([0.0]), np.array([nv]))))[0, :2]
        base = Xh(H.feat(np.array([0.0]), np.array([nv]), 0.0))[0, :2]
        self.assertGreater((tip - base) @ d, 0.02)                        # đầu mũi vượt đường giữa về phía mặt xa
        peak = lambda t: self.an.eye_shapes(F, dict(self.an.EXPR, turn=t))["upper"]
        x_at = lambda up: up[np.argmax(up[:, 1]), 0]
        self.assertGreater(x_at(peak(0.7)), x_at(peak(0.0)))              # đỉnh mí dịch về phía mặt hướng tới
        self.assertLess(x_at(peak(-0.7)), x_at(peak(0.0)))

    def test_back_locks_fork_into_child_locks_over_a_dark_inner_layer(self):
        import numpy as np
        l = next(x for x in self.C.locks if x["kind"] == "back")
        sp = np.stack([np.zeros(34), np.linspace(0, -1.4, 34), np.zeros(34)], axis=1)
        kids, under = self.an.lock_children(sp, l, 0)
        self.assertEqual(len(kids), 2)
        self.assertFalse(under.is_empty)
        tips = [k[1][-1] for k in kids]
        self.assertGreater(abs(tips[0][0] - tips[1][0]), 0.2 * l["w"])    # hai ngọn con toả ra hai bên
        self.assertNotAlmostEqual(tips[0][1], tips[1][1], places=2)        # dài ngắn khác nhau
        for g, lf, rt, sgn in kids:
            self.assertLess(np.linalg.norm(lf[0] - rt[0]), 0.01)           # lọn con mọc ra từ một điểm, không có mép vuông

    def test_open_eye_is_an_almond_with_corners(self):
        S = self.an.eye_shapes(self.C.H.face, dict(self.an.EXPR))
        up, lo = S["upper"], S["lower"]
        hh = self.C.H.face["eye"]["hh"]
        self.assertLess(abs(up[0, 1] - lo[0, 1]), 0.02 * hh)               # hai mí gặp nhau ở khoé trong
        self.assertLess(abs(up[-1, 1] - lo[-1, 1]), 0.02 * hh)             # và ở khoé ngoài
        self.assertGreater(up[-1, 1], up[0, 1])                            # khoé ngoài cao hơn khoé trong
        self.assertGreater(up[:, 1].max(), -lo[:, 1].min())                # mí trên vồng hơn mí dưới
        top_of_iris = S["c"][1] + S["ry"]
        self.assertGreater(top_of_iris, up[:, 1].max())                    # mí trên che một phần đỉnh tròng
        self.assertIn("lower_lash", S)
        E = self.C.H.face["eye"]
        self.assertLess(2 * E["hh"] / (2 * E["hw"]), 0.70)                 # mắt điện ảnh: bề cao dưới 0,7 bề ngang
        self.assertAlmostEqual(2 * (E["u"] - E["hw"]), 2 * E["hw"], delta=0.02)      # hai mắt cách nhau một con mắt
        self.assertAlmostEqual(S["rx"], S["ry"], delta=1e-6)               # nhìn thẳng: tròng mắt tròn

    def test_scarf_tail_never_grows_a_spike_when_seen_edge_on(self):
        # Khung 1 và 5 của cảnh: một đoạn đuôi khăn gần nghiêng cạnh mà sống dải chĩa về máy quay. Mã cũ chia bề ngang cho cos
        # nên mép dải văng ra thành một cái gai dài (mảng khăn kéo xuống tới y = 2,9 và lên tới 5,4).
        for f in (1, 5):
            art, _ = self.turn.art_at(f)
            pts = np.vstack([np.asarray(it["pts"])[:, :2] for it in art.items if it.get("k") == "fill" and it.get("col") == "scarf"])
            self.assertGreater(pts[:, 1].min(), 3.5, f)
            self.assertLess(pts[:, 1].max(), 5.2, f)
            self.assertGreater(pts[:, 0].min(), -0.9, f)

    def test_ear_sits_between_brow_and_nose_and_shows_only_from_the_front_or_side(self):
        an, so, H = self.an, self.so, self.C.H
        E, F = H.s["ear"], H.face
        self.assertAlmostEqual(E["y1"], F["brow"]["v"], delta=0.05)                 # đỉnh tai ngang đường mày
        self.assertAlmostEqual(E["y0"], F["nose_v"], delta=0.03)                    # dái tai ngang chân mũi
        side = an.ear_shapes(H, so.Xf(so.rot_y(-90)), 1)                            # nhìn ngang: mặt bên +x của đầu quay về máy quay
        if side["side_z"] < 0:
            side = an.ear_shapes(H, so.Xf(so.rot_y(90)), 1)
        x0, y0, x1, y1 = side["poly"].bounds
        self.assertTrue(0.40 < (x1 - x0) / (y1 - y0) < 0.70, (x1 - x0) / (y1 - y0))  # vành tai rộng khoảng nửa bề cao
        self.assertGreater(side["front_z"], an.EAR_SHOW)
        back = an.ear_shapes(H, so.Xf(so.rot_y(180)), 1)                            # nhìn từ sau: tai nằm dưới tóc
        self.assertLess(back["front_z"], an.EAR_SHOW)

        def ear_on_top(f):
            """Có mảng da nào được vẽ sau mảng tóc cuối cùng không (tai ló ra trên tóc)."""
            art, _ = self.turn.art_at(f)
            last_hair = max(i for i, it in enumerate(art.items) if it.get("k") == "fill" and it.get("col") == "hair")
            return any(it.get("k") == "fill" and it.get("col") == "skin" for it in art.items[last_hair + 1:])
        self.assertFalse(ear_on_top(10))                                            # khung 10: lưng quay về máy quay
        self.assertTrue(ear_on_top(120))                                            # khung 120: quay lại nhìn, thấy tai bên gần

    def test_hair_on_the_skull_has_parting_lines_from_a_crown(self):
        """Nhìn từ sau, mảng tóc ôm đầu có các nét chia lọn toả từ xoáy tóc, không phải một mảng trơn."""
        an, so, H = self.an, self.so, self.C.H
        art = an.Art()
        xf = so.Xf(so.rot_y(180))
        cap = so.soften(H.cap_loft.moved(xf).facing(), 0.008)
        an._crown(art, H, xf, cap, np.array([0.3, 0.6, 0.74]))
        lines = [it for it in art.items if it["k"] == "line"]
        self.assertGreaterEqual(len(lines), 8)
        W = np.asarray(xf(H.shell(H.hair["crown"]["y"], H.hair["crown"]["lon"])))[:2]
        starts = np.array([min(np.linalg.norm(np.asarray(it["pts"])[[0, -1]] - W, axis=1)) for it in lines])
        self.assertLess(np.median(starts), 0.22)                                    # các nét xuất phát quanh xoáy tóc

    def test_skin_under_the_ear_runs_into_the_neck_when_the_head_is_in_profile(self):
        """Đi thẳng xuống từ dái tai lúc đầu quay ngang: da hàm rồi cổ rồi khăn, không có mảng tóc chen vào giữa (tóc chen
        vào thì góc hàm thành một cục da lơ lửng dưới tai)."""
        from shapely.geometry import Point
        an_, H = self.an, self.C.H
        for f in (72, 73, 74):
            art, info = self.turn.art_at(f)
            er = max((an_.ear_shapes(H, info["Xh"], sd) for sd in (-1, 1)), key=lambda e: e["side_z"])
            xy = np.asarray(er["poly"].exterior.coords)
            lobe = xy[np.argmin(xy[:, 1])]
            fills = [(it["col"], self.so.poly(np.asarray(it["pts"])[:, :2])) for it in art.items if it.get("k") == "fill"]
            seen = []
            for dy in np.arange(0.02, 0.30, 0.01):
                pt, top = Point(lobe[0] + 0.01, lobe[1] - dy), None
                for col, g in fills:
                    if g.is_valid and g.contains(pt):
                        top = col
                seen.append(top)
            self.assertEqual(seen[0], "skin", f)
            self.assertNotIn("hair", seen, f)

    def test_eyes_open_in_two_frames_with_the_brows_already_lifting(self):
        """Khung mở mắt nửa chừng mà mày còn hạ thì đọc thành cái lườm; mày nhấc trước, mí mở trong hai khung."""
        e77, e78, e79 = (self.turn.pose_at(f)[1] for f in (77, 78, 79))
        self.assertEqual(e77["open"], 0)
        self.assertGreaterEqual(e78["open"], 0.5)
        self.assertEqual(e79["open"], 1)
        self.assertGreaterEqual(e78["brow"], 0.4)

    def test_hands_behind_the_back_do_not_vanish_in_one_frame_as_the_body_turns(self):
        """Xếp cả cẳng tay theo điểm giữa thì khi thân xoay ngang, cẳng tay và găng bên xa nhảy ra sau thân trong MỘT khung
        (khung 77 sang 78). Phần găng còn nhìn thấy phải đổi dần qua các khung của đoạn quay."""
        from shapely.geometry import Polygon
        from shapely.ops import unary_union

        def seen(f):
            art, _ = self.turn.art_at(f)
            fills = [(it["col"], Polygon(np.asarray(it["pts"])[:, :2]).buffer(0)) for it in art.items if it["k"] == "fill"]
            mitts = [g for c, g in fills if c == "mitt"]
            box = unary_union(mitts).envelope
            area, over = 0.0, Polygon()
            for c, g in reversed(fills):                   # hình vẽ sau che hình vẽ trước
                g = g.intersection(box)
                if c == "mitt":
                    area += g.difference(over).area
                over = over.union(g)
            return area
        v = [seen(f) for f in range(74, 87)]
        drop = max((a - b) / a for a, b in zip(v, v[1:]))
        self.assertLess(drop, 0.2, [round(x, 4) for x in v])

    def test_sleeve_shadow_tapers_to_nothing_at_both_ends(self):
        """Dải bóng của một khúc tay cắt ngang ở hai đầu đọc thành miếng chữ nhật dán lên tay áo; có taper thì hai đầu nhọn."""
        from shapely.geometry import Point
        so = self.so
        a, b, light = np.array([0.0, 1.0, 0.0]), np.array([0.2, 0.0, 0.0]), np.array([0.7, 0.4, 0.6])
        flat = so.tube_dark(a, b, 0.14, 0.12, light)
        tap = so.tube_dark(a, b, 0.14, 0.12, light, taper=(0.4, 0.4))
        self.assertGreater(flat.area, 0.01)
        self.assertTrue(0.3 * flat.area < tap.area < 0.95 * flat.area)
        for end in (a, b):
            disc = Point(end[:2]).buffer(0.10)
            self.assertGreater(flat.intersection(disc).area, 10 * tap.intersection(disc).area + 1e-9)

    def test_mitten_is_a_round_body_with_a_short_thumb(self):
        """Găng tay liền ngón: thân tròn không gãy góc, ngón cái là một múi ngắn (dài thì đọc thành ngón tay đang chỉ)."""
        art, _ = self.turn.art_at(120)
        mitts = [self.so.poly(np.asarray(it["pts"])[:, :2]) for it in art.items if it.get("k") == "fill" and it.get("col") == "mitt"]
        self.assertTrue(mitts)
        g = max(mitts, key=lambda q: q.area)
        self.assertGreater(g.area / g.convex_hull.area, 0.90)                       # ngón cái không thò ra như một cái que
        q = np.asarray(g.simplify(0.012).exterior.coords)[:-1]
        v1, v2 = q - np.roll(q, 1, axis=0), np.roll(q, -1, axis=0) - q
        turn_ = np.degrees(np.abs(np.arctan2(v1[:, 0] * v2[:, 1] - v1[:, 1] * v2[:, 0], (v1 * v2).sum(axis=1))))
        self.assertLess(turn_.max(), 62.0)                                          # đường bao không có góc nhọn

    def test_face_shape_fits_the_feature_size(self):
        H, F = self.C.H, self.C.H.face
        E = F["eye"]
        xs, ys = np.asarray(H.skull.outline().exterior.coords).T[:2]
        self.assertLess((xs.max() - xs.min()) / (ys.max() - ys.min()), 0.76)        # đầu không bè ngang
        eyes_wide = 2 * float(H.A(E["v"])) / (2 * E["hw"])
        self.assertTrue(3.7 < eyes_wide < 4.5, eyes_wide)                           # mặt ngang mắt rộng khoảng 4 con mắt
        lower = F["nose_v"] / (E["v"] - F["nose_v"])
        self.assertTrue(1.25 < lower < 1.6, lower)                                  # chân mũi-cằm so với mắt-chân mũi
        self.assertAlmostEqual(F["brow"]["v"] - F["nose_v"], F["nose_v"], delta=0.02)   # mày-chân mũi bằng chân mũi-cằm
        A = H.A
        slopes = [(A(b) - A(a)) / (b - a) for a, b in ((0.04, 0.08), (0.08, 0.14), (0.14, 0.20), (0.20, 0.27))]
        self.assertEqual(slopes, sorted(slopes, reverse=True))                      # hàm cong lồi, không phải chữ V thẳng

    def test_iris_stays_round_on_screen_when_the_eyes_look_at_the_camera(self):
        wide = self.an.eye_shapes(self.C.H.face, dict(self.an.EXPR, iris_aspect=1.4))
        self.assertAlmostEqual(wide["rx"] / wide["ry"], 1.4, delta=1e-6)   # mặt co ngang 0,7 thì tròng nới ngang 1,4 lần trên mặt
        for e in (dict(self.an.EXPR), dict(self.an.EXPR, wide=0.9), dict(self.an.EXPR, gaze=(0.6, 0.0), iris_aspect=1.2)):
            S = self.an.eye_shapes(self.C.H.face, e)
            for k in ("iris_rim", "iris_dark", "iris_light", "pupil_halo"):
                for g in getattr(S[k], "geoms", [S[k]]):
                    self.assertEqual(len(g.interiors), 0, k)               # mảng bóng không được là hình có lỗ
            self.assertLess(S["iris_rim"].area, 0.3 * S["iris"].area)

    def test_film_finish_keeps_size_and_leaves_the_face_readable(self):
        import finish
        from PIL import Image, ImageDraw
        turn = self.turn
        art, info = turn.art_at(120)
        cam = turn.T["cam"](120)
        res = (270, 480)
        M, tone = finish.mattes(art, cam, res)
        self.assertIn("skin", M)
        self.assertIn("hair", M)
        self.assertNotIn("blush", M)                                      # má hồng do lớp hoàn thiện vẽ mềm
        alpha = np.zeros((res[1], res[0]), np.uint8)
        for m in M.values():
            alpha |= (m.astype(np.uint8) * 255)
        ch = np.zeros((res[1], res[0], 4), np.uint8)
        ch[..., :3] = (200, 120, 110)
        ch[..., 3] = alpha
        out = finish.composite(ch, art, cam, 120, cam0=turn.T["cam"](1))
        self.assertEqual(out.shape, (res[1], res[0], 3))
        inside = alpha > 0
        self.assertGreater(inside.mean(), 0.15)
        lum = out.astype(float) @ np.array([0.30, 0.59, 0.11])
        self.assertGreater(lum[~inside].mean(), lum[inside].mean())       # ngày tuyết: phông sáng hơn nhân vật
        self.assertLess((lum > 250).mean(), 0.05)                         # không cháy sáng cả khung
        out2 = finish.composite(ch, art, cam, 120, cam0=turn.T["cam"](1))
        np.testing.assert_array_equal(out, out2)                          # cùng khung thì hạt và tuyết giống hệt

    def test_refine_pass_draws_thinner_outlines_in_the_colour_of_each_material(self):
        """Bản hoàn thiện: nét bao của áo, khăn, da mang màu của chính chất liệu (không còn một màu gần đen chung) và
        mảnh hơn bản tô màu; số nét và hình nét không đổi."""
        turn, an = self.turn, self.an
        art, _ = turn.art_at(120)
        pal = turn.palette()
        mats = dict(fill="fill", ink="ink")
        u = turn.T["cam"](1)[2] / turn.RES[0]
        a = turn.strokes_colour(art, pal, mats, u, skip=("blush",))
        b = turn.strokes_colour(art, pal, mats, u, skip=("blush",), refine=True)
        self.assertEqual(len(a), len(b))
        ink = [(x, y) for x, y in zip(a, b) if x["mat"] == "ink"]
        for x, y in ink:
            np.testing.assert_array_equal(x["pts"], y["pts"])
            self.assertLess(float(np.max(y["radius"])), float(np.max(x["radius"])))
        tr = turn.trace_colours(pal)
        cols = {y["color"] for _, y in ink}
        for k in ("coat", "scarf", "skin"):
            self.assertIn(tr[k], cols, k)
            self.assertNotEqual(tr[k], pal["line"], k)
        lum = lambda h: float(an._hx(h) @ np.array([0.30, 0.59, 0.11]))
        for k in ("coat", "scarf", "mitt"):                               # nét màu sẫm hơn màu bóng của chất liệu
            self.assertLess(lum(tr[k]), lum(pal[k][1]), k)
        changed = sum(1 for x, y in ink if x["color"] != y["color"])
        self.assertGreater(changed, 8)

    def test_refine_cast_shadows_fall_only_on_materials_behind_the_caster(self):
        """Bóng đổ thêm của bản hoàn thiện: khăn đổ bóng lên áo, đúng màu bóng của hồ sơ; da và tóc không bị đổi (bóng tóc
        mái trên trán đã có trong hình vẽ); không tầng bóng nào rơi lên chất liệu nằm trước vật đổ bóng."""
        import finish
        turn = self.turn
        art, _ = turn.art_at(120)
        cam = turn.T["cam"](120)
        res = (540, 960)
        M, tone = finish.mattes(art, cam, res)
        pal = turn.palette()
        ch = np.zeros((res[1], res[0], 4), np.uint8)
        for k, m in M.items():
            v = pal.get(k, "#808080")
            ch[m, :3] = (finish._rgb(v if isinstance(v, str) else v[0]) * 255).astype(np.uint8)
            ch[m, 3] = 255
        quiet = dict(rim=0, soft=0, wrap=0, diffusion=0, bloom=0, grain=0, vignette=0, hair_glow=0, blush=0, grade=0,
                     hair_grad=0, ambient=0, glow=0)
        base = finish.composite(ch, art, cam, 120, cam0=turn.T["cam"](1), opts=quiet).astype(int)
        cast = finish.composite(ch, art, cam, 120, cam0=turn.T["cam"](1),
                                opts=dict(quiet, cast=1.0, deep=0.45, pal=pal)).astype(int)
        diff = np.abs(cast - base).sum(axis=2) > 12
        self.assertGreater(int((diff & M["coat"]).sum()), 300)            # khăn và tóc đổ bóng lên áo
        for k in ("skin", "hair", "white", "iris"):
            self.assertEqual(int((diff & M[k]).sum()), 0, k)
        self.assertEqual(int((diff & ~(ch[..., 3] > 0)).sum()), 0)        # phông không đổi
        self.assertTrue((cast <= base + 1).all())                         # chỉ làm tối, không làm sáng
        order = finish.order_map(art, cam, res)
        self.assertGreater(float(order[M["scarf"]].mean()), float(order[M["coat"]].mean()))   # khăn vẽ sau áo: nằm trước
        ys, xs = np.where(diff & M["coat"] & (tone == 0))
        got = cast[ys, xs].mean(axis=0)
        want = finish._rgb(pal["coat"][1]) * 255
        self.assertLess(float(np.abs(got - want).max()), 40.0)            # bóng đổ gần màu bóng của áo trong hồ sơ

    def test_far_eye_is_narrower_in_three_quarter_view(self):
        H, e = self.C.H, self.C.H.face["eye"]
        for yaw in (25, 35, 45):
            Xh = self.an.Xf(self.an.rot_y(yaw), (0, 0, 0))
            H.fcurve = H.face["curve"] + H.face.get("curve_side", 2.2) * (1 - np.cos(np.radians(yaw))) ** 2
            w = {}
            for side in (-1, 1):
                u = side * np.array([e["u"] - e["hw"], e["u"] + e["hw"]])
                p = Xh(H.feat(u, np.full(2, e["v"])))
                w[side] = abs(p[1, 0] - p[0, 0])
            near, far = w[-1], w[1]                       # quay sang phải khung: nửa mặt bên +x là nửa xa
            self.assertLess(far, near, yaw)
            self.assertGreater(far / near, 0.35, f"mắt xa bị ép quá ở {yaw} độ")
        H.fcurve = H.face["curve"]

    def test_shot_is_ten_seconds_and_ends_looking_back(self):
        t = self.turn
        self.assertEqual(t.END / t.FPS, 10)
        self.assertEqual(t.RES, (1080, 1920))
        p0, _ = t.pose_at(1)
        p1, e1 = t.pose_at(t.END)
        self.assertGreater(abs(p0["head_yaw"]), 120, "mở đầu nhìn từ sau lưng")
        self.assertTrue(20 <= p1["head_yaw"] <= 60, "kết thúc ở góc ba phần tư về phía máy quay")
        self.assertGreater(abs(p1["body_yaw"]) - abs(p1["head_yaw"]), 40, "thân quay ít hơn đầu: ngoái lại qua vai")
        self.assertGreater(e1["smile"], 0.6)

    def test_drawn_on_twos_except_the_fast_turn(self):
        t = self.turn
        for f in range(1, t.END + 1):
            h = t.held(f)
            self.assertIn(f - h, (0, 1))
            if t.ONES[0] <= f <= t.ONES[1]:
                self.assertEqual(h, f)
        self.assertEqual(t.held(2), 1)

    def test_hair_and_scarf_never_stretch(self):
        t = self.turn
        S = t.sim()
        chains = self.C.locks + self.C.tails
        for f in (1, 40, 70, 82, 100, 176, 240):
            st = S.frames[f]
            for c, pts in zip(chains, st["locks"] + st["tails"]):
                seg = np.linalg.norm(np.diff(pts, axis=0), axis=1)
                np.testing.assert_allclose(seg, c["seg"], rtol=1e-6, err_msg=f"khung {f}")

    def test_hair_lags_the_head_then_settles(self):
        """Ngọn tóc sau bị bỏ lại khi đầu quay nhanh (lệch xa hình nghỉ) rồi lắng lại ở cuối cảnh."""
        t, C = self.turn, self.C
        S = t.sim()
        back = [i for i, l in enumerate(C.locks) if l["kind"] == "back"]

        def lag(f):
            p, _ = t.pose_at(f)
            Xb, Xh = C.frames(p)
            tg = S.targets(f, Xb, Xh)
            return float(np.mean([np.linalg.norm(S.frames[f]["locks"][i][-1] - tg[i][-1]) for i in back]))

        self.assertGreater(max(lag(f) for f in range(64, 84)), 1.5 * max(lag(50), lag(236)))

    def test_every_frame_builds_a_complete_drawing(self):
        t = self.turn
        for f in (1, 60, 73, 82, 100, 180, 240):
            art, info = t.art_at(f)
            cols = {i["col"] for i in art.items if i["k"] == "fill"}
            self.assertTrue({"hair", "coat", "scarf"} <= cols, f)
            self.assertTrue(any(i["k"] == "shade" for i in art.items), f)
            self.assertTrue(any(i["k"] == "guide" for i in art.items), f"khung {f}: bản phác cần nét dựng")
            if info["facing"] > 0.2:                      # mặt quay về máy quay thì phải có mắt
                self.assertIn("iris" if t.pose_at(t.held(f))[1]["open"] > 0.5 else "skin", cols | {"skin"}, f)
            for i in art.items:
                self.assertTrue(np.isfinite(np.asarray(i["pts"], float)).all(), f)


class TestGreetShot(unittest.TestCase):
    """Cảnh thứ hai của Sao anime: vẫy tay chào lúc chiều tối (studio/greet.py), dựng trên một bản riêng của turn.py."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        import greet
        import turn
        cls.greet, cls.turn = greet, turn

    def test_greet_runs_on_its_own_copy_and_leaves_the_turn_shot_alone(self):
        g, t = self.greet, self.turn
        self.assertIsNot(g.B, t)
        self.assertEqual((t.NAME, g.B.NAME), ("turn", "greet"))
        self.assertEqual(t.T["head_yaw"](1), 150)                         # cảnh turn vẫn mở đầu quay lưng
        self.assertEqual((t.held(10), t.held(61)), (9, 61))
        self.assertIsNone(t.PAL_LOOK)
        self.assertEqual(t.LOOK, {})
        self.assertEqual((g.held(10), g.held(80), g.held(150)), (9, 80, 149))   # nhận ra và vung tay vẽ từng khung
        self.assertTrue(g.B.SCRIPT.endswith("greet.py"))

    def test_eyes_lead_the_head_when_she_notices(self):
        T = self.greet.T
        self.assertGreater(T["gaze"](59)[0], 0.5)                         # mắt đã liếc về phía máy quay
        self.assertLess(abs(T["head_yaw"](59) - T["head_yaw"](54)), 4.0)  # đầu chưa quay
        self.assertGreater(T["head_yaw"](72) - T["head_yaw"](60), 40.0)   # rồi đầu quay theo

    def test_waving_arm_is_raised_drawn_on_top_and_swings_then_settles(self):
        g = self.greet
        sh_y = g.character().B["shoulder"][1]
        p0, _ = g.pose_at(40)
        self.assertFalse(p0["arms"][g.SIDE]["top"])                       # lúc chờ: tay còn chắp sau lưng
        self.assertAlmostEqual(p0["arms"][g.SIDE]["w"][1], g.an.POSE["hand_y"], places=6)
        xs = []
        for f in range(g.WAVE0, g.WAVE1 + 1):
            a = g.pose_at(f)[0]["arms"][g.SIDE]
            self.assertTrue(a["top"])
            self.assertGreater(a["w"][1], sh_y + 0.1, f)                  # cổ tay cao hơn vai suốt đoạn vẫy
            xs.append(a["w"][0])
        xs = np.asarray(xs) - np.mean(xs)
        self.assertGreaterEqual(int((np.diff(np.sign(xs)) != 0).sum()), 8)    # năm nhịp vẫy: ít nhất tám lần đổi chiều
        amp = lambda a, b: float(np.ptp([g.pose_at(f)[0]["arms"][g.SIDE]["w"][0] for f in range(a, b)]))
        self.assertLess(amp(210, 240), 0.3 * amp(110, 142))               # cuối cảnh nhịp vẫy đã lắng
        # bàn tay đi sau cẳng tay: góc gập cổ tay đổi dấu sau khi cẳng tay đổi chiều, không cùng lúc
        flop = [g.pose_at(f)[0]["arms"][g.SIDE]["flop"] for f in range(110, 142)]
        self.assertGreater(float(np.ptp(flop)), 15.0)
        art, _ = g.art_at(190)                                            # khung mắt mở (đoạn giữa mắt nhắm cười)
        fills = [i["col"] for i in art.items if i["k"] == "fill"]
        last = lambda c: max(i for i, x in enumerate(fills) if x == c)
        self.assertGreater(last("mitt"), last("scarf"))                   # găng của tay vẫy vẽ sau khăn và đầu
        self.assertGreater(last("mitt"), last("iris"))

    def test_dusk_colour_set_is_derived_not_tinted(self):
        import finish
        g, t = self.greet, self.turn
        base, dusk = t.palette(), g.palette()
        hx = finish._rgb
        self.assertEqual(base["skin"][0], t.character().pal["skin"][0])   # bảng gốc không bị sửa
        for k in ("skin", "coat", "scarf", "hair"):
            lit, sh = hx(dusk[k][0]), hx(dusk[k][1])
            self.assertLess(float(sh @ [0.30, 0.59, 0.11]), float(lit @ [0.30, 0.59, 0.11]), k)
            self.assertGreater(lit[0] / max(lit[2], 1e-3), hx(base[k][0])[0] / max(hx(base[k][0])[2], 1e-3), k)   # phần sáng ấm hơn
            self.assertLess(sh[0] / max(sh[2], 1e-3), lit[0] / max(lit[2], 1e-3), k)                              # phần bóng lạnh hơn
        s = hx(dusk["skin"][1])
        self.assertGreater(s[0], s[2])                                    # bóng trên da vẫn ngả hồng, không xanh tím
        self.assertEqual(dusk["glint"], base["glint"])

    def test_dusk_background_is_darker_than_day_and_has_warm_lamps(self):
        import finish
        cam = self.greet.T["cam"](1)
        res = (270, 480)
        day = finish.background(cam, cam, res, "day")
        dusk = finish.background(cam, cam, res, "dusk")
        lum = lambda a: a @ np.array([0.30, 0.59, 0.11], np.float32)
        self.assertLess(float(lum(dusk).mean()), 0.8 * float(lum(day).mean()))
        self.assertGreater(float(dusk[:60, :, 2].mean()), float(dusk[:60, :, 0].mean()) + 0.08)      # đỉnh trời xanh chàm
        warm = (lum(dusk) > 0.75) & (dusk[..., 0] > dusk[..., 2] + 0.15)
        self.assertGreater(int(warm.sum()), 150)                          # đèn: đốm sáng ấm
        self.assertLess(int(((lum(day) > 0.75) & (day[..., 0] > day[..., 2] + 0.15)).sum()), 20)

    def test_key_light_comes_from_the_lantern_that_is_visible_in_frame(self):
        import finish
        g = self.greet
        self.assertEqual(g.LOOK_NAME, "lamp")
        lamp = np.asarray(finish.NEAR_LAMP["pos"], float)
        to_lamp = lamp - np.array([0.2, 5.3, 0.1])                        # từ mặt nhân vật tới đèn
        self.assertGreater(float(g.LIGHT @ (to_lamp / np.linalg.norm(to_lamp))), 0.93)
        cam, res = g.T["cam"](1), (270, 480)
        bg = finish.background(cam, cam, res, "dusk_lamp")
        sc = res[0] / cam[2]
        x, y = int((lamp[0] - cam[0]) * sc + res[0] / 2), int(res[1] / 2 - (lamp[1] - cam[1]) * sc)
        self.assertTrue(0 < x < res[0] and 0 < y < res[1])                # đèn nằm trong khung
        lum = lambda im: im @ np.array([0.30, 0.59, 0.11], np.float32)
        patch = lum(bg)[y - 6:y + 7, x - 5:x + 6]                         # kính đèn (có nan khung tối chạy qua giữa)
        self.assertGreater(float(patch.max()), 0.92)                      # kính đèn là chỗ sáng nhất
        self.assertGreaterEqual(float(patch.max()), float(lum(bg).max()) - 0.03)
        plain = lum(finish.background(cam, cam, res, "dusk"))
        self.assertLess(float(plain[y - 6:y + 7, x - 5:x + 6].max()), 0.6)

    def test_lamp_light_falls_off_down_the_coat_and_shadows_fall_away_from_the_lamp(self):
        import finish
        import preview
        g = self.greet
        f, res = 128, (270, 480)
        art, _ = g.art_at(f)
        cam = g.T["cam"](f)
        M, tone = finish.mattes(art, cam, res)
        alpha = np.clip(sum(m.astype(np.float32) for m in M.values()), 0, 1)
        rgb = np.asarray(preview.render(art, g.palette(), cam, size=res, bg="#000000").convert("RGB"))
        ch = np.dstack([rgb, (alpha * 255).astype(np.uint8)])
        base = dict(finish.REFINE, pal=g.palette(), **finish.DUSK_LAMP)
        lum = lambda im: im.astype(np.float32) @ np.array([0.30, 0.59, 0.11], np.float32)
        on = lum(finish.composite(ch, art, cam, f, opts=base))
        off = lum(finish.composite(ch, art, cam, f, opts=dict(base, lamp=None)))
        lit = M["coat"] & (tone == 0)
        rows = np.where(lit.any(axis=1))[0]
        cut = rows[0] + (rows[-1] - rows[0]) // 3
        top, low = lit.copy(), lit.copy()
        top[cut:] = False
        low[:rows[-1] - (rows[-1] - rows[0]) // 3] = False
        r_top = float(on[top].mean() / off[top].mean())
        r_low = float(on[low].mean() / off[low].mean())
        self.assertGreater(r_top, r_low + 0.12)                           # gần đèn sáng hơn hẳn gấu áo
        # bóng khối của thân áo nằm ở nửa xa đèn (đèn ở bên trái khung)
        sh = M["coat"] & (tone == 1)
        cx = np.where(M["coat"].any(axis=0))[0].mean()
        xs = np.where(sh)[1]
        self.assertGreater(float((xs > cx).mean()), 0.6)

    def test_60_fps_output_draws_every_frame_at_its_own_time(self):
        g, t = self.greet, self.turn
        B = g.B
        self.assertEqual((t.n_out(), t.tf(7), t.out_fps()), (240, 7, 24))     # cảnh 24 khung/giây không đổi
        try:
            B.OUT_FPS = 60
            self.assertEqual((B.n_out(), B.out_fps()), (600, 60))
            self.assertEqual(B.tf(1), 1.0)
            self.assertAlmostEqual(B.tf(251), 101.0)                      # 250 khung xuất = 100 khung của trục 24
            self.assertEqual(B.held(10.4), 10.4)                          # không giữ hình
            a, _ = B.art_at(B.tf(251))
            B.OUT_FPS = None
            b, _ = B.art_at(101)
            self.assertEqual(len(a.items), len(b.items))
            self.assertTrue(all(np.allclose(np.asarray(x["pts"]), np.asarray(y["pts"])) for x, y in zip(a.items, b.items)))
            B.OUT_FPS = 60
            w = [g.pose_at(B.tf(n))[0]["arms"][g.SIDE]["w"][1] for n in range(226, 232)]   # đoạn vung tay lên
            self.assertTrue(all(y1 > y0 for y0, y1 in zip(w, w[1:])))     # mỗi khung xuất tay lên cao thêm một chút
            self.assertIn("60fps", B.frames_dir("refine", False))
        finally:
            B.OUT_FPS = None
        self.assertNotIn("60fps", B.frames_dir("refine", False))
        s0, s1, sm = B.sim_state(120), B.sim_state(121), B.sim_state(120.5)
        self.assertTrue(np.allclose(sm["locks"][0], (s0["locks"][0] + s1["locks"][0]) / 2))

    def test_film_proportion_figure_is_about_seven_heads_and_the_anime_one_is_untouched(self):
        import anime as an
        import solid as so
        g, t = self.greet, self.turn
        C, C6 = g.character(), t.character()
        self.assertEqual((g.CHAR, C6.hs), ("sao_film", 1.0))              # cảnh quay đầu vẫn dùng Sao 6 đầu
        heads = (C.B["chin_y"] + C.hs) / C.hs
        self.assertTrue(6.7 < heads < 7.2, heads)
        neck = (C.B["chin_y"] - C.B["shoulder"][1] - C.B["arm_r"][0]) / C.hs      # cằm xuống đỉnh vai: khoảng 1/3 đầu, không phải nửa đầu
        self.assertTrue(0.25 < neck < 0.40, neck)
        Xb, Xh = C.frames(an.POSE)
        skull = C.H.skull.moved(Xh).outline()
        x0, y0, x1, y1 = skull.bounds
        self.assertAlmostEqual(y0, C.B["chin_y"], delta=0.03)             # cằm giữ nguyên chỗ, đầu nhỏ lại
        self.assertAlmostEqual(y1 - y0, C.hs, delta=0.04)
        self.assertGreater(2 * (C.B["shoulder"][0] + C.B["arm_r"][0]) / (x1 - x0), 1.9)   # vai rộng gần gấp đôi đầu
        # phép dời hình có tỉ lệ: nghịch đảo và hợp thành đúng
        A = so.Xf(so.rot_y(30), (0.2, 1.0, -0.4), 0.84)
        Bx = so.Xf(so.rot_x(-20), (0.1, -0.3, 0.5), 1.0)
        q = np.array([[0.3, -0.2, 0.9], [1.0, 2.0, 3.0]])
        self.assertTrue(np.allclose(A.inv(A(q)), q))
        self.assertTrue(np.allclose((A @ Bx)(q), A(Bx(q))))
        self.assertAlmostEqual(float(np.linalg.norm(A.dir((0, 0, 1)))), 1.0)
        # khăn: một đầu rủ trước ngực có nút ở gốc; cổ lộ ra dưới cằm
        self.assertGreater(C.B["scarf_tails"][0]["at"][2], 0.2)
        self.assertEqual(C.B["scarf_knot"]["tail"], 0)
        art, _ = g.art_at(220)
        fills = [(i["col"], np.asarray(i["pts"])) for i in art.items if i["k"] == "fill"]
        neck = [pts for col, pts in fills if col == "skin"][0]
        scarf_top = max(pts[:, 1].max() for col, pts in fills if col == "scarf")
        self.assertGreater(float(neck[:, 1].max()), scarf_top + 0.02)

    def test_raised_sleeve_is_one_piece_and_hair_has_a_form_shadow(self):
        g = self.greet
        C = g.character()
        self.assertTrue(C.B.get("sleeve2"))
        self.assertIsNotNone(C.H.hair.get("form_shadow"))
        art, _ = g.art_at(96)
        shades = [np.asarray(i["pts"]) for i in art.items if i["k"] == "shade" and i["col"] == "hair" and i["tone"] == "sh"]
        fills = [np.asarray(i["pts"]) for i in art.items if i["k"] == "fill" and i["col"] == "hair"]

        def area(p):
            x, y = p[:, 0], p[:, 1]
            return 0.5 * abs(float(np.dot(x, np.roll(y, -1)) - np.dot(y, np.roll(x, -1))))
        big = max(area(p) for p in shades)
        self.assertGreater(big, 0.04)                                     # một mảng bóng lớn, không chỉ các dải mảnh dọc lọn
        # bóng khối nằm ở phía KHUẤT đèn (đèn ở trên bên trái): các mảng bóng lớn ở bên phải mặt nhiều hơn bên trái rõ rệt
        # (bên trái vẫn có bóng: các lọn rủ sau lưng, dưới bóng của đầu)
        face = max((np.asarray(i["pts"]) for i in art.items if i["k"] == "fill" and i["col"] == "skin"), key=area)
        cx = float(face[:, 0].mean())
        bigs = [p for p in shades if area(p) > 0.01]
        left = sum(area(p) for p in bigs if p[:, 0].mean() < cx)
        right = sum(area(p) for p in bigs if p[:, 0].mean() > cx)
        self.assertGreater(right, left * 1.2)
        self.assertTrue(fills)
        # bóng tóc trong cảnh chiều tối không gần đen: sáng hơn nét viền rõ rệt
        pal = g.B.palette()
        lum = lambda h: sum(int(h.lstrip("#")[i:i + 2], 16) * w for i, w in zip((0, 2, 4), (0.299, 0.587, 0.114)))
        self.assertGreater(lum(pal["hair"][1]), 43)

    def test_scarf_end_comes_out_from_under_a_wrap_and_the_raised_arm_drags_the_coat(self):
        g = self.greet
        C = g.character()
        # nút khăn là một VÒNG DẢI quấn ngang bó khăn (không phải cục nút tròn), hai đầu khăn dài ngắn khác nhau chui ra từ đó
        self.assertEqual((C.B["scarf_knot"]["kind"], C.B["scarf_knot"]["shape"]), ("knot", "band"))
        self.assertGreater(C.B["scarf_knot"]["r"][0], C.B["scarf_knot"]["r"][1] * 1.4)
        tails = C.B["scarf_tails"]
        self.assertEqual(len(tails), 2)
        self.assertGreater(tails[0]["len"], tails[1]["len"] * 1.8)
        self.assertIn("scarf_turn", C.B)                                  # vòng khăn có hai lớp chồng nhau
        seen = []
        orig = type(g.art_at(1)[0]).line

        def line(art, pts, **kw):
            seen.append((kw.get("col"), kw.get("zone"), len(np.asarray(pts))))
            return orig(art, pts, **kw)
        Art = type(g.art_at(1)[0])
        Art.line = line
        try:
            g.art_at(220)
            up = [x for x in seen if x == ("coat_trace", (0.15, 0.5), 9)]
            seen.clear()
            g.art_at(20)
            down = [x for x in seen if x == ("coat_trace", (0.15, 0.5), 9)]
        finally:
            Art.line = orig
        self.assertEqual((len(up), len(down)), (3, 0))                    # nếp kéo chỉ có khi tay giơ lên

    def test_film_face_has_a_lit_neck_a_narrow_fringe_shadow_and_a_broken_hair_outline(self):
        from shapely.geometry import Polygon
        from shapely.ops import unary_union
        g, t = self.greet, self.turn
        C = g.character()
        film = C.H.face["film"]
        self.assertTrue(film["tufts"] and film["bang_cast"] < 0.05 and C.B["neck_light"])
        self.assertNotIn("film", t.character().H.face)                    # nhân vật của cảnh quay đầu không đổi
        art, info = g.art_at(220)
        items = art.items
        k = next(i for i, it in enumerate(items) if it["k"] == "fill" and it.get("col") == "skin")      # cổ là mảng da đầu tiên
        neck = Polygon(np.asarray(items[k]["pts"])).buffer(0)
        dark = []
        for it in items[k + 1:]:
            if it["k"] != "shade" or it.get("col") != "skin":
                break
            dark.append(Polygon(np.asarray(it["pts"])).buffer(0))
        shaded = unary_union(dark).intersection(neck).area / neck.area
        self.assertTrue(0.25 < shaded < 0.92, shaded)                     # cổ có bên sáng bên tối, không tô bóng kín
        # đường bao tóc: mảng tóc không còn lồi trơn như mũ (túm tóc làm tỉ lệ diện tích / bao lồi giảm)
        hair = unary_union([Polygon(np.asarray(it["pts"])).buffer(0) for it in items if it["k"] == "fill" and it.get("col") == "hair"])
        top = hair.intersection(Polygon([(-9, info["head"].centroid.y), (9, info["head"].centroid.y), (9, 9), (-9, 9)]))
        C.H.face["film"] = dict(film, tufts=[])
        try:
            art0, _ = g.art_at(220)
        finally:
            C.H.face["film"] = film
        hair0 = unary_union([Polygon(np.asarray(it["pts"])).buffer(0) for it in art0.items if it["k"] == "fill" and it.get("col") == "hair"])
        top0 = hair0.intersection(Polygon([(-9, info["head"].centroid.y), (9, info["head"].centroid.y), (9, 9), (-9, 9)]))
        self.assertLess(top.area / top.convex_hull.area, top0.area / top0.convex_hull.area - 0.002)

    def test_self_review_measures_first_and_never_passes_a_region_unseen(self):
        sys.path.insert(0, str(ROOT / "studio"))
        import review
        g, t = self.greet, self.turn
        sp = review.spec()
        film = review.judge(review.measure(g.character()), sp)
        self.assertTrue(all(v["ok"] for v in film.values()), {k: v["value"] for k, v in film.items() if not v["ok"]})
        old = review.judge(review.measure(t.character()), sp)             # hình 6 đầu trượt đúng các mục người dùng chê
        self.assertFalse(old["heads_tall"]["ok"])
        self.assertFalse(old["shoulder_width_heads"]["ok"])
        box, fm = review.frame_boxes(g, 220)
        self.assertEqual(set(box), {"face_hair", "neck_scarf", "shoulders_torso", "arms_hands"})
        self.assertGreater(fm["neck_visible_heads"], sp["frame_measures"]["neck_visible_heads"]["min"])
        self.assertLess(fm["neck_visible_heads"], sp["frame_measures"]["neck_visible_heads"]["max"])
        px = review.to_px(box["face_hair"], g.T["cam"](220), (1080, 1920))
        self.assertTrue(0 <= px[0] < px[2] <= 1080 and 0 <= px[1] < px[3] <= 1920)
        rec = dict(measures=film, frames={"220": dict(measures={}, regions={
            "neck_scarf": dict(image="x.png", verdict=None, note=""), "whole": dict(image="y.png", verdict="pass", note="")})})
        self.assertEqual(len(review.summary(rec)), 1)                     # vùng chưa soi thì chưa xong
        rec["frames"]["220"]["regions"]["neck_scarf"]["verdict"] = "fail"
        self.assertEqual(len(review.summary(rec)), 1)
        rec["frames"]["220"]["regions"]["neck_scarf"]["verdict"] = "unknown"
        self.assertEqual(len(review.summary(rec)), 1)                     # chưa rõ cũng chưa xong
        rec["frames"]["220"]["regions"]["neck_scarf"]["verdict"] = "pass"
        self.assertEqual(review.summary(rec), [])
        past = review.history("greet", "shoulders_torso")                 # nhật ký duyệt: lời người duyệt giữ nguyên văn
        self.assertTrue(past and all(r["reviewer_words"] or r["cause"] for r in past))
        self.assertTrue(all(set(r["regions"]) <= set(review.REGIONS) for r in review.history()))


class TestPencilSketch(unittest.TestCase):
    """Phác chì (studio/sketch.py): nét có lực tay, gạch bóng không tràn, dáng cong trơn."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        import sketch
        cls.k = sketch

    def test_stroke_lifts_at_both_ends(self):
        P = self.k.Paper()
        P.line("200,400 500,400 800,400", 6, .9, (.3, .3), wob=0)
        ss = self.k.SS
        width = [int((P.g[:, x * ss] > .2).sum()) for x in (215, 500, 785)]
        self.assertGreater(width[1], width[0])
        self.assertGreater(width[1], width[2])

    def test_hatching_stays_inside_the_clip_shape(self):
        P, ss = self.k.Paper(), self.k.SS
        P.hatch("200,300! 700,300! 700,700! 200,700!", clip="200,300! 450,300! 450,700! 200,700!")
        self.assertGreater(P.g[310 * ss:690 * ss, 210 * ss:440 * ss].max(), .1)
        self.assertLess(P.g[:, 460 * ss:].max(), .02)

    def test_pose_curve_has_no_kink(self):
        y = np.arange(860.0, 1920.0, 4)
        x = self.k.body_warp(np.stack([np.full_like(y, 480), y], 1))[:, 0]
        self.assertLess(np.abs(np.diff(x, 2)).max(), .12)                  # không gãy khúc cùng độ cao trên mọi nét
        self.assertGreater(x[y == 1080][0] - x[y == 1500][0], 40)          # lồng ngực và hông lệch hai phía

    def test_turned_face_keeps_its_construction(self):
        import sketch_face as sf
        for name, f in sf.FACES.items():
            with self.subTest(face=name):
                h = sf.Head(f)
                w = f.eye_w / 2
                x = lambda u, y: float(h.turn(u, y))
                near = x(f.eye_x + w, f.eye_y) - x(f.eye_x - w, f.eye_y)
                far = x(-f.eye_x + w, f.eye_y) - x(-f.eye_x - w, f.eye_y)
                self.assertLess(far, near * .95)                           # mắt xa hẹp hơn mắt gần
                edge = h.far_edge()
                at = lambda y: np.interp(y, edge[:, 1], edge[:, 0])
                cx = -f.eye_x + 2.5 + (f.eye_w - 46) * .30                 # tâm mắt xa như draw_eye đặt
                self.assertGreater(x(cx - w * .88, f.eye_y - 3), at(f.eye_y - 3) - .5)   # đuôi mắt xa không lòi khỏi viền má
                self.assertLess(x(0, f.mouth_y), x(0, f.eye_y) + 1)        # trục mũi miệng ngả về phía quay


class TestCutout(unittest.TestCase):
    """Hình có sẵn -> cử động (studio/cutout.py). Hình nguồn không ở trong git, nên chỉ kiểm phần chuyển động."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        try:
            import cutout
        except ImportError as e:
            raise unittest.SkipTest(str(e))
        cls.c = cutout

    def test_starts_and_ends_at_rest(self):
        for t in (0.0, 4.0):
            p = self.c.pose(t, 4.0)
            for k in ("fore", "hand", "tips", "sway"):
                self.assertAlmostEqual(p[k], 0, places=3)

    def test_wave_is_smooth_and_uneven(self):
        import numpy as np
        for T in (4.0, 10.0):
            v = np.array([self.c.pose(i / 60, T)["fore"] for i in range(int(T * 60))])
            self.assertLess(np.abs(np.diff(v)).max(), 1.6)
            self.assertGreater(np.ptp(v), 10)
            turn = np.where(np.diff(np.sign(np.diff(v))) != 0)[0]
            self.assertGreater(np.ptp(np.diff(turn)), 1)

    def test_blink_closes_fully_and_briefly(self):
        k = [self.c.lid(i / 60, 4.0) for i in range(240)]
        self.assertGreater(max(k), .95)
        self.assertLess(sum(x > .02 for x in k), 20)
        self.assertEqual(k[0], 0)
        self.assertEqual(k[-1], 0)

    def test_warp_of_nothing_keeps_the_picture(self):
        import numpy as np
        c = self.c
        im = np.zeros((c.H, c.W, 4), np.float32)
        im[600:900, 400:700] = 200
        (y0, y1, x0, x1), p = c.warp(im, lambda x, y: (0 * x, 0 * y))
        self.assertLess(np.abs(p - im[y0:y1, x0 - c.SHIFT:x1 - c.SHIFT]).max(), 1)


class TestCutoutThreeQuarter(unittest.TestCase):
    """Sao góc 3/4 (studio/cutout34.py): bản riêng của bộ cắt lớp, chỉ kiểm phần chuyển động."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        try:
            import cutout
            import cutout34
        except ImportError as e:
            raise unittest.SkipTest(str(e))
        cls.c, cls.m = cutout, cutout34

    def test_does_not_touch_the_wave_shot(self):
        self.assertAlmostEqual(self.c.K, 1080 / 756)
        self.assertIsNone(self.c.SKIN)
        self.assertEqual(self.c.ARCH, 1.0)
        self.assertIsNot(self.m.c, self.c)

    def test_eyes_open_at_both_ends_and_rest_closed_in_the_gust(self):
        self.assertEqual(self.m.lid(0, 6.0), 0)
        self.assertLess(self.m.lid(6.0, 6.0), .01)
        self.assertGreater(self.m.lid(3.2, 6.0), .99)
        g = [self.m.gust(i / 60, 6.0) for i in range(361)]
        self.assertTrue(120 < g.index(max(g)) < 260)
        self.assertLess(max(abs(b - a) for a, b in zip(g, g[1:])), .02)

    def test_curve_passes_through_its_points(self):
        q = self.m.curve([(0, 0), (3, 4), (6, 0)])
        for x, y in ((0, 0), (3, 4), (6, 0)):
            self.assertLess(min((a - x) ** 2 + (b - y) ** 2 for a, b in q), .02)


class TestKeyDrawing(unittest.TestCase):
    """Khung khoá vẽ tay (studio/keydraw.py): đường viền đặt điểm bằng mắt, mặt lấy từ bộ khung."""

    @classmethod
    def setUpClass(cls):
        sys.path.insert(0, str(ROOT / "studio"))
        import keydraw
        cls.k = keydraw

    def test_marked_points_stay_sharp_and_the_rest_is_smooth(self):
        def sharpest(p):
            d = np.diff(np.vstack([p, p[:2]]), axis=0)
            d = d[np.linalg.norm(d, axis=1) > 1e-6]
            a = np.arctan2(d[:, 1], d[:, 0])
            return np.degrees(np.abs((np.diff(a) + np.pi) % (2 * np.pi) - np.pi)).max()
        square = "100,100{0} 300,100{0} 300,300{0} 100,300{0}"
        self.assertGreater(sharpest(self.k.path(square.format("!"))), 80)
        self.assertLess(sharpest(self.k.path(square.format(""))), 30)

    def test_pose_moves_the_hips_and_keeps_the_head(self):
        k = self.k
        head = np.array([[300.0, 500.0], [520.0, 800.0]])
        self.assertTrue(np.allclose(k.pose_warp(head), head))              # mặt đã duyệt không bị xê dịch
        ribs, hips = (k.pose_warp(np.array([[430.0, y]]))[0, 0] - 430 for y in (1150.0, 1540.0))
        self.assertGreater(ribs, 15)                                       # lồng ngực giãn về phía tay giơ
        self.assertLess(hips, -15)                                         # hông trụ nhô về phía kia: thân có đường cong
        belt = k.pose_warp(np.array([[274.0, 1330.0], [578.0, 1330.0]]))
        self.assertGreater(belt[1, 1] - belt[0, 1], 25)                    # đai dốc xuống phía tay giơ, ngược với đường vai

    def test_hand_placed_light_stays_inside_its_shape(self):
        k = self.k
        sh = k.Sheet()
        g = sh.shape("300,300! 500,300! 500,500! 300,500!", "coat", lit=("200,200 200,600 340,600 340,200",), outline=False)
        im = np.asarray(sh.im.resize((k.W, k.H)))
        self.assertEqual(tuple(im[400, 260]), (0, 0, 0, 0))                # mảng sáng không tràn ra ngoài
        self.assertNotEqual(tuple(im[400, 320]), tuple(im[400, 460]))      # mép về phía đèn sáng, phần còn lại ở tông bóng
        self.assertTrue(g.is_valid)


if __name__ == "__main__":
    unittest.main()
