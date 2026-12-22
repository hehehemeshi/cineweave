import json, shutil, tempfile, unittest
from pathlib import Path
from authormem import pipeline

ROOT = Path(__file__).resolve().parent.parent
TALE = str(ROOT / "worlds" / "tale-e2e")


class PipelineTest(unittest.TestCase):
    def test_split_and_groups(self):
        card = "Place: x\nEvents:\n1. a\n2. b\n3. c\nValue turn: y\nLength: about 900 words"
        head, evs, tail = pipeline._split_events(card)
        self.assertEqual(evs, ["a", "b", "c"])
        self.assertTrue(tail.startswith("Value turn"))
        self.assertEqual(pipeline._groups(3, 2), [[0, 1, 2]])      # a lone last item joins the group before
        self.assertEqual(pipeline._groups(4, 2), [[0, 1], [2, 3]])
        self.assertEqual(pipeline._groups(7, 3), [[0, 1, 2], [3, 4, 5, 6]])

    def test_units_cover_every_beat_once(self):
        us = pipeline.units(TALE, 900, 3)
        from authormem.loader import load_world, scenes
        w = load_world(TALE)
        for _, sc in scenes(w):
            got = [b for u in us if u["scene"] == sc["id"] for b in u["beats"]]
            self.assertEqual(got, [b["beat"] for b in sc["script"]])
        u = us[1]
        self.assertIn("Just before:", u["card"])
        self.assertIn("Narration: third person", u["card"])
        self.assertRegex(u["card"], r"Length: about \d+ words")

    def test_a_full_scene_may_have_more_words(self):
        plain = pipeline.units(TALE, 900, 3)
        sid = plain[0]["scene"]
        more = pipeline.units(TALE, 900, 3, {sid: 1800})
        for a, b in zip(plain, more):
            self.assertEqual(b["length"] > a["length"], a["scene"] == sid)

    def test_a_twist_is_not_in_the_card_before_its_beat(self):
        from authormem.loader import load_world
        world = Path(__file__).resolve().parents[1] / "worlds" / "unpaid-loaf-2"
        w = load_world(world)
        text = {s["id"]: s["text"] for s in w["canon"]["secrets"]}
        us = pipeline.units(world, 900, 3)
        for t in w["journey"]["twists"]:
            cards = [text[t["secret"]] in u["card"] for u in us if u["scene"] == t["revealed_in"]]
            self.assertFalse(cards[0], t["id"])

    def test_status_lists_stages_and_next(self):
        s = pipeline.status(TALE)
        for st in ("world", "script", "plan", "pack", "write1", "pick1", "write2", "collect", "stitch", "readers", "report"):
            self.assertIn(st, s)
        self.assertTrue("next:" in s or "all stages done" in s)

    def test_stale_output_is_not_done(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "collect.json").write_text(json.dumps({"version": 3}))
            self.assertFalse(pipeline._fresh(d / "collect.json", 4))
            self.assertTrue(pipeline._fresh(d / "collect.json", 3))
        finally:
            shutil.rmtree(d)

    def test_chosen_prefers_round_two(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "pick").mkdir()
            json.dump({"s1-1/u1": [{"letter": "A", "text": "one"}, {"letter": "B", "text": "two"}],
                       "s1-1/u2": [{"letter": "A", "text": "three"}]}, open(d / "pick" / "short1.json", "w"))
            json.dump({"s1-1/u1": {"pick": "B", "redo": False}, "s1-1/u2": {"pick": "A", "redo": True}},
                      open(d / "pick" / "pick1_ch1.json", "w"))
            json.dump({"s1-1/u2": [{"letter": "A", "text": "new"}]}, open(d / "pick" / "short2.json", "w"))
            json.dump({"s1-1/u2": {"pick": "A", "redo": False}}, open(d / "pick" / "pick2_ch1.json", "w"))
            out, flagged = pipeline._chosen(d)
            self.assertEqual(out, {"s1-1/u1": "two", "s1-1/u2": "new"})
            self.assertEqual(flagged, [])
            json.dump({"s1-1/u2": {"pick": "A", "problems": ["x"], "missing": [2]}, "s1-1/u1": {"pick": "A"}}, open(d / "pick" / "pick2_ch1.json", "w"))
            self.assertEqual(pipeline._problems(d), {"s1-1/u2": ["x", "missing beat 2"]})
        finally:
            shutil.rmtree(d)

    def test_briefs_have_no_unfilled_placeholders(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "wish.md").write_text("a wish")
            pipeline.prep_world("worlds/x", d, 0)
            pipeline.prep_stitch(TALE, d, 9)
            self.assertIn("William Morris", (d / "briefs" / "stitch.md").read_text())
            pipeline.prep_readers(TALE, d, 9)
        finally:
            shutil.rmtree(d)

    def test_second_writer_has_its_own_adapter_and_voice(self):
        d = Path(tempfile.mkdtemp())
        try:
            (d / "wish.md").write_text("a wish")
            (d / "config.json").write_text(json.dumps({"lora": "dunsany"}))
            pipeline.prep_world("worlds/x", d, 0)
            text = next((d / "briefs").glob("sa_world*")).read_text(encoding="utf-8")
            self.assertIn("Lord Dunsany", text)
            self.assertNotIn("William Morris", text.split("Voice constraint:")[1].split("Read first:")[0])
            job = pipeline._job(pipeline.cfg(d), {"id": "s1-1/u1", "card": "Place: x\nValue turn: y\nLength: about 100 words"})
            self.assertEqual(job["lora"], "runs/dunsany-qwen3-14b-v2-unit/lora_unit")
            self.assertNotIn("Value turn", job["card"])
            self.assertEqual(pipeline.cfg(d)["keep"], 16)
            (d / "config.json").write_text("{}")                      # the default writer is still Morris v5-unit
            self.assertEqual(pipeline.writer_of(pipeline.cfg(d))["author"], "William Morris")
            self.assertEqual(pipeline._job(pipeline.cfg(d), {"card": "x"})["lora"], "runs/morris-qwen3-14b-v5-unit/lora_unit")
        finally:
            shutil.rmtree(d)

    def test_new_run_takes_its_writers_settings(self):
        d = Path(tempfile.mkdtemp())
        old = pipeline.run_dir
        try:
            (d / "wish.md").write_text("a wish")
            pipeline.run_dir = lambda w: d / Path(w).name
            pipeline.new("worlds/a", d / "wish.md", lora="dunsany")
            pipeline.new("worlds/b", d / "wish.md")
            pipeline.new("worlds/c", d / "wish.md", lora="dunsany", keep=5)
            self.assertEqual([pipeline.cfg(d / x)["keep"] for x in "abc"], [16, 4, 5])
        finally:
            pipeline.run_dir = old
            shutil.rmtree(d)

    def test_raw_ids_become_names(self):
        names = {"c_ermyn": "Ermyn", "sp_gate": "the gate"}
        self.assertEqual(pipeline._unid("c_ermyn came to sp_gate; c_unknown stays.", names),
                         "Ermyn came to the gate; c_unknown stays.")



class VideoScriptTest(unittest.TestCase):
    def test_voiceover_must_be_verbatim_and_in_budget(self):
        import tempfile, re
        from authormem import videoscript as vs
        from authormem.loader import load_world
        d = Path(tempfile.mkdtemp())
        try:
            w = load_world("worlds/tale-e2e")
            (d / "prose").mkdir(); (d / "video").mkdir()
            shots = vs.ordered_shots(w)
            for sc in {s["scene"] for s in shots}:
                (d / "prose" / f"{sc}.txt").write_text("She went to the well. It was cold.", encoding="utf-8")
            vo = {s["id"]: {"spans": []} for s in shots}
            vo[shots[0]["id"]] = {"spans": ["She went to the well."]}
            vo[shots[1]["id"]] = {"spans": ["She flew to the moon."]}
            json.dump(vo, open(d / "video" / "voiceover.json", "w"))
            probs = vs.check_voiceover("worlds/tale-e2e", d)
            self.assertEqual(len(probs), 1)
            self.assertIn("not verbatim", probs[0])
            out = vs.build("worlds/tale-e2e", d)
            self.assertEqual(out["shots"][0]["voice_over"], "She went to the well.")
            self.assertTrue(all(f["prompt"] for s in out["shots"] for f in s["frames"]))
        finally:
            shutil.rmtree(d)


class CinecheckTest(unittest.TestCase):
    def test_counts_emotion_and_flags_missing_lens(self):
        from authormem import cinecheck as cc
        d = {"cast": [{"name": "Ermyn", "look": "tall"}, {"name": "Fell", "look": "a great grey hound"}],
             "shots": [{"scene": "s1", "action": "She kneels. Long lens, shallow focus.", "continuity": "Cut on her look.",
                        "frames": [{"prompt": "A stone basin by a turf house door, mist. In frame: Ermyn (tall): kneels, eyes wet with fear, left | Fell: lies. Light: dawn. Colour: grey."}]},
                       {"scene": "s1", "action": "Wide view.", "continuity": "",
                        "frames": [{"prompt": "The road. In frame: Ermyn (tall): walks, right. Light: noon. Colour: dust."}]}]}
        r = {x["aspect"][:2]: x for x in cc.coverage(d)}
        self.assertEqual((r["1 "]["have"], r["1 "]["of"]), (1, 2))   # first row: emotion, Fell excluded as an animal
        self.assertEqual(r["7 "]["pct"], 50)
        self.assertEqual(r["10"]["pct"], 50)


class ProductionTest(unittest.TestCase):
    def test_generations_fit_platform_limits_and_cover_every_shot(self):
        import tempfile
        from authormem import production, videoscript as vs
        from authormem.loader import load_world
        d = Path(tempfile.mkdtemp())
        try:
            w = load_world("worlds/tale-e2e")
            (d / "prose").mkdir(); (d / "video").mkdir()
            shots = vs.ordered_shots(w)
            for sc in {s["scene"] for s in shots}:
                (d / "prose" / f"{sc}.txt").write_text("x.", encoding="utf-8")
            json.dump({s["id"]: {"spans": []} for s in shots}, open(d / "video" / "voiceover.json", "w"))
            p = production.build("worlds/tale-e2e", vs.build("worlds/tale-e2e", d))
            gens = p["generations"]
            self.assertTrue(all(production.MIN_GEN <= g["seconds"] <= production.MAX_GEN for g in gens))
            self.assertTrue(all(len({x["scene"] for x in [g]}) == 1 for g in gens))
            self.assertEqual({s["shot"] for g in gens for s in g["shots"]}, {s["id"] for s in shots})
            self.assertAlmostEqual(sum(g["seconds"] for g in gens), sum(s["duration_s"] for s in shots), delta=1)
            self.assertTrue(all(g["location"] for g in gens))
            kinds = {e["kind"] for e in p["elements"].values()}
            self.assertTrue({"character", "prop", "location"} <= kinds)
        finally:
            shutil.rmtree(d)


class KeyframeTimingTest(unittest.TestCase):
    def test_wound_taken_inside_a_shot_is_not_on_its_first_keyframe(self):
        from authormem import visual
        from authormem.loader import load_world
        st = {k["id"]: k["state"] for k in visual.fill_states(load_world("worlds/tale-e2e"))}
        self.assertEqual(st["s2-2-sh8-kf1"]["c_gerwin"]["injuries"], [])
        self.assertTrue(st["s2-2-sh8-kf2"]["c_gerwin"]["injuries"])
        self.assertEqual(st["s3-3-sh8-kf1"]["c_ashild"]["holds"], ["i_cup"])


class VoQwenTest(unittest.TestCase):
    def test_clause_answers_become_verbatim_spans_within_budget(self):
        from authormem import vo_qwen
        text = "The sun rose over the wood; the spring talked to itself. Ermyn knelt by the basin, and drew water, and looked down the road."
        cl = vo_qwen.clauses(text)
        self.assertTrue(all(c in text for c in cl))
        item = {"clauses": cl, "shots": ["a", "b"]}
        spans, notes = vo_qwen._build(item, {"a": [[1, 2]], "b": [[2, 3], [9, 9]]}, {"a": 40, "b": 40})
        self.assertEqual(spans["a"], [cl[0] + " " + cl[1]])
        self.assertEqual(spans["b"], [cl[2]])          # clause 2 already used, run 9 out of range
        self.assertGreaterEqual(notes, 1)
        spans, _ = vo_qwen._build(item, {"a": [[1, 3]], "b": []}, {"a": 4, "b": 0})
        self.assertLessEqual(sum(len(x.split()) for x in spans["a"]), 4 * 1.15 + 3)


class ScriptReadTest(unittest.TestCase):
    W = "worlds/tale-e2e-v5"

    def test_doc_and_lint(self):
        import tempfile
        from authormem import scriptread
        with tempfile.TemporaryDirectory() as d:
            t = scriptread.doc(self.W, Path(d) / "doc.md").read_text()
        self.assertIn("s3-3/b19", t)
        self.assertIn("h2:", t)
        ok = {"decision": "revise", "majors": [{"where": ["s3-2/b4"], "kind": "body", "problem": "x", "fix": "y"}], "minors": []}
        self.assertEqual(scriptread.lint(ok, self.W), [])
        bad = {"decision": "approve", "majors": [{"where": ["s9-9/b1"], "kind": "style", "problem": "x", "fix": "y"}]}
        probs = scriptread.lint(bad, self.W)
        self.assertTrue(any("does not exist" in x for x in probs) and any("approve with majors" in x for x in probs))

    def test_stage_flow(self):
        import tempfile, json as J
        from authormem import pipeline as P
        with tempfile.TemporaryDirectory() as d:
            R = Path(d)
            (R / "script_read").mkdir()
            put = lambda f, x: (R / "script_read" / f).write_text(J.dumps(x))
            self.assertEqual(P._sr_state(R, 7)[:1], (False,))                      # nothing read yet
            put("read.json", {"version": 7, "decision": "revise", "majors": [1]})
            fresh, r, nfix, need = P._sr_state(R, 7)
            self.assertTrue(fresh and need and nfix == 0)
            self.assertFalse(P._fix_proposed(R, 7))
            put("fix_r1.proposal.json", {})
            self.assertTrue(P._fix_proposed(R, 7))
            self.assertFalse(P._fix_reviewed(R, 7))
            put("review_r1.json", {"decision": "approve"})
            self.assertTrue(P._fix_reviewed(R, 7))
            (R / "script_read" / "fix_r1.committed").write_text("8")
            (R / "script_read" / "fix_r2.committed").write_text("9")
            self.assertFalse(P._sr_state(R, 9)[3])                                  # two rounds done: no more fixes


class QualityGate(unittest.TestCase):
    def test_low_score_stops_the_pictures(self):
        import tempfile
        with tempfile.TemporaryDirectory() as t:
            R = Path(t)
            (R / "readers").mkdir()
            (R / "config.json").write_text(json.dumps({"min_score": 7}))
            self.assertFalse(pipeline.quality_ok(R))
            (R / "readers" / "prose1.md").write_text("**7/10** as a published tale. Voice 3/5")
            (R / "readers" / "prose2.md").write_text("## 1. Reader score\n**6.5/10.** no")
            self.assertFalse(pipeline.quality(None, R, 1)[0])
            (R / "readers" / "prose2.md").write_text("**7.5 / 10**")
            self.assertTrue(pipeline.quality(None, R, 1)[0])
            (R / "readers" / "prose2.md").write_text("no number")
            self.assertFalse(pipeline.quality_ok(R))
            (R / "config.json").write_text(json.dumps({"min_score": 0}))
            self.assertTrue(pipeline.quality_ok(R))


if __name__ == "__main__":
    unittest.main()
