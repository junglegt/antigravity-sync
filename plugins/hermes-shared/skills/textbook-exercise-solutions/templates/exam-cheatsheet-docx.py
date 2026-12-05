# -*- coding: utf-8 -*-
"""考试必背清单（卡片式）Word 生成模板 —— 复制后只改 DATA 区。

用法：
  1) 改 CH / PITS / MEMO 三块数据；公式里 _{..} 下标、^{..} 上标
  2) python exam-cheatsheet-docx.py  → 生成 .docx
  3) WPS 打开 docx，ExportAsFixedFormat(..., 17) 导 PDF
  4) pymupdf 逐页 get_pixmap(dpi=110) 存图，视觉检查上下标与分页

版式要点（已确认好用）：一章一页；三列「等级｜公式/结论｜什么时候用」；
★ 行淡黄底加粗＝必须默写，○ 行白底＝会用即可；每章末一行易错；最后加默写自测页。
"""
import os
from docx import Document
from docx.shared import Pt, Cm, RGBColor
from docx.enum.text import WD_ALIGN_PARAGRAPH
from docx.enum.table import WD_ALIGN_VERTICAL
from docx.oxml.ns import qn
from docx.oxml import OxmlElement

DOCX = r"C:\Users\win\Documents\必背清单.docx"
TITLE = "《科目》必背清单"
SUBTITLE = ["教材 / 作者 · 章节范围", "考试日期 · 目标分数 · 考场限制"]

# ---------------- DATA（只改这里） ----------------
# (章标题, 考频说明, [(等级, 公式/结论, 什么时候用), ...], 本章易错)
CH = [
    ("第X章　章名", "考频 高", [
        ("★", "Z = (X̄ − μ0)/(σ/√n) ~ N(0,1)", "σ 已知时标准化；区间与检验的起点"),
        ("★", "χ^{2} = (n−1)S^{2}/σ^{2} ~ χ^{2}(n−1)", "μ 未知、用 X̄ 代替，自由度 n−1"),
        ("○", "Eχ^{2}(n) = n，Dχ^{2}(n) = 2n", "算完拿来自检"),
    ], "① 自由度取 n 还是 n−1；② S^{2}（除 n−1）与 s^{*2}（除 n）别混；③ 分位点是上侧分位点"),
]

# 默写自测页：(章节, 要默写什么, 留白行数)
MEMO = [("第X章", "统计量构造；区间公式；检验统计量", 4)]
# --------------------------------------------------

BLACK, DARKRED, GRAY, BLUE = (0x1F, 0x1F, 0x1F), (0x8B, 0x2F, 0x0D), (0x66, 0x66, 0x66), (0x1F, 0x3B, 0x73)


def build(text):
    """把 _{..}/^{..} 拆成 (纯文本, [(起始下标, 长度, 'sub'|'sup')])。"""
    plain, spans, i = [], [], 0
    while i < len(text):
        if text[i] in "_^" and i + 1 < len(text) and text[i + 1] == "{":
            j = text.find("}", i + 2)
            if j == -1:
                plain.append(text[i:]); i = len(text); continue
            seg = text[i + 2:j]
            spans.append((len("".join(plain)), len(seg), text[i]))
            plain.append(seg)
            i = j + 1
        else:
            plain.append(text[i]); i += 1
    return "".join(plain), spans


def sty(run, size, bold=False, color=None, east="宋体"):
    run.font.size = Pt(size)
    run.font.bold = bold
    run.font.name = "Times New Roman"
    run._element.get_or_add_rPr().rFonts.set(qn("w:eastAsia"), east)
    if color:
        run.font.color.rgb = RGBColor(*color)


def add_rich(par, text, size, bold=False, color=None, east="宋体"):
    """唯一入口：任何要显示的文字都走这里，否则 _{}/^{} 会原样露出。"""
    plain, spans = build(text)
    idx = 0
    for st, ln, mode in spans:
        if st > idx:
            sty(par.add_run(plain[idx:st]), size, bold, color, east)
        r = par.add_run(plain[st:st + ln])
        sty(r, size, bold, color, east)
        if mode == "_":
            r.font.subscript = True
        else:
            r.font.superscript = True
        idx = st + ln
    if idx < len(plain):
        sty(par.add_run(plain[idx:]), size, bold, color, east)


def shade_cell(cell, hexcolor):
    tcPr = cell._tc.get_or_add_tcPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    tcPr.append(shd)


def shade_par(par, hexcolor):
    pPr = par._p.get_or_add_pPr()
    shd = OxmlElement("w:shd")
    shd.set(qn("w:val"), "clear"); shd.set(qn("w:color"), "auto"); shd.set(qn("w:fill"), hexcolor)
    pPr.append(shd)


def table_borders(tbl, color="BFBFBF", sz=4):
    tblPr = tbl._tbl.tblPr
    borders = OxmlElement("w:tblBorders")
    for edge in ("top", "left", "bottom", "right", "insideH", "insideV"):
        el = OxmlElement("w:" + edge)
        el.set(qn("w:val"), "single"); el.set(qn("w:sz"), str(sz))
        el.set(qn("w:space"), "0"); el.set(qn("w:color"), color)
        borders.append(el)
    tblPr.append(borders)


def cell_text(cell, text, size, bold=False, color=None, east="宋体", align=WD_ALIGN_PARAGRAPH.LEFT):
    cell.vertical_alignment = WD_ALIGN_VERTICAL.CENTER
    p = cell.paragraphs[0]
    p.alignment = align
    pf = p.paragraph_format
    pf.space_before = Pt(3); pf.space_after = Pt(3); pf.line_spacing = 1.15
    add_rich(p, text, size, bold, color, east)


def main():
    doc = Document()
    sec = doc.sections[0]
    sec.page_width, sec.page_height = Cm(21.0), Cm(29.7)
    sec.top_margin = sec.bottom_margin = Cm(1.8)
    sec.left_margin = sec.right_margin = Cm(1.9)

    normal = doc.styles["Normal"]
    normal.font.name = "Times New Roman"
    normal.font.size = Pt(10.5)
    normal.element.rPr.rFonts.set(qn("w:eastAsia"), "宋体")

    hp = sec.header.paragraphs[0]
    hp.alignment = WD_ALIGN_PARAGRAPH.RIGHT
    sty(hp.add_run(TITLE + " · 冲刺"), 8.5, False, (0x99, 0x99, 0x99))

    fp = sec.footer.paragraphs[0]
    fp.alignment = WD_ALIGN_PARAGRAPH.CENTER
    sty(fp.add_run("第 "), 8.5, False, (0x99, 0x99, 0x99))
    r = fp.add_run(); sty(r, 8.5, False, (0x99, 0x99, 0x99))
    f1 = OxmlElement("w:fldChar"); f1.set(qn("w:fldCharType"), "begin")
    it = OxmlElement("w:instrText"); it.set(qn("xml:space"), "preserve"); it.text = "PAGE"
    f2 = OxmlElement("w:fldChar"); f2.set(qn("w:fldCharType"), "end")
    r._r.append(f1); r._r.append(it); r._r.append(f2)
    sty(fp.add_run(" 页"), 8.5, False, (0x99, 0x99, 0x99))

    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(2)
    sty(p.add_run(TITLE), 21, True, DARKRED, "黑体")
    for line in SUBTITLE:
        p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
        p.paragraph_format.space_after = Pt(1)
        sty(p.add_run(line), 10, False, GRAY)
    p = doc.add_paragraph(); p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.space_after = Pt(8)
    sty(p.add_run("★ 必须默写出来　　"), 9.5, True, DARKRED)
    sty(p.add_run("○ 会用即可（知道条件与结论）"), 9.5, False, GRAY)

    for ci, (title, freq, items, pit) in enumerate(CH):
        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(10 if ci else 4)
        p.paragraph_format.space_after = Pt(4)
        shade_par(p, "1F3B73")
        sty(p.add_run("  " + title + "　"), 14.5, True, (0xFF, 0xFF, 0xFF), "黑体")
        sty(p.add_run("（" + freq + "）"), 9.5, False, (0xD9, 0xE2, 0xF3), "黑体")

        tbl = doc.add_table(rows=len(items) + 1, cols=3)
        tbl.autofit = False
        table_borders(tbl)
        widths = (Cm(1.1), Cm(9.4), Cm(6.6))
        for j, h in enumerate(("等级", "公式 / 结论", "什么时候用")):
            c = tbl.cell(0, j); c.width = widths[j]
            shade_cell(c, "E8E8E8")
            cell_text(c, h, 9, True, BLACK, "黑体", WD_ALIGN_PARAGRAPH.CENTER)

        for i, (tag, formula, usage) in enumerate(items, start=1):
            cells = tbl.rows[i].cells
            for j in range(3):
                cells[j].width = widths[j]
                shade_cell(cells[j], "FFF7E0" if tag == "★" else "FFFFFF")
            cell_text(cells[0], tag, 13, True, DARKRED, "宋体", WD_ALIGN_PARAGRAPH.CENTER)
            cell_text(cells[1], formula, 11.5, tag == "★", BLACK)
            cell_text(cells[2], usage, 9, False, GRAY)

        p = doc.add_paragraph()
        p.paragraph_format.space_before = Pt(6); p.paragraph_format.space_after = Pt(2)
        sty(p.add_run("⚠ 本章易错："), 9.5, True, DARKRED)
        add_rich(p, pit, 9.5, False, (0x59, 0x59, 0x59))

        if ci < len(CH) - 1:
            doc.add_page_break()

    doc.add_page_break()
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(2)
    sty(p.add_run("默写自测"), 16, True, DARKRED, "黑体")
    p = doc.add_paragraph(); p.paragraph_format.space_after = Pt(8)
    sty(p.add_run("用法：盖住上面的公式区，只看「要默写什么」，在右侧空格默写；写不出就回查，标记后再默一遍。"), 9, False, GRAY)

    t2 = doc.add_table(rows=1, cols=3)
    t2.autofit = False
    table_borders(t2)
    w2 = (Cm(2.0), Cm(9.6), Cm(5.5))
    for j, h in enumerate(("章节", "要默写什么", "默写区")):
        c = t2.cell(0, j); c.width = w2[j]
        shade_cell(c, "E8E8E8")
        cell_text(c, h, 9, True, BLACK, "黑体", WD_ALIGN_PARAGRAPH.CENTER)
    for ch, names, rows in MEMO:
        for k in range(rows):
            cells = t2.add_row().cells
            for j in range(3):
                cells[j].width = w2[j]
            if k == 0:
                cell_text(cells[0], ch, 10, True, BLUE)
            cell_text(cells[1], names if k == 0 else "", 9, False, BLACK)
            cell_text(cells[2], "", 9)

    doc.save(DOCX)
    print("saved", DOCX, os.path.getsize(DOCX))


if __name__ == "__main__":
    main()
