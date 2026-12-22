"""The new core features also work in wuxia: oaths of the martial world, use limits and the cost
paid, a secret one is sworn to keep, optional levels, creeds on the card.
Run: python3 -m unittest discover -s tests"""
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


class Core(unittest.TestCase):
    def setUp(self):
        self.world = M.load_world(WORLD)

    def broken(self):
        return copy.deepcopy(self.world)

    def test_sworn_brotherhood_is_an_oath_of_the_pack(self):
        w = self.broken()
        scene(w, "s3-1")["events"][0]["changes"].append(
            {"type": "oath", "who": "c_han", "to": "c_lam", "kind": "brotherhood", "text": "sống chết có nhau"})
        self.assertEqual(M.validate(w), ([], []))
        text = M.render_card(M.cut_card(w, "s3-2"))
        self.assertIn("Đàm Thu Hàn đã thề với Khuất Bá Lâm (kết nghĩa): sống chết có nhau (từ cảnh s3-1)", text)

    def test_hurting_a_sworn_brother_warns(self):
        w = self.broken()
        scene(w, "s3-1")["events"][0]["changes"] += [
            {"type": "oath", "who": "c_han", "to": "c_lam", "kind": "brotherhood"}]
        scene(w, "s3-2")["events"][0]["changes"].append(
            {"type": "injury", "who": "c_lam", "add": "trầy tay", "by": "c_han"})
        self.assertIn("OATH_AGAINST", codes(M.validate(w)[1]))

    def test_inner_force_has_a_use_limit_and_a_cost_each_time(self):
        w = self.broken()
        s = next(x for x in w["canon"]["power"]["skills"] if x["id"] == "k_thinhtuyet")
        s["uses"], s["pay_each_use"] = {"times": 1, "per_days": 1}, True    # vận công rồi phải điều tức
        self.assertIn("COST_UNPAID", codes(M.validate(w)[0]))
        for sid in ("s4-3", "s6-1"):                     # Hàn uses it in these two scenes
            scene(w, sid)["events"][0]["changes"].append(
                {"type": "cost_paid", "who": "c_han", "skill": "k_thinhtuyet", "text": "tay tê lạnh thêm"})
        self.assertEqual(M.validate(w)[0], [])
        scene(w, "s6-1")["uses_skills"].append({"who": "c_han", "skill": "k_thinhtuyet"})
        self.assertIn("USE_LIMIT", codes(M.validate(w)[0]))

    def test_an_oath_of_secrecy_binds_the_knower(self):
        w = self.broken()
        ch = next(c for _, sc in M.scenes(w) for e in sc["events"] for c in e["changes"]
                  if c["type"] == "knowledge" and c["to"] == "knows")
        ch["bound"] = "thề với sư môn không nói ra"
        st = M.replay(w, M.index(w))
        self.assertEqual(st["bound"][ch["who"]][ch["secret"]], "thề với sư môn không nói ra")

    def test_levels_are_optional_and_the_word_is_the_packs(self):
        self.assertIn("tầng 3/3", M.render_card(M.cut_card(self.world, "s6-1")))
        w = self.broken()
        s = next(x for x in w["canon"]["power"]["skills"] if x["id"] == "k_yenhoi")
        del s["levels"]
        next(c for c in w["characters"] if c["id"] == "c_yen")["initial"]["skills"]["k_yenhoi"] = 1
        self.assertNotIn("LEVEL_NOTES", codes(M.validate(w)[1]))
        sid = next(sc["id"] for _, sc in M.scenes(w) if "c_yen" in sc["present"])
        text = M.render_card(M.cut_card(w, sid))
        self.assertIn(s["name"], text)
        self.assertNotIn(f"{s['name']} tầng", text)

    def test_creed_is_on_the_card(self):
        self.assertIn("Thính Tuyết Môn: Mỗi đời chỉ truyền tâm pháp cho một đệ tử",
                      M.render_card(M.cut_card(self.world, "s3-1")))


if __name__ == "__main__":
    unittest.main()
