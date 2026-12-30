"""Test cho phần không cần model: chia đoạn lời nói, BM25, RRF, đọc ghi chú.
Chạy từ cineweave/learn:  python -m unittest discover -s tests
"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parent.parent
from cineweave.animation import paths as _paths  # noqa: E402

sys.path.insert(0, str(_paths.FILMS))             # các phim: films/<tên>.py
sys.path.insert(0, str(ROOT))                     # tên cũ (bản chuyển tiếp): mem3, studio/*, tools/*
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

    def test_sets_and_props_have_records(self):
        """Bối cảnh và đạo cụ là asset có hồ sơ: phim chỉ gọi tên, không vẽ lại nền hay đạo cụ trong file phim."""
        import inspect
        import props
        import sets
        from mem3 import store
        kinds = {(d["kind"], d["id"]) for d in store.read_assets()}
        for want in (("set", "winter_night"), ("prop", "snowman"), ("prop", "street_lamp")):
            self.assertIn(want, kinds)
        S = sets.load("winter_night")
        self.assertEqual(tuple(S.lamp), (self.short.LAMP_X, self.short.LAMP_Y))
        self.assertAlmostEqual(S.lamp_top[1] - S.lamp[1], props.LAMP["proportions"]["bulb_h"])
        self.assertEqual(sets.load("winter_night", lamp=None).light(0.0).w, 0.0)   # không cột đèn: chỉ còn ánh trăng
        src = inspect.getsource(self.short)
        for word in ("gp_object(", "gradient_rect(", "def draw_snowman", "def build_background"):
            self.assertNotIn(word, src)

    def test_film_flow_checks_a_film(self):
        """Quy trình chung (film.py): phim hiện có và khung mẫu đều qua bước kiểm tra; lỗi nối cảnh bị bắt."""
        import types
        import film
        import film_template
        self.assertEqual(film.check(self.short), [])
        self.assertEqual(film.check(film_template), [])
        bad = types.SimpleNamespace(NAME="bad", FPS=24, SHOTS=[("a", 1, 10), ("b", 12, 20)], END=20, BOARD=[(30, "x", "")],
                                    TEXTS=[("t", 5, 40, 0.5, 60, 0.5)])
        self.assertEqual(len(film.check(bad)), 3)
        self.assertEqual(film.shot_at(self.short.SHOTS, 109), ("s2", 0, 108))
        self.assertTrue(film.out(self.short, "mp4", True).endswith("short_draft.mp4"))

    def test_gift_film_swaps_outfit_on_the_beat(self):
        """Phim thứ hai: đổi trang phục đúng khung chớp sáng, không đổi chỗ đứng, xương vẫn cứng ở cả hai bộ."""
        import cast
        import film
        import gift
        self.assertEqual(film.check(gift), [])
        sao, prints = gift.tracks()
        self.assertEqual({sao[f][1] for f in range(1, gift.SWAP)}, {"winter"})
        self.assertEqual({sao[f][1] for f in range(gift.SWAP, gift.END + 1)}, {"elf"})
        self.assertEqual(gift.SWAP % gift.BEAT, 0)                           # chớp sáng rơi đúng phách
        self.assertEqual(gift.END, 18 * gift.BAR)                            # phim dài đúng 18 ô nhịp của bản nhạc
        elf = cast.load("sao", "elf")
        want = elf.P
        for f in (300, 352, 378, 424, 464, 596, 700):
            m = elf.measure(sao[f][0])
            for k, v in m.items():
                base = k.rsplit("_", 1)[0]
                if base in ("upper_arm", "forearm", "thigh", "shin"):
                    self.assertAlmostEqual(v, want[base], places=6, msg=f"{k} ở khung {f}")
            for key in "nf":
                self.assertGreaterEqual(sao[f][0]["foot_" + key][1], -1e-9)

    def test_pose_issues_catch_visible_arm_faults(self):
        """Độ dài xương đúng chưa đủ: phép kiểm tra dáng phải bắt được các lỗi tay mà người xem thấy."""
        import cast
        elf = cast.load("sao", "elf")
        base = dict(turn=0.0, knees=None, far_mid=1.0, near_mid=1.0)
        self.assertEqual(cast.pose_issues(elf, elf.pose(base)), [])
        found = lambda **kw: " | ".join(cast.pose_issues(elf, elf.pose(dict(base, **kw))))
        self.assertIn("khác lớp", found(far_mid=0.0))                         # một tay sau thân, một tay trước thân
        self.assertIn("vắt sang bên kia", found(arm_f=(-176.0, -56.0)))      # tay bắt chéo qua ngực
        flip = cast.pose_issues(elf, elf.pose(dict(base, arm_f=(-60.0, 0.0))), prev=elf.pose(dict(base, arm_f=(-60.0, -120.0))))
        self.assertTrue(any("lật chiều" in m for m in flip))
        self.assertIn("đè lên mặt", found(far_mid=0.0, near_mid=0.0, front=1.0, arm_n=(120.0, 60.0)))
        jerk = cast.pose_issues(elf, elf.pose(dict(base, arm_f=(40.0, 60.0))), prev=elf.pose(base))
        self.assertTrue(any("giật" in m for m in jerk))

    def test_dance_film_loops_without_a_seam(self):
        """Phim nhảy lặp vòng: khung cuối nối về khung đầu, tay không lỗi ở mọi khung, nhạc dài đúng một vòng."""
        import os
        import tempfile
        import wave
        import dance
        import film
        self.assertEqual(film.check(dance), [])
        self.assertEqual(dance.END, sum(n * fpb for n, fpb in dance.SEGS))    # chậm + trống chuyển + cao trào
        self.assertLess(dance.SEGS[2][1], dance.SEGS[0][1])                  # cao trào nhanh hơn đoạn chậm
        self.assertEqual(dance.SEGS[-1][1], dance.SEGS[0][1])                # ô kết về lại nhịp chậm của đầu vòng
        self.assertEqual(dance.beat_frame(0), 1)
        self.assertAlmostEqual(dance.unit_at(dance.beat_frame(dance.C0)), dance.C0 * 10.0)
        keys = dance.beat_keys()
        self.assertEqual(len(keys), dance.NB)
        for k in keys:                                                       # góc tay nằm trong khoảng nội suy thẳng
            self.assertTrue(all(-180 <= v < 180 for v in k["arm_f"]) and all(0 <= v < 360 for v in k["arm_n"]))
        with tempfile.TemporaryDirectory() as d:
            w = wave.open(dance.audio(os.path.join(d, "a.wav")))
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), dance.END / dance.FPS, places=3)

    def test_crawler_cleans_posts_and_reads_only_open_sources(self):
        import crawl
        t = crawl.text('<p>Use <b>Noise</b> &amp; Build.</p><ul><li>one</li><li>two</li></ul>'
                       '<pre><code>gp.layers.new("ink")</code></pre><img src="x" alt="graph">')
        self.assertIn("Use Noise & Build.", t)
        self.assertIn("- one", t)
        self.assertIn('```\ngp.layers.new("ink")\n```', t)
        self.assertIn("[hình: graph]", t)
        self.assertNotIn("<", t)
        self.assertTrue(crawl.API.startswith("https://api.stackexchange.com/"))      # API chính thức, không cào trang
        src = open(crawl.__file__, encoding="utf-8").read()
        for host in ("reddit.com/", "youtube.com/", "blenderartists.org/"):
            self.assertNotIn(host, src)

    def test_new_character_version_bends_knees_forward_and_keeps_bones(self):
        import cast
        old, new = cast.load("sao", "elf"), cast.load("sao3", "elf")
        squat = dict(crouch=0.42, far_mid=1.0, near_mid=1.0)
        self.assertTrue(cast.leg_issues(old, old.pose(**squat)))               # bản cũ: gối bè ngang khi nhún
        self.assertEqual(cast.leg_issues(new, new.pose(**squat)), [])          # bản mới: gối trên đường hông - cổ chân
        self.assertLess(max(cast.check("sao3")[2].values()), 1e-6)             # xương vẫn dài đúng hồ sơ
        self.assertTrue(all(ok for _, _, ok, _ in cast.proportions("sao3")))
        walk = new.pose(knees=1, foot_f=(0.3, 0.0, 0), foot_n=(-0.3, 0.1, 0))  # bước đi (knees đặt rõ) không bị đổi
        self.assertEqual(new.skeleton(walk)["limbs"]["f"]["knee_z"], 0.0)
        slide = new.pose(**squat, foot_f=(0.2, 0.0, 0))
        self.assertTrue(any("trượt" in e for e in cast.leg_issues(new, slide, new.pose(**squat))))

    def test_flat_preschool_characters_stay_simple(self):
        """Nhân vật phẳng cho mẫu giáo: 6-10 hình đóng, đầu 1/3 đến 1/2 chiều cao, viền cùng tông màu tô (không đen)."""
        from cineweave.animation import paths as ap
        from cineweave.animation.character import flat
        specs = [json.loads(q.read_text()) for q in sorted((ap.CAST / "flat").glob("*.json"))]
        self.assertGreaterEqual(len(specs), 4)
        for sp in specs:
            self.assertTrue(6 <= flat.shape_count(sp) <= 10, sp["id"])
            self.assertTrue(0.33 <= flat.head_share(sp) <= 0.50, sp["id"])
            self.assertNotEqual(flat.darker(sp["cloth"]), "#000000")
        self.assertEqual(len({sp["cloth"] for sp in specs}), len(specs))       # mỗi nhân vật một màu áo

    def test_post_text_is_checked_before_it_is_written(self):
        import types
        import dance
        import film
        self.assertEqual(film.post_issues(dance), [])
        bad = types.SimpleNamespace(POST=dict(title="x" * 61, hook="same", description="same\nmore", tags=["xmas", "#a b"]))
        errs = "\n".join(film.post_issues(bad))
        for word in ("title", "lặp lại hook", "thẻ sai dạng: xmas", "thẻ sai dạng: #a b", "3 đến 8"):
            self.assertIn(word, errs)
        self.assertTrue(film.post_issues(types.SimpleNamespace()))

    def test_music_is_as_long_as_the_film(self):
        import os
        import tempfile
        import wave
        import gift
        import music
        self.assertAlmostEqual(music.hz("A4"), 440.0)
        self.assertAlmostEqual(music.hz("C5"), 523.251, places=2)
        for part in (music.VERSE, music.CHORUS):                             # mỗi đoạn giai điệu dài đúng 8 ô nhịp
            self.assertEqual(sum(d for _, d in part), 32)
        with tempfile.TemporaryDirectory() as d:
            path = gift.audio(os.path.join(d, "a.wav"))
            w = wave.open(path)
            self.assertAlmostEqual(w.getnframes() / w.getframerate(), gift.END / gift.FPS, places=2)

    def test_contact_shadows_are_thin(self):
        import cast
        self.assertLess(cast.GAPS["arm_body"], cast.GAPS["head_body"])
        self.assertLessEqual(cast.GAPS["head_body"], 0.10)                   # bóng cằm, bóng tay là dải mảnh, không trùm áo



class TestPuppet(unittest.TestCase):
    """Con rối cắt từ hình vẽ: làm nét, cắt bộ phận, ráp lại, xoay khớp (không cần Blender, không cần hình thật)."""

    PAPER, INK, PINK, SKIN = (246, 237, 219), (60, 30, 25), (240, 150, 158), (248, 212, 181)

    def drawing(self, arm):
        """Hình thử: đầu tròn, thân chữ nhật, một tay áo hồng với bàn tay màu da, buông xuống hoặc đưa ngang."""
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (140, 170), self.PAPER)
        d = ImageDraw.Draw(im)
        if arm == "down":                                                  # tay trái buông dọc thân
            d.rectangle([32, 118, 44, 132], fill=self.SKIN, outline=self.INK, width=3)
            d.rectangle([29, 70, 47, 120], fill=self.PINK, outline=self.INK, width=3)
        else:                                                              # tay phải đưa ngang
            d.rectangle([126, 73, 138, 85], fill=self.SKIN, outline=self.INK, width=3)
            d.rectangle([92, 70, 128, 88], fill=self.PINK, outline=self.INK, width=3)
        d.rectangle([44, 70, 96, 140], fill=self.PINK, outline=self.INK, width=3)
        d.ellipse([42, 16, 98, 72], fill=self.SKIN, outline=self.INK, width=3)
        return im

    def spec(self):
        down = dict(side="l", outer=[[(44, 70), (30, 71), (29, 90), (29, 112)], [(29, 112), (29, 121)]],
                    inner=[[(47, 88), (47, 100), (47, 112)], [(47, 112), (47, 121)]])
        up = dict(side="r", outer=[[(96, 70), (108, 70), (121, 70)], [(121, 70), (129, 70)]],
                  inner=[[(93, 88), (108, 88), (121, 88)], [(121, 88), (129, 88)]])
        parts = dict(head=dict(source="d", poly=[(0, 0), (140, 0), (140, 69), (0, 69)]),
                     body=dict(source="d", poly=[(47, 69), (98, 69), (98, 142), (44, 142), (44, 122), (47, 122)]),
                     sleeve_down_l=dict(source="d", sleeve="down", root=[(52, 88), (52, 72)]),
                     hand_down_l=dict(source="d", poly=[(30, 118), (46, 118), (46, 134), (30, 134)]),
                     sleeve_up_r=dict(source="u", sleeve="up", root=[(88, 88), (88, 72)]),
                     hand_up_r=dict(source="u", poly=[(126, 71), (140, 71), (140, 87), (126, 87)]))
        for n in ("sleeve_down", "hand_down"):
            parts[n + "_r"] = dict(mirror_of=n + "_l")
        for n in ("sleeve_up", "hand_up"):
            parts[n + "_l"] = dict(mirror_of=n + "_r")
        return dict(id="thu", scale=4, margin=30, axis_x=70.0, ground_y=140.0,
                    joints=dict(root=[70, 138], neck=[70, 70], hip_l=[60, 138], hip_r=[80, 138], shoulder_l=[46, 80]),
                    arms=dict(down=down, up=up), order=["arms", "body", "head", "arms_front"], parts=parts)

    def test_clean_upscale_keeps_colours_and_drops_paper(self):
        import numpy as np
        from cineweave.animation.character import puppet
        up = puppet.clean_upscale(np.asarray(self.drawing("down")))
        self.assertEqual(up.shape, (680, 560, 4))
        self.assertEqual(int(up[4, 4, 3]), 0, "nền giấy phải trong suốt")
        self.assertEqual(int(up[440, 280, 3]), 255)
        self.assertLess(np.abs(up[440, 280, :3].astype(int) - self.PINK).sum(), 30, "màu mảng lệch khỏi hình gốc")
        self.assertLess(int(up[440, 178:182, :3].max()), 110, "nét viền phải còn là nét sẫm")

    def test_smooth_upscale_keeps_thin_lines_and_round_edges(self):
        import numpy as np
        from PIL import Image, ImageDraw
        from cineweave.animation.character import puppet
        big = Image.new("RGB", (1200, 1200), self.PAPER)                    # vẽ lớn rồi thu nhỏ: mép pha mềm như hình thật
        d = ImageDraw.Draw(big)
        d.ellipse([200, 200, 1000, 1000], fill=(223, 86, 77), outline=self.INK, width=40)
        d.arc([420, 100, 1500, 1180], 150, 235, fill=(130, 40, 40), width=16)               # đường may mảnh trên nền đỏ
        a = np.asarray(big.resize((120, 120), Image.LANCZOS))
        up = puppet.smooth_upscale(a)
        self.assertEqual(up.shape, (480, 480, 4))
        solid = up[..., 3] > 127
        yy, xx = np.nonzero(solid & ~np.pad(solid, 1)[2:, 1:-1])            # mép dưới của hình tròn
        r = np.hypot(xx - 239.5, yy + 0.5 - 239.5) / 4
        self.assertLess(r[abs(xx - 240) < 100].std(), 0.12, "viền ngoài phải tròn đều, không gợn")
        self.assertAlmostEqual(float(np.median(r)), 40.0, delta=0.4)
        angles = np.radians(np.arange(178, 214, 0.5))
        x, y = 96 + 53.2 * np.cos(angles), 64 + 53.2 * np.sin(angles)
        seam = np.array([up[int(v * 4) - 3:int(v * 4) + 4, int(u * 4) - 3:int(u * 4) + 4, 0].min() for u, v in zip(x, y)])
        self.assertLess(int(seam.max()), 185, "đường may mảnh không được đứt quãng")

    def test_trouser_legs_stay_joined_at_the_crotch(self):
        import numpy as np
        from PIL import Image, ImageDraw
        from cineweave.animation.character import puppet
        im = Image.new("RGB", (140, 200), self.PAPER)
        d = ImageDraw.Draw(im)
        d.polygon([(44, 100), (96, 100), (96, 180), (74, 180), (70, 130), (66, 180), (44, 180)], fill=(71, 96, 126), outline=self.INK, width=3)
        d.rectangle([40, 40, 100, 104], fill=self.PINK, outline=self.INK, width=3)
        leg = lambda x0, x1: dict(source="d", poly=[(x0, 105), (x1, 105), (x1, 190), (x0, 190)], grow=[dict(poly=[(x0, 80), (x1, 80), (x1, 106), (x0, 106)], column=True)])
        spec = dict(id="quan", scale=4, margin=30, axis_x=70.0, ground_y=180.0, leg_soft=[131, 155],
                    joints=dict(root=[70, 100], neck=[70, 45], hip_l=[57, 131], hip_r=[83, 131], shoulder_l=[46, 60]),
                    order=["leg_l", "leg_r", "body"],
                    parts=dict(body=dict(source="d", poly=[(36, 36), (104, 36), (104, 105), (36, 105)]), leg_l=leg(36, 70), leg_r=leg(70, 104)))
        p = puppet.Puppet(puppet.build(spec, {"d": im}))
        for rot in (0.0, 5.0, 10.0):
            a = np.asarray(p.render(dict(leg_l=dict(rot=-rot, lift=6), leg_r=dict(rot=rot, lift=6), arm_l=None, arm_r=None)))[..., 3]
            at = lambda x, y: a[(y + 30) * 4, int((x + 30) * 4)]
            self.assertGreater(min(int(at(x, y)) for x in (69, 69.75, 70, 70.25, 71) for y in range(100, 121)), 250, f"dang chân {rot} độ: hở đũng quần")
            self.assertEqual(int(at(70, 160)), 0, "giữa hai ống quần phải còn khoảng trống")
        spec["leg_knee"] = [131, 175]                                      # khuỵu gối: cạp quần theo thân, gối mở ra, bàn chân đứng yên
        q = puppet.Puppet(puppet.build(spec, {"d": im}))
        row = lambda dy, y: np.nonzero(np.asarray(q.render(dict(body=(0.0, dy, 0.0), arm_l=None, arm_r=None)))[int((y + 30) * 4), :, 3] > 127)[0]
        for y in (177, 179):
            self.assertTrue(np.array_equal(row(0, y), row(7, y)), "bàn chân phải đứng yên khi khuỵu gối")
        knee = int(row(7, 153)[-1] - row(0, 153)[-1])
        self.assertGreater(knee, 2, "gối phải mở nhẹ ra ngoài khi khuỵu")
        self.assertLess(knee, 9, "gối phình nhiều thì ống quần gãy góc giữa đùi")
        foot = lambda r: np.nonzero(np.asarray(p.render(dict(leg_l=dict(rot=-r), leg_r=dict(rot=r), arm_l=None, arm_r=None)))[(175 + 30) * 4, :, 3])[0]
        self.assertGreater(foot(10)[-1] - foot(0)[-1], 20, "chân phải dang ra")

    def test_rest_pose_matches_drawing_and_arm_swings_in_one_piece(self):
        import numpy as np
        from scipy import ndimage
        from cineweave.animation.character import puppet
        src = {"d": self.drawing("down"), "u": self.drawing("up")}
        pack = puppet.build(self.spec(), src)
        p = puppet.Puppet(pack)
        m, k = pack["meta"]["margin"], pack["meta"]["scale"]
        alpha = lambda pose: np.asarray(p.render(pose))[..., 3] > 127
        at = lambda a, x, y: bool(a[(y + m) * k, (x + m) * k])
        whole = puppet.clean_upscale(np.asarray(src["d"]))[..., 3] > 127
        rest = alpha(dict(arm_r=None))[m * k:-m * k, m * k:-m * k]
        self.assertGreater((whole & rest).sum() / (whole | rest).sum(), 0.97, "dáng đứng yên phải trùng hình gốc")

        hand = []
        for s in np.linspace(0, 1, 9):                                     # đưa tay từ buông tới giơ: luôn liền một khối với thân, cổ tay đi lên đều
            a = alpha(dict(arm_l=dict(swing=s), arm_r=dict(swing=s)))
            self.assertEqual(ndimage.label(ndimage.binary_opening(a, iterations=3))[1], 1, f"swing {s}: tay rời khỏi thân")
            self.assertTrue(at(a, 70, 110) and at(a, 46, 80) and at(a, 94, 80), f"swing {s}: thân hoặc gốc tay bị hở")
            hand.append(p.arm("l", swing=s)["hand_dst"].mean((0, 1)))
        self.assertTrue(all(b[1] < a[1] for a, b in zip(hand, hand[1:])), "cổ tay phải đi lên liên tục")
        steps = [np.linalg.norm(b - a) for a, b in zip(hand, hand[1:])]
        self.assertLess(max(steps) / min(steps), 2.0, "tay không được nhảy chỗ giữa hai hình vẽ")

        pit = [p.arm("l", swing=s)["dst"][1, 6] / k - m for s in (0.0, 0.3, 0.6, 1.0)]       # điểm nách của tay trái
        self.assertLess(max(np.linalg.norm(q - pit[0]) for q in pit), 3.0, "nách phải đứng yên khi tay đưa lên")
        up = alpha(dict(arm_l=dict(swing=1.0), arm_r=dict(swing=1.0)))
        self.assertTrue(at(up, 115, 79) and at(up, 25, 79), "tay giơ phải có đủ hai bên")
        self.assertFalse(at(up, 38, 110), "tay đã đưa lên mà vẫn còn ở chỗ cũ")
        self.assertFalse(at(alpha(dict(offset=(0, -20))), 70, 135), "nhảy lên thì chỗ chân cũ phải trống")

    def test_soft_detail_keeps_drawing_colours(self):
        """Vùng phóng thẳng (kẽ ngón tay) không được sinh màu lạ: từng bị tràn số, da hoá xanh."""
        import numpy as np
        from cineweave.animation.character import puppet
        spec = self.spec()
        spec["soft"] = {"d": [[(31, 117), (45, 117), (45, 133), (31, 133)]]}
        pack = puppet.build(spec, {"d": self.drawing("down"), "u": self.drawing("up")})
        a = pack["parts"]["hand_down_l"].astype(int)
        px = a[a[..., 3] > 200][:, :3]
        tri = np.array([self.INK, self.SKIN, self.PINK, self.PAPER])
        self.assertTrue((px >= tri.min(0) - 12).all() and (px <= tri.max(0) + 12).all(), "có màu nằm ngoài dải màu của hình gốc")

    def test_arm_keeps_one_size_at_every_angle(self):
        """Người dùng thấy tay buông thì nhỏ, giơ lên thì to: bề dày và độ dài tay phải đều ở mọi góc, cho mọi hồ sơ có arm_shape."""
        import numpy as np
        from cineweave.animation.character import puppet
        spec = self.spec()
        spec["arm_shape"] = dict(reach=52.0, push=1.0, width=[[0, 18], [1, 16]], hand=dict(down=1.0, up=0.9))
        packs = [puppet.build(spec, {"d": self.drawing("down"), "u": self.drawing("up")})]
        for f in sorted((ROOT / "memory/cast/puppet").glob("*.json")):     # hồ sơ thật: chỉ cần số đo, không cần hình
            s = json.loads(f.read_text())
            if "arm_shape" in s:
                k, m = s["scale"], s["margin"]
                packs.append(dict(parts={}, meta=dict(s, size=[400 * k, 500 * k], scale=k, margin=m)))
        self.assertGreaterEqual(len(packs), 2)
        for pack in packs:
            p = puppet.Puppet(pack)
            wide, far = [], []
            for s in np.linspace(0, 1, 11):
                d = p.arm("l", swing=s)["dst"][1:] / p.k - p.margin
                o, i = d[:, 1], d[:, 6]
                t = np.gradient((o + i) / 2, axis=0)
                w = np.abs((i - o)[:, 0] * t[:, 1] - (i - o)[:, 1] * t[:, 0]) / np.linalg.norm(t, axis=1)
                wide.append(w[20:36].mean())
                far.append(np.linalg.norm((o[-1] + i[-1]) / 2 - np.array(pack["meta"]["joints"]["shoulder_l"])))
            self.assertLess(max(wide) / min(wide), 1.10, f"{pack['meta']['id']}: bề dày tay đổi theo góc {np.round(wide, 1)}")
            self.assertLess(max(far) / min(far), 1.08, f"{pack['meta']['id']}: độ dài tay đổi theo góc {np.round(far, 1)}")

    def test_cast_specs_are_consistent(self):
        folder = ROOT / "memory" / "cast" / "puppet"
        for f in folder.glob("*.json"):
            s = json.loads(f.read_text())
            self.assertEqual(s["kind"], "puppet_character", f.name)
            if "derive" in s:                                              # người mới: trẻ em mượn thân của bé gốc, người lớn vẽ hết bằng bút
                for base in {s["derive"][n] for n in ("body", "legs") if n in s["derive"]}:
                    self.assertNotIn("derive", json.loads((folder / f"{base}.json").read_text()), f"{f.name}: {base} phải là nhân vật gốc")
                self.assertTrue(s["derive"]["head"], f.name)
                self.assertEqual("upper" in s["derive"], s["loai"] != "tre_em", f"{f.name}: người lớn phải có thân trên và tay riêng, không mượn tay trẻ em")
                continue
            if "pet" in s:                                                 # con vật bốn chân vẽ hẳn bằng bút (bài kiểm riêng: test_pet)
                self.assertEqual(s["loai"], "con_vat", f.name)
                self.assertLessEqual({"palette", "stand", "sit", "front", "hind", "tail", "head", "ear"}, set(s["pet"]), f.name)
                continue
            for n, part in s["parts"].items():
                if "mirror_of" in part:
                    self.assertIn(part["mirror_of"], s["parts"], f"{f.name}: {n} lật gương một bộ phận không có")
                else:
                    self.assertIn(part["source"], s["source"]["crops"], f"{f.name}: {n} lấy từ vùng cắt không có")
                    self.assertTrue(part.get("sleeve") in s["arms"] or len(part["poly"]) >= 3)
            self.assertEqual(set(s["arms"]), {"down", "up"})
            for art in s["arms"]:
                for side in "lr":
                    for piece in ("sleeve", "hand"):
                        self.assertIn(f"{piece}_{art}_{side}", s["parts"], f"{f.name}: thiếu {piece} {art} bên {side}")
                for edge in ("outer", "inner"):                            # hai đoạn của một mép phải nối nhau ở đường may cổ tay
                    self.assertEqual(s["arms"][art][edge][0][-1], s["arms"][art][edge][1][0])
            for key in ("root", "neck", "hip_l", "hip_r", "shoulder_l"):
                self.assertIn(key, s["joints"])

    def test_actions_loop_and_use_known_keys(self):
        from cineweave.animation.motion.puppet_actions import ACTIONS, EXTRA
        known = {"offset", "squash", "body", "head", "arm_l", "arm_r", "leg_l", "leg_r", "body_art", "tail", "bend", "breath"}

        def flat(v):
            if isinstance(v, dict):
                return [x for key in sorted(v) for x in flat(v[key])]
            if isinstance(v, (tuple, list)):
                return [x for item in v for x in flat(item)]
            return [v]
        self.assertFalse(set(ACTIONS) & set(EXTRA))
        for name, (label, seconds, fn) in {**ACTIONS, **EXTRA}.items():
            a, b = fn(0.0), fn(1.0 - 1e-9)
            self.assertLessEqual(set(a), known, name)
            self.assertEqual(sorted(a), sorted(b), name)
            for x, y in zip(flat(a), flat(b)):
                if isinstance(x, (int, float)) and not isinstance(x, bool) and isinstance(y, (int, float)):
                    self.assertAlmostEqual(x, y, places=3, msg=f"{name}: đầu và cuối vòng không khớp")
                else:
                    self.assertEqual(x, y, name)
            self.assertGreater(seconds, 0)


if __name__ == "__main__":
    unittest.main()


class TestKidCharacter(unittest.TestCase):
    """Nhân vật kiểu kid: tay giơ phải nằm ngoài đầu, tay buông ngang hông (không cần Blender)."""

    def test_raised_hand_clears_head_and_hanging_hand_at_hip(self):
        import math
        from cineweave.animation.character import kid
        for p in (ROOT / "memory" / "cast" / "kid").glob("*.json"):
            s = json.loads(p.read_text())
            j = kid.joints(s, dict(arm_r=(28.0, 40.0, "open")))
            h, (cx, cy), (rx, ry) = j["arm_r"]["hand"], s["head_c"], s["head_r"]
            self.assertGreater(math.hypot((h[0] - cx) / rx, (h[1] - cy) / ry), 1.15, f"{p.name}: tay vẫy chạm đầu")
            rest = kid.joints(s)["arm_l"]["hand"]
            self.assertTrue(s["skirt"][3] < rest[1] < s["torso"][1] + 0.1, f"{p.name}: tay buông không nằm giữa gấu áo và gấu váy")
            # số đo trên ảnh tham khảo: gấu áo rộng khoảng 0.23-0.27 chiều cao, ngực khoảng 0.2, vai hẹp hơn gấu áo (dáng quả lê), ống tay áo thon dần và xấp xỉ bề rộng chân
            self.assertLess(2 * s["torso"][0] / 3.96, 0.28, f"{p.name}: gấu áo quá bè so với chiều cao")
            self.assertLess(2 * s.get("chest", s["torso"][0] - 0.11) / 3.96, 0.22, f"{p.name}: ngực (giữa hai nét nách) quá bè so với chiều cao")
            self.assertLess(s["shoulder"][0], s["torso"][0], f"{p.name}: vai rộng hơn gấu áo, mất dáng quả lê")
            r = s["arm_r"]
            self.assertTrue(r[0] >= r[1] >= r[2], f"{p.name}: tay áo không thon dần về cổ tay")
            self.assertLessEqual(r[2], s["leg_r"], f"{p.name}: cổ tay to hơn chân")
            self.assertLessEqual(r[0], s["leg_r"] * 1.15, f"{p.name}: bắp tay to hơn chân quá nhiều")
