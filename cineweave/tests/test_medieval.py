"""Tests for the core features added with the genre split, and for the medieval pack, on
worlds/sample-medieval (a draft world). Each new check fires on a broken copy and stays silent on
the sample. Run: python3 -m unittest discover -s tests"""
import copy
import sys
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(ROOT))
import memory as M  # noqa: E402

WORLD = ROOT / "worlds" / "sample-medieval"
WUXIA = ROOT / "worlds" / "sample-wuxia"


def scene(world, sid):
    return next(sc for _, sc in M.scenes(world) if sc["id"] == sid)


def skill(world, kid):
    return next(s for s in world["canon"]["power"]["skills"] if s["id"] == kid)


def char(world, cid):
    return next(c for c in world["characters"] if c["id"] == cid)


def codes(problems):
    return {p["code"] for p in problems}


def card(world, sid, fmt="lines"):
    return M.render_card(M.cut_card(world, sid, allow_draft=True), fmt)


class Base(unittest.TestCase):
    def setUp(self):
        self.world = M.load_world(WORLD)
        self.ix = M.index(self.world)

    def broken(self):
        return copy.deepcopy(self.world)

    def assertBlocks(self, world, code, sid="s3-1"):
        errs, _ = M.validate(world)
        self.assertIn(code, codes(errs))
        with self.assertRaises(M.CardError):
            M.cut_card(world, sid, allow_draft=True)

    def assertWarns_(self, world, code):
        errs, warns = M.validate(world)
        self.assertEqual(errs, [])
        self.assertIn(code, codes(warns))


class Sample(Base):
    def test_sample_has_no_errors_and_no_warnings(self):
        self.assertEqual(M.validate(self.world), ([], []))

    def test_sample_stays_a_draft(self):
        with self.assertRaises(M.CardError) as cm:
            M.cut_card(self.world, "s3-1")
        self.assertIn("Chưa duyệt", str(cm.exception))

    def test_pack_is_chosen_by_meta_genre(self):
        self.assertEqual(M.pack_of(self.world).NAME, "medieval")
        self.assertEqual(M.pack_of(M.load_world(WUXIA)).NAME, "wuxia")

    def test_genre_missing_warns_and_unknown_errors(self):
        w = self.broken()
        del w["canon"]["meta"]["genre"]
        self.assertIn("GENRE", codes(M.validate(w)[1]))
        w["canon"]["meta"]["genre"] = "scifi"
        self.assertIn("GENRE", codes(M.validate(w)[0]))

    def test_parts_table_lists_the_pack_parts(self):
        parts = M.render_parts(self.world)
        for row in ("| Tài nghệ và phép |", "| Lời thề |", "| Thái ấp và tước vị |", "| Ngày có tên (lễ, giỗ) |"):
            self.assertIn(row, parts)
        self.assertNotIn("võ công", parts)


class Oaths(Base):
    def test_oath_and_fief_are_replayed(self):
        before = M.replay(self.world, self.ix, stop_before="s1-1")
        self.assertEqual(before["oaths"], [])
        self.assertEqual(before["holders"]["p_hollin"], "f_holt")
        mid = M.replay(self.world, self.ix, stop_before="s2-1")
        self.assertEqual([(o["who"], o["to"], o["kind"]) for o in M.active_oaths(mid)],
                         [("c_aldwen", "c_haverel", "fealty")])
        self.assertEqual(mid["fiefs"]["p_hollin"]["vassal"], "c_aldwen")
        self.assertEqual(mid["holders"]["p_hollin"], "f_holt")       # granted in law, not yet in hand
        end = M.replay(self.world, self.ix)
        self.assertEqual(end["holders"]["p_hollin"], "c_aldwen")

    def test_unknown_kind_and_breaking_an_oath_never_sworn_are_errors(self):
        w = self.broken()
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "oath", "who": "c_aldwen", "to": "c_merrow", "kind": "brotherhood"})
        self.assertBlocks(w, "OATH")
        w = self.broken()
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "oath", "who": "c_aldwen", "to": "c_merrow", "act": "break"})
        self.assertBlocks(w, "OATH")

    def test_fealty_to_one_lord_at_a_time(self):
        w = self.broken()
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "oath", "who": "c_aldwen", "to": "c_merrow", "kind": "fealty"})
        self.assertBlocks(w, "OATH")
        w = self.broken()                       # a vow to someone else is not a second fealty
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "oath", "who": "c_aldwen", "to": "c_merrow", "kind": "vow", "text": "không nói với thầy tu nào"})
        self.assertEqual(M.validate(w)[0], [])

    def test_acting_against_a_sworn_lord_warns_unless_the_oath_is_broken(self):
        w = self.broken()                       # P7 of the gap table
        changes = scene(w, "s3-1")["events"][1]["changes"]
        changes.append({"type": "relation", "from": "c_aldwen", "to": "c_haverel",
                        "add_grudge": {"text": "giết cha", "for": "family"}})
        self.assertWarns_(w, "OATH_AGAINST")
        changes.append({"type": "oath", "who": "c_aldwen", "to": "c_haverel", "act": "break"})
        self.assertNotIn("OATH_AGAINST", codes(M.validate(w)[1]))
        end = M.replay(w, M.index(w))
        self.assertEqual(end["holders"]["p_hollin"], "c_haverel")    # the fief goes back to the lord
        self.assertIsNone(end["fiefs"]["p_hollin"]["vassal"])
        self.assertIn("đã bội thề với Haverel Dunmere", M.render_state(w, end))

    def test_grudge_for_the_lord_needs_a_sworn_lord(self):
        w = self.broken()
        scene(w, "s2-1")["events"][1]["changes"][2]["add_grudge"]["for"] = "lord"   # Varric swore to no one
        self.assertBlocks(w, "GRUDGE", "s2-1")
        w = self.broken()
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "relation", "from": "c_aldwen", "to": "c_merrow", "add_grudge": {"text": "x", "for": "lord"}})
        self.assertNotIn("GRUDGE", codes(M.validate(w)[0]))

    def test_card_shows_oaths_fiefs_and_titles(self):
        text = card(self.world, "s3-1")
        self.assertIn("## Lời thề lúc vào cảnh", text)
        self.assertIn("Aldwen Corrow đã thề với Haverel Dunmere (trung thành chư hầu)", text)
        self.assertIn("Thái ấp Cối xay Hollin: của Haverel Dunmere, ban cho Aldwen Corrow", text)
        self.assertIn("Aldwen Corrow: hiệp sĩ", text)


class Places(Base):
    def test_a_place_changes_hands_to_a_character(self):
        self.assertIn("Thuộc về: Nhà Holt", card(self.world, "s2-1"))
        w = self.broken()                       # a third scene at Hollin shows the new holder
        sc = copy.deepcopy(scene(w, "s2-1"))
        sc.update(id="s2-2", days_before=0, events=[], uses_skills=[], uses_items=[], extras=[])
        w["journey"]["stages"][1]["scenes"].append(sc)
        w["journey"]["chapters"][1]["scenes"].append("s2-2")
        self.assertIn("Thuộc về: Aldwen Corrow", card(w, "s2-2"))

    def test_holder_must_exist(self):
        w = self.broken()
        scene(w, "s2-1")["events"][0]["changes"][3]["to"] = "c_khongco"
        self.assertBlocks(w, "REF", "s2-1")


class UsesAndCost(Base):
    def test_uses_are_limited_per_period(self):
        w = self.broken()                       # P6: a second use the next night
        sc = copy.deepcopy(scene(w, "s3-1"))
        sc.update(id="s3-2", days_before=1, acts_on_secrets=[],
                  events=[{"id": "e1", "text": "x", "changes": [
                      {"type": "cost_paid", "who": "c_merrow", "skill": "k_giuhoi", "text": "một năm nữa"}]}])
        w["journey"]["stages"][2]["scenes"].append(sc)
        w["journey"]["chapters"][2]["scenes"].append("s3-2")
        self.assertBlocks(w, "USE_LIMIT", "s3-2")
        sc["days_before"] = 30
        self.assertNotIn("USE_LIMIT", codes(M.validate(w)[0]))

    def test_every_use_must_record_the_cost_paid(self):
        w = self.broken()
        ch = scene(w, "s3-1")["events"][0]["changes"]
        ch[:] = [c for c in ch if c["type"] != "cost_paid"]
        self.assertBlocks(w, "COST_UNPAID")

    def test_uses_field_must_be_well_formed(self):
        w = self.broken()
        skill(w, "k_giuhoi")["uses"] = {"times": 0, "per_days": 30}
        self.assertBlocks(w, "USE_LIMIT")

    def test_magic_must_declare_limit_cost_and_standing(self):
        for field, code in (("uses", "MAGIC_LIMIT"), ("pay_each_use", "MAGIC_COST"), ("cost", "MAGIC_COST")):
            w = self.broken()
            del skill(w, "k_giuhoi")[field]
            self.assertIn(code, codes(M.validate(w)[0]), field)
        w = self.broken()
        del skill(w, "k_giuhoi")["magic"]["standing"]
        self.assertIn("MAGIC", codes(M.validate(w)[0]))

    def test_card_shows_uses_left_and_the_cost_paid_this_time(self):
        text = card(self.world, "s3-1")
        self.assertIn("còn dùng được 1/1 lần trong 30 ngày", text)
        self.assertIn("Merrow Lisk trả giá cho Phép Giữ Hơi lần này: mất một năm tuổi thọ", text)
        self.assertIn("## Giá đã trả", M.render_state(self.world, M.replay(self.world, self.ix)))


class Levels(Base):
    def test_a_skill_without_levels_has_no_level_warning_or_tier(self):
        self.assertNotIn("levels", skill(self.world, "k_giuhoi"))
        text = card(self.world, "s3-1")
        self.assertIn("- Merrow Lisk: Phép Giữ Hơi (giữ hơi thở", text)
        self.assertNotIn("tầng", text)
        self.assertNotIn("1/1 (", text)

    def test_a_level_above_one_needs_levels(self):
        w = self.broken()
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "power", "who": "c_aldwen", "skill": "k_kiemkhien", "level": 2})
        self.assertBlocks(w, "LEVEL")


class Names(Base):
    def test_banned_names_match_whole_words(self):
        w = self.broken()                       # P5: "Borsalen" only contains "Bors"
        char(w, "c_varric")["name"] = "Borsalen Holt"
        self.assertNotIn("NAME_BANNED", codes(M.validate(w)[0]))
        char(w, "c_varric")["name"] = "Bors Holt"
        self.assertBlocks(w, "NAME_BANNED")
        c = M.cut_card(self.world, "s2-1", allow_draft=True)
        self.assertEqual(codes(M.draft_check(self.world, c, "Chàng nghĩ tới Borsalen.")[0]), set())
        self.assertIn("NAME_BANNED", codes(M.draft_check(self.world, c, "Chàng nhớ chuyện kể về Camelot.")[0]))

    def test_titles_before_names_are_not_unknown_names(self):
        c = M.cut_card(self.world, "s1-1", allow_draft=True)
        _, warns = M.draft_check(self.world, c, "Cả sảnh im lặng khi Ser Aldwen quỳ xuống trước Haverel Dunmere.")
        self.assertNotIn("NAME_UNKNOWN", codes(warns))
        _, warns = M.draft_check(self.world, c, "Cả sảnh im lặng khi Ser Bodric Vane bước vào.")
        self.assertIn("NAME_UNKNOWN", codes(warns))

    def test_transmission_compares_the_house_field(self):
        self.assertNotIn("TRANSMISSION", codes(M.validate(self.world)[1]))     # Merrow Lisk is a Lisk
        w = self.broken()
        char(w, "c_merrow")["house"] = "Corrow"
        self.assertWarns_(w, "TRANSMISSION")
        w = self.broken()
        del char(w, "c_merrow")["house"]       # medieval does not read the house from the name
        self.assertWarns_(w, "TRANSMISSION")


class Church(Base):
    def test_confession_binds_and_telling_it_warns(self):
        st = M.replay(self.world, self.ix)
        self.assertIn("s_thuocdoc", st["bound"]["c_tamsel"])
        w = self.broken()                       # P3: the priest breaks the seal
        sc = scene(w, "s1-2")
        sc["present"].append("c_aldwen")
        sc["events"][1]["changes"].append({"type": "knowledge", "who": "c_aldwen", "secret": "s_thuocdoc",
                                           "to": "suspects", "how": "told", "from": "c_tamsel"})
        self.assertWarns_(w, "BOUND")

    def test_card_marks_the_bound_knower(self):
        w = self.broken()
        sc = copy.deepcopy(scene(w, "s1-2"))
        sc.update(id="s1-3", events=[], secrets_in_play=["s_thuocdoc"])
        w["journey"]["stages"][0]["scenes"].append(sc)
        w["journey"]["chapters"][0]["scenes"].append("s1-3")
        self.assertIn("Cha Tamsel biết (bị buộc giữ kín)", card(w, "s1-3"))

    def test_witchcraft_in_front_of_the_church_warns(self):
        w = self.broken()
        scene(w, "s3-1")["present"].append("c_tamsel")
        self.assertWarns_(w, "WITCHCRAFT_SEEN")
        skill(w, "k_giuhoi")["magic"]["standing"] = "lawful"
        self.assertNotIn("WITCHCRAFT_SEEN", codes(M.validate(w)[1]))

    def test_relic_and_rite_are_needed_when_the_magic_names_them(self):
        w = self.broken()
        w["canon"]["power"]["rites"] = [{"id": "r_thuc", "name": "thức trắng bên lửa", "at": "rừng"}]
        skill(w, "k_giuhoi")["magic"]["needs"] = {"rite": "r_thuc"}
        skill(w, "k_giuhoi")["needs_items"] = ["i_hienchuong"]       # a relic: the core's hold rule
        self.assertBlocks(w, "RITE")
        self.assertIn("NEEDS_ITEM", codes(M.validate(w)[0]))
        scene(w, "s3-1")["rites"] = [{"who": "c_merrow", "rite": "r_thuc"}]
        del skill(w, "k_giuhoi")["needs_items"]
        self.assertEqual(M.validate(w)[0], [])
        w["canon"]["power"]["rites"][0]["at"] = "tu viện"
        self.assertBlocks(w, "RITE")


class Calendar(Base):
    def test_named_day_is_on_the_card(self):
        self.assertIn("Hôm nay là: Lễ Thánh Lửa mùa thu", card(self.world, "s1-1"))
        self.assertNotIn("Hôm nay là", card(self.world, "s2-1"))

    def test_fighting_on_a_feast_day_warns(self):
        w = self.broken()
        w["canon"]["meta"]["calendar"]["named_days"][0]["day"] = 2          # the fight at Hollin is on day 2
        self.assertWarns_(w, "FEAST_FIGHT")
        w["canon"]["meta"]["calendar"]["named_days"][0]["kind"] = "death_day"
        self.assertNotIn("FEAST_FIGHT", codes(M.validate(w)[1]))


class Romance(Base):
    def test_dubbing_changes_the_title(self):
        w = self.broken()
        scene(w, "s3-1")["events"][1]["changes"].append(
            {"type": "title", "who": "c_aldwen", "to": "lãnh chúa Hollin", "by": "c_haverel"})
        self.assertEqual(M.validate(w)[0], [])
        self.assertEqual(M.replay(w, M.index(w))["titles"]["c_aldwen"], "lãnh chúa Hollin")
        self.assertIn("Aldwen Corrow từ đây là lãnh chúa Hollin (do Haverel Dunmere phong)", card(w, "s3-1"))

    def test_hidden_identity_is_on_the_card_and_in_the_names(self):
        w = self.broken()
        w["canon"]["secrets"].append({"id": "s_danh", "text": "Hiệp sĩ Áo Xám là Aldwen Corrow"})
        char(w, "c_aldwen")["identity_secret"] = "s_danh"
        scene(w, "s2-1")["events"][0]["changes"].insert(0, {"type": "known_as", "who": "c_aldwen", "to": "Hiệp sĩ Áo Xám"})
        self.assertEqual(M.validate(w)[0], [])
        text = card(w, "s3-1")
        self.assertIn('Aldwen Corrow đang được gọi là "Hiệp sĩ Áo Xám"; Merrow Lisk chưa biết tên thật', text)
        c = M.cut_card(w, "s3-1", allow_draft=True)
        self.assertNotIn("NAME_UNKNOWN", codes(M.draft_check(w, c, "Bà gọi chàng là Hiệp sĩ Áo Xám.")[1]))

    def test_an_enchantment_is_lifted_only_by_its_condition(self):
        w = self.broken()
        scene(w, "s2-1")["events"][1]["changes"].append(
            {"type": "injury", "who": "c_varric", "add": "bị yểm câm", "release": "được tha thứ trước mặt dân làng"})
        heal = {"type": "injury", "who": "c_varric", "heal": "bị yểm câm"}
        scene(w, "s2-1")["events"][1]["changes"].append(heal)
        self.assertBlocks(w, "RELEASE", "s2-1")
        heal["met"] = "được tha thứ trước mặt dân làng"
        self.assertEqual(M.validate(w)[0], [])

    def test_card_states_the_release_condition(self):
        w = self.broken()
        scene(w, "s2-1")["events"][1]["changes"].append(
            {"type": "injury", "who": "c_aldwen", "add": "bị yểm ngủ", "release": "một nụ hôn của người không mang ơn chàng"})
        self.assertIn("bị yểm ngủ (chỉ giải được khi: một nụ hôn của người không mang ơn chàng)", card(w, "s3-1"))

    def test_a_rumour_foreshadows_a_skill(self):
        w = self.broken()
        ch = scene(w, "s2-1")["events"][1]["changes"]
        ch[:] = [c for c in ch if c["type"] != "rumour"]
        self.assertWarns_(w, "FORESHADOW")
        ch.append({"type": "plant", "id": "p_ba", "text": "dân làng nhắc tới bà Lisk", "skill": "k_giuhoi"})
        self.assertNotIn("FORESHADOW", codes(M.validate(w)[1]))


class CourtlyLove(Base):
    def love(self, w, **extra):
        w["characters"].append({"id": "c_isolt", "name": "Elswyth Dunmere", "gender": "nữ", "pronoun": "nàng",
                                "faction": "f_dunmere", "house": "Dunmere", "role": "con gái lãnh chúa",
                                "want": "x", "look": {"face": "y"}, "initial": {"place": "p_rungai"}})
        w["canon"]["items"].append({"id": "i_khan", "name": "khăn tay thêu nai trắng", "holder": "c_isolt"})
        sc = scene(w, "s3-1")
        sc["present"].append("c_isolt")
        sc["events"][1]["changes"].append({"type": "oath", "who": "c_aldwen", "to": "c_isolt", "kind": "love_service",
                                           "text": "phục vụ nàng, không nói tên nàng", "secret": True,
                                           "token": "i_khan", **extra})
        return w

    def test_service_token_and_secrecy(self):
        w = self.love(self.broken(), confidants=["c_merrow"])
        errs, warns = M.validate(w)
        self.assertEqual(errs, [])
        self.assertNotIn("OATH_SEEN", codes(warns))
        end = M.replay(w, M.index(w))
        self.assertEqual(end["items"]["i_khan"], "c_aldwen")
        text = M.render_state(w, end)
        self.assertIn("Aldwen Corrow đã thề với Elswyth Dunmere (phục vụ quý bà)", text)
        self.assertIn("giữ kín, chỉ Aldwen Corrow, Elswyth Dunmere, Merrow Lisk biết; vật tin: khăn tay thêu nai trắng", text)

    def test_a_secret_oath_sworn_in_front_of_others_warns(self):
        self.assertIn("OATH_SEEN", codes(M.validate(self.love(self.broken()))[1]))


class PacksStayApart(Base):
    def test_wuxia_grudge_value_is_not_medieval(self):
        w = self.broken()
        scene(w, "s2-1")["events"][1]["changes"][2]["add_grudge"]["for"] = "school"
        self.assertBlocks(w, "GRUDGE", "s2-1")

    def test_weapon_check_is_core_and_runs_here_too(self):
        w = self.broken()
        skill(w, "k_kiemkhien")["weapon"] = "giáo"          # nobody holds a spear
        self.assertIn("WEAPON", codes(M.validate(w)[0]))

    def test_medieval_oath_kinds_and_confession_are_unknown_to_wuxia(self):
        w = copy.deepcopy(M.load_world(WUXIA))
        scene(w, "s3-1")["events"][0]["changes"].append(
            {"type": "oath", "who": "c_lam", "to": "c_han", "kind": "fealty"})
        self.assertIn("OATH", codes(M.validate(w)[0]))
        w = copy.deepcopy(M.load_world(WUXIA))
        scene(w, "s6-1")["events"][2]["changes"][0]["add_grudge"] = {"text": "x", "for": "lord"}
        self.assertIn("GRUDGE", codes(M.validate(w)[0]))
        w = copy.deepcopy(M.load_world(WUXIA))
        next(c for _, sc in M.scenes(w) for e in sc["events"] for c in e["changes"]
             if c["type"] == "knowledge")["how"] = "confession"
        self.assertIn("CHANGE", codes(M.validate(w)[0]))


class CostMeter(Base):
    """The price of magic counted on a meter (years of life): optional, per skill."""

    def test_meter_goes_down_and_shows_on_card_and_report(self):
        st = M.replay(self.world, self.ix)
        self.assertEqual(st["meters"]["c_merrow"]["m_tuoitho"], 3)
        self.assertIn("tuổi thọ còn 4 năm, mỗi lần mất 1", card(self.world, "s3-1"))
        self.assertIn("(−1 năm)", card(self.world, "s3-1"))
        self.assertIn("tuổi thọ còn 3 năm", M.render_state(self.world, st))

    def test_meter_cannot_go_below_zero(self):
        w = self.broken()
        char(w, "c_merrow")["initial"]["meters"]["m_tuoitho"] = 0
        self.assertBlocks(w, "METER")

    def test_meter_needs_a_start_value(self):
        w = self.broken()
        del char(w, "c_merrow")["initial"]["meters"]
        self.assertBlocks(w, "METER")

    def test_amount_overrides_per_use_and_needs_a_meter(self):
        w = self.broken()
        paid = next(c for ev in scene(w, "s3-1")["events"] for c in ev.get("changes", []) if c["type"] == "cost_paid")
        paid["amount"] = 5
        self.assertBlocks(w, "METER")                      # 4 years left, 5 asked
        paid["amount"] = 2
        self.assertEqual(M.replay(w, M.index(w))["meters"]["c_merrow"]["m_tuoitho"], 2)
        del skill(w, "k_giuhoi")["cost_meter"]
        self.assertBlocks(w, "METER")                      # an amount with no meter to take it from

    def test_meter_is_optional(self):
        w = self.broken()
        del skill(w, "k_giuhoi")["cost_meter"]
        del char(w, "c_merrow")["initial"]["meters"]
        self.assertEqual(M.validate(w)[0], [])


class BannedNamesOnePlace(Base):
    def test_banned_names_come_only_from_the_world_file(self):
        w = self.broken()
        w["canon"]["naming"]["banned_names"] = []
        w["characters"][0]["name"] = "Lancelot Corrow"
        self.assertNotIn("NAME_BANNED", codes(M.validate(w)[0]))
        w = self.broken()
        w["characters"][0]["name"] = "Lancelot Corrow"
        self.assertIn("NAME_BANNED", codes(M.validate(w)[0]))


if __name__ == "__main__":
    unittest.main()
