#!/usr/bin/env python3
"""把扫描 PDF 的指定页段拼成一张缩略图网格，用于快速定位章节/习题/答案页。

用法（Windows，bash）：
    python contact_sheet.py <pdf> <out.png> [--start 1] [--end 25] [--cols 5] [--dpi 70]
例：
    python contact_sheet.py "C:/Users/win/AppData/Local/hermes/attachments/教材.pdf" \\
        "$TMPDIR/sheet.png" --start 43 --end 60 --cols 6

每格左上角用红字标 PDF 页码（1-based），缩略图只用于定位，不用于读公式。
依赖：pymupdf + Pillow（本机常用 /c/Python314/python 已装；Hermes venv 可能缺，先试后装）。
"""
import argparse
import os

import pymupdf
from PIL import Image, ImageDraw


def build(pdf, out, start, end, cols, dpi, cell_w=220):
    doc = pymupdf.open(pdf)
    end = min(end, doc.page_count)
    thumbs = []
    for pno in range(start, end + 1):
        pix = doc[pno - 1].get_pixmap(dpi=dpi)
        im = Image.frombytes("RGB", [pix.width, pix.height], pix.samples)
        im = im.resize((cell_w, max(1, int(cell_w * pix.height / pix.width))))
        dr = ImageDraw.Draw(im)
        dr.rectangle([0, 0, 58, 20], fill="white")
        dr.text((3, 4), str(pno), fill="red")
        thumbs.append(im)
    w, h = thumbs[0].size
    rows = (len(thumbs) + cols - 1) // cols
    sheet = Image.new("RGB", (w * cols, h * rows), "white")
    for k, t in enumerate(thumbs):
        sheet.paste(t, ((k % cols) * w, (k // cols) * h))
    os.makedirs(os.path.dirname(os.path.abspath(out)) or ".", exist_ok=True)
    sheet.save(out)
    print(f"{out} ({sheet.width}x{sheet.height}) pages {start}-{end}, cols={cols}")
    return sheet.size


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("pdf")
    ap.add_argument("out")
    ap.add_argument("--start", type=int, default=1)
    ap.add_argument("--end", type=int, default=25)
    ap.add_argument("--cols", type=int, default=5)
    ap.add_argument("--dpi", type=int, default=70)
    ap.add_argument("--cell", type=int, default=220, help="每格宽度（像素）")
    a = ap.parse_args()
    build(a.pdf, a.out, a.start, a.end, a.cols, a.dpi, a.cell)
