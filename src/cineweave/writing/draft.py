"""Cheap checks on a written scene."""
import argparse
import heapq
import json
import re
import sys
from pathlib import Path

from cineweave.core.base import *
from cineweave.memory.loader import *
from cineweave.memory.genre import banned_names, name_hit, titles

def _narration(text):
    text = re.sub(r"“[^”]*”|\"[^\"]*\"", " ", text)
    return "\n".join(l for l in text.splitlines() if not l.lstrip().startswith(("-", "–", "—")))


def _cap_sequences(text):
    seqs, cur, cur_start, at_start = [], [], True, True

    def flush():
        nonlocal cur
        if len(cur) >= 2:
            seqs.append((cur, cur_start))
        cur = []

    for m in re.finditer(r"[^\W\d_]+|[^\w\s]|\n", text):
        tok = m.group()
        if tok[0].isalpha():
            if tok[0].isupper():
                if not cur:
                    cur_start = at_start
                cur.append(tok)
            else:
                flush()
            at_start = False
        else:
            flush()
            if tok in ".!?…\n:“\"-–—":
                at_start = True
    flush()
    return seqs


def _sublist(small, big):
    return any(big[i:i + len(small)] == small for i in range(len(big) - len(small) + 1))


def draft_check(world, card, text):
    """Cheap checks on a written scene. Returns (errors, warnings)."""
    errs, warns = [], []
    allowed = set(card["allowed_names"])
    for b in banned_names(world):
        if name_hit(b, text):
            errs.append({"code": "NAME_BANNED", "where": card["scene"], "msg": f"bài viết dùng tên cấm: {b}"})
    world_names = {n for n, _, _ in all_names(world)}
    for n in sorted(world_names - allowed):
        if n in text and not any(n in a for a in allowed):
            errs.append({"code": "NAME_OUTSIDE", "where": card["scene"],
                         "msg": f"bài viết dùng tên không có trong thẻ: {n}"})
    name_tokens = [n.replace(",", " ").split() for n in world_names]
    unknown = set()
    heads = [x.split() for x in titles(world)]      # "Ser Aldwen": a title may stand before a name
    for seq, at_start in _cap_sequences(text):
        options = [seq] + ([seq[1:]] if at_start else [])
        options += [o[len(h):] for o in list(options) for h in heads if h and o[:len(h)] == h]
        if any(len(o) < 2 or any(_sublist(o, nt) for nt in name_tokens) for o in options):
            continue
        unknown.add(" ".join(seq))
    for u in sorted(unknown):
        warns.append({"code": "NAME_UNKNOWN", "where": card["scene"],
                      "msg": f"cụm viết hoa không có trong memory, có thể là tên tự bịa: {u}"})
    toks = [t.lower() for t in re.findall(r"[^\W\d_]+", text)]
    seen = set()
    for i in range(len(toks) - REPEAT_NGRAM + 1):
        g = " ".join(toks[i:i + REPEAT_NGRAM])
        if g in seen:
            warns.append({"code": "REPEAT", "where": card["scene"], "msg": f"lặp chuỗi {REPEAT_NGRAM} tiếng: {g}"})
            break
        seen.add(g)
    if re.search(r"(?<![^\W\d_])[Tt]ôi(?![^\W\d_])", _narration(text)):
        warns.append({"code": "PERSON", "where": card["scene"], "msg": "lời kể dùng ngôi thứ nhất ('tôi') ngoài lời thoại"})
    return errs, warns
