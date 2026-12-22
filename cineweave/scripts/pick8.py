"""Pick the best of 8 drafts per card using both judges (fidelity + coherence).

  python3 -I scripts/pick8.py RUN_DIR CARDS_FILE [--style STYLE.json --out KIND]   # reads RUN_DIR/w8_KEY.json, w8_fid_out*.jsonl, w8_coh_out*.jsonl,
                                                    # write8_out.jsonl; writes RUN_DIR/write_p8.jsonl and prints a table

Pick rule, in order: narration in the person the card asks for; fewest serious faults (fidelity
contradicts + invented, plus coherence issues marked major); most card events done; fewest minor
coherence issues; lower draft number. Coherence comes before events done because it was the main
weakness found on 2026-12-14.

With --style (scores from scripts/style_score.py, higher = more like the author): keep the drafts in
the right person with the fewest serious faults, drop those whose events done is more than 0.25 below
the best of that group, and take the one that reads most like the author. Added 2026-12-14 because
picking on faults alone chose flat, short drafts that readers spotted more easily.
"""
import json
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
from judge import card_narration, load  # noqa: E402


def draft_stats(fid, coh, want):
    ev = fid.get("events", [])
    got = fid.get("narration")
    narr_ok = not (want in ("first", "third") and got in ("first", "third", "mixed") and got != want)
    issues = coh.get("issues", [])
    return {
        "narr_ok": narr_ok,
        "done": sum(e == "done" for e in ev) / max(1, len(ev)),
        "fid_bad": sum(i.get("type") in ("contradicts", "invented") for i in fid.get("issues", [])),
        "major": sum(i.get("severity") == "major" for i in issues),
        "minor": sum(i.get("severity") != "major" for i in issues),
    }


def rank_key(s, draft_no):
    return (s["narr_ok"], -(s["fid_bad"] + s["major"]), s["done"], -s["minor"], -draft_no)


def choose(rows, style=None):
    """rows: (rank_key, stats, keyinfo, neutral_id). Returns the chosen row."""
    if style is None:
        return max(rows, key=lambda r: r[0])
    top = max((r[0][0], r[0][1]) for r in rows)
    group = [r for r in rows if (r[0][0], r[0][1]) == top]
    best_done = max(r[1]["done"] for r in group)
    group = [r for r in group if r[1]["done"] >= best_done - 0.25]
    return max(group, key=lambda r: (style[r[3]], r[0]))


def main(rd, cards_file, style_file=None, out_kind="p8"):
    rd = Path(rd)
    key = json.loads((rd / "w8_KEY.json").read_text())
    fid = {x["id"]: x for f in sorted(rd.glob("w8_fid_out*.jsonl")) for x in load(f)}
    coh = {x["id"]: x for f in sorted(rd.glob("w8_coh_out*.jsonl")) for x in load(f)}
    missing = [i for i in key if i not in fid or i not in coh]
    if missing:
        sys.exit(f"thiếu kết quả chấm cho {len(missing)} bản: {missing[:5]}")
    want = card_narration(cards_file)
    texts = {(x["id"], x["k"]): x["text"] for x in load(rd / "write8_out.jsonl")}
    style = None
    if style_file:
        raw = json.loads(Path(style_file).read_text())
        style = {i: raw[f"{k['id']}|{k['temp']}#{k['k']}"] for i, k in key.items()}
    by_card = defaultdict(list)
    by_temp = defaultdict(list)
    for i, k in key.items():
        s = draft_stats(fid[i], coh[i], want.get(k["id"]))
        draft_no = (0 if k["temp"] == "t0.80" else 4) + k["k"]
        by_card[k["id"]].append((rank_key(s, draft_no), s, k, i))
        by_temp[k["temp"]].append(s)
    print(f"{'nhiệt độ':9} {'bản':>4} {'sai ngôi':>9} {'lỗi nặng mạch lạc':>18} {'trái thẻ+bịa':>13} {'diễn biến đúng':>15}")
    for t, ss in sorted(by_temp.items()):
        n = len(ss)
        print(f"{t:9} {n:4} {sum(not s['narr_ok'] for s in ss):9} {sum(s['major'] for s in ss) / n:18.2f} "
              f"{sum(s['fid_bad'] for s in ss) / n:13.2f} {sum(s['done'] for s in ss) / n:15.0%}")
    with open(rd / f"write_{out_kind}.jsonl", "w", encoding="utf-8") as f:
        for cid, rows in sorted(by_card.items()):
            _, s, k, i = choose(rows, style)
            if style:
                s = {**s, "style": round(style[i], 2)}
            f.write(json.dumps({"id": cid, "kind": out_kind, "src": i, "temp": k["temp"], "k": k["k"], **s,
                                "text": texts[(f"{cid}|{k['temp']}", k["k"])]}, ensure_ascii=False) + "\n")
            print(f"  {cid:7} chọn {i} {k['temp']} #{k['k']}: nặng {s['major']}, trái/bịa {s['fid_bad']}, "
                  f"diễn biến {s['done']:.0%}, nhẹ {s['minor']}" + (f", giọng {s['style']}" if style else ""))
    print(f"đã ghi {rd / f'write_{out_kind}.jsonl'}")


if __name__ == "__main__":
    a = sys.argv[1:]
    opt = {a[i]: a[i + 1] for i in range(2, len(a) - 1, 2)}
    if len(a) < 2 or set(opt) - {"--style", "--out"}:
        sys.exit(__doc__)
    main(a[0], a[1], opt.get("--style"), opt.get("--out", "p8"))
