"""A review sheet for a person: N random cards with their passages, to mark each card right or wrong.
  python3 scripts/review_sheet.py data/gutenberg3-medieval/cards_with_text.jsonl OUT.md --filter "Morris" -n 15
"""
import argparse
import json
import random
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from authormem import train_card  # noqa: E402

ap = argparse.ArgumentParser()
ap.add_argument("cards")
ap.add_argument("out")
ap.add_argument("--filter", default="")
ap.add_argument("-n", type=int, default=15)
ap.add_argument("--seed", type=int, default=5)
ap.add_argument("--lang", default="en")
a = ap.parse_args()
rows = [json.loads(l) for l in open(a.cards, encoding="utf-8") if l.strip()]
rows = [r for r in rows if a.filter.replace("_", " ") in r["source"].replace("_", " ")]
pick = random.Random(a.seed).sample(rows, min(a.n, len(rows)))
out = ["# Tờ duyệt thẻ", "",
       f"{len(pick)} thẻ chọn ngẫu nhiên (seed {a.seed}) trong {len(rows)} thẻ. Với mỗi thẻ, đọc đoạn văn rồi đánh dấu:",
       "- [ ] **Đúng**: mọi diễn biến có trong đoạn văn, đúng thứ tự, không có gì từ ngoài đoạn văn.",
       "- [ ] **Sai**: ghi dòng sai (ví dụ `Events 3: đoạn văn không có chi tiết này`).", ""]
for i, r in enumerate(pick, 1):
    card = {**r["card"], "length": train_card.round_length(train_card.word_count(r["text"]))}
    out += [f"## {i}. đoạn {r['row']}-{r['seg']}: {r['source']}", "",
            "- [ ] Đúng   - [ ] Sai: ______", "", "**Thẻ**", "", "```", train_card.render(card, a.lang), "```", "",
            "**Đoạn văn**", "", r["text"], "", "---", ""]
Path(a.out).write_text("\n".join(out), encoding="utf-8")
print(f"đã ghi {a.out}: {len(pick)} thẻ")
