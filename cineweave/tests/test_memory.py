"""Tests for memory.py on the sample world. Run: python3 -m unittest discover -s tests -v"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory as M  # noqa: E402

WORLD = ROOT / "worlds" / "sample-wuxia"


def scene(world, sid):
    return next(sc for _, sc in M.scenes(world) if sc["id"] == sid)


def codes(problems):
    return {p["code"] for p in problems}


class Base(unittest.TestCase):
    def setUp(self):
        self.world = M.load_world(WORLD)
        self.ix = M.index(self.world)

    def broken(self):
        return copy.deepcopy(self.world)


class SampleWorld(Base):
    def test_sample_passes_all_checks(self):
        errs, warns = M.validate(self.world)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    def test_state_is_replayed_per_scene(self):
        before = M.replay(self.world, self.ix, stop_before="s3-1")
        self.assertNotIn("s_killer", before["knowledge"]["c_han"])
        after = M.replay(self.world, self.ix, stop_before="s3-2")
        self.assertEqual(after["knowledge"]["c_han"]["s_killer"], "suspects")
        self.assertEqual(after["relations"]["c_han"]["c_lam"]["debts"],
                         ["lo hậu sự cho sư phụ", "cứu mạng ở Hàn Nha Lĩnh"])
        self.assertEqual(after["factions"]["f_thietkieu|f_thinhtuyet"], "thù địch")
        mid = M.replay(self.world, self.ix, stop_before="s5-1")
        self.assertEqual(mid["knowledge"]["c_han"]["s_killer"], "knows")
        self.assertEqual(mid["items"]["i_ha"], "c_han")
        self.assertEqual(mid["skills"]["c_han"]["k_thinhtuyet"], 2)
        self.assertFalse(mid["alive"]["c_mac"])
        self.assertEqual(mid["plants"]["p_vetchem"]["paid"], "s4-1")
        self.assertIsNone(mid["plants"]["p_okhoa"]["paid"])
        end = M.replay(self.world, self.ix)
        self.assertEqual(end["skills"]["c_han"]["k_thinhtuyet"], 3)
        self.assertEqual(end["plants"]["p_okhoa"]["paid"], "s5-2")

    def test_relation_matrix_is_directed(self):
        end = M.replay(self.world, self.ix, stop_before="s5-1")
        self.assertIn("mở cửa ngục", end["relations"]["c_yen"]["c_han"]["hiding"])
        self.assertIsNone(end["relations"]["c_han"]["c_yen"]["hiding"])
        self.assertNotIn("s_release", end["knowledge"]["c_han"])

    def test_calendar(self):
        st = M.replay(self.world, self.ix, stop_before="s3-1")
        cal = M.calendar(self.world, st["day"])
        self.assertEqual((cal["day"], cal["year"], cal["season"]), (377, 2, "thu"))

    def test_travel_days(self):
        self.assertEqual(M.travel_days(self.world, "p_bichlac", "p_hannha"), 7)
        self.assertEqual(M.travel_days(self.world, "p_vongnguyet", "p_vongnguyet"), 0)


class HardChecks(Base):
    def assertBlocks(self, world, code):
        errs, _ = M.validate(world)
        self.assertIn(code, codes(errs))
        with self.assertRaises(M.CardError):
            M.cut_card(world, "s3-1", allow_draft=True)

    def test_skill_not_learned_yet(self):
        w = self.broken()
        scene(w, "s3-1")["uses_skills"].append({"who": "c_han", "skill": "k_doankieu"})
        self.assertBlocks(w, "SKILL")

    def test_skill_used_before_the_stage_that_teaches_it(self):
        w = self.broken()
        scene(w, "s1-2")["uses_skills"] = [{"who": "c_han", "skill": "k_thinhtuyet"}]
        self.assertBlocks(w, "SKILL")

    def test_acting_on_unknown_secret(self):
        w = self.broken()
        scene(w, "s3-1")["acts_on_secrets"] = [{"who": "c_han", "secret": "s_killer"}]
        self.assertBlocks(w, "SECRET")

    def test_dead_character_present(self):
        w = self.broken()
        scene(w, "s3-1")["present"].append("c_mac")
        self.assertBlocks(w, "DEAD")

    def test_travel_too_fast(self):
        w = self.broken()
        scene(w, "s3-1")["days_before"] = 3
        self.assertBlocks(w, "TRAVEL")

    def test_recall_of_a_later_memory(self):
        w = self.broken()
        scene(w, "s1-2")["recalls"] = ["m_tuyet"]
        self.assertBlocks(w, "RECALL")

    def test_item_not_held(self):
        w = self.broken()
        scene(w, "s2-1")["uses_items"] = [{"who": "c_han", "item": "i_ha"}]
        self.assertBlocks(w, "ITEM")

    def test_payoff_without_plant(self):
        w = self.broken()
        scene(w, "s1-2")["events"][0]["changes"].append({"type": "payoff", "plant": "p_okhoa"})
        self.assertBlocks(w, "PAYOFF")

    def test_knowledge_cannot_go_back(self):
        w = self.broken()
        scene(w, "s4-3")["events"][0]["changes"].append(
            {"type": "knowledge", "who": "c_han", "secret": "s_killer", "to": "suspects"})
        self.assertBlocks(w, "KNOW_DOWN")

    def test_level_above_skill_maximum(self):
        w = self.broken()
        scene(w, "s2-1")["events"][0]["changes"][1]["level"] = 4
        self.assertBlocks(w, "LEVEL")

    def test_banned_name(self):
        w = self.broken()
        w["canon"]["places"][0]["name"] = "Thiếu Lâm Trấn"
        self.assertBlocks(w, "NAME_BANNED")

    def test_unknown_reference(self):
        w = self.broken()
        scene(w, "s3-1")["present"].append("c_nobody")
        self.assertBlocks(w, "REF")

    def test_pov_must_be_present_and_allowed(self):
        w = self.broken()
        scene(w, "s4-1")["pov"] = "c_van"
        self.assertBlocks(w, "POV")

    def test_more_than_five_present(self):
        w = self.broken()
        for i in range(4):
            c = copy.deepcopy(w["characters"][1])
            c["id"], c["name"] = f"c_x{i}", f"Người Thừa {i}"
            c["initial"]["place"] = "p_hannha"
            w["characters"].append(c)
            scene(w, "s3-1")["present"].append(c["id"])
        self.assertBlocks(w, "PRESENT_MAX")


    def test_gender_required(self):
        w = self.broken()
        del w["characters"][0]["gender"]
        self.assertBlocks(w, "GENDER")

    def test_spot_must_be_inside_the_scene_place(self):
        w = self.broken()
        scene(w, "s3-1")["spot"] = "sp_nguc"
        self.assertBlocks(w, "SPOT")

    def test_weapon_skill_needs_a_weapon_in_hand(self):
        w = self.broken()
        scene(w, "s4-3")["uses_skills"].append({"who": "c_han", "skill": "k_kiem"})
        self.assertBlocks(w, "WEAPON")


    def test_secret_cannot_appear_before_it_happens(self):
        w = self.broken()
        scene(w, "s3-2")["secrets_in_play"] = ["s_release"]
        self.assertBlocks(w, "SECRET_EARLY")

    def test_chapters_must_cover_every_scene_in_order(self):
        w = self.broken()
        w["journey"]["chapters"][1]["scenes"] = []
        self.assertBlocks(w, "CHAPTER")

    def test_every_scene_needs_a_thread(self):
        w = self.broken()
        del scene(w, "s3-1")["thread"]
        self.assertBlocks(w, "THREAD")


class SoftChecks(Base):
    def test_missing_look_arc_and_mood_only_warn(self):
        w = self.broken()
        del w["characters"][0]["look"]
        del w["characters"][0]["arc"]
        del scene(w, "s2-1")["mood"]
        errs, warns = M.validate(w)
        self.assertEqual(errs, [])
        self.assertTrue({"LOOK", "ARC", "MOOD"} <= codes(warns))

    def test_arc_end_is_checked_only_when_the_journey_is_complete(self):
        w = self.broken()
        ev = scene(w, "s6-1")["events"][2]                 # Hàn never reaches his arc end
        ev["changes"] = [c for c in ev["changes"] if c["type"] != "belief"]
        _, warns = M.validate(w)
        self.assertIn("ARC_END", codes(warns))
        w["journey"]["complete"] = False
        _, warns = M.validate(w)
        self.assertNotIn("ARC_END", codes(warns))

    def test_missing_level_note_and_pronoun_only_warn(self):
        w = self.broken()
        del w["canon"]["power"]["skills"][0]["level_notes"]["3"]
        del w["characters"][0]["pronoun"]
        errs, warns = M.validate(w)
        self.assertEqual(errs, [])
        self.assertTrue({"LEVEL_NOTES", "PRONOUN"} <= codes(warns))

    def test_missing_want_and_falling_stakes_only_warn(self):
        w = self.broken()
        w["characters"][0]["want"] = ""
        w["journey"]["stages"][2]["stakes_level"] = 1
        errs, warns = M.validate(w)
        self.assertEqual(errs, [])
        self.assertTrue({"WANT", "STAKES", "BLOCKS"} <= codes(warns))

    def test_actor_not_present_warns(self):
        w = self.broken()
        scene(w, "s2-1")["events"][0]["changes"].append(
            {"type": "injury", "who": "c_lam", "add": "trầy tay"})
        _, warns = M.validate(w)
        self.assertIn("ABSENT_ACTOR", codes(warns))


class Card(Base):
    def test_draft_entries_are_refused_by_default(self):
        w = self.broken()
        del w["characters"][0]["status"]          # Đàm Thu Hàn back to draft
        with self.assertRaises(M.CardError) as cm:
            M.cut_card(w, "s3-1")
        self.assertIn("Chưa duyệt", str(cm.exception))
        self.assertIn("Đàm Thu Hàn", str(cm.exception))

    def test_sample_world_is_reviewed(self):
        self.assertEqual(M.cut_card(self.world, "s6-1")["scene"], "s6-1")    # no --allow-draft needed
        for line in M.render_parts(self.world).splitlines()[2:]:
            cells = [c.strip() for c in line.split("|")[1:-1]]
            if cells[1] != "chưa có":
                self.assertEqual(cells[2], cells[3], line)

    def test_reviewed_entries_are_accepted(self):
        w = self.broken()
        for row in (w["characters"] + w["canon"]["places"] + w["canon"]["secrets"]
                    + w["canon"]["power"]["skills"] + [sc for _, sc in M.scenes(w)]):
            row["status"] = "reviewed"
        self.assertEqual(M.cut_card(w, "s3-1")["scene"], "s3-1")

    def test_card_holds_only_the_slice_for_the_scene(self):
        card = M.cut_card(self.world, "s3-1", allow_draft=True)
        self.assertEqual([p["name"] for p in card["present"]], ["Đàm Thu Hàn", "Khuất Bá Lâm"])
        self.assertEqual(card["present"][0]["age"], 20)
        self.assertEqual(card["time"]["season"], "thu")
        han = card["power"][0]
        self.assertEqual([(s["name"], s["level"]) for s in han["skills"]],
                         [("Thính Tuyết Kiếm", 1), ("Thính Tuyết Tâm Pháp", 1)])
        self.assertEqual(han["injuries"], ["tay trái mất cảm giác nóng lạnh"])
        self.assertEqual(card["secrets"][0]["status"],
                         {"Đàm Thu Hàn": "không biết → nghi trong cảnh này", "Khuất Bá Lâm": "biết",
                          "người đọc": "không biết → nghi trong cảnh này"})
        self.assertEqual(card["voice"][0]["address"], {"Khuất Bá Lâm": "sư huynh"})
        self.assertEqual(card["recalls"][0]["text"], "tiếng chuông gió ở hiên nhà sư phụ đêm ông mất")
        self.assertEqual(len(card["continuity"]["far"]), 2)
        self.assertIn("phục kích", card["summary"])
        self.assertIn("Thạch Tiểu Yên", card["continuity"]["next"])
        self.assertNotIn("Lạc Nhạn Độ", card["allowed_names"])
        self.assertNotIn("quyển hạ Thính Tuyết Tâm Pháp", card["allowed_names"])

    def test_relations_on_the_card_are_the_state_on_entry(self):
        card = M.cut_card(self.world, "s3-1", allow_draft=True)
        cell = next(r for r in card["relations"] if r["from"] == "Đàm Thu Hàn")
        self.assertEqual(cell["feeling"], "kính trọng, tin tuyệt đối")
        self.assertEqual(cell["debts"], ["lo hậu sự cho sư phụ"])
        hidden = next(r for r in card["relations"] if r["from"] == "Khuất Bá Lâm")
        self.assertEqual(hidden["hiding"], "biết hung thủ là cha mình")

    def test_card_carries_the_five_new_parts(self):
        card = M.cut_card(self.world, "s3-1", allow_draft=True)
        self.assertEqual(card["place"]["spot"]["name"], "đèo phía bắc")
        self.assertEqual((card["present"][0]["gender"], card["present"][0]["pronoun"]), ("nam", "hắn"))
        self.assertIn("chịu lạnh", card["power"][0]["skills"][1]["can"])
        self.assertIn("kiếm sắt cũ", [i["name"] for i in card["items"]])
        self.assertIn("tín ngưỡng".capitalize(), M.render_card(card))
        self.assertEqual([h["text"][:13] for h in card["prehistory"]], ["Khuất Mộ Vân "])
        later = M.cut_card(self.world, "s4-1", allow_draft=True)
        self.assertEqual(len(later["prehistory"]), 2)

    def test_look_and_belief_change_through_events(self):
        before = M.replay(self.world, self.ix, stop_before="s4-2")
        self.assertEqual(before["look"]["c_han"]["marks"], "")
        self.assertEqual(before["belief"]["c_han"], "Ngay cả sư huynh cũng có thể giấu mình")
        end = M.replay(self.world, self.ix, stop_before="s4-3")
        self.assertEqual(end["look"]["c_han"]["marks"], "sẹo đao chéo trên vai phải")
        self.assertNotIn("vai phải trúng đao", end["injuries"]["c_han"])
        self.assertEqual(end["belief"]["c_yen"], "Có những việc phải làm dù cha cấm")

    def test_card_carries_chapter_thread_mood_and_extras(self):
        last = M.cut_card(self.world, "s1-2", allow_draft=True)
        self.assertEqual((last["chapter"]["pos"], last["chapter"]["of"]), (2, 2))
        self.assertIn("đầu trấn", last["chapter"]["ends_on"])
        mid = M.cut_card(self.world, "s4-2", allow_draft=True)
        self.assertIsNone(mid["chapter"]["ends_on"])
        self.assertEqual(mid["thread"]["name"], "Thạch Tiểu Yên")
        self.assertIn("Thạch Tiểu Yên tìm đến", mid["thread"]["previous"])
        ambush = M.cut_card(self.world, "s3-1", allow_draft=True)
        self.assertIsNone(ambush["thread"]["previous"])
        self.assertEqual(ambush["extras"][0]["faction"], "Thiết Kiều Bảo")
        self.assertEqual(ambush["present"][0]["mood"], {"in": "nóng lòng xuống núi", "out": "biết ơn mà lạnh người"})
        self.assertEqual(ambush["present"][0]["belief"], "Sư huynh là người duy nhất trên đời có thể tin")
        self.assertEqual(ambush["present"][0]["look"]["habit"], "miết ngón cái lên chuôi kiếm khi nghĩ")

    def test_state_report_hides_secrets_that_have_not_happened(self):
        before = M.render_state(self.world, M.replay(self.world, self.ix, stop_before="s4-1"))
        self.assertNotIn("mở cửa ngục", before)
        self.assertIn("mở cửa ngục", M.render_state(self.world, M.replay(self.world, self.ix)))

    def test_sword_is_taken_in_prison(self):
        mid = M.replay(self.world, self.ix, stop_before="s5-1")
        self.assertEqual(mid["items"]["i_kiem_han"], "c_van")
        self.assertEqual(M.replay(self.world, self.ix)["items"]["i_kiem_han"], "c_han")

    def test_three_formats_render(self):
        card = M.cut_card(self.world, "s3-1", allow_draft=True)
        self.assertNotIn("{p.get", M.render_card(card, "brief"))
        self.assertIn("mùa thu năm thứ 2", M.render_card(card, "brief"))
        for fmt in ("lines", "brief", "json"):
            text = M.render_card(card, fmt)
            self.assertIn("Hàn Nha Lĩnh", text)
            self.assertIn("chuông gió", text)

    def test_preceding_passage_is_read_from_drafts(self):
        import shutil
        import tempfile
        tmp = Path(tempfile.mkdtemp())
        try:
            shutil.copytree(WORLD, tmp / "w")
            (tmp / "w" / "drafts").mkdir()
            (tmp / "w" / "drafts" / "s2-1.txt").write_text("Tuyết tan chậm trên vách đá.", encoding="utf-8")
            card = M.cut_card(M.load_world(tmp / "w"), "s3-1", allow_draft=True)
            self.assertEqual(card["continuity"]["preceding_passage"], "Tuyết tan chậm trên vách đá.")
        finally:
            shutil.rmtree(tmp)


class DraftCheck(Base):
    def setUp(self):
        super().setUp()
        self.card = M.cut_card(self.world, "s3-1", allow_draft=True)

    def test_clean_draft(self):
        text = ("Sương xuống dày trên Hàn Nha Lĩnh. Đàm Thu Hàn siết chuôi kiếm.\n"
                "– Sư huynh! – hắn gọi.\n"
                "Khuất Bá Lâm cười: “Chuyện nhỏ thôi, tôi lo được.”\n"
                "Đoạn Kiều Đao vạch một đường chéo trong sương. Người của Thiết Kiều Bảo lùi lại.")
        errs, warns = M.draft_check(self.world, self.card, text)
        self.assertEqual(errs, [])
        self.assertEqual(warns, [])

    def test_name_outside_the_card(self):
        errs, _ = M.draft_check(self.world, self.card, "Hắn nhớ con đò ở Lạc Nhạn Độ.")
        self.assertIn("NAME_OUTSIDE", codes(errs))

    def test_banned_name(self):
        errs, _ = M.draft_check(self.world, self.card, "Hắn từng nghe danh Thiếu Lâm.")
        self.assertIn("NAME_BANNED", codes(errs))

    def test_invented_name_warns(self):
        _, warns = M.draft_check(self.world, self.card, "Trên Hàn Nha Lĩnh, hắn nhớ đến Tuyệt Tình Cốc.")
        self.assertEqual([w["msg"].split(": ")[1] for w in warns if w["code"] == "NAME_UNKNOWN"],
                         ["Tuyệt Tình Cốc"])

    def test_repetition_and_first_person_warn(self):
        line = "hắn lùi một bước rồi lại tiến một bước trong sương. "
        _, warns = M.draft_check(self.world, self.card, line * 2 + "Tôi không tin điều đó.")
        self.assertTrue({"REPEAT", "PERSON"} <= codes(warns))



class NewParts(Base):
    """Parts added from the 2026-12-12 research: false beliefs, the reader, value turns,
    skill limits and transmission, favours and grudges."""

    def test_false_belief_is_held_then_replaced_by_the_truth(self):
        st = M.replay(self.world, self.ix, stop_before="s4-3")
        self.assertIn("fb_helper", st["false"]["c_han"])
        end = M.replay(self.world, self.ix)
        self.assertNotIn("fb_helper", end["false"]["c_han"])     # learning s_helper removed it
        self.assertNotIn("fb_lam", end["false"]["c_van"])        # dropped explicitly in s6-1

    def test_false_belief_errors(self):
        w = self.broken()
        scene(w, "s6-1")["events"][0]["changes"].append(
            {"type": "false_belief", "who": "c_van", "id": "fb_none", "drop": True})
        self.assertIn("FALSE", codes(M.validate(w)[0]))

    def test_reader_learns_with_the_pov_and_by_reveal(self):
        st = M.replay(self.world, self.ix, stop_before="s4-3")
        self.assertEqual(st["reader"]["s_killer"], "knows")      # Hàn (pov) learned it in s4-1
        self.assertEqual(st["reader"]["s_helper"], "knows")      # Yên (pov) in s4-2
        self.assertNotIn("s_release", st["reader"])
        self.assertEqual(st["knowledge"]["c_han"].get("s_helper", "none"), "none")

    def test_card_tells_the_writer_about_dramatic_irony(self):
        card = M.cut_card(self.world, "s4-3", allow_draft=True)
        irony = " ".join(card["irony"])
        self.assertIn("Người đọc đã biết mà Đàm Thu Hàn chưa biết", irony)
        self.assertIn("Người đọc mới nghi", irony)
        self.assertIn("tin sai", M.render_card(card))

    def test_reader_behind_at_the_end_warns(self):
        w = self.broken()
        scene(w, "s5-2")["events"][1]["changes"] = [
            c for c in scene(w, "s5-2")["events"][1]["changes"] if c["type"] != "reveal"]
        self.assertIn("READER_BEHIND", codes(M.validate(w)[1]))

    def test_how_a_character_learned_is_kept(self):
        end = M.replay(self.world, self.ix)
        self.assertEqual(end["how"]["c_han"]["s_killer"], {"how": "told", "from": "c_van", "scene": "s4-1"})
        w = self.broken()
        scene(w, "s3-1")["events"][2]["changes"][0]["how"] = "dreamt"
        self.assertIn("CHANGE", codes(M.validate(w)[0]))

    def test_value_turn(self):
        w = self.broken()
        scene(w, "s2-1")["value"]["out"] = "-"
        self.assertIn("VALUE_FLAT", codes(M.validate(w)[1]))
        scene(w, "s2-1")["value"]["out"] = "?"
        self.assertIn("VALUE", codes(M.validate(w)[0]))
        del scene(w, "s2-1")["value"]
        self.assertIn("VALUE", codes(M.validate(w)[1]))
        self.assertIn("lúc vào âm, lúc ra dương", M.render_card(M.cut_card(self.world, "s2-1", allow_draft=True)))

    def test_manual_must_be_held_to_reach_a_level(self):
        w = self.broken()
        scene(w, "s4-2")["events"][1]["changes"].pop(0)      # quyển hạ never reaches Hàn
        self.assertIn("MANUAL", codes(M.validate(w)[0]))

    def test_transmission_mismatch_only_warns(self):
        w = self.broken()
        w["characters"][0]["initial"]["skills"]["k_doankieu"] = 1    # Hàn is not a Khuất
        errs, warns = M.validate(w)
        self.assertEqual(errs, [])
        self.assertIn("TRANSMISSION", codes(warns))

    def test_skill_without_limits_warns(self):
        w = self.broken()
        del w["canon"]["power"]["skills"][0]["limits"]
        self.assertIn("SKILL_SHAPE", codes(M.validate(w)[1]))

    def test_card_shows_limits_and_weakness(self):
        text = M.render_card(M.cut_card(self.world, "s6-1", allow_draft=True))
        self.assertIn("điểm yếu: mỗi đường chém chéo từ vai trái để hở sườn phải", text)
        self.assertIn("không làm được:", text)

    def test_grudge_is_two_way_with_whom_it_is_for(self):
        mid = M.replay(self.world, self.ix, stop_before="s6-1")
        self.assertEqual(mid["relations"]["c_han"]["c_van"]["grudges"], [{"text": "giết sư phụ", "for": "school"}])
        self.assertIn("báo cho sư môn", M.render_card(M.cut_card(self.world, "s6-1", allow_draft=True)))
        end = M.replay(self.world, self.ix)
        self.assertEqual(end["relations"]["c_han"]["c_van"]["grudges"], [])
        self.assertEqual(end["relations"]["c_han"]["c_lam"]["debts"], [])
        w = self.broken()
        scene(w, "s6-1")["events"][2]["changes"][0]["settle_grudge"] = "món thù khác"
        self.assertIn("GRUDGE", codes(M.validate(w)[0]))

    def test_the_story_is_complete(self):
        end = M.replay(self.world, self.ix)
        self.assertTrue(self.world["journey"]["complete"])
        self.assertTrue(all(p["paid"] for p in end["plants"].values()))
        self.assertTrue(all(q["answered"] for q in end["questions"].values()))
        for ch in self.world["characters"]:
            if ch.get("arc", {}).get("end"):
                self.assertEqual(end["belief"][ch["id"]], ch["arc"]["end"])
        w = self.broken()
        scene(w, "s6-1")["events"][0]["changes"].pop(0)      # q_side never answered
        self.assertIn("QUESTION_OPEN", codes(M.validate(w)[1]))



class MoreParts(Base):
    """Telling order, development ledger, faction goals, reputation, history, budget, foreshadowing."""

    def flashback_world(self):
        w = self.broken()
        ch = w["journey"]["chapters"]
        ch[0]["scenes"] = ["s1-1"]
        ch[1]["scenes"] = ["s2-1", "s1-2"]          # the funeral is told after the year in the valley
        scene(w, "s1-2")["told_as"] = "flashback"
        return w

    def test_flashback_must_be_marked(self):
        w = self.flashback_world()
        self.assertEqual(M.validate(w)[0], [])
        del scene(w, "s1-2")["told_as"]
        self.assertIn("CHAPTER", codes(M.validate(w)[0]))
        w2 = self.broken()
        scene(w2, "s2-1")["told_as"] = "flashback"   # marked, but told in order
        self.assertIn("CHAPTER", codes(M.validate(w2)[0]))

    def test_flashback_card_uses_story_state_and_telling_order(self):
        w = self.flashback_world()
        card = M.cut_card(w, "s1-2", allow_draft=True)
        self.assertEqual(card["told_as"], "flashback")
        self.assertIn("Cảnh hồi tưởng", M.render_card(card))
        self.assertIn("một mình", card["continuity"]["previous"])    # told right after the valley
        han = card["power"][0]
        self.assertEqual([s["name"] for s in han["skills"]], ["Thính Tuyết Kiếm"])   # story time: before the valley

    def test_development_ledger(self):
        mid = M.replay(self.world, self.ix, stop_before="s5-1")
        self.assertEqual(mid["devs"]["p_hosuon"], "advanced")
        self.assertEqual(mid["devs"]["q_helper"], "open")
        self.assertEqual(mid["devs"]["th_thu"], "advanced")
        end = M.replay(self.world, self.ix)
        self.assertTrue(all(v == "resolved" for v in end["devs"].values()))
        card = M.cut_card(self.world, "s5-1", allow_draft=True)
        self.assertIn("câu hỏi: Ai đang giúp Đàm Thu Hàn trong ngục?", [d["text"] for d in card["open_threads"]])
        w = self.broken()
        scene(w, "s4-2")["events"][1]["changes"].append({"type": "development", "id": "p_vetchem", "status": "blocked"})
        self.assertIn("DEV", codes(M.validate(w)[0]))      # already paid in s4-1
        w = self.broken()
        del scene(w, "s6-2")["thread_resolves"]
        self.assertIn("THREAD_OPEN", codes(M.validate(w)[1]))

    def test_faction_goal_clock(self):
        mid = M.replay(self.world, self.ix, stop_before="s4-2")
        self.assertEqual(mid["clocks"]["f_thietkieu|g_tamphap"], 1)
        self.assertEqual(M.replay(self.world, self.ix)["clocks"]["f_thietkieu|g_tamphap"], 0)
        self.assertIn("Gom đủ hai quyển", M.render_card(M.cut_card(self.world, "s4-1", allow_draft=True)))
        w = self.broken()
        scene(w, "s4-2")["events"][0]["changes"][-1]["advance"] = -5
        self.assertIn("CLOCK", codes(M.validate(w)[0]))

    def test_reputation_is_kept_apart_from_truth(self):
        card = M.cut_card(self.world, "s4-1", allow_draft=True)
        van = next(s for s in card["standing"] if s["name"] == "Khuất Mộ Vân")
        self.assertEqual(van["reputation"], "phó bảo chủ nghiêm, công bằng")
        self.assertIn("giết thầy cũ", van["truth"])
        end = M.replay(self.world, self.ix)
        self.assertIn("bị phế tay đao", end["reputation"]["c_van"])

    def test_history_of_one_value(self):
        h = M.history(self.world, self.ix, ["items", "i_kiem_han"])
        self.assertEqual([v for _, _, v in h], ["c_han", "c_van", "c_han"])
        self.assertEqual(h[1][:2], ("s4-1", "s5-1"))

    def test_budget_drops_low_priority_blocks_only(self):
        full = M.render_card(M.cut_card(self.world, "s6-1", allow_draft=True))
        short = M.render_card(M.cut_card(self.world, "s6-1", allow_draft=True), budget=60)
        self.assertLess(len(short.splitlines()), len(full.splitlines()))
        self.assertIn("Bỏ bớt vì giới hạn độ dài", short)
        for keep in ("## Việc xảy ra", "## Người đọc biết gì", "## Thay đổi sau cảnh này", "## Có mặt"):
            if keep in full:
                self.assertIn(keep, short)

    def test_non_pov_inner_life_is_marked(self):
        text = M.render_card(M.cut_card(self.world, "s6-1", allow_draft=True))
        self.assertIn("Khuất Mộ Vân: không phải điểm nhìn", text)
        self.assertNotIn("Đàm Thu Hàn: không phải điểm nhìn", text)
        self.assertIn("Tả cảnh vật qua tâm trạng của Đàm Thu Hàn", text)

    def test_decisive_skill_must_be_shown_before(self):
        w = self.broken()
        scene(w, "s6-1")["uses_skills"][2]["decisive"] = True     # Vân's đao was seen in s3-1 (Lâm) and s4-1
        self.assertNotIn("FORESHADOW", codes(M.validate(w)[1]))
        w["canon"]["power"]["skills"].append({"id": "k_moi", "name": "Lạc Tuyết Chưởng", "kind": "chưởng", "levels": 1,
                                              "limits": ["x"], "weakness": ["y"], "transmission": {"by": "master"},
                                              "level_notes": {"1": "z"}})
        w["characters"][0]["initial"]["skills"]["k_moi"] = 1
        scene(w, "s6-1")["uses_skills"].append({"who": "c_han", "skill": "k_moi", "decisive": True})
        self.assertIn("FORESHADOW", codes(M.validate(w)[1]))


if __name__ == "__main__":
    unittest.main()
