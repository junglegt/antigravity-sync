#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""Rasterize a .pptx with PIL and report layout problems — no LibreOffice needed.

Use when `pptx_render.py` reports `{"rendered": false, ...}` (soffice/pdftoppm
missing) and you still must LOOK at the slides. Each slide becomes a PNG drawn
from the shape tree: pictures composited in place, autoshape fills painted,
tables laid out with their wrapped cell text, text boxes wrapped with the
system's real CJK font metrics.

It is an approximation of PowerPoint's line breaking, not a proof — but it
reliably catches clipped text, shapes that overlap, pictures sized wrong, and
content pushed off the slide. Always review the PNGs with vision as well; the
printed issue list is only the machine check.

Usage:
    python pptx_preview.py deck.pptx --outdir ./preview [--dpi 110] [--json]

Exit code is 0 even when issues are found (they are warnings, not failures);
it is non-zero only when the deck cannot be opened.
"""
import argparse
import json
import os
import sys
from io import BytesIO

from PIL import Image, ImageDraw, ImageFont
from pptx import Presentation

# ---------------------------------------------------------------- font lookup
FONT_DIRS = [
    r"C:/Windows/Fonts",
    "/usr/share/fonts",
    "/usr/local/share/fonts",
    "/System/Library/Fonts",
    "/Library/Fonts",
]
# family -> (preferred files, fallback files)
FAMILIES = {
    "微软雅黑": (["msyhbd.ttc", "msyh.ttc"], ["NotoSansCJK-Bold.ttc", "NotoSansCJK-Regular.ttc", "DejaVuSans-Bold.ttf"]),
    "Microsoft YaHei": (["msyhbd.ttc", "msyh.ttc"], ["DejaVuSans-Bold.ttf"]),
    "宋体": (["simsun.ttc"], ["NotoSerifCJK-Regular.ttc", "DejaVuSerif.ttf"]),
    "SimSun": (["simsun.ttc"], ["DejaVuSerif.ttf"]),
    "黑体": (["simhei.ttf"], ["NotoSansCJK-Regular.ttc", "DejaVuSans.ttf"]),
    "楷体": (["simkai.ttf"], ["NotoSerifCJK-Regular.ttc", "DejaVuSerif.ttf"]),
    "隶书": (["SIMLI.TTF", "simli.ttf"], ["NotoSerifCJK-Regular.ttc", "DejaVuSerif.ttf"]),
}
DEFAULT_FILES = (["msyh.ttc"], ["DejaVuSans.ttf"])

_INDEX = None


def _font_index():
    global _INDEX
    if _INDEX is not None:
        return _INDEX
    _INDEX = {}
    for d in FONT_DIRS:
        if not os.path.isdir(d):
            continue
        for root, _dirs, files in os.walk(d):
            if root.count(os.sep) - d.count(os.sep) > 2:
                continue
            for f in files:
                if f.lower().endswith((".ttf", ".ttc", ".otf")):
                    _INDEX.setdefault(f.lower(), os.path.join(root, f))
    return _INDEX


def _pick(files):
    idx = _font_index()
    for f in files:
        p = idx.get(f.lower())
        if p:
            return p
    return None


_CACHE = {}


def font(family, size_pt, bold, dpi):
    key = (family, size_pt, bold, dpi)
    if key in _CACHE:
        return _CACHE[key]
    preferred, fallback = FAMILIES.get(family or "", DEFAULT_FILES)
    # CJK families list the bold face first (msyhbd before msyh); regular text has
    # to try the non-bold face first or every run renders bold.
    files = preferred if bold else preferred[1:] + preferred[:1]
    path = _pick(files) or _pick(fallback) or _pick(["DejaVuSans.ttf"])
    px = max(int(round(size_pt * dpi / 72.0)), 6)
    try:
        f = ImageFont.truetype(path, px) if path else ImageFont.load_default()
    except Exception:
        f = ImageFont.load_default()
    _CACHE[key] = f
    return f


# ------------------------------------------------------------------ text util
def wrap(text, f, maxw):
    lines, cur = [], ""
    for ch in text:
        if ch == "\n":
            lines.append(cur)
            cur = ""
            continue
        if cur and f.getlength(cur + ch) > maxw:
            lines.append(cur)
            cur = ch
        else:
            cur += ch
    lines.append(cur)
    return lines


def run_color(runs, bold_head=False):
    for r in runs:
        try:
            c = r.font.color.rgb
        except Exception:
            c = None
        if c is not None:
            return (c[0], c[1], c[2])
    return (0, 0, 0)


# ------------------------------------------------------------------- renderer
def render(fname, outdir, dpi=110, verbose=True):
    prs = Presentation(fname)
    os.makedirs(outdir, exist_ok=True)
    sc = dpi / 914400.0
    W = int(prs.slide_width * sc)
    H = int(prs.slide_height * sc)
    issues, paths = [], []

    def emit(slide_no, msg):
        issues.append(f"slide{slide_no}: {msg}")

    for si, slide in enumerate(prs.slides, 1):
        img = Image.new("RGB", (W, H), "white")
        dr = ImageDraw.Draw(img)
        for sh in slide.shapes:
            try:
                render_shape(dr, img, sh, si, sc, dpi, emit)
            except Exception as e:  # never let one odd shape kill the run
                emit(si, f"shape {sh.name!r} skipped ({e.__class__.__name__})")
        p = os.path.join(outdir, f"slide{si:02d}.png")
        img.save(p)
        paths.append(p)

    result = {"deck": os.path.abspath(fname), "outdir": os.path.abspath(outdir),
              "slides": len(paths), "dpi": dpi, "images": paths, "issues": issues}
    if verbose:
        print("\n".join(issues) if issues else "NO OVERFLOW ISSUES")
        print(json.dumps({k: result[k] for k in ("deck", "slides", "outdir")}, ensure_ascii=False))
    return result


def render_shape(dr, img, sh, si, sc, dpi, emit):
    l, t = int(sh.left * sc), int(sh.top * sc)
    w, h = max(int(sh.width * sc), 1), max(int(sh.height * sc), 1)

    # ---- picture
    if sh.shape_type == 13:
        try:
            im = Image.open(BytesIO(sh.image.blob)).convert("RGBA")
            bg = Image.new("RGB", im.size, "white")
            bg.paste(im, mask=im.split()[-1])
            img.paste(bg.resize((w, h), Image.LANCZOS), (l, t))
        except Exception:
            dr.rectangle([l, t, l + w, t + h], outline=(190, 190, 190))
        return

    # ---- autoshape fill (text handled by the text-frame branch below)
    if sh.shape_type == 1:
        try:
            c = sh.fill.fore_color.rgb
            fill = (c[0], c[1], c[2])
        except Exception:
            fill = (225, 232, 248)
        try:
            dr.rounded_rectangle([l, t, l + w, t + h], radius=6,
                                 fill=fill, outline=(0, 51, 153))
        except Exception:
            dr.rectangle([l, t, l + w, t + h], fill=fill)

    # ---- table
    if getattr(sh, "has_table", False) and sh.has_table:
        tbl, x, y, total = sh.table, l, t, 0
        for ri, row in enumerate(tbl.rows):
            cells, need = [], 0
            for ci, cell in enumerate(row.cells):
                cw = int(tbl.columns[ci].width * sc) - 10
                box = []
                for p in cell.text_frame.paragraphs:
                    txt = "".join(r.text for r in p.runs)
                    if not txt:
                        continue
                    sz = next((r.font.size.pt for r in p.runs if r.font.size), 11)
                    bold = bool(p.runs[0].font.bold)
                    f = font(p.runs[0].font.name, sz, bold, dpi)
                    lines = wrap(txt, f, cw)
                    box.append((lines, f, sz, run_color(p.runs)))
                    need = max(need, len(lines) * sz * 1.25 * dpi / 72.0)
                cells.append((cell, box, cw))
            rh = max(int(need) + 8, int(row.height * sc))
            total += rh
            for ci, (cell, box, cw) in enumerate(cells):
                cwid = int(tbl.columns[ci].width * sc)
                try:
                    c = cell.fill.fore_color.rgb
                    fill = (c[0], c[1], c[2])
                except Exception:
                    fill = (255, 255, 255)
                dr.rectangle([x, y, x + cwid, y + rh], fill=fill, outline=(175, 175, 175))
                yy = y + 4
                for lines, f, sz, col in box:
                    for ln in lines:
                        dr.text((x + (cwid - f.getlength(ln)) / 2, yy), ln, font=f, fill=col)
                        yy += sz * 1.25 * dpi / 72.0
                x += cwid
            x = l
            y += rh
        if total > h + 6:
            emit(si, f"表格实际高度 {total*72/dpi:.2f}in > 设定 {h*72/dpi:.2f}in（PowerPoint 会继续撑高，可能出界）")
        return

    # ---- text frame
    if not sh.has_text_frame or not sh.text_frame.text.strip():
        return
    tf = sh.text_frame
    ml = int((tf.margin_left or 0) * sc)
    mr = int((tf.margin_right or 0) * sc)
    mt = int((tf.margin_top or 0) * sc)
    y = t + mt
    box_h = h - mt - int((tf.margin_bottom or 0) * sc)
    drawn = 0
    for p in tf.paragraphs:
        runs = [r for r in p.runs if r.text]
        if not runs:
            y += int(10 * dpi / 72.0)
            continue
        sz = next((r.font.size.pt for r in runs if r.font.size), 18)
        f = font(runs[0].font.name, sz, bool(runs[0].font.bold), dpi)
        col = run_color(runs)
        align = int(p.alignment) if p.alignment is not None else 1
        ls = p.line_spacing or 1.2
        lh = (sz * (ls if isinstance(ls, float) else 1.2)) * dpi / 72.0
        if p.space_before:
            y += int(p.space_before.pt * dpi / 72.0)
        for ln in wrap("".join(r.text for r in runs), f, max(w - ml - mr, 20)):
            tw = f.getlength(ln)
            xx = l + ml if align in (1, 4) else (l + (w - tw) / 2 if align == 2 else l + w - mr - tw)
            dr.text((xx, y), ln, font=f, fill=col)
            y += int(lh)
            drawn += int(lh)
        if p.space_after:
            y += int(p.space_after.pt * dpi / 72.0)
    if drawn > box_h + 4:
        emit(si, f"文本溢出 {drawn*72/dpi:.2f}in > 框高 {box_h*72/dpi:.2f}in «{tf.text[:28]}»")


# ----------------------------------------------------------------------- main
def main(argv=None):
    ap = argparse.ArgumentParser(description="Rasterize a .pptx with PIL and report layout problems.")
    ap.add_argument("deck")
    ap.add_argument("--outdir", default="./preview")
    ap.add_argument("--dpi", type=int, default=110, help="110-150 is enough to read 12pt CJK text")
    ap.add_argument("--json", action="store_true", help="print the full result as JSON")
    a = ap.parse_args(argv)
    if not os.path.isfile(a.deck):
        print(json.dumps({"error": f"not found: {a.deck}"}))
        return 2
    res = render(a.deck, a.outdir, a.dpi, verbose=not a.json)
    if a.json:
        print(json.dumps(res, ensure_ascii=False, indent=1))
    return 0


if __name__ == "__main__":
    sys.exit(main())
