#!/usr/bin/env python3
"""Gom hỏi đáp từ nguồn MỞ thành "gói đọc" (read pack) để người học (agent) đọc rồi viết ghi chú.

Nguồn hiện dùng: API chính thức của Stack Exchange (nội dung CC BY-SA, cho phép đọc tự động, có hạn mức mỗi ngày).
Không dùng: YouTube và Reddit (chặn truy cập tự động), diễn đàn Blender Artists (robots.txt cấm bot AI và /search).
Thêm nguồn mới thì chỉ thêm nguồn có API công khai hoặc robots.txt cho phép, và ghi lý do ở đây.

Lệnh:
  crawl.py quota                                  hạn mức còn lại hôm nay
  crawl.py search "<từ khoá>" [--site blender] [-n 8] [--tagged grease-pencil]
        từ khoá dạng "tag:grease-pencil;animation" lấy bài điểm cao nhất mang đủ các thẻ đó (từ khoá dài thường ra ít bài)
  crawl.py pack <chủ-đề> "<từ khoá 1>" "<từ khoá 2>" ... [--site blender] [-n 6] [--min-score 2]
        -> cache/crawl/<chủ-đề>/pack.md  (câu hỏi + các câu trả lời điểm cao, kèm link, điểm, giấy phép)
           cache/crawl/<chủ-đề>/items.json

Bản gốc chỉ nằm trong cache/ (không commit). Ghi chú commit phải viết lại bằng lời của mình và dẫn link từng bài.
"""
from __future__ import annotations

import argparse
import gzip
import html
import json
import re
import sys
import time
import urllib.parse
import urllib.request
from pathlib import Path

from cineweave.animation.paths import LEARN as ROOT  # noqa: E402
CACHE = ROOT / "cache" / "crawl"
API = "https://api.stackexchange.com/2.3"
AGENT = "learning-notes-reader/1.0"
SITES = ("blender", "graphicdesign", "video", "gamedev", "crafts", "computergraphics")
PAUSE = 1.5                                      # giây giữa hai lần gọi; API yêu cầu thêm `backoff` thì cộng vào


def api(path, **params):
    """Một lần gọi API. Trả về dict; tôn trọng `backoff`; lỗi hạn mức thì dừng hẳn chứ không thử lại."""
    url = f"{API}/{path}?{urllib.parse.urlencode(params)}"
    req = urllib.request.Request(url, headers={"User-Agent": AGENT, "Accept-Encoding": "gzip"})
    with urllib.request.urlopen(req, timeout=40) as r:
        raw = r.read()
        if r.headers.get("Content-Encoding") == "gzip":
            raw = gzip.decompress(raw)
    d = json.loads(raw)
    if "error_id" in d:
        raise SystemExit(f"API từ chối: {d.get('error_name')}: {d.get('error_message')}")
    time.sleep(PAUSE + float(d.get("backoff", 0)))
    return d


def text(body):
    """HTML của bài viết -> chữ thường; giữ khối mã và xuống dòng của danh sách."""
    body = re.sub(r"<pre[^>]*><code[^>]*>(.*?)</code></pre>", lambda m: "\n```\n" + m.group(1) + "\n```\n", body, flags=re.S)
    body = re.sub(r"<li[^>]*>", "\n- ", body)
    body = re.sub(r"</(p|h\d|blockquote|ul|ol)>", "\n", body)
    body = re.sub(r"<img[^>]*alt=\"([^\"]*)\"[^>]*>", r"[hình: \1]", body)
    body = re.sub(r"<[^>]+>", "", body)
    return re.sub(r"\n{3,}", "\n\n", html.unescape(body)).strip()


def search(query, site="blender", n=8, tagged=None):
    p = dict(order="desc", sort="relevance", q=query, site=site, pagesize=n, filter="withbody", answers=1)
    if query.startswith("tag:"):                 # "tag:grease-pencil;animation" -> bài điểm cao nhất mang các thẻ đó
        p.pop("q")
        p.update(sort="votes", tagged=query[4:])
    elif tagged:
        p["tagged"] = tagged
    return api("search/advanced", **p)


def answers(ids, site):
    """Câu trả lời của một nhóm câu hỏi (tối đa 100 id một lần), điểm cao trước."""
    if not ids:
        return []
    d = api(f"questions/{';'.join(map(str, ids))}/answers", order="desc", sort="votes", site=site,
            pagesize=100, filter="withbody")
    return d["items"]


def pack(topic, queries, site="blender", n=6, min_score=2, per_question=2, tagged=None):
    out = CACHE / topic
    out.mkdir(parents=True, exist_ok=True)
    seen, items = set(), []
    for q in queries:
        d = search(q, site, n, tagged)
        for it in d["items"]:
            if it["question_id"] in seen or it["score"] < min_score:
                continue
            seen.add(it["question_id"])
            items.append(dict(id=it["question_id"], site=site, query=q, title=html.unescape(it["title"]),
                              score=it["score"], link=it["link"], tags=it.get("tags", []),
                              license=it.get("content_license", "CC BY-SA"), body=text(it.get("body", "")), answers=[]))
    by_id = {it["id"]: it for it in items}
    ids = list(by_id)
    for i in range(0, len(ids), 100):
        for a in answers(ids[i:i + 100], site):
            q = by_id[a["question_id"]]
            if len(q["answers"]) < per_question and a["score"] >= 1:
                q["answers"].append(dict(score=a["score"], accepted=a.get("is_accepted", False),
                                         license=a.get("content_license", "CC BY-SA"), body=text(a.get("body", ""))))
    items = [it for it in items if it["answers"]]
    (out / "items.json").write_text(json.dumps(items, ensure_ascii=False, indent=1), encoding="utf-8")
    lines = [f"# Gói đọc: {topic}", "",
             f"Nguồn: {site}.stackexchange.com qua API chính thức, {len(items)} câu hỏi có trả lời. "
             "Nội dung của người dùng, giấy phép ghi ở từng bài. Viết ghi chú bằng lời của mình và dẫn link.", ""]
    for it in items:
        lines += [f"## {it['title']}", f"{it['link']} · điểm {it['score']} · {it['license']} · thẻ: {', '.join(it['tags'])}",
                  "", "**Hỏi:** " + it["body"][:1800], ""]
        for a in it["answers"]:
            lines += [f"**Trả lời (điểm {a['score']}{', được chấp nhận' if a['accepted'] else ''}):** " + a["body"][:3500], ""]
    (out / "pack.md").write_text("\n".join(lines), encoding="utf-8")
    return out / "pack.md", len(items)


def main(argv=None):
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="cmd", required=True)
    sub.add_parser("quota")
    s = sub.add_parser("search")
    s.add_argument("query")
    p = sub.add_parser("pack")
    p.add_argument("topic")
    p.add_argument("queries", nargs="+")
    p.add_argument("--min-score", type=int, default=2)
    for x in (s, p):
        x.add_argument("--site", default="blender", choices=SITES)
        x.add_argument("-n", type=int, default=6)
        x.add_argument("--tagged")
    a = ap.parse_args(argv)
    if a.cmd == "quota":
        d = api("info", site="blender")
        print(f"còn {d['quota_remaining']} / {d['quota_max']} lần gọi hôm nay")
    elif a.cmd == "search":
        for it in search(a.query, a.site, a.n, a.tagged)["items"]:
            print(f"{it['score']:4d}  {it['question_id']}  {html.unescape(it['title'])}")
    else:
        path, n = pack(a.topic, a.queries, a.site, a.n, a.min_score, tagged=a.tagged)
        print(path, f"({n} câu hỏi)")


if __name__ == "__main__":
    main(sys.argv[1:])
