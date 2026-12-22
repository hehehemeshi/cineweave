#!/usr/bin/env python
"""Data-driven CineWeave deck builder.

Usage:
  ../.venv/bin/python build_deck.py [deck.json] [out.pptx]
Defaults: deck.json / CineWeave_G2_Final.pptx next to this script.
Relative image paths in deck.json are resolved against deck.json's folder.
"""
import json
import math
import os
import re
import sys

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.shapes import MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

HERE = os.path.dirname(os.path.abspath(__file__))

# ---------------------------------------------------------------- theme
NAVY = RGBColor(0x14, 0x21, 0x3D)
NAVY2 = RGBColor(0x1E, 0x2F, 0x55)   # lighter navy for motif on dark slides
AMBER = RGBColor(0xF2, 0xA5, 0x41)
TEAL = RGBColor(0x2A, 0x9D, 0x8F)
CORAL = RGBColor(0xE7, 0x6F, 0x51)
SLATE = RGBColor(0x8D, 0x99, 0xAE)
LIGHT = RGBColor(0xED, 0xF2, 0xF4)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
INK = RGBColor(0x22, 0x2B, 0x3A)      # body text
GREY = RGBColor(0xC9, 0xCF, 0xD6)
ACCENTS = [AMBER, TEAL, CORAL, SLATE]

HEAD_FONT = "Calibri"
BODY_FONT = "Calibri"
FOOTER_TEXT = "Group 2  ·  DDM501.22"

SW, SH = 13.333, 7.5            # slide size (in)
MX = 0.6                        # side margin
TITLE_H = 1.05                  # navy title band height
TOP = 1.4                       # content top
BOTTOM = 6.85                   # content bottom (footer below)


# ---------------------------------------------------------------- helpers
def I(v):
    return Inches(v)


def est_lines(text, width_in, size_pt, char_w=0.50):
    """Rough wrapped-line count for Calibri-ish fonts."""
    cpl = max(1, int(width_in * 72 / (size_pt * char_w)))
    n = 0
    for para in str(text).split("\n"):
        plain = para.replace("**", "")
        n += max(1, math.ceil(len(plain) / cpl))
    return n


def set_bullet(p, char="•", color=AMBER, indent_in=0.28):
    pPr = p._p.get_or_add_pPr()
    pPr.set("marL", str(int(Inches(indent_in))))
    pPr.set("indent", str(-int(Inches(indent_in))))
    for tag in ("a:buNone", "a:buChar", "a:buAutoNum", "a:buClr", "a:buFont"):
        for el in pPr.findall(qn(tag)):
            pPr.remove(el)
    buClr = pPr.makeelement(qn("a:buClr"), {})
    srgb = buClr.makeelement(qn("a:srgbClr"), {"val": str(color)})
    buClr.append(srgb)
    buFont = pPr.makeelement(qn("a:buFont"), {"typeface": "Arial"})
    buChar = pPr.makeelement(qn("a:buChar"), {"char": char})
    pPr.append(buClr)
    pPr.append(buFont)
    pPr.append(buChar)


def add_runs(p, text, size, color=INK, bold=False, font=BODY_FONT, lead_color=None):
    """Add runs to paragraph p, honouring **bold** segments."""
    parts = re.split(r"(\*\*[^*]+\*\*)", str(text))
    for part in parts:
        if not part:
            continue
        is_b = part.startswith("**") and part.endswith("**")
        r = p.add_run()
        r.text = part[2:-2] if is_b else part
        f = r.font
        f.size = Pt(size)
        f.name = font
        f.bold = bold or is_b
        f.color.rgb = (lead_color or NAVY) if is_b else color


def textbox(slide, x, y, w, h, text="", size=16, color=INK, bold=False,
            align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP, font=BODY_FONT,
            margin=0.0, italic=False, wrap=True):
    tb = slide.shapes.add_textbox(I(x), I(y), I(w), I(h))
    tf = tb.text_frame
    tf.word_wrap = wrap
    tf.auto_size = None
    tf.vertical_anchor = anchor
    for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
        setattr(tf, side, I(margin))
    p = tf.paragraphs[0]
    p.alignment = align
    if text != "":
        add_runs(p, text, size, color=color, bold=bold, font=font)
        for r in p.runs:
            r.font.italic = italic
    return tb


def rect(slide, x, y, w, h, fill, shape=MSO_SHAPE.RECTANGLE, line=None, radius=None):
    s = slide.shapes.add_shape(shape, I(x), I(y), I(w), I(h))
    s.fill.solid()
    s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    st = s._element.find(qn("p:style"))   # drop theme style (LibreOffice draws its shadow)
    if st is not None:
        s._element.remove(st)
    if radius is not None and shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if s.has_text_frame:
        s.text_frame.text = ""
    return s


def notes(slide, d):
    txt = d.get("notes")
    if txt:
        if isinstance(txt, list):
            txt = "\n".join(txt)
        slide.notes_slide.notes_text_frame.text = str(txt)


def resolve(path, base):
    if not path:
        return None
    p = path if os.path.isabs(path) else os.path.join(base, path)
    return p if os.path.exists(p) else None


def place_image(slide, path, x, y, w, h, frame=True):
    """Fit image inside box preserving aspect ratio; return actual (x,y,w,h)."""
    if path is None:
        r = rect(slide, x, y, w, h, LIGHT, line=GREY)
        textbox(slide, x, y + h / 2 - 0.25, w, 0.5, "[image missing]", 14, SLATE,
                align=PP_ALIGN.CENTER)
        return x, y, w, h
    with Image.open(path) as im:
        iw, ih = im.size
    ar = iw / ih
    if w / h > ar:
        ah, aw = h, h * ar
    else:
        aw, ah = w, w / ar
    ax, ay = x + (w - aw) / 2, y + (h - ah) / 2
    pic = slide.shapes.add_picture(path, I(ax), I(ay), I(aw), I(ah))
    if frame:
        pic.line.color.rgb = GREY
        pic.line.width = Pt(0.75)
    return ax, ay, aw, ah


def film_strip(slide, y, color=NAVY2):
    """Cinematic perforation motif on dark slides."""
    n, gap = 34, SW / 34
    for i in range(n):
        rect(slide, i * gap + gap * 0.2, y, gap * 0.6, 0.16, color,
             shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.25)


def bg(slide, color):
    f = slide.background.fill
    f.solid()
    f.fore_color.rgb = color


# ---------------------------------------------------------------- frames
class Builder:
    def __init__(self, base):
        self.base = base
        self.prs = Presentation()
        self.prs.slide_width = I(SW)
        self.prs.slide_height = I(SH)
        self.blank = self.prs.slide_layouts[6]
        self.n = 0

    def new(self):
        self.n += 1
        return self.prs.slides.add_slide(self.blank)

    def content_frame(self, d):
        s = self.new()
        bg(s, WHITE)
        rect(s, 0, 0, SW, TITLE_H, NAVY)
        rect(s, MX, TITLE_H / 2 - 0.09, 0.18, 0.18, AMBER, shape=MSO_SHAPE.OVAL)
        title = d.get("title", "")
        size = 30 if len(title) <= 55 else (26 if len(title) <= 70 else 22)
        textbox(s, MX + 0.35, 0, SW - 2 * MX - 0.35, TITLE_H, title, size, WHITE,
                bold=True, anchor=MSO_ANCHOR.MIDDLE, font=HEAD_FONT)
        # footer
        textbox(s, MX, 7.02, 6, 0.3, FOOTER_TEXT, 11, SLATE, anchor=MSO_ANCHOR.MIDDLE)
        textbox(s, SW - MX - 1.5, 7.02, 1.5, 0.3, str(self.n), 11, SLATE,
                align=PP_ALIGN.RIGHT, anchor=MSO_ANCHOR.MIDDLE)
        notes(s, d)
        return s

    def dark_frame(self, d):
        s = self.new()
        bg(s, NAVY)
        film_strip(s, 0.25)
        film_strip(s, SH - 0.41)
        notes(s, d)
        return s

    # ---------- reusable blocks
    def bullets(self, s, items, x, y, w, h, max_size=20, min_size=13):
        items = items or []
        size = min_size
        for sz in range(max_size, min_size - 1, -1):
            lines = sum(est_lines(t, w - 0.3, sz) for t in items)
            need = lines * sz * 1.22 / 72 + len(items) * sz * 0.55 / 72
            if need <= h:
                size = sz
                break
        tb = textbox(s, x, y, w, h, "", size)
        tf = tb.text_frame
        for i, t in enumerate(items):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            sub = isinstance(t, str) and t.startswith("  ")
            set_bullet(p, char="–" if sub else "•", color=SLATE if sub else AMBER,
                       indent_in=0.55 if sub else 0.28)
            if sub:
                p.level = 1
            p.space_after = Pt(size * 0.55)
            add_runs(p, t.strip(), size - (2 if sub else 0))
        return size

    def kpi_cards(self, s, kpis, x, y, w, h, cols=None, gap=0.3):
        kpis = (kpis or [])[:8]
        if not kpis:
            return
        n = len(kpis)
        if cols is None:
            cols = n if n <= 4 else math.ceil(n / 2)
        rows = math.ceil(n / cols)
        cw = (w - gap * (cols - 1)) / cols
        ch = (h - gap * (rows - 1)) / rows
        for i, k in enumerate(kpis):
            r, c = divmod(i, cols)
            cx, cy = x + c * (cw + gap), y + r * (ch + gap)
            rect(s, cx, cy, cw, ch, LIGHT, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.08)
            val = str(k.get("value", ""))
            color = {"teal": TEAL, "coral": CORAL, "navy": NAVY}.get(k.get("color"), AMBER)
            # value font: fit width and height
            vs = min(54, ch * 72 * 0.48, (cw - 0.3) * 72 / (max(1, len(val)) * 0.55))
            vs = max(18, int(vs))
            label = str(k.get("label", ""))
            ls = 14 if ch >= 1.5 else 13
            vh = vs * 1.15 / 72
            lh = est_lines(label, cw - 0.3, ls) * ls * 1.2 / 72
            top = cy + max(0.08, (ch - vh - lh - 0.05) / 2)
            textbox(s, cx + 0.15, top, cw - 0.3, vh, val, vs, color, bold=True,
                    align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.BOTTOM, font=HEAD_FONT)
            textbox(s, cx + 0.15, top + vh + 0.05, cw - 0.3, lh + 0.05, label, ls, SLATE,
                    align=PP_ALIGN.CENTER)

    # ---------- layouts
    def title(self, d):
        s = self.dark_frame(d)
        rect(s, MX + 0.2, 1.45, 1.6, 0.07, AMBER)
        textbox(s, MX + 0.2, 1.65, SW - 2 * MX - 0.4, 1.9, d.get("title", ""), 44, WHITE,
                bold=True, anchor=MSO_ANCHOR.TOP, font=HEAD_FONT)
        textbox(s, MX + 0.2, 3.55, SW - 2 * MX - 0.4, 0.6, d.get("subtitle", ""), 24,
                AMBER, italic=True)
        textbox(s, MX + 0.2, 4.2, SW - 2 * MX - 0.4, 0.45, d.get("tagline", ""), 18, LIGHT)
        members = d.get("members", [])
        if members:
            n = len(members)
            gap = 0.25
            w = (SW - 2 * MX - 0.4 - gap * (n - 1)) / n
            for i, m in enumerate(members):
                mx = MX + 0.2 + i * (w + gap)
                rect(s, mx, 5.3, w, 0.95, NAVY2, shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.12)
                rect(s, mx + 0.2, 5.3 + 0.95 / 2 - 0.08, 0.16, 0.16, ACCENTS[i % 4],
                     shape=MSO_SHAPE.OVAL)
                name = m if isinstance(m, str) else m.get("name", "")
                role = "" if isinstance(m, str) else m.get("role", "")
                textbox(s, mx + 0.5, 5.3, w - 0.6, 0.95 if not role else 0.55, name, 15,
                        WHITE, bold=True,
                        anchor=MSO_ANCHOR.MIDDLE if not role else MSO_ANCHOR.BOTTOM)
                if role:
                    textbox(s, mx + 0.5, 5.87, w - 0.6, 0.35, role, 12, SLATE)

    def section(self, d, closing=False):
        s = self.dark_frame(d)
        num = d.get("number")
        y0 = 2.55 if not closing else 2.35
        if num is not None and not closing:
            textbox(s, MX + 0.2, 1.3, 3, 1.2, str(num).zfill(2), 60, AMBER, bold=True,
                    anchor=MSO_ANCHOR.BOTTOM, font=HEAD_FONT)
        rect(s, MX + 0.2, y0, 1.6, 0.07, AMBER)
        textbox(s, MX + 0.2, y0 + 0.2, SW - 2 * MX - 0.4, 1.5, d.get("title", ""),
                54 if closing else 44, WHITE, bold=True, font=HEAD_FONT)
        textbox(s, MX + 0.2, y0 + 1.75, SW - 2 * MX - 0.4, 1.4, d.get("subtitle", ""), 22,
                LIGHT)
        if closing:
            textbox(s, MX + 0.2, 6.35, 8, 0.4, FOOTER_TEXT, 14, SLATE)

    def bullets_image(self, d):
        s = self.content_frame(d)
        kpis = d.get("kpis") or []
        bottom = BOTTOM - (1.45 if kpis else 0)
        img = resolve(d.get("image"), self.base)
        has_img = bool(d.get("image"))
        if has_img:
            split = d.get("split", 0.46)  # fraction of width for text
            tw = (SW - 2 * MX) * split
            self.bullets(s, d.get("bullets"), MX, TOP, tw, bottom - TOP)
            ix = MX + tw + 0.4
            iw = SW - MX - ix
            cap = d.get("caption")
            ih = bottom - TOP - (0.4 if cap else 0)
            ax, ay, aw, ah = place_image(s, img, ix, TOP, iw, ih)
            if cap:
                textbox(s, ix, ay + ah + 0.06, iw, 0.32, cap, 11, SLATE, italic=True,
                        align=PP_ALIGN.CENTER)
        else:
            self.bullets(s, d.get("bullets"), MX, TOP, SW - 2 * MX, bottom - TOP)
        if kpis:
            self.kpi_cards(s, kpis, MX, BOTTOM - 1.25, SW - 2 * MX, 1.25, cols=len(kpis[:8]))

    def image_full(self, d):
        s = self.content_frame(d)
        anns = d.get("annotations") or []
        cap = d.get("caption")
        img = resolve(d.get("image"), self.base)
        legend_w = 3.6 if anns else 0
        iw = SW - 2 * MX - (legend_w + 0.35 if anns else 0)
        ih = BOTTOM - TOP - (0.4 if cap else 0)
        ax, ay, aw, ah = place_image(s, img, MX, TOP, iw, ih)
        if cap:
            textbox(s, MX, ay + ah + 0.06, iw, 0.32, cap, 11, SLATE, italic=True,
                    align=PP_ALIGN.CENTER)
        if anns:
            r = 0.4
            for i, a in enumerate(anns):
                cx = ax + float(a.get("x", 0.5)) * aw
                cy = ay + float(a.get("y", 0.5)) * ah
                cx = min(max(cx, ax + r / 2), ax + aw - r / 2)
                cy = min(max(cy, ay + r / 2), ay + ah - r / 2)
                c = rect(s, cx - r / 2, cy - r / 2, r, r, AMBER, shape=MSO_SHAPE.OVAL,
                         line=WHITE)
                c.line.width = Pt(2)
                tf = c.text_frame
                for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
                    setattr(tf, side, 0)
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                add_runs(p, str(i + 1), 14, color=NAVY, bold=True)
            # legend
            lx = SW - MX - legend_w
            rect(s, lx, TOP, legend_w, BOTTOM - TOP, LIGHT,
                 shape=MSO_SHAPE.ROUNDED_RECTANGLE, radius=0.04)
            textbox(s, lx + 0.25, TOP + 0.15, legend_w - 0.5, 0.4,
                    d.get("legend_title", "What to look at"), 15, NAVY, bold=True)
            avail = BOTTOM - TOP - 0.75
            tw = legend_w - 0.95
            size = 11
            for sz in range(15, 10, -1):
                need = sum(est_lines(a.get("text", ""), tw, sz) * sz * 1.22 / 72 + 0.18
                           for a in anns)
                if need <= avail:
                    size = sz
                    break
            y = TOP + 0.65
            for i, a in enumerate(anns):
                t = a.get("text", "")
                h = est_lines(t, tw, size) * size * 1.22 / 72
                c = rect(s, lx + 0.22, y + 0.01, 0.3, 0.3, AMBER, shape=MSO_SHAPE.OVAL)
                tf = c.text_frame
                for side in ("margin_left", "margin_right", "margin_top", "margin_bottom"):
                    setattr(tf, side, 0)
                tf.vertical_anchor = MSO_ANCHOR.MIDDLE
                p = tf.paragraphs[0]
                p.alignment = PP_ALIGN.CENTER
                add_runs(p, str(i + 1), 11, color=NAVY, bold=True)
                textbox(s, lx + 0.65, y, tw, max(h, 0.3), t, size, INK)
                y += max(h, 0.3) + 0.18

    def kpis(self, d):
        s = self.content_frame(d)
        bullets = d.get("bullets") or []
        k = (d.get("kpis") or [])[:8]
        rows = 1 if len(k) <= 4 else 2
        if bullets:
            kh = 1.7 if rows == 1 else 3.1
            self.kpi_cards(s, k, MX, TOP, SW - 2 * MX, kh)
            self.bullets(s, bullets, MX, TOP + kh + 0.35, SW - 2 * MX,
                         BOTTOM - TOP - kh - 0.35, max_size=18)
        else:
            kh = 2.4 if rows == 1 else BOTTOM - TOP - 0.3
            y = TOP + (BOTTOM - TOP - kh) / 2 if rows == 1 else TOP + 0.1
            self.kpi_cards(s, k, MX, y, SW - 2 * MX, kh)

    def table(self, d):
        s = self.content_frame(d)
        cols = d.get("columns", [])
        rows = d.get("rows", [])
        note = d.get("note")
        W = SW - 2 * MX
        avail_h = BOTTOM - TOP - (0.45 if note else 0)
        nc = max(1, len(cols))
        # column widths proportional to content length (clamped)
        lens = []
        for j in range(nc):
            texts = [str(cols[j])] + [str(r[j]) if j < len(r) else "" for r in rows]
            lens.append(min(60, max(6, max(len(t) for t in texts))))
        tot = sum(lens)
        widths = [W * l / tot for l in lens]
        if "col_widths" in d:  # optional explicit relative widths
            cw = d["col_widths"]
            widths = [W * c / sum(cw) for c in cw]
        pad = 0.2
        size = 10
        for sz in range(18, 9, -1):
            h = 0
            for r in [cols] + rows:
                ln = max(est_lines(str(r[j]) if j < len(r) else "", widths[j] - pad, sz,
                                   0.52) for j in range(nc))
                h += ln * sz * 1.2 / 72 + 0.14
            if h <= avail_h:
                size = sz
                break
        row_h = [max(est_lines(str(r[j]) if j < len(r) else "", widths[j] - pad, size,
                               0.52) for j in range(nc)) * size * 1.2 / 72 + 0.14
                 for r in [cols] + rows]
        gs = s.shapes.add_table(len(rows) + 1, nc, I(MX), I(TOP), I(W), I(sum(row_h)))
        tbl = gs.table
        # remove default table style banding look
        tblPr = tbl._tbl.tblPr
        tblPr.set("bandRow", "0")
        tblPr.set("firstRow", "0")
        for j, w in enumerate(widths):
            tbl.columns[j].width = I(w)
        for i, r in enumerate([cols] + rows):
            tbl.rows[i].height = I(row_h[i])
            for j in range(nc):
                cell = tbl.cell(i, j)
                cell.fill.solid()
                if i == 0:
                    cell.fill.fore_color.rgb = NAVY
                else:
                    cell.fill.fore_color.rgb = LIGHT if i % 2 == 0 else WHITE
                cell.margin_left = cell.margin_right = I(pad / 2)
                cell.margin_top = cell.margin_bottom = I(0.05)
                cell.vertical_anchor = MSO_ANCHOR.MIDDLE
                tf = cell.text_frame
                tf.word_wrap = True
                p = tf.paragraphs[0]
                txt = str(r[j]) if j < len(r) else ""
                if i == 0:
                    add_runs(p, txt, size, color=WHITE, bold=True)
                else:
                    hl = d.get("highlight_col") == j
                    add_runs(p, txt, size, color=(NAVY if hl else INK), bold=hl)
        if note:
            textbox(s, MX, BOTTOM - 0.38, W, 0.35, note, 12, SLATE, italic=True)

    def two_images(self, d):
        s = self.content_frame(d)
        imgs = (d.get("images") or [])[:2]
        caps = d.get("captions") or []
        gap = 0.45
        w = (SW - 2 * MX - gap) / 2
        has_cap = any(caps)
        h = BOTTOM - TOP - (0.5 if has_cap else 0)
        for i in range(2):
            x = MX + i * (w + gap)
            p = resolve(imgs[i], self.base) if i < len(imgs) else None
            ax, ay, aw, ah = place_image(s, p, x, TOP, w, h)
            if i < len(caps) and caps[i]:
                textbox(s, x, ay + ah + 0.1, w, 0.4, caps[i], 13, SLATE,
                        align=PP_ALIGN.CENTER)

    def build(self, slides, out):
        for d in slides:
            lay = d.get("layout", "bullets_image")
            if lay == "title":
                self.title(d)
            elif lay == "section":
                self.section(d)
            elif lay == "closing":
                self.section(d, closing=True)
            elif lay == "bullets_image":
                self.bullets_image(d)
            elif lay == "image_full":
                self.image_full(d)
            elif lay == "kpis":
                self.kpis(d)
            elif lay == "table":
                self.table(d)
            elif lay == "two_images":
                self.two_images(d)
            else:
                raise ValueError(f"unknown layout: {lay}")
        self.prs.core_properties.title = slides[0].get("title", "Deck") if slides else "Deck"
        self.prs.core_properties.author = "Group 2"
        self.prs.save(out)
        print(f"wrote {out} ({self.n} slides)")


def main():
    src = sys.argv[1] if len(sys.argv) > 1 else os.path.join(HERE, "deck.json")
    out = sys.argv[2] if len(sys.argv) > 2 else os.path.join(HERE, "CineWeave_G2_Final.pptx")
    with open(src, encoding="utf-8") as f:
        data = json.load(f)
    slides = data["slides"] if isinstance(data, dict) else data
    Builder(os.path.dirname(os.path.abspath(src))).build(slides, out)


if __name__ == "__main__":
    main()
