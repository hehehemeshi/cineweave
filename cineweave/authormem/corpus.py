"""Pipeline step 1: clean the author's text and cut it into passages. Standard library only.

clean_text      Gutenberg markup and layout: _italics_ markers, editorial notes in [*...], runs of blank lines,
                spaces. Paragraphs stay separated by one blank line.
trim_fragments  drop a broken first sentence (passage starts in lower case) and a broken last sentence
                (passage ends without closing punctuation), so the writer never learns to start mid-sentence.
                Verse lines (short lines) at the end are left alone.
book_passages   a whole book -> contiguous passages of about `target` words, cut only between paragraphs,
                and preferably at a scene break ("* * *") or chapter heading. Each passage keeps the tail of
                the one before it ("before"), because when writing, the writer is given the end of the
                previous scene.
"""
import re

GUTENBERG_START = re.compile(r"\*\*\*\s*START OF (THE|THIS) PROJECT GUTENBERG.*?\*\*\*", re.I | re.S)
GUTENBERG_END = re.compile(r"\*\*\*\s*END OF (THE|THIS) PROJECT GUTENBERG", re.I)
HEADING = re.compile(r"^\s*(CHAPTER|BOOK|PART|CANTO)\b[^\n]{0,400}$|^\s*[IVXLC]+\.?\s*$|^\s*\d+\.?\s*$", re.I)
BREAK = re.compile(r"^\s*(\*\s*){3,}\s*$|^\s*(\*\s*)+$|^\s*[-—~]{3,}\s*$")
END_PUNCT = ".!?…\"”’)]—"


def strip_gutenberg(text):
    m = GUTENBERG_START.search(text)
    if m:
        text = text[m.end():]
    m = GUTENBERG_END.search(text)
    if m:
        text = text[:m.start()]
    return text


def clean_text(text):
    text = text.replace("\r\n", "\n").replace("\r", "\n").replace("﻿", "")
    text = re.sub(r"\[(?:\*|Illustration|Footnote)[^\]]*\]", "", text)     # editorial notes, illustrations
    text = re.sub(r"(?<![\w*])_([^_\n]{1,200})_(?![\w*])", r"\1", text)      # _italics_ -> italics
    text = re.sub(r"[ \t]+", " ", text)
    text = re.sub(r" *\n *", "\n", text)
    text = re.sub(r"\n{3,}", "\n\n", text)
    return text.strip()


def unwrap(text):
    """Join hard-wrapped lines inside a paragraph (Gutenberg wraps at about 70 characters).
    Short lines are kept (verse, letters)."""
    out = []
    for para in re.split(r"\n\s*\n", text):
        lines = [l.strip() for l in para.split("\n") if l.strip()]
        if not lines:
            continue
        if len(lines) > 1 and sum(len(l) > 50 for l in lines[:-1]) >= len(lines[:-1]) * 0.7:
            out.append(" ".join(lines))
        else:
            out.append("\n".join(lines))
    return "\n\n".join(out)


def trim_fragments(text):
    t = text.strip()
    if t and t[0].islower():
        m = re.search(r"[.!?…][\"”’)]*\s+(?=[\"“‘(]?[A-Z])", t)
        if m and m.end() < len(t) * 0.3:
            t = t[m.end():]
    last = t.rsplit("\n", 1)[-1]
    if t and t[-1] not in END_PUNCT and len(last) > 60:
        m = None
        for m in re.finditer(r"[.!?…][\"”’)]*(?=\s)", t):
            pass
        if m and m.end() > len(t) * 0.7:
            t = t[:m.end()]
    return t.strip()


def _words(s):
    return len(s.split())


def prose_share(text):
    """Share of words in real prose paragraphs (25+ words, ending in closing punctuation).
    Tables of contents, glossaries, indexes and lists score low."""
    paras = [p for p in text.split("\n\n") if p.strip()]
    total = sum(_words(p) for p in paras) or 1
    good = sum(_words(p) for p in paras if _words(p) >= 25 and p.rstrip()[-1:] in END_PUNCT)
    return good / total


def book_passages(text, target=1000, low=600, high=1600, before_words=80, min_prose=0.6, start_at=None):
    """Cut one book into contiguous passages. Returns a list of {"text", "before"}.
    Passages that are mostly not prose (contents, glossary) are dropped; "before" still links
    each kept passage to the text just before it in the book."""
    text = strip_gutenberg(text)
    if start_at:                                # skip an editor's preface, notes, front matter
        m = re.search(start_at, text)
        if not m:
            raise ValueError(f"không thấy chỗ bắt đầu: {start_at!r}")
        text = text[m.start():]
    text = unwrap(clean_text(text))
    paras = text.split("\n\n")
    while paras and not (_words(paras[0]) >= 25 and paras[0].rstrip()[-1:] in END_PUNCT):
        paras.pop(0)                            # title lines before the first prose paragraph
    passages, cur, n = [], [], 0

    def flush():
        nonlocal cur, n
        if cur and n >= low // 3:
            passages.append("\n\n".join(cur))
        elif cur and passages:                 # a short tail joins the previous passage
            passages[-1] += "\n\n" + "\n\n".join(cur)
        cur, n = [], 0

    for p in paras:
        if HEADING.match(p) or BREAK.match(p):
            if n >= low:
                flush()
            continue                            # headings and break marks are not prose
        cur.append(p)
        n += _words(p)
        if n >= target and (n >= high or p.rstrip()[-1:] in END_PUNCT):
            flush()
    flush()
    out = []
    for i, t in enumerate(passages):
        if prose_share(t) < min_prose:
            continue
        prev = passages[i - 1] if i and prose_share(passages[i - 1]) >= min_prose else ""
        out.append({"text": trim_fragments(t) if not prev else t, "before": tail(prev, before_words) if prev else ""})
    return out


def tail(text, n=80):
    w = text.split()
    return " ".join(w[-n:])


def main(argv):
    """memory.py prep-corpus BOOK.txt [...] --out passages.jsonl [--hold NAME] [--start-at BOOK=REGEX]"""
    import argparse
    import json
    from pathlib import Path
    ap = argparse.ArgumentParser(prog="prep-corpus")
    ap.add_argument("books", nargs="+", help="mỗi cuốn một file .txt (UTF-8)")
    ap.add_argument("--out", required=True, help="JSONL {row, source, text, before} cho các cuốn dùng để train")
    ap.add_argument("--hold", action="append", default=[], help="phần tên file của cuốn để riêng làm bài kiểm")
    ap.add_argument("--start-at", action="append", default=[], metavar="FILE=REGEX",
                    help="văn thật của cuốn này bắt đầu từ chỗ khớp REGEX (bỏ lời giới thiệu)")
    ap.add_argument("--target", type=int, default=1000)
    a = ap.parse_args(argv)
    starts = dict(x.split("=", 1) for x in a.start_at)
    out = Path(a.out)
    held_path = out.with_name(out.stem + "_heldout.jsonl")
    row = 0
    with open(out, "w", encoding="utf-8") as fo, open(held_path, "w", encoding="utf-8") as fh:
        for b in a.books:
            name = Path(b).stem
            sa = next((v for k, v in starts.items() if k in name), None)
            ps = book_passages(Path(b).read_text(encoding="utf-8"), target=a.target, start_at=sa)
            held = any(h in name for h in a.hold)
            for p in ps:
                (fh if held else fo).write(json.dumps({"row": row, "source": name, **p}, ensure_ascii=False) + "\n")
                row += 1
            w = sum(len(p["text"].split()) for p in ps)
            print(f"{name}: {len(ps)} đoạn, {w} chữ" + (" (để riêng)" if held else ""))
    print(f"đã ghi {out} và {held_path}")
    return 0
