# CLAUDE.md - Bidul Project Guide

## Project Overview

**Bidul** is a Python-based event management and document generation system that transforms event data (Excel/CSV) into professionally formatted PDF documents and SVG graphics for "Le Bidul" - a monthly cultural agenda publication for the Sarthe region in France.

## Architecture

### Core Pipeline
```
Input (CSV/XLS) → [BIDULEUR] → HTML → [MISENPAGEUR] → PDF/SVG/PNG
                                            ↑
                                      [leTruc GUI]
```

### Modules

| Module | Purpose |
|--------|---------|
| **biduleur/** | Data parsing & HTML generation from Excel/CSV |
| **misenpageur/** | Layout engine & PDF/SVG rendering (ReportLab) |
| **leTruc/** | pywebview GUI (HTML/JS, WebView2 on Windows) |
| **publisher/** | Social media automation (Instagram, Facebook) |
| **indexer/** | OCR pipeline for PDF archive extraction |
| **indexer_ia/** | AI-enhanced OCR with Google Drive integration |
| **tapageur/** | Additional processing utilities |
| **outils-bidul/** | Utility scripts (gallery, flyers, covers) |

## Quick Commands

```bash
# Install dependencies
pip install -r requirements.txt

# Launch GUI
python run_gui.py

# CLI - Full pipeline
python cli.py -i input.xlsx --out output.pdf

# CLI - Data only (XLS → HTML)
python -m biduleur.main input.xlsx --out-bidul output.html

# CLI - Render only (HTML → PDF)
python -m misenpageur.main --html input.html --out output.pdf

# Build Windows executable
pip install pyinstaller==6.6.0
pyinstaller bidul.spec --clean --noconfirm
```

## Key Files

| File | Purpose |
|------|---------|
| `misenpageur/config.yml` | Styling, typography, layout parameters |
| `misenpageur/layout.yml` | Geometric coordinates (points) |
| `biduleur/constants.py` | Column names, HTML constants |
| `misenpageur/misenpageur/draw_logic.py` | Core rendering algorithm |
| `misenpageur/misenpageur/drawing.py` | ReportLab drawing primitives |
| `misenpageur/misenpageur/textflow.py` | Text wrapping and icon handling |
| `misenpageur/misenpageur/config.py` | Config dataclass with YAML loading |
| `misenpageur/misenpageur/font_discovery.py` | Dynamic system font discovery (TTF scanner) |
| `misenpageur/misenpageur/fonts.py` | Font registration (ReportLab TTFont) |
| `leTruc/web/app.py` | pywebview entry point + `Api` exposed to the page |
| `leTruc/web/index.html` | Single-page UI (HTML/CSS/JS) |
| `leTruc/web/schema.py` | Settings schema (fields, defaults, advanced panel) |
| `leTruc/web/service.py` | Payload validation, paths, run manager, template copy |
| `leTruc/web/configio.py` | Config JSON import/export (maps legacy keys: `generate_svg`, `_generate_html`) |
| `leTruc/_helpers.py` | `run_pipeline` and config defaults (no GUI dependency) |
| `cli.py` | Main CLI entry point |
| `run_gui.py` | GUI launcher script |

Output checkboxes (main screen): `print_pdf` = "Fichiers d'impression (pdf + .svg)" (default on), `generate_agenda_html` = "Agenda HTML". Advanced › Sorties: `svg_pdf` (→ `svg_for_pdf`), `generate_html` (intermediate HTML). `generate_svg` is derived in `service.build_pipeline_kwargs`.

## Code Conventions

- **Functions**: `snake_case`
- **Classes**: `PascalCase`
- **Constants**: `UPPER_SNAKE_CASE`
- **Private**: Prefix with `_`
- **Type hints**: Python 3.10+ syntax throughout
- **Logging**: Use `logging.getLogger(__name__)`

## Configuration-Driven Design

All styling via YAML config files:
```python
@dataclass
class Config:
    input_html: str = "input.html"
    font_name: str = "ArialNarrow"      # Body text font
    date_font_name: str | None = None   # Date font (None = inherit from body)
    date_bold: bool = False
    date_italic: bool = False
    date_alignment: str = "left"        # "left", "center", "right"
    # Inline images (v1.7.0)
    inline_images_enabled: bool = False
    inline_images_dir: str = ""         # default: misenpageur/assets/images/
    inline_images_scale: float = 0.85   # fraction of section width
    inline_images_margin: float = 1.0   # pt before/after each image
    # ...

@classmethod
def from_yaml(cls, path: str) -> "Config":
    with open(path, "r", encoding="utf-8") as f:
        return cls(**yaml.safe_load(f))
```

### Font System

Fonts are discovered dynamically at runtime via `font_discovery.py`:
- Pure Python TTF name table reader (uses `struct`, no fontTools dependency)
- Scans `C:\Windows\Fonts`, project `assets/fonts/`, and `BIDUL_FONTS_DIR` env var
- On-demand registration via `register_font_family_by_name()` in `fonts.py`
- GUI comboboxes populated with all discovered font families (~85 on typical Windows)

## Dependencies

### Core
- **Data**: pandas, openpyxl, beautifulsoup4
- **Rendering**: reportlab, Pillow, PyYAML, lxml, svglib
- **GUI**: pywebview (WebView2 runtime on Windows)
- **External**: pdf2svg (for SVG export)

### Optional (for extended modules)
- **OCR/Indexer**: pytesseract, pdf2image, PyPDF2, opencv-python, langdetect
- **Publisher**: instagrapi, google-api-python-client
- **AI**: transformers, torch (for indexer_ia)

## Testing

Limited test coverage in `misenpageur/tests/`. Manual testing via CLI/GUI. GitHub Actions validates builds.

```bash
# Run existing tests
python -m pytest misenpageur/tests/
```

## Key Features

- Auto-fitting typography (font size scales to content, accounts for inline images)
- **Dynamic font discovery**: scans system fonts (C:\Windows\Fonts, project assets) via pure Python TTF reader (no external dependency)
- **Independent font selectors** in GUI: body text, dates, cucaracha, Instagram stories
- **Date styling**: configurable alignment (left/center/right), bold, italic, independent font
- **Flexible date formats** (v1.7.0): ISO (`2014-08-31`), year only (`2005`), month-year (`08-2021` → `Août 2021`), Excel Timestamps
- **Inline images in agenda body** (v1.7.0): `GENRE = "img"` in Excel with filename, auto-sized and centered
- **Dynamic spectacle columns**: detects any number of `GENRE N` / `NOM SPECTACLE N` columns (not fixed to 4)
- **Clickable hyperlinks**: Excel cell hyperlinks extracted via openpyxl and rendered in PDF
- Intelligent logo packing (rectpack algorithm)
- SVG logos and "ours" (legal mentions) support
- Icon replacement (chapeau, free icons)
- INACTIF column for event filtering
- Instagram Stories export (1080x1920 PNG)
- Cell markup (`biduleur/markdown_utils.py`): `**bold**`, `*italic*`, `[[verbatim]]` (no automatic casing)
- Venue names (`<span class="lieu">`) are kept unsplit when it adds no line (`textflow._mk_paragraph`)
- Debug mode with timestamped artifacts
- Config import/export via JSON (includes font choices, date styling, cover image, inline images settings, debug mode)
- Drag-and-drop file support in GUI

## Python Version

Requires Python 3.10+ (uses `match` statement, modern type hints)

## Project Structure

```
bidul.biduleur/
├── biduleur/          # Data parsing module
├── misenpageur/       # Rendering engine
│   ├── misenpageur/   # Core rendering logic
│   ├── assets/        # Logos, icons, ours
│   └── tests/         # Unit tests
├── leTruc/            # GUI application
├── publisher/         # Social media automation
├── indexer/           # OCR pipeline
├── indexer_ia/        # AI-enhanced OCR
├── outils-bidul/      # Utility scripts
├── cli.py             # CLI entry point
├── run_gui.py         # GUI launcher
└── bidul.spec         # PyInstaller spec
```

## Common Workflows

### Generate PDF from Excel
```bash
python cli.py -i events.xlsx --out bidul.pdf
```

### Debug mode (timestamped outputs)
Set `debug_mode: true` in config.yml or use GUI checkbox.

### Import config in GUI
Use "Importer Config" button to load a previously exported config.json.
