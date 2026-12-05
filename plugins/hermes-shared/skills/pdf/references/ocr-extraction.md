# OCR & Document Text Extraction (merged from the ocr-and-documents skill)

Scripts referenced below live in this skill's scripts/ directory.
# PDF & Document Extraction

For DOCX: see the `docx` skill (create/edit) or use `python-docx` for structured reads.
For PPTX: see the `powerpoint` skill (full create/read/edit support).
For PDF manipulation (merge, split, forms, watermarks, creation): see the `pdf` skill.
This skill covers **text extraction from PDFs and scanned documents**.

> **Coming from a `read_file` EXTRACTION COVERAGE WARNING?** `read_file` auto-converts local PDFs but reads the text layer only; the warning footer lists the pages that yielded no text (scanned images). For a handful of pages, render + vision is fastest: `pdftoppm -jpeg -r 150 -f N -l N file.pdf $TMPDIR/page` then `vision_analyze` each image. For bulk OCR of many pages, use marker-pdf below (Step 2).

## Vision transcription for Chinese / formula-dense scans (preferred over OCR engines)

Textbooks, lecture notes and exam papers (Chinese prose + math) transcribe better by *looking* at page images than by OCR: tesseract/marker shred superscripts, fractions and table digits, and the repair cost exceeds reading the image directly. Use this path for math/stat textbooks, 讲义, 试卷, 标准/规范扫描件.

1. **Confirm there is no text layer**: `pdftotext -f 1 -l 5 in.pdf -` empty (or `page.get_text()` all blank) ⇒ image-only. `pdfinfo` may be absent while `pdftotext` exists; page count/metadata come from pymupdf (`doc.page_count`, `doc.metadata`, `doc.get_toc()` — empty TOC on scans).
2. **Render on demand, never the whole book** (≈1 MB per 140-dpi A4 PNG; 300 pages is gigabytes):
   ```python
   import pymupdf, os
   d = pymupdf.open(src)
   os.makedirs(out, exist_ok=True)   # pix.save does NOT create dirs: missing dir raises FzErrorSystem code=2
   for n in pages_1based:
       d[n-1].get_pixmap(dpi=140).save(os.path.join(out, f'p{n:03d}.png'))
   ```
   Note `$TMPDIR` may be `/tmp` while the real workspace is a native path (`C:/Users/.../cache/scratch`); a bash `mkdir` under `/tmp` does not create the native path — create it in Python with `os.makedirs`.
3. **Two resolutions**: dpi=140 for layout/page identification (A4 → 1158×1638; vision downsamples ~2× and Chinese body text is still legible); **crop at dpi≈230 for formulas, sub/superscripts and table digits**:
   ```python
   r = page.rect
   clip = pymupdf.Rect(r.x0, r.y0+0.30*r.height, r.x1, r.y0+0.58*r.height)
   page.get_pixmap(dpi=230, clip=clip).save(...)
   ```
   Ask for "逐字抄录，含公式结构" and batch 2–4 `vision_analyze` calls per turn instead of one page per round-trip.
4. **Never quote a formula or a coefficient from a downscaled full-page read** when the numbers matter: re-crop that region before writing it into an answer.

### Book page ↔ PDF page offset (needed to jump to chapters, exercises, answer keys)

- Read the printed folio numbers off 2–3 pages of known content and solve `PDF page = book page + offset`. From then on use the TOC's book pages arithmetically instead of paging through.
- **Do not trust digits read from a scanned TOC or index** — they are routinely misread (76 → 86 style). Any location obtained by arithmetic from a TOC must be verified by rendering that page and reading its footer/heading; verify both ends of a section (start and last page), especially for exercise blocks, answer keys and appendix tables.
- `pip install pymupdf` into a system Python if the active venv has no pip; import as `pymupdf` (`fitz` is a deprecated alias).

## Step 1: Remote URL Available?

If the document has a URL, **always try `web_extract` first**:

```
web_extract(urls=["https://arxiv.org/pdf/2402.03300"])
web_extract(urls=["https://example.com/report.pdf"])
```

This handles PDF-to-markdown conversion via Firecrawl with no local dependencies.

Only use local extraction when: the file is local, web_extract fails, or you need batch processing.

## Step 2: Choose Local Extractor

| Feature | pymupdf (~25MB) | marker-pdf (~3-5GB) |
|---------|-----------------|---------------------|
| **Text-based PDF** | ✅ | ✅ |
| **Scanned PDF (OCR)** | ❌ | ✅ (90+ languages) |
| **Tables** | ✅ (basic) | ✅ (high accuracy) |
| **Equations / LaTeX** | ❌ | ✅ |
| **Code blocks** | ❌ | ✅ |
| **Forms** | ❌ | ✅ |
| **Headers/footers removal** | ❌ | ✅ |
| **Reading order detection** | ❌ | ✅ |
| **Images extraction** | ✅ (embedded) | ✅ (with context) |
| **Images → text (OCR)** | ❌ | ✅ |
| **EPUB** | ✅ | ✅ |
| **Markdown output** | ✅ (via pymupdf4llm) | ✅ (native, higher quality) |
| **Install size** | ~25MB | ~3-5GB (PyTorch + models) |
| **Speed** | Instant | ~1-14s/page (CPU), ~0.2s/page (GPU) |

**Decision**: Use pymupdf unless you need OCR, equations, forms, or complex layout analysis.

If the user needs marker capabilities but the system lacks ~5GB free disk:
> "This document needs OCR/advanced extraction (marker-pdf), which requires ~5GB for PyTorch and models. Your system has [X]GB free. Options: free up space, provide a URL so I can use web_extract, or I can try pymupdf which works for text-based PDFs but not scanned documents or equations."

---

## pymupdf (lightweight)

```bash
pip install pymupdf pymupdf4llm
```

**Via helper script**:
```bash
python scripts/extract_pymupdf.py document.pdf              # Plain text
python scripts/extract_pymupdf.py document.pdf --markdown    # Markdown
python scripts/extract_pymupdf.py document.pdf --tables      # Tables
python scripts/extract_pymupdf.py document.pdf --images out/ # Extract images
python scripts/extract_pymupdf.py document.pdf --metadata    # Title, author, pages
python scripts/extract_pymupdf.py document.pdf --pages 0-4   # Specific pages
```

**Inline**:
```bash
python -c "
import pymupdf
doc = pymupdf.open('document.pdf')
for page in doc:
    print(page.get_text())
"
```

---

## marker-pdf (high-quality OCR)

```bash
# Check disk space first
python scripts/extract_marker.py --check

pip install marker-pdf
```

**Via helper script**:
```bash
python scripts/extract_marker.py document.pdf                # Markdown
python scripts/extract_marker.py document.pdf --json         # JSON with metadata
python scripts/extract_marker.py document.pdf --output_dir out/  # Save images
python scripts/extract_marker.py scanned.pdf                 # Scanned PDF (OCR)
python scripts/extract_marker.py document.pdf --use_llm      # LLM-boosted accuracy
```

**CLI** (installed with marker-pdf):
```bash
marker_single document.pdf --output_dir ./output
marker /path/to/folder --workers 4    # Batch
```

---

## Arxiv Papers

```
# Abstract only (fast)
web_extract(urls=["https://arxiv.org/abs/2402.03300"])

# Full paper
web_extract(urls=["https://arxiv.org/pdf/2402.03300"])

# Search
web_search(query="arxiv GRPO reinforcement learning 2026")
```

## Split, Merge & Search

pymupdf handles these natively — use `execute_code` or inline Python:

```python
# Split: extract pages 1-5 to a new PDF
import pymupdf
doc = pymupdf.open("report.pdf")
new = pymupdf.open()
for i in range(5):
    new.insert_pdf(doc, from_page=i, to_page=i)
new.save("pages_1-5.pdf")
```

```python
# Merge multiple PDFs
import pymupdf
result = pymupdf.open()
for path in ["a.pdf", "b.pdf", "c.pdf"]:
    result.insert_pdf(pymupdf.open(path))
result.save("merged.pdf")
```

```python
# Search for text across all pages
import pymupdf
doc = pymupdf.open("report.pdf")
for i, page in enumerate(doc):
    results = page.search_for("revenue")
    if results:
        print(f"Page {i+1}: {len(results)} match(es)")
        print(page.get_text("text"))
```

No extra dependencies needed — pymupdf covers split, merge, search, and text extraction in one package.

---

## Notes

- `web_extract` is always first choice for URLs
- pymupdf is the safe default — instant, no models, works everywhere
- marker-pdf is for OCR, scanned docs, equations, complex layouts — install only when needed
- Both helper scripts accept `--help` for full usage
- marker-pdf downloads ~2.5GB of models to `~/.cache/huggingface/` on first use
- For Word docs: `pip install python-docx` (better than OCR — parses actual structure)
- For PowerPoint: see the `powerpoint` skill (uses python-pptx)
