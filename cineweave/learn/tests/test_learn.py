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

    def drawing(self):
        from PIL import Image, ImageDraw
        im = Image.new("RGB", (120, 160), self.PAPER)
        d = ImageDraw.Draw(im)
        d.rectangle([74, 70, 106, 84], fill=self.PINK, outline=self.INK, width=3)      # tay phải, chìa ngang
        d.rectangle([44, 66, 76, 132], fill=self.PINK, outline=self.INK, width=3)      # thân
        d.ellipse([32, 14, 88, 70], fill=self.SKIN, outline=self.INK, width=3)         # đầu
        return im

    def spec(self):
        return dict(id="thu", scale=4, margin=30, axis_x=60.0, ground_y=132.0,
                    joints=dict(root=[60, 130], neck=[60, 68], hip_l=[52, 130], hip_r=[68, 130]),
                    arms=dict(up=dict(side="r", shoulder=[76, 77], elbow=[90, 77], wrist=[102, 77], front=False)),
                    order=["arm_back", "body", "arm_mid", "head", "arm_front"],
                    parts=dict(head=dict(source="a", poly=[(0, 0), (120, 0), (120, 66), (78, 66), (74, 70.5), (46, 70.5), (42, 66), (0, 66)]),
                               body=dict(source="a", poly=[(40, 66), (42, 66), (46, 70.5), (74, 70.5), (75, 66), (75, 136), (40, 136)],
                                         grow=[dict(poly=[(46, 60), (74, 60), (74, 70.5), (46, 70.5)], px=12)]),
                               arm_up_r=dict(source="a", poly=[(75, 66), (112, 66), (112, 90), (75, 90)]),
                               arm_up_l=dict(mirror_of="arm_up_r")))

    def test_clean_upscale_keeps_colours_and_drops_paper(self):
        import numpy as np
        from cineweave.animation.character import puppet
        up = puppet.clean_upscale(np.asarray(self.drawing()))
        self.assertEqual(up.shape, (640, 480, 4))
        self.assertEqual(int(up[4, 4, 3]), 0, "nền giấy phải trong suốt")
        self.assertEqual(int(up[400, 240, 3]), 255)
        self.assertLess(np.abs(up[400, 240, :3].astype(int) - self.PINK).sum(), 30, "màu mảng lệch khỏi hình gốc")
        self.assertLess(int(up[400, 180:184, :3].max()), 110, "nét viền phải còn là nét sẫm")

    def test_parts_reassemble_and_joints_move_only_their_part(self):
        import numpy as np
        from cineweave.animation.character import puppet
        src = self.drawing()
        pack = puppet.build(self.spec(), {"a": src})
        p = puppet.Puppet(pack)
        m, k = pack["meta"]["margin"], pack["meta"]["scale"]
        whole = puppet.clean_upscale(np.asarray(src))[..., 3] > 127
        rest = np.asarray(p.render(dict(arm_r=dict(art="up"))))[m * k:-m * k, m * k:-m * k, 3] > 127
        self.assertGreater((whole & rest).sum() / (whole | rest).sum(), 0.97, "ráp lại không khớp hình gốc")
        at = lambda im, x, y: int(np.asarray(im)[(y + m) * k, (x + m) * k, 3])
        up = p.render(dict(arm_r=dict(art="up", rot=60)))
        self.assertEqual(at(up, 100, 77), 0, "tay đã xoay đi mà vẫn còn ở chỗ cũ")
        self.assertEqual(at(up, 88, 56), 255, "tay xoay 60 độ phải nằm chếch lên")
        self.assertEqual(at(up, 60, 100), 255, "thân không được đổi khi xoay tay")
        both = p.render(dict(arm_l=dict(art="up"), arm_r=dict(art="up")))
        self.assertEqual(at(both, 20, 77), 255, "tay lật gương phải nằm đối xứng bên kia")
        self.assertEqual(at(p.render(dict(offset=(0, -20), arm_r=dict(art="up"))), 60, 140), 0, "nhảy lên thì chỗ chân cũ phải trống")

    def test_cast_specs_are_consistent(self):
        for f in (ROOT / "memory" / "cast" / "puppet").glob("*.json"):
            s = json.loads(f.read_text())
            self.assertEqual(s["kind"], "puppet_character", f.name)
            for n, part in s["parts"].items():
                if "mirror_of" in part:
                    self.assertIn(part["mirror_of"], s["parts"], f"{f.name}: {n} lật gương một bộ phận không có")
                else:
                    self.assertIn(part["source"], s["source"]["crops"], f"{f.name}: {n} lấy từ vùng cắt không có")
                    self.assertGreaterEqual(len(part["poly"]), 3)
            for art, info in s["arms"].items():
                for side in "lr":
                    self.assertIn(f"arm_{art}_{side}", s["parts"], f"{f.name}: thiếu tay {art} bên {side}")
            for key in ("root", "neck", "hip_l", "hip_r"):
                self.assertIn(key, s["joints"])

    def test_actions_loop_and_use_known_keys(self):
        from cineweave.animation.motion.puppet_actions import ACTIONS, EXTRA
        known = {"offset", "squash", "body", "head", "arm_l", "arm_r", "leg_l", "leg_r", "body_art"}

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
