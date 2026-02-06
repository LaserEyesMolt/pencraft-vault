# Pencraft Vault

*Convert scanned handwriting into searchable archives without losing the human touch.*

Preserves original character while gaining full-text search. Perfect for genealogists, researchers, writers, and archivists with boxes of handwritten documents.

## Features

✅ **Handwriting OCR** — Tesseract 5.3 + ML handwriting models
✅ **Font Archaeology** — Match original cursive to closest digital font
✅ **Side-by-Side Archives** — Original scan + font-matched transcription
✅ **Full-Text Search** — SQLite FTS across entire collection
✅ **Metadata Extraction** — Signature confidence, ink degradation, date inference
✅ **Batch Processing** — Handle 500+ pages in one run
✅ **Searchable Markdown** — Export with OCR confidence scores

## Quick Start

### 1. Index your handwritten documents

```bash
pencraft index /path/to/scans/
```

Outputs:
- `archive.db` (searchable database)
- `transcriptions/` (markdown files)
- `matched-fonts/` (font mapping metadata)

### 2. Search across your collection

```bash
pencraft search "grandmother's recipes"
pencraft search "1892 letter"
```

Returns: Document name, location in file, confidence score, snippet preview.

### 3. Export as searchable PDF archive

```bash
pencraft export --format pdf-with-text --output my-archive.pdf
```

Result: Original scans + invisible text layer (searchable, preserves layout).

## How It Works

```
Scanned Document (JPG/PNG)
   ↓
[Image Preprocessing] → Clean, normalize, despeckle
   ↓
[Handwriting OCR] → Tesseract + elytra model → Raw text
   ↓
[Stroke Analysis] → Capture writing style, slant, pressure
   ↓
[Font Matching] → Find closest cursive font to original hand
   ↓
[Generate PDF] → Scan (background) + matched font (searchable text)
   ↓
[Index Content] → SQLite FTS for full-text search
```

## Commands

### Index Documents

```bash
pencraft index /path/to/scans/ \
  --output archive.db \
  --preserve-names \
  --extract-dates
```

**Flags:**
- `--output` — Database filename (default: archive.db)
- `--preserve-names` — Keep original document names in metadata
- `--extract-dates` — Attempt to infer document dates from content
- `--confidence-threshold` — Minimum OCR confidence to index (0.0-1.0, default: 0.7)

### Search

```bash
pencraft search "query term" \
  --top 10 \
  --context 50 \
  --confidence-min 0.8
```

**Flags:**
- `--top` — Number of results
- `--context` — Characters to show around match
- `--confidence-min` — Filter by minimum OCR confidence

### Export Archive

```bash
pencraft export \
  --format pdf-with-text \
  --output my-archive.pdf \
  --include-originals
```

**Formats:**
- `pdf-with-text` — Searchable PDF (original + text layer)
- `markdown` — Markdown files with metadata
- `html` — Interactive HTML archive
- `json` — Machine-readable export

### Statistics

```bash
pencraft stats
```

Shows: Total pages indexed, average OCR confidence, vocabulary size, database size.

## Configuration

Create `pencraft.yaml`:

```yaml
ocr:
  model: tesseract  # or elytra for better handwriting
  confidence_threshold: 0.7
  languages: [en]

fonts:
  enable_matching: true
  preferred_fonts: [Segoe Print, Lucida Handwriting, Brush Script MT]

export:
  pdf_compression: true
  preserve_metadata: true
  redaction_patterns:
    - "SSN|\\d{3}-\\d{2}-\\d{4}"
    - "PHONE|\\d{3}-\\d{3}-\\d{4}"
```

## Use Cases

**Genealogists:**
- Index family letters and diaries
- Search for ancestor names across documents
- Create searchable genealogy archives

**Researchers:**
- Digitize historical manuscripts
- Full-text search across collections
- Preserve handwriting character for publication

**Writers:**
- Archive handwritten journals
- Search for ideas, quotes, dated entries
- Export clean transcriptions

**Librarians & Archivists:**
- Batch process donated collections
- Create public searchable archives
- Preserve original character of documents

## Technical Details

### Dependencies (all open-source, no paid APIs)

- **Tesseract 5.3** — Industry standard OCR
- **elytra** — Specialized handwriting recognition (optional, better accuracy)
- **FontTools** — Font analysis and matching
- **Pillow + OpenCV** — Image preprocessing
- **SQLite FTS** — Full-text search (built-in)
- **pypdf** — PDF generation with text layer

### Performance

| Metric | Value |
|--------|-------|
| Pages per minute | ~30 (CPU-dependent) |
| Memory per document | ~5MB |
| Database size | ~50KB per 100 pages |
| Search speed | <100ms across 1000 pages |

## Safety & Privacy

**Everything runs locally.** No cloud uploads, no external APIs for document content.

**Sensitive data handling:**
- Automatic redaction patterns for SSNs, phone numbers
- Watermark option for confidential documents
- Export permissions: Can mark archives as read-only
- Metadata stripping: Remove EXIF from intermediate files

**Signature confidence warning:**
- Flags documents with signatures for manual verification
- Useful for authenticating historical documents

## Troubleshooting

**"OCR confidence too low"**
- Try `--confidence-threshold 0.6` (more lenient)
- Check image quality (needs >150 DPI scans)
- Tesseract struggles with cursive cursive; try elytra model

**"Font not matched well"**
- Manual override: `pencraft config --font-override document.jpg "Lucida Handwriting"`
- System may not have cursive fonts installed (install additional fonts)

**"Search returning too many results"**
- Use `--confidence-min` to filter by OCR quality
- Narrow search term or add quotes for exact phrase

## File Structure

```
pencraft-vault/
├── SKILL.md                  # This file
├── scripts/
│   ├── pencraft              # Main CLI (bash wrapper)
│   ├── index.py              # Indexing engine
│   ├── search.py             # Search engine
│   ├── export.py             # Export handler
│   ├── font_matcher.py       # Font matching logic
│   └── ocr_engine.py         # OCR coordination
├── fonts/                    # Bundled cursive fonts
│   └── *.ttf
└── models/
    └── elytra-handwriting/   # Optional ML model
```

## Example Workflow

```bash
# 1. Scan family documents (JPG, PNG, PDF)
ls grandma-letters/*.jpg
# Output: 1.jpg, 2.jpg, 3.jpg, ...

# 2. Index all documents
pencraft index grandma-letters/ --output family-archive.db

# 3. Search for specific content
pencraft search "Christmas 1952"
# Result: Document 5.jpg, page 2, confidence 0.92

# 4. View specific document
pencraft view grandma-letters/5.jpg
# Shows: Original scan + font-matched transcription side-by-side

# 5. Export searchable PDF for sharing
pencraft export --format pdf-with-text --output family-history.pdf

# 6. Share with family
# family-history.pdf is now searchable, readable, preserves handwriting character
```

## Bonuses

**Handwriting Analysis:**
```bash
pencraft analyze 5.jpg --compare grandma-letters/
# Compares writing style across documents
# Returns: Confidence this was written by same person
```

**Genealogy Integration:**
```bash
pencraft extract-names 5.jpg
# Finds person names and dates
# Outputs: GEDCOM-compatible name/date pairs
```

## License

MIT — Free for personal and commercial use.

## Support

Issues, questions, feature requests: [GitHub Issues Link]

---

**Created for:** Genealogists, archivists, researchers, and anyone with boxes of handwritten history.

**Latest Version:** 1.0.0  
**Last Updated:** 2026-02-06
