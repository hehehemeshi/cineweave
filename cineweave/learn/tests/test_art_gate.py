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

    def test_taller_character_keeps_line_weight_and_rig(self):
        import numpy as np
        from cineweave.animation.character import derive, puppet
        from cineweave.animation.motion.puppet_actions import ACTIONS
        import test_learn
        toy = test_learn.TestPuppet()
        spec = toy.spec()
        spec["arm_shape"] = dict(reach=50.0, width=[[0, 18], [1, 18]])
        base = puppet.build(spec, dict(d=toy.drawing("down"), u=toy.drawing("up")))
        rec = dict(id="cao", loai="nguoi_lon", derive=dict(
            body="thu", stretch=[[95, 120, 12]], recolour=[{"from": list(toy.PINK), "to": [84, 118, 168], "parts": ["body*", "sleeve*"]}],
            head=[dict(op="ellipse", c=[70, 40], r=[28, 28], fill=[252, 212, 178])],
            head_back=[dict(op="ellipse", c=[70, 14], r=[12, 8], fill=[90, 60, 40])]))
        pack = derive.derive(rec, lambda cid: json.loads(json.dumps(base["meta"])) and dict(meta=json.loads(json.dumps(base["meta"])), parts=dict(base["parts"])))
        self.assertAlmostEqual(pack["meta"]["ground_y"], base["meta"]["ground_y"] + 12, delta=0.1)
        self.assertEqual(pack["meta"]["order"][0], "head_back", "búi tóc sau đầu nằm sau cùng")
        side = lambda p, y: int((p["parts"]["body"][int((y + 30) * 4), :, :3][p["parts"]["body"][int((y + 30) * 4), :, 3] > 127].sum(-1) < 260).sum())
        self.assertAlmostEqual(side(pack, 110), side(base, 105), delta=6, msg="kéo dài thân mà nét dọc dày lên")
        mid = pack["parts"]["body"][int((112 + 30) * 4), int((70 + 30) * 4), :3].astype(int)
        self.assertLess(np.abs(mid - [84, 118, 168]).max(), 12)
        p = puppet.Puppet(pack)
        frames = [np.asarray(p.render(ACTIONS[n][2](t))) for n, t in (("idle", 0.0), ("wave", 0.3))]
        self.assertTrue(all((f[..., 3] > 127).sum() > 20000 for f in frames))
        self.assertFalse(np.array_equal(*frames))


if __name__ == "__main__":
    unittest.main()
