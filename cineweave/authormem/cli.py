"""Command line."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

from .base import *
from .loader import *
from .state import *
from .checks import *
from .card import *
from .draft import *
from .report import *
from . import measure, train_card

def _print_problems(errs, warns):
    for e in errs:
        print(f"LỖI   [{e['code']}] {e['where']}: {e['msg']}")
    for w in warns:
        print(f"CẢNH BÁO [{w['code']}] {w['where']}: {w['msg']}")


def main(argv=None):
    argv = sys.argv[1:] if argv is None else argv
    if argv[:1] == ["prep-corpus"]:        # step 1: clean whole books and cut contiguous passages
        from . import corpus
        return corpus.main(argv[1:])
    if argv[:1] == ["assemble"]:           # split passages at the extractor's scene starts
        from . import assemble
        return assemble.main(argv[1:])
    ap = argparse.ArgumentParser(description="Story memory: check, state, card, draft-check")
    sub = ap.add_subparsers(dest="cmd", required=True)
    p = sub.add_parser("check", help="chạy bộ kiểm trên một thế giới")
    p.add_argument("world")
    p = sub.add_parser("view", help="phần memory một role cần (story | visual), cho một cảnh hoặc một chương")
    p.add_argument("world"); p.add_argument("role", choices=["story", "visual"]); p.add_argument("scope")
    p = sub.add_parser("apply", help="thử một proposal trên bản sao; --commit cùng --review approve thì ghi")
    p.add_argument("world"); p.add_argument("proposal"); p.add_argument("--review"); p.add_argument("--commit", action="store_true")
    p = sub.add_parser("storyboard", help="ghép storyboard một chương từ shot, keyframe, script (không dùng model)")
    p.add_argument("world"); p.add_argument("chapter", type=int); p.add_argument("--out")
    p = sub.add_parser("sbcheck", help="kiểm storyboard bằng luật (tay, sẹo, vai, máy, giờ, số người); không dùng model")
    p.add_argument("world"); p.add_argument("chapter", type=int, nargs="?")
    p = sub.add_parser("pipeline", help="CineWeave cho một thế giới: tình trạng từng bước, hoặc 'run' để chạy mọi bước tự động đang chờ")
    p.add_argument("world"); p.add_argument("action", nargs="?", default="status", choices=["status", "run", "new", "spend", "vocheck", "scope", "cinecheck", "cinelint", "voqwen", "scriptlint", "cineblanks", "cinepatch", "voapply", "reporthtml"])
    p.add_argument("rest", nargs="*"); p.add_argument("--wish"); p.add_argument("--writer", choices=["qwen-beats", "claude"])
    p.add_argument("--lora", choices=["v4", "v5-unit", "dunsany", "dunsany-v1"], help="which trained writer adapter writes this story (pipeline.WRITERS); default v5-unit (Morris)")
    p.add_argument("--chapters", type=int); p.add_argument("--scope", choices=["prose", "storyboard", "video"]); p.add_argument("--budget", type=int); p.add_argument("--compare-with", help="an earlier tale (.md) for the blind A/B eval stage")
    p = sub.add_parser("schema", help="kiểm mọi file của thế giới theo schema/memory.schema.json")
    p.add_argument("world")
    p = sub.add_parser("craft", help="soi thế giới nghèo ở đâu so với lựa chọn của người viết (lời khuyên, không chặn gì)")
    p.add_argument("world")
    p = sub.add_parser("parts", help="liệt kê các phần của memory và tình trạng từng phần")
    p.add_argument("world")
    p = sub.add_parser("state", help="in các bảng trạng thái")
    p.add_argument("world")
    p.add_argument("--before", help="mã cảnh: trạng thái lúc vào cảnh này (mặc định: cuối truyện)")
    p = sub.add_parser("card", help="cắt thẻ cho một cảnh")
    p.add_argument("world")
    p.add_argument("scene")
    p.add_argument("--format", choices=["lines", "brief", "json", "train", "train-json"], default="lines",
                   help="train: thẻ train (khuôn chung cho train và viết); train-json: thẻ train dạng JSON")
    p.add_argument("--length", type=int, help="độ dài mong muốn (chữ), chỉ dùng với --format train")
    p.add_argument("--lang", choices=["vi", "en"], default="vi", help="nhãn của thẻ train")
    p.add_argument("--narration", choices=["first", "third", "frame"], default="third", help="ngôi kể của truyện (thẻ train)")
    p.add_argument("--allow-draft", action="store_true", help="cho phép dùng mục chưa duyệt")
    p.add_argument("--budget", type=int, help="số dòng tối đa của thẻ (định dạng lines); bỏ bớt mục ít quan trọng")
    p = sub.add_parser("history", help="một giá trị trạng thái đổi thế nào qua các cảnh")
    p.add_argument("world")
    p.add_argument("path", nargs="+", help="ví dụ: items i_kiem_han | knowledge c_han s_killer | relations c_han c_lam")
    p = sub.add_parser("draft-check", help="kiểm nhanh một bài viết so với thẻ cảnh")
    p.add_argument("world")
    p.add_argument("scene")
    p.add_argument("file")
    p.add_argument("--allow-draft", action="store_true")
    p = sub.add_parser("train-pairs", help="kiểm các thẻ rút từ văn gốc và dựng cặp train (thẻ → đoạn văn)")
    p.add_argument("file", help="JSONL, mỗi dòng {\"card\": {...}, \"text\": \"đoạn văn gốc\"}")
    p.add_argument("--out", help="ghi các cặp hợp lệ ra file JSONL {\"input\", \"output\"}")
    p.add_argument("--lang", choices=["vi", "en"], default="vi", help="nhãn của thẻ (train và viết phải dùng cùng một thứ)")
    p = sub.add_parser("measure", help="số đo văn phong của từng file văn bản")
    p.add_argument("files", nargs="+")
    p.add_argument("--json", action="store_true")
    p.add_argument("--lang", choices=["vi", "en"], default="vi", help="ngôn ngữ của văn (đại từ, lời dẫn)")
    p = sub.add_parser("compare", help="so một bài với văn của tác giả: chép nguyên văn, số đo, Delta")
    p.add_argument("candidate")
    p.add_argument("--author", nargs="+", required=True, help="các file văn của tác giả cần học (nhóm A)")
    p.add_argument("--lang", choices=["vi", "en"], default="vi", help="ngôn ngữ của văn (đại từ, lời dẫn)")
    p.add_argument("--other", action="append", default=[], metavar="TÊN=FILE[,FILE]",
                   help="nhóm đối chiếu, ví dụ B=b1.txt,b2.txt hoặc R=r1.txt; lặp lại được")
    p.add_argument("--n", type=int, default=10, help="độ dài chuỗi chung tính là chép (chữ); mặc định 10")
    p.add_argument("--mfw", type=int, default=300, help="số chữ hay gặp nhất dùng cho Delta; mặc định 300")
    p.add_argument("--chunk", type=int, default=5000, help="độ dài mỗi đoạn khi tính Delta (chữ); mặc định 5000")
    a = ap.parse_args(argv)

    if a.cmd in ("train-pairs", "measure", "compare"):
        return _text_commands(a)
    if a.cmd == "pipeline":
        from . import pipeline
        if a.action == "new":
            print(pipeline.new(a.world, a.wish, writer=a.writer, lora=a.lora, chapters=a.chapters, scope=a.scope, budget_tokens=a.budget, compare_with=a.compare_with))
            return 0
        if a.action == "spend":
            print(pipeline.spend(a.world, a.rest[0], a.rest[1]))
            return 0
        if a.action == "vocheck":
            probs = pipeline.vocheck(a.world)
            print("\n".join(probs) if probs else "voice-over: no problems")
            return 1 if probs else 0
        if a.action == "reporthtml":
            from . import report_html
            print(report_html.build(a.world, a.rest[0] if a.rest else None)); return 0
        if a.action == "voapply":
            probs = pipeline.voapply(a.world)
            print("\n".join(probs) if probs else "voice-over: no problems")
            return 1 if probs else 0
        if a.action == "cineblanks":
            from . import cine
            b = pipeline._cine_blanks(a.rest[0])
            print(f"{len(b)} empty fields" + ("".join("\n  " + x for x in b[:40])))
            return 1 if b else 0
        if a.action == "cinepatch":
            from . import cine
            if a.rest[0] == "merge":
                print(cine.patch_merge(a.rest[1], a.rest[2]), "entries merged")
            else:
                print(cine.patch_extract(a.rest[1], a.rest[2], a.rest[3]))
            return 0
        if a.action == "scriptlint":
            probs = pipeline.scriptlint(a.world, a.rest[0])
            print("\n".join(probs))
            return 1 if probs else 0
        if a.action == "voqwen":
            from . import vo_qwen
            R = pipeline.run_dir(a.world)
            if a.rest[:1] == ["pack"]:
                f, n = vo_qwen.pack(a.world, R)
                print(f"{n} scenes -> {f} (copied to upload-g4/pipeline-instruct/{Path(a.world).name}/); run colab/qwen_instruct_jobs.ipynb")
            else:
                print(json.dumps(vo_qwen.apply(a.world, R, use="--use" in a.rest), indent=1))
                probs = pipeline.vocheck(a.world) if "--use" in a.rest else []
                print("\n".join(probs) if probs else "")
            return 0
        if a.action == "cinelint":
            probs = pipeline.cinelint(a.world, a.rest[0], a.rest[1])
            print("\n".join(probs) if probs else "cine: no problems")
            return 1 if probs else 0
        if a.action == "cinecheck":
            print(pipeline.cinecheck(a.world))
            return 0
        if a.action == "scope":
            print(pipeline.set_scope(a.world, a.rest[0]))
            return 0
        if a.action == "run":
            print(pipeline.run(a.world))
        print(pipeline.status(a.world))
        return 0
    world = load_world(a.world)
    if a.cmd == "view":
        from .canon import view
        print(json.dumps(view(a.world, a.role, a.scope), ensure_ascii=False, indent=1))
        return 0
    if a.cmd == "apply":
        from .canon import apply
        prop = json.loads(Path(a.proposal).read_text(encoding="utf-8"))
        rev = json.loads(Path(a.review).read_text(encoding="utf-8")) if a.review else None
        res = apply(a.world, prop, rev, commit=a.commit)
        for e in res["errors"]:
            print(f"LỖI [{e['code']}] {e['where']}: {e['msg']}")
        for w in res["warnings"]:
            print(f"CẢNH BÁO [{w['code']}] {w['where']}: {w['msg']}")
        state = "đã ghi" if a.commit and res["ok"] else ("đạt, chưa ghi" if res["ok"] else "bị chặn")
        print(f"{state}; {len(res['errors'])} lỗi, {len(res['warnings'])} cảnh báo; memory bản {res['version']}")
        return 0 if res["ok"] else 1
    if a.cmd == "storyboard":
        from . import visual
        w = load_world(a.world)
        w["visual"]["keyframes"] = visual.fill_states(w)
        sb = visual.storyboard(w, a.chapter)
        md = visual.storyboard_md(sb, w)
        if a.out:
            Path(a.out).write_text(md, encoding="utf-8")
            Path(a.out).with_suffix(".json").write_text(json.dumps({**sb, "keyframes": w["visual"]["keyframes"]}, ensure_ascii=False, indent=1), encoding="utf-8")
        print(md if not a.out else f"{len(sb['panels'])} khung → {a.out}")
        return 0
    if a.cmd == "sbcheck":
        from . import sbcheck
        f = sbcheck.check(load_world(a.world), a.chapter)
        print(sbcheck.report(f))
        return 1 if any(x[0] == "error" for x in f) else 0
    if a.cmd == "schema":
        from .schema import check_world
        res = check_world(a.world)
        for f, errs in res.items():
            for e in errs:
                print(f"LỖI [SCHEMA] {f}: {e}")
        print(f"{sum(len(e) for e in res.values())} lỗi schema")
        return 1 if res else 0
    if a.cmd == "check":
        errs, warns = validate(world)
        _print_problems(errs, warns)
        print(f"{len(errs)} lỗi, {len(warns)} cảnh báo")
        return 1 if errs else 0
    if a.cmd == "craft":
        from . import craft
        print(craft.report(load_world(a.world)))
        return 0
    if a.cmd == "parts":
        print(render_parts(world))
        return 0
    if a.cmd == "history":
        for first, last, val in history(world, index(world), a.path):
            span = first if first == last else f"{first} → {last}"
            print(f"{span}: {json.dumps(val, ensure_ascii=False)}")
        return 0
    if a.cmd == "state":
        errs, _ = validate(world)
        if errs:
            _print_problems(errs, [])
            return 1
        print(render_state(world, replay(world, index(world), stop_before=a.before)))
        return 0
    try:
        card = cut_card(world, a.scene, allow_draft=a.allow_draft)
    except CardError as e:
        print(f"KHÔNG CẮT THẺ: {e}")
        return 1
    if a.cmd == "card":
        if a.format.startswith("train"):
            tc = train_card.from_world(world, a.scene, allow_draft=a.allow_draft, length=a.length, lang=a.lang, narration=a.narration)
            d = train_card.density(tc)
            if d is not None and d < train_card.MIN_DENSITY:
                print(f"CẢNH BÁO: {len(tc['events'])} diễn biến cho {tc['length']} chữ ({d}/1000 chữ). Thẻ train có "
                      f"khoảng 7/1000; ghi diễn biến chi tiết hơn trong memory hoặc giảm --length, "
                      f"kẻo writer tự bịa phần thiếu.", file=sys.stderr)
            print(json.dumps(tc, ensure_ascii=False, indent=1) if a.format == "train-json" else train_card.render(tc, a.lang))
            return 0
        print(render_card(card, a.format, budget=a.budget))
        return 0
    errs, warns = draft_check(world, card, Path(a.file).read_text(encoding="utf-8"))
    _print_problems(errs, warns)
    print(f"{len(errs)} lỗi, {len(warns)} cảnh báo")
    return 1 if errs else 0


def _read(path):
    return Path(path).read_text(encoding="utf-8")


def _text_commands(a):
    if a.cmd == "train-pairs":
        good, bad = [], 0
        for n, pair, probs, warns in train_card.pairs_from_jsonl(_read(a.file).splitlines(), a.lang):
            for p in probs:
                print(f"LỖI   dòng {n}: {p}")
            for w in warns:
                print(f"CẢNH BÁO dòng {n}: {w}")
            if pair:
                good.append(pair)
            else:
                bad += 1
        if a.out:
            Path(a.out).write_text("".join(json.dumps(p, ensure_ascii=False) + "\n" for p in good), encoding="utf-8")
        print(f"{len(good)} cặp hợp lệ, {bad} dòng lỗi" + (f"; đã ghi {a.out}" if a.out else ""))
        return 1 if bad else 0
    if a.cmd == "measure":
        res = {f: measure.style(_read(f), lang=a.lang) for f in a.files}
        if a.json:
            print(json.dumps(res, ensure_ascii=False, indent=1))
        else:
            print("\n\n".join(measure.render_style(f, s) for f, s in res.items()))
        return 0
    cand = _read(a.candidate)
    author = [(f, _read(f)) for f in a.author]
    groups = {"A": [t for _, t in author]}
    for spec in a.other:
        name, _, files = spec.partition("=")
        if not files:
            print(f"--other cần dạng TÊN=FILE[,FILE]: {spec}")
            return 2
        groups[name] = [_read(f) for f in files.split(",")]
    print(measure.render_style(a.candidate, measure.style(cand, lang=a.lang)))
    print()
    print(measure.render_style("Nhóm A (gộp)", measure.style("\n".join(groups["A"]), lang=a.lang)))
    print()
    print(measure.render_copying(measure.copying(cand, author, n=a.n)))
    print()
    try:
        print(measure.render_delta(measure.delta(cand, groups, mfw=a.mfw, chunk=a.chunk)))
    except ValueError as e:
        print(f"## Delta\n- Chưa tính được: {e}")
    return 0
