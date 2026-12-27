"""Luật kiến trúc: trong gói cineweave, tầng trên chỉ gọi tầng dưới (hoặc cùng tầng). Xem docs/architecture.md.

    python -m unittest discover -s tests
"""
import ast
import unittest
from pathlib import Path

SRC = Path(__file__).resolve().parents[1] / "src" / "cineweave"

# Số nhỏ là tầng thấp. Một mô-đun chỉ được import mô-đun ở tầng có số nhỏ hơn hoặc bằng.
STORY = {"core": 0, "memory": 1, "checks": 2, "writing": 3, "production": 4, "pipeline": 5, "reporting": 5,
         "tools": 6, "observability": 6}
ANIMATION = {"core": 0, "audio": 0, "character": 1, "motion": 1, "stage": 2, "film": 3}

# Nợ đã biết, ghi rõ để không âm thầm tăng thêm. Bỏ dần từng dòng khi gỡ xong.
KNOWN_DEBT = {
    ("checks.checks", "cineweave.memory.visual"),        # ổn về tầng; ghi lại vì là import trễ trong hàm
}


def imports(path):
    tree = ast.parse(path.read_text(encoding="utf-8"))
    for node in ast.walk(tree):
        if isinstance(node, ast.ImportFrom) and node.module and node.level == 0:
            yield node.module
            for a in node.names:
                yield f"{node.module}.{a.name}"
        elif isinstance(node, ast.Import):
            for a in node.names:
                yield a.name
        elif isinstance(node, ast.ImportFrom) and node.level > 0:
            yield "RELATIVE"


class Layers(unittest.TestCase):
    def check(self, root, prefix, order, also_allowed=()):
        bad = []
        for layer, rank in order.items():
            for f in sorted((root / layer).glob("**/*.py")):
                for mod in imports(f):
                    if mod == "RELATIVE":
                        if "packs" not in f.parts and f.name != "__init__.py":
                            bad.append(f"{f.relative_to(SRC)}: import tương đối (dùng tên đầy đủ cineweave....)")
                        continue
                    if any(mod == a or mod.startswith(a + ".") for a in also_allowed):
                        continue
                    if not mod.startswith(prefix + "."):
                        if mod.startswith("cineweave.") and prefix != "cineweave":
                            bad.append(f"{f.relative_to(SRC)}: gọi ra ngoài phần của mình ({mod})")
                        continue
                    other = mod[len(prefix) + 1:].split(".")[0]
                    if other in order and order[other] > rank:
                        bad.append(f"{f.relative_to(SRC)} (tầng {layer}) gọi lên tầng {other}: {mod}")
        self.assertEqual(sorted(set(bad)), [])

    def test_story_layers_only_call_downwards(self):
        self.check(SRC, "cineweave", STORY)

    def test_story_does_not_depend_on_animation_or_learning(self):
        for layer in STORY:
            for f in (SRC / layer).glob("**/*.py"):
                for mod in imports(f):
                    self.assertFalse(mod.startswith(("cineweave.animation", "cineweave.learning")), f"{f}: {mod}")

    def test_animation_layers_only_call_downwards(self):
        self.check(SRC / "animation", "cineweave.animation", ANIMATION,
                   also_allowed=("cineweave.animation", "cineweave.animation.paths", "cineweave.core.paths"))

    def test_no_module_finds_data_from_its_own_location(self):
        """Đường dẫn dữ liệu chỉ được suy ra ở paths.py; chỗ khác dùng __file__ là sai (trừ đọc tệp mẫu nằm cạnh mã)."""
        allowed = {"core/paths.py", "animation/paths.py", "animation/film/film.py"}
        bad = [str(f.relative_to(SRC)) for f in SRC.glob("**/*.py")
               if "__file__" in f.read_text(encoding="utf-8") and str(f.relative_to(SRC)) not in allowed]
        self.assertEqual(bad, [])


if __name__ == "__main__":
    unittest.main()
