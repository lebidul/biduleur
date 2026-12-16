# Le Truc — interface web (pywebview) Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Remplacer l'interface Tkinter de Le Truc par une fenêtre pywebview (page HTML/CSS/JS) au look de `tapageur`, avec un écran principal en 3 blocs et des réglages avancés générés depuis un schéma Python.

**Architecture:** Nouveau paquet `leTruc/web/`. La logique testable est en Python pur (`schema.py`, `service.py`, `configio.py`, `errors.py`, `inputcheck.py`) ; `app.py` expose une classe `Api` à la page `index.html` (JS vanilla, sans build). `run_pipeline` (dans `leTruc/_helpers.py`) n'est pas modifié ; la file de messages `('start'|'status'|'final', …)` est relayée vers la page.

**Tech Stack:** Python 3.10+, pywebview (WebView2), pythonnet/clr_loader, pytest, PyInstaller 6.6.0.

## Global Constraints

- Spec : `docs/superpowers/specs/2026-12-15-letruc-gui-web-design.md`. Branche de travail : `feature/letruc-gui-web` (ne jamais travailler sur master).
- Ne pas modifier le pipeline : `biduleur/`, `misenpageur/`, `publisher/`. `run_pipeline` garde sa signature.
- Dans le dépôt, de nombreux fichiers sont non suivis (`gcp_creds_biduleur.json`, `config.json`, bases `.db`…) : **toujours `git add` avec des chemins explicites, jamais `git add .` ni `-A`**. Le dossier non suivi `leTruc/ui/` est un reste de l'ancienne branche : ne pas l'ajouter.
- Messages de commit terminés par `Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>`.
- Textes de l'interface en français. Noms de fonctions `snake_case`, classes `PascalCase`, hints Python 3.10+, logging via `logging.getLogger(__name__)`.
- Les identifiants WordPress (`publisher/wordpress_credentials.json`, git-ignoré) ne doivent jamais apparaître dans un config exporté, un log ou un message d'erreur.
- Thème sombre par défaut ; seul le thème est mémorisé entre deux lancements (`%APPDATA%/leTruc/settings.json`).
- Les champs « expert » ne sont visibles qu'avec le mode expert.
- Tests : `python -m pytest leTruc/tests -q` (dossier à créer, avec `leTruc/tests/__init__.py`).

## File Structure

| Fichier | Responsabilité |
|---|---|
| `leTruc/web/__init__.py` | Marqueur de paquet |
| `leTruc/web/errors.py`, `inputcheck.py` | Repris de `feature/letruc-gui-moderne` (purs) |
| `leTruc/web/schema.py` | `Field`, `FIELDS`, `build_defaults`, `schema_for_js` |
| `leTruc/web/service.py` | `build_pipeline_kwargs`, `derive_paths`, `list_outputs`, `RunManager` |
| `leTruc/web/configio.py` | `export_config`, `import_config` (compatibles anciens `config.json`) |
| `leTruc/web/wordpress_ui.py` | Validation WordPress sur dict, identifiants (sans Tk) |
| `leTruc/web/settings.py` | Thème mémorisé |
| `leTruc/web/app.py` | `Api`, `main()` pywebview |
| `leTruc/web/index.html` | Page unique (écran principal + panneau avancé) |
| `leTruc/tests/…` | Tests pytest |

---

### Task 1: Paquet `leTruc/web` + modules purs `errors` et `inputcheck`

**Files:**
- Create: `leTruc/web/__init__.py` (vide), `leTruc/tests/__init__.py` (vide)
- Create (récupérés de l'ancienne branche) : `leTruc/web/errors.py`, `leTruc/web/inputcheck.py`, `leTruc/tests/test_errors.py`, `leTruc/tests/test_inputcheck.py`

**Interfaces:**
- Produces: `explain_error(message: str | None) -> ExplainedError(headline: str, detail: str)` ; `check_input_file(path: str) -> InputCheck(ok: bool, message: str, event_count: int = 0)`.

- [ ] **Step 1: Récupérer les fichiers depuis l'ancienne branche**

```bash
mkdir -p leTruc/web leTruc/tests
: > leTruc/web/__init__.py
: > leTruc/tests/__init__.py
git show feature/letruc-gui-moderne:leTruc/ui/errors.py > leTruc/web/errors.py
git show feature/letruc-gui-moderne:leTruc/ui/inputcheck.py > leTruc/web/inputcheck.py
git show feature/letruc-gui-moderne:leTruc/tests/test_errors.py > leTruc/tests/test_errors.py
git show feature/letruc-gui-moderne:leTruc/tests/test_inputcheck.py > leTruc/tests/test_inputcheck.py
```

- [ ] **Step 2: Corriger les imports (`leTruc.ui.` → `leTruc.web.`) et l'en-tête**

```bash
sed -i 's/leTruc\.ui\./leTruc.web./g; s#leTruc/ui/#leTruc/web/#g' leTruc/web/errors.py leTruc/web/inputcheck.py leTruc/tests/test_errors.py leTruc/tests/test_inputcheck.py
grep -rn "leTruc.ui\|tkinter\|ttkbootstrap" leTruc/web leTruc/tests
```
Expected: aucune ligne affichée.

- [ ] **Step 3: Lancer les tests**

Run: `python -m pytest leTruc/tests -q`
Expected: tous PASS.

- [ ] **Step 4: Commit**

```bash
git add leTruc/web/__init__.py leTruc/web/errors.py leTruc/web/inputcheck.py leTruc/tests/__init__.py leTruc/tests/test_errors.py leTruc/tests/test_inputcheck.py
git commit -m "feat(letruc-web): modules purs errors et inputcheck (repris de l'ancienne branche)

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 2: Schéma des réglages

**Files:**
- Create: `leTruc/web/schema.py`
- Test: `leTruc/tests/test_schema.py`

**Interfaces:**
- Produces:
  - `Field` (dataclass gelée) : `key: str`, `type: str` (`bool|str|text|int|float|choice|color|font|file|savefile|dir`), `group: str`, `label: str = ""`, `help: str = ""`, `default: Any = None`, `cfg: tuple[str, ...] | None = None` (chemin dans l'ancien `config.json`), `choices: tuple[str, ...] = ()`, `level: str = "normal"` (`normal|expert`), `visible_if: dict | None = None` (`{"key": …, "equals": …}`), `required: bool = False`.
  - `FIELDS: list[Field]`, `FIELDS_BY_KEY: dict[str, Field]`.
  - `GROUPS: dict[str, str]` — titre de chaque groupe affiché dans le panneau avancé ; groupes sans titre (`main`, `stories`) = écran principal, non rendus dans le panneau.
  - `build_defaults(cfg_defaults: dict | None = None) -> dict` — valeur par défaut de chaque `key` (surchargée par `_load_cfg_defaults()` quand possible).
  - `schema_for_js() -> list[dict]` — `dataclasses.asdict` de chaque champ.

- [ ] **Step 1: Écrire les tests (qui échouent)**

```python
# leTruc/tests/test_schema.py
import inspect

from leTruc._helpers import run_pipeline
from leTruc.web import schema


def _params():
    return inspect.signature(run_pipeline).parameters


def test_chaque_cle_est_un_parametre_de_run_pipeline():
    inconnus = [f.key for f in schema.FIELDS if f.key not in _params()]
    assert inconnus == []


def test_tous_les_parametres_obligatoires_sont_couverts():
    requis = {n for n, p in _params().items()
              if p.default is inspect.Parameter.empty and n != "status_queue"}
    # les chemins de sortie sont dérivés, mais restent des champs du schéma
    manquants = requis - {f.key for f in schema.FIELDS}
    assert manquants == set()


def test_cles_uniques_et_types_connus():
    cles = [f.key for f in schema.FIELDS]
    assert len(cles) == len(set(cles))
    types = {"bool", "str", "text", "int", "float", "choice", "color", "font", "file", "savefile", "dir"}
    assert {f.type for f in schema.FIELDS} <= types
    for f in schema.FIELDS:
        if f.type == "choice":
            assert f.choices, f.key


def test_visible_if_pointe_vers_un_champ_existant():
    for f in schema.FIELDS:
        if f.visible_if:
            assert f.visible_if["key"] in schema.FIELDS_BY_KEY, f.key


def test_defauts_issus_de_config_yml():
    d = schema.build_defaults({"body_font_name": "Zorglub", "skip_cover": True, "stories_enabled": False})
    assert d["body_font_name"] == "Zorglub"
    assert d["generate_cover"] is False
    assert d["generate_stories"] is False


def test_defauts_valeurs_attendues():
    d = schema.build_defaults({})
    assert d["generate_svg"] is True
    assert d["print_pdf"] is False
    assert d["generate_stories"] is True
    assert d["generate_html"] is False
    assert set(d) == {f.key for f in schema.FIELDS}


def test_schema_for_js_serialisable():
    import json
    json.dumps(schema.schema_for_js())
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest leTruc/tests/test_schema.py -q`
Expected: FAIL (`ModuleNotFoundError: leTruc.web.schema`).

- [ ] **Step 3: Implémenter `schema.py`**

```python
# leTruc/web/schema.py
"""Déclaration unique de tous les réglages de Le Truc (clé = paramètre de run_pipeline)."""
from dataclasses import asdict, dataclass
from typing import Any


@dataclass(frozen=True)
class Field:
    key: str
    type: str
    group: str
    label: str = ""
    help: str = ""
    default: Any = None
    cfg: tuple[str, ...] | None = None
    choices: tuple[str, ...] = ()
    level: str = "normal"
    visible_if: dict | None = None
    required: bool = False


# Groupes affichés dans le panneau avancé (ordre = ordre des onglets).
GROUPS: dict[str, str] = {
    "mise_en_page": "Mise en page",
    "dates": "Dates",
    "cucaracha": "Cucaracha",
    "sorties": "Sorties",
    "expert": "Expert",
}
# Groupes rendus à la main sur l'écran principal : "main", "stories".
# Onglets spéciaux (non générés depuis FIELDS) : "Abréviations", "WordPress".

_SEP_BOX = {"key": "date_separator_type", "equals": "box"}
_CUCA_AUTO = {"key": "cucaracha_font_size_mode", "equals": "auto"}

FIELDS: list[Field] = [
    # ---- écran principal ----
    Field("input_file", "file", "main", "Fichier du mois", required=True, default=""),
    Field("input_file_2", "file", "main", "2ᵉ fichier (Bidul d'été)", default=""),
    Field("summer_mode", "bool", "main", "Mode Bidul d'été", default=False, cfg=("summer_mode",)),
    Field("summer_separator_style", "choice", "main", "Séparation des mois", default="banner",
          choices=("banner", "inline"), cfg=("summer_separator_style",)),
    Field("generate_cover", "bool", "mise_en_page", "Avec couverture", default=True),
    Field("cover_image", "file", "main", "Image de couverture", default="", cfg=("cover_image",)),
    Field("auteur_couv", "str", "main", "Auteur de la couverture", default="", cfg=("auteur_couv",)),
    Field("auteur_couv_url", "str", "main", "URL de l'auteur", default="", cfg=("auteur_couv_url",)),
    Field("cucaracha_type", "choice", "main", "Cucaracha", default="none",
          choices=("none", "text", "image"), cfg=("cucaracha_box", "content_type")),
    Field("cucaracha_value", "text", "main", "Contenu du Cucaracha", default="",
          cfg=("cucaracha_box", "content_value")),
    Field("poster_title", "str", "main", "Titre du poster", required=True, default="",
          cfg=("poster", "title")),
    Field("font_size_mode", "choice", "main", "Taille de police", default="auto",
          choices=("auto", "forced"), cfg=("font_size_mode",)),
    Field("font_size_forced", "float", "main", "Taille forcée (pt)", default=10.0, cfg=("font_size_forced",)),
    Field("print_pdf", "bool", "main", "PDF d'impression", default=False),
    Field("generate_svg", "bool", "main", "SVG éditables (Inkscape)", default=True, cfg=("generate_svg",)),
    Field("generate_html", "bool", "main", "Fichiers HTML", default=False),
    # ---- stories (bloc replié de l'écran principal) ----
    Field("generate_stories", "bool", "stories", "Créer les images Stories", default=True,
          cfg=("stories", "enabled")),
    Field("stories_font_name", "font", "stories", "Police", default="Arial",
          cfg=("stories", "agenda_font_name")),
    Field("stories_font_size", "int", "stories", "Taille", default=45, cfg=("stories", "agenda_font_size")),
    Field("stories_font_color", "color", "stories", "Couleur du texte", default="#000000",
          cfg=("stories", "text_color")),
    Field("stories_bg_type", "choice", "stories", "Fond", default="color", choices=("color", "image"),
          cfg=("stories", "background_type")),
    Field("stories_bg_color", "color", "stories", "Couleur de fond", default="#FFFFFF",
          cfg=("stories", "background_color")),
    Field("stories_bg_image", "file", "stories", "Image de fond", default="",
          cfg=("stories", "background_image")),
    Field("stories_alpha", "float", "stories", "Transparence du voile", default=0.5,
          cfg=("stories", "background_image_alpha")),
    # ---- mise en page ----
    Field("body_font_name", "font", "mise_en_page", "Police du corps", default="Arial Narrow", cfg=("font_name",)),
    Field("chapeau_icon_enabled", "bool", "mise_en_page", "Icône « au chapeau »", default=False,
          cfg=("chapeau_icon_enabled",)),
    Field("free_icon_enabled", "bool", "mise_en_page", "Icône « 0€ »", default=False, cfg=("free_icon_enabled",)),
    Field("festival_subgroup_enabled", "bool", "mise_en_page", "Regrouper par festival", default=False,
          cfg=("festival_subgroup_enabled",)),
    Field("poster_design", "int", "mise_en_page", "Design du poster", default=0, cfg=("poster", "design")),
    Field("background_alpha", "float", "mise_en_page", "Transparence du voile du poster", default=0.85,
          cfg=("poster", "background_image_alpha")),
    Field("page_margin_mm", "float", "mise_en_page", "Marge de page (mm)", default=1.0, level="expert",
          cfg=("pdf_layout", "page_margin_mm")),
    Field("font_size_safety_factor", "float", "mise_en_page", "Facteur de sécurité de la taille", default=1.0,
          level="expert", cfg=("poster", "font_size_safety_factor")),
    # ---- dates ----
    Field("date_separator_type", "choice", "dates", "Séparateur de dates", default="ligne",
          choices=("ligne", "box", "aucun")),
    Field("date_box_back_color", "color", "dates", "Couleur de la boîte", default="#E0E0E0",
          visible_if=_SEP_BOX, cfg=("date_box", "back_color")),
    Field("date_font_name", "font", "dates", "Police des dates", default="(Identique au corps)"),
    Field("date_alignment", "choice", "dates", "Alignement", default="left",
          choices=("left", "center", "right"), cfg=("date_alignment",)),
    Field("date_bold", "bool", "dates", "Gras", default=False, cfg=("date_bold",)),
    Field("date_italic", "bool", "dates", "Italique", default=False, cfg=("date_italic",)),
    Field("date_color", "color", "dates", "Couleur des dates", default="#000000", cfg=("date_color",)),
    Field("bidul_label_enabled", "bool", "dates", "Étiquette « Bidul »", default=False,
          cfg=("bidul_label_enabled",)),
    Field("bidul_label_color", "color", "dates", "Couleur de l'étiquette", default="#000000",
          cfg=("bidul_label_color",), visible_if={"key": "bidul_label_enabled", "equals": True}),
    Field("date_spacing", "float", "dates", "Espacement des dates (pt)", default=4.0, level="expert"),
    # ---- cucaracha ----
    Field("cucaracha_text_font", "font", "cucaracha", "Police du texte", default="Arial",
          cfg=("cucaracha_box", "text_font_name")),
    Field("cucaracha_font_size", "float", "cucaracha", "Taille (pt)", default=8.0,
          cfg=("cucaracha_box", "text_font_size")),
    Field("cucaracha_font_size_mode", "choice", "cucaracha", "Mode de taille", default="fixed",
          choices=("fixed", "auto"), cfg=("cucaracha_box", "text_font_size_mode")),
    Field("cucaracha_font_size_min", "float", "cucaracha", "Taille minimale (pt)", default=5.0,
          visible_if=_CUCA_AUTO, cfg=("cucaracha_box", "text_font_size_min")),
    Field("cucaracha_font_size_max", "float", "cucaracha", "Taille maximale (pt)", default=20.0,
          visible_if=_CUCA_AUTO, cfg=("cucaracha_box", "text_font_size_max")),
    # ---- sorties ----
    Field("split_pdf", "bool", "sorties", "Un PDF par page", default=False),
    Field("out_pdf", "savefile", "sorties", "Fichier PDF", default="", required=True, cfg=("output_pdf",)),
    Field("out_html", "savefile", "sorties", "Fichier HTML", default=""),
    Field("out_agenda_html", "savefile", "sorties", "Fichier HTML de l'agenda", default=""),
    Field("out_svg_dir", "dir", "sorties", "Dossier des SVG", default="", cfg=("output_svg_dir",)),
    Field("stories_output_dir", "dir", "sorties", "Dossier des Stories", default="",
          cfg=("stories_output_dir",)),
    # ---- expert ----
    Field("debug_mode", "bool", "expert", "Mode debug (fichiers intermédiaires)", default=False,
          level="expert", cfg=("debug_mode",)),
    Field("ours_background_png", "file", "expert", "Ours : image de fond", default="", level="expert",
          cfg=("section_1", "ours_background_png")),
    Field("ours_layout", "str", "expert", "Ours : disposition", default="svg", level="expert",
          cfg=("ours_layout",)),
    Field("ours_svg_file", "file", "expert", "Ours : fichier SVG", default="", level="expert",
          cfg=("ours_svg_file",)),
    Field("logos_dir", "dir", "expert", "Logos : dossier", default="", level="expert", cfg=("logos_dir",)),
    Field("logos_layout", "choice", "expert", "Logos : disposition", default="svg", level="expert",
          choices=("svg", "colonnes"), cfg=("logos_layout",)),
    Field("logos_padding_mm", "float", "expert", "Logos : espacement (mm)", default=1.0, level="expert",
          cfg=("logos_padding_mm",)),
    Field("logos_svg_file", "file", "expert", "Logos : fichier SVG", default="", level="expert",
          cfg=("logos_svg_file",)),
    Field("logos_print_svg_file", "file", "expert", "Logos : SVG d'impression", default="", level="expert",
          cfg=("logos_print_svg_file",)),
    Field("inline_images_enabled", "bool", "expert", "Images dans le corps", default=False, level="expert",
          cfg=("inline_images_enabled",)),
    Field("inline_images_dir", "dir", "expert", "Images : dossier", default="", level="expert",
          cfg=("inline_images_dir",)),
    Field("inline_images_scale", "float", "expert", "Images : échelle", default=0.85, level="expert",
          cfg=("inline_images_scale",)),
    Field("inline_images_margin", "float", "expert", "Images : marge (pt)", default=1.0, level="expert",
          cfg=("inline_images_margin",)),
    Field("inline_images_auto_scale", "bool", "expert", "Images : échelle automatique", default=False,
          level="expert", cfg=("inline_images_auto_scale",)),
    Field("date_grouping_enabled", "bool", "expert", "Expérimental : regrouper les dates", default=False,
          level="expert", cfg=("date_grouping_enabled",)),
    Field("festival_in_date_header", "bool", "expert", "Expérimental : festival dans l'en-tête de date",
          default=False, level="expert", cfg=("festival_in_date_header",)),
]

FIELDS_BY_KEY: dict[str, Field] = {f.key: f for f in FIELDS}

# Nom dans _load_cfg_defaults() quand il diffère de la clé du schéma.
_CFG_ALIASES = {"cover_image": "cover", "generate_stories": "stories_enabled",
                "cucaracha_font_size": "cucaracha_text_font_size", "date_spacing": "date_spacing"}


def build_defaults(cfg_defaults: dict | None = None) -> dict:
    """Valeur par défaut de chaque réglage, surchargée par config.yml (via _load_cfg_defaults)."""
    cfg_defaults = cfg_defaults or {}
    out = {f.key: f.default for f in FIELDS}
    for f in FIELDS:
        src = _CFG_ALIASES.get(f.key, f.key)
        if src in cfg_defaults and cfg_defaults[src] is not None:
            val = cfg_defaults[src]
            if f.type == "float":
                try:
                    val = float(val)
                except (TypeError, ValueError):
                    continue
            out[f.key] = val
    if "skip_cover" in cfg_defaults:
        out["generate_cover"] = not cfg_defaults["skip_cover"]
    if out.get("input_file_2") is None:
        out["input_file_2"] = ""
    return out


def schema_for_js() -> list[dict]:
    return [asdict(f) for f in FIELDS]
```

- [ ] **Step 4: Lancer les tests**

Run: `python -m pytest leTruc/tests/test_schema.py -q`
Expected: PASS. Si `test_tous_les_parametres_obligatoires_sont_couverts` signale un paramètre manquant, ajouter le `Field` correspondant ; si `test_chaque_cle…` signale une clé inconnue, la corriger.

- [ ] **Step 5: Commit**

```bash
git add leTruc/web/schema.py leTruc/tests/test_schema.py
git commit -m "feat(letruc-web): schéma unique des réglages (clé = paramètre de run_pipeline)

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 3: `service.py` — validation, chemins dérivés, lancement du pipeline

**Files:**
- Create: `leTruc/web/service.py`
- Test: `leTruc/tests/test_service.py`

**Interfaces:**
- Consumes: `schema.FIELDS`, `schema.FIELDS_BY_KEY`, `schema.build_defaults`, `leTruc._helpers._default_paths_from_input`, `leTruc._helpers.run_pipeline`.
- Produces:
  - `derive_paths(input_file: str) -> dict` — `{"out_pdf","out_html","out_agenda_html","out_svg_dir","stories_output_dir"}`.
  - `build_pipeline_kwargs(payload: dict) -> tuple[dict, dict[str, str]]` — `(kwargs, errors)` ; `errors` = `{clé: message}` (vide si OK) ; `kwargs` est directement passable à `run_pipeline` (sans `status_queue` ni `stop_event`) ; ajoute `abbreviations_enabled` (dict) si présent dans le payload. Les chemins de sortie vides sont dérivés du fichier d'entrée.
  - `list_outputs(kwargs: dict) -> list[dict]` — `[{"label": str, "path": str, "kind": "file"|"dir"}]` pour les sorties qui existent.
  - `RunManager(runner=None)` : `start(kwargs, on_event) -> None`, `stop() -> None`, propriété `running: bool`. `on_event(dict)` reçoit `{"type":"start","total":int}`, `{"type":"status","text":str,"step":int}` ou `{"type":"final","ok":bool,"message":str}`.

- [ ] **Step 1: Écrire les tests (qui échouent)**

```python
# leTruc/tests/test_service.py
import threading

from leTruc.web import schema, service


def _payload(tmp_path, **over):
    f = tmp_path / "mois.xlsx"
    f.write_text("x")
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "Mon agenda"})
    p.update(over)
    return p


def test_derive_paths(tmp_path):
    d = service.derive_paths(str(tmp_path / "mois.xlsx"))
    assert d["out_pdf"] == str(tmp_path / "mois.pdf")
    assert d["out_svg_dir"] == str(tmp_path / "svgs")
    assert d["stories_output_dir"] == str(tmp_path / "stories")


def test_payload_valide(tmp_path):
    kwargs, errors = service.build_pipeline_kwargs(_payload(tmp_path))
    assert errors == {}
    assert kwargs["out_pdf"] == str(tmp_path / "mois.pdf")
    assert isinstance(kwargs["page_margin_mm"], float)
    assert isinstance(kwargs["stories_font_size"], int)
    assert "status_queue" not in kwargs and "stop_event" not in kwargs


def test_virgule_decimale(tmp_path):
    kwargs, errors = service.build_pipeline_kwargs(_payload(tmp_path, page_margin_mm="1,5"))
    assert errors == {}
    assert kwargs["page_margin_mm"] == 1.5


def test_nombre_invalide_signale_le_champ(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, date_spacing="abc"))
    assert "date_spacing" in errors


def test_champs_obligatoires(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, poster_title="  ", input_file=""))
    assert "poster_title" in errors and "input_file" in errors


def test_fichier_inexistant(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, input_file=str(tmp_path / "absent.xlsx")))
    assert "input_file" in errors


def test_mode_ete_exige_le_second_fichier(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, summer_mode=True, input_file_2=""))
    assert "input_file_2" in errors


def test_chemin_de_sortie_personnalise_conserve(tmp_path):
    kwargs, _ = service.build_pipeline_kwargs(_payload(tmp_path, out_pdf=str(tmp_path / "x" / "mon.pdf")))
    assert kwargs["out_pdf"] == str(tmp_path / "x" / "mon.pdf")


def test_abbreviations_transmises(tmp_path):
    kwargs, _ = service.build_pipeline_kwargs(_payload(tmp_path, abbreviations_enabled={"saint": True}))
    assert kwargs["abbreviations_enabled"] == {"saint": True}


def test_cles_inconnues_ignorees(tmp_path):
    kwargs, _ = service.build_pipeline_kwargs(_payload(tmp_path, wordpress={"publish": True}, n_importe_quoi=1))
    assert "n_importe_quoi" not in kwargs and "wordpress" not in kwargs


def test_list_outputs(tmp_path):
    pdf = tmp_path / "a.pdf"
    pdf.write_text("x")
    out = service.list_outputs({"out_pdf": str(pdf), "generate_svg": True,
                                "out_svg_dir": str(tmp_path / "absent")})
    assert out == [{"label": "PDF", "path": str(pdf), "kind": "file"}]


def test_run_manager_relaie_les_messages():
    def runner(q, stop_event=None, **kw):
        q.put(("start", 3))
        q.put(("status", "Étape 1", 1, None))
        q.put(("final", True, "Terminé"))

    events, done = [], threading.Event()

    def on_event(ev):
        events.append(ev)
        if ev["type"] == "final":
            done.set()

    mgr = service.RunManager(runner=runner)
    mgr.start({"a": 1}, on_event)
    assert done.wait(5)
    assert [e["type"] for e in events] == ["start", "status", "final"]
    assert events[1] == {"type": "status", "text": "Étape 1", "step": 1}
    assert events[2] == {"type": "final", "ok": True, "message": "Terminé"}


def test_run_manager_exception_du_runner():
    def runner(q, stop_event=None, **kw):
        raise RuntimeError("boum")

    events, done = [], threading.Event()
    mgr = service.RunManager(runner=runner)
    mgr.start({}, lambda ev: (events.append(ev), ev["type"] == "final" and done.set()))
    assert done.wait(5)
    assert events[-1]["ok"] is False and "boum" in events[-1]["message"]


def test_run_manager_stop_leve_l_evenement():
    seen = {}

    def runner(q, stop_event=None, **kw):
        stop_event.wait(5)
        seen["stopped"] = stop_event.is_set()
        q.put(("final", False, "Traitement interrompu"))

    done = threading.Event()
    mgr = service.RunManager(runner=runner)
    mgr.start({}, lambda ev: ev["type"] == "final" and done.set())
    mgr.stop()
    assert done.wait(5) and seen["stopped"]
    assert mgr.running is False
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest leTruc/tests/test_service.py -q`
Expected: FAIL (module absent).

- [ ] **Step 3: Implémenter `service.py`**

```python
# leTruc/web/service.py
"""Logique de l'interface web : validation du payload, chemins, lancement du pipeline (sans UI)."""
import logging
import os
import queue
import threading
import traceback

from . import schema

log = logging.getLogger(__name__)

_OUT_KEYS = ("out_pdf", "out_html", "out_agenda_html", "out_svg_dir", "stories_output_dir")


def derive_paths(input_file: str) -> dict:
    from leTruc._helpers import _default_paths_from_input
    p = _default_paths_from_input(input_file)
    return {"out_pdf": p["pdf"], "out_html": p["html"], "out_agenda_html": p["agenda_html"],
            "out_svg_dir": p["svg_output_dir"], "stories_output_dir": p["stories_output"]}


def _coerce(field: schema.Field, value):
    """Convertit une valeur du payload ; lève ValueError (message lisible) si impossible."""
    t = field.type
    if t == "bool":
        if isinstance(value, str):
            return value.strip().lower() in ("1", "true", "oui", "on")
        return bool(value)
    if t == "int":
        try:
            return int(str(value).strip().replace(",", "."). split(".")[0])
        except ValueError:
            raise ValueError("Nombre entier attendu.")
    if t == "float":
        try:
            return float(str(value).strip().replace(",", "."))
        except ValueError:
            raise ValueError("Nombre attendu (ex. 1,5).")
    if value is None:
        return ""
    return str(value).strip()


def build_pipeline_kwargs(payload: dict) -> tuple[dict, dict[str, str]]:
    """Valide et convertit le payload de la page en arguments de run_pipeline."""
    defaults = schema.build_defaults({})
    kwargs: dict = {}
    errors: dict[str, str] = {}
    for f in schema.FIELDS:
        raw = payload.get(f.key, defaults[f.key])
        if raw is None or (isinstance(raw, str) and raw.strip() == "" and f.type in ("int", "float")):
            raw = defaults[f.key]
        try:
            kwargs[f.key] = _coerce(f, raw)
        except ValueError as e:
            errors[f.key] = str(e)
    if errors and not kwargs.get("input_file"):
        kwargs.setdefault("input_file", "")

    # chemins de sortie dérivés du fichier d'entrée quand ils sont vides
    inp = kwargs.get("input_file", "")
    if inp:
        derived = derive_paths(inp)
        for k in _OUT_KEYS:
            if not kwargs.get(k):
                kwargs[k] = derived[k]

    # champs obligatoires
    for f in schema.FIELDS:
        if f.required and not kwargs.get(f.key) and f.key not in errors:
            errors[f.key] = "Ce champ est obligatoire."
    if inp and not os.path.isfile(inp) and "input_file" not in errors:
        errors["input_file"] = "Fichier introuvable."
    if kwargs.get("summer_mode"):
        f2 = kwargs.get("input_file_2", "")
        if not f2:
            errors["input_file_2"] = "Le mode Bidul d'été demande un second fichier."
        elif not os.path.isfile(f2):
            errors["input_file_2"] = "Fichier introuvable."
    if kwargs.get("generate_cover") and kwargs.get("cover_image") and not os.path.isfile(kwargs["cover_image"]):
        errors["cover_image"] = "Image de couverture introuvable."

    # date_font_name : la page envoie déjà "(Identique au corps)" ; run_pipeline l'attend tel quel
    if isinstance(payload.get("abbreviations_enabled"), dict):
        kwargs["abbreviations_enabled"] = {str(k): bool(v) for k, v in payload["abbreviations_enabled"].items()}
    return kwargs, errors


def list_outputs(kwargs: dict) -> list[dict]:
    """Sorties réellement présentes sur le disque après une création."""
    candidates = [("PDF", "out_pdf", "file", None), ("SVG", "out_svg_dir", "dir", "generate_svg"),
                  ("Stories", "stories_output_dir", "dir", "generate_stories"),
                  ("HTML", "out_html", "file", "generate_html")]
    out = []
    for label, key, kind, flag in candidates:
        path = kwargs.get(key)
        if flag and not kwargs.get(flag):
            continue
        if path and (os.path.isfile(path) if kind == "file" else os.path.isdir(path)):
            out.append({"label": label, "path": path, "kind": kind})
    return out


class RunManager:
    """Exécute run_pipeline dans un thread et relaie sa file de messages."""

    def __init__(self, runner=None):
        self._runner = runner
        self._stop = threading.Event()
        self._threads: list[threading.Thread] = []
        self._running = False

    @property
    def running(self) -> bool:
        return self._running

    def stop(self) -> None:
        self._stop.set()

    def start(self, kwargs: dict, on_event) -> None:
        if self._running:
            raise RuntimeError("Une création est déjà en cours.")
        if self._runner is None:
            from leTruc._helpers import run_pipeline
            self._runner = run_pipeline
        self._stop.clear()
        self._running = True
        q: queue.Queue = queue.Queue()

        def work():
            try:
                self._runner(q, stop_event=self._stop, **kwargs)
            except Exception:
                log.exception("Échec du pipeline")
                q.put(("final", False, "Erreur inattendue :\n" + traceback.format_exc()))

        def relay():
            while True:
                msg = q.get()
                kind = msg[0]
                try:
                    if kind == "start":
                        on_event({"type": "start", "total": msg[1]})
                    elif kind == "status":
                        on_event({"type": "status", "text": msg[1], "step": msg[2]})
                    elif kind == "final":
                        self._running = False
                        on_event({"type": "final", "ok": bool(msg[1]), "message": msg[2]})
                        return
                except Exception:
                    log.exception("Erreur d'envoi d'un événement à la page")
                    if kind == "final":
                        return

        for target in (work, relay):
            t = threading.Thread(target=target, daemon=True)
            t.start()
            self._threads.append(t)
```

Note : corriger l'espace parasite dans `_coerce` (`.replace(",", "."). split` → `.replace(",", ".").split`) avant de lancer les tests.

- [ ] **Step 4: Lancer les tests**

Run: `python -m pytest leTruc/tests/test_service.py leTruc/tests/test_schema.py -q`
Expected: PASS.

- [ ] **Step 5: Commit**

```bash
git add leTruc/web/service.py leTruc/tests/test_service.py
git commit -m "feat(letruc-web): service de validation et d'exécution du pipeline

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 4: `configio.py` — import/export compatible avec les anciens `config.json`

**Files:**
- Create: `leTruc/web/configio.py`
- Test: `leTruc/tests/test_configio.py`

**Interfaces:**
- Consumes: `schema.FIELDS` (chemin `cfg` de chaque champ).
- Produces:
  - `export_config(payload: dict, dest_path: str) -> None` — écrit un JSON au format historique (`asdict(Config)` + extras `_…`). Ne contient jamais d'identifiants WordPress ; le dict `payload["wordpress"]` (options UI, sans secret) est écrit sous `_wordpress`.
  - `import_config(path: str) -> dict` — renvoie un payload **partiel** (uniquement les clés trouvées), clés = clés du schéma, plus `abbreviations_enabled` (dict) et `wordpress` (dict) si présents. Chemins relatifs résolus par rapport au dossier du fichier de config (puis à la racine des ressources).

- [ ] **Step 1: Écrire les tests (qui échouent)**

```python
# leTruc/tests/test_configio.py
import json
from dataclasses import asdict

from leTruc.web import configio, schema


def _payload(**over):
    p = schema.build_defaults({})
    p.update({"input_file": "C:/x/mois.xlsx", "poster_title": "Titre", "page_margin_mm": 2.5,
              "date_separator_type": "box", "date_box_back_color": "#112233", "date_spacing": 6.0,
              "date_font_name": "Georgia", "generate_cover": False, "stories_font_size": 33,
              "cucaracha_type": "text", "cucaracha_value": "Salut\nles amis",
              "print_pdf": True, "split_pdf": True,
              "abbreviations_enabled": {"saint": True, "sainte": False},
              "wordpress": {"publish": True, "page_url": "https://x.fr/wp-admin/post.php?post=1&action=edit"}})
    p.update(over)
    return p


def test_aller_retour(tmp_path):
    dest = tmp_path / "c.json"
    p = _payload()
    configio.export_config(p, str(dest))
    back = configio.import_config(str(dest))
    for k in ("input_file", "poster_title", "page_margin_mm", "date_separator_type", "date_box_back_color",
              "date_spacing", "date_font_name", "generate_cover", "stories_font_size", "cucaracha_type",
              "cucaracha_value", "print_pdf", "split_pdf", "abbreviations_enabled", "wordpress"):
        assert back[k] == p[k], k


def test_separateur_aucun_et_ligne(tmp_path):
    for sep in ("ligne", "aucun"):
        dest = tmp_path / f"{sep}.json"
        configio.export_config(_payload(date_separator_type=sep), str(dest))
        assert configio.import_config(str(dest))["date_separator_type"] == sep


def test_police_identique_au_corps(tmp_path):
    dest = tmp_path / "c.json"
    configio.export_config(_payload(date_font_name="(Identique au corps)"), str(dest))
    assert configio.import_config(str(dest))["date_font_name"] == "(Identique au corps)"


def test_pas_de_secret_wordpress(tmp_path):
    dest = tmp_path / "c.json"
    configio.export_config(_payload(wordpress={"publish": True, "user": "bob", "password": "S3CRET",
                                               "app_password": "S3CRET"}), str(dest))
    text = dest.read_text(encoding="utf-8")
    assert "S3CRET" not in text and "bob" not in text
    assert "publish" in json.loads(text)["_wordpress"]


def test_import_ancien_config_json(tmp_path):
    """Un config.json historique (asdict(Config) + extras) est lu correctement."""
    from leTruc._helpers import _project_defaults
    from misenpageur.misenpageur.config import Config
    cfg = Config.from_yaml(_project_defaults()["config"])
    data = asdict(cfg)
    data["font_name"] = "Georgia"
    data["poster"]["title"] = "Ancien titre"
    data["pdf_layout"]["page_margin_mm"] = 3.0
    data["skip_cover"] = True
    data["_input_file"] = "D:/mois/ancien.xlsx"
    data["_abbreviations_enabled"] = {"saint": True}
    data["_split_pdf"] = True
    data["_wordpress"] = {"publish": False}
    f = tmp_path / "old.json"
    f.write_text(json.dumps(data, default=str), encoding="utf-8")
    got = configio.import_config(str(f))
    assert got["body_font_name"] == "Georgia"
    assert got["poster_title"] == "Ancien titre"
    assert got["page_margin_mm"] == 3.0
    assert got["generate_cover"] is False
    assert got["input_file"] == "D:/mois/ancien.xlsx"
    assert got["abbreviations_enabled"] == {"saint": True}
    assert got["split_pdf"] is True
    assert got["wordpress"] == {"publish": False}


def test_chemin_relatif_resolu_depuis_le_dossier_du_config(tmp_path):
    (tmp_path / "couv.png").write_text("x")
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"cover_image": "couv.png"}), encoding="utf-8")
    assert configio.import_config(str(f))["cover_image"] == str(tmp_path / "couv.png")


def test_cles_absentes_ne_sont_pas_renvoyees(tmp_path):
    f = tmp_path / "c.json"
    f.write_text(json.dumps({"auteur_couv": "Zoé"}), encoding="utf-8")
    assert configio.import_config(str(f)) == {"auteur_couv": "Zoé"}


def test_import_yaml(tmp_path):
    f = tmp_path / "c.yml"
    f.write_text("auteur_couv: Zoé\nposter:\n  title: Hello\n", encoding="utf-8")
    got = configio.import_config(str(f))
    assert got == {"auteur_couv": "Zoé", "poster_title": "Hello"}
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest leTruc/tests/test_configio.py -q`
Expected: FAIL (module absent).

- [ ] **Step 3: Implémenter `configio.py`**

```python
# leTruc/web/configio.py
"""Export / import de la configuration sur des dictionnaires (format historique de config.json)."""
import json
import logging
import os
from dataclasses import asdict
from pathlib import Path

from . import schema

log = logging.getLogger(__name__)

SAME_AS_BODY = "(Identique au corps)"

# extras historiques "_xxx" → clé du schéma (écrits à l'export, prioritaires à l'import)
_EXTRAS = {
    "_input_file": "input_file", "_input_file_2": "input_file_2",
    "_split_pdf": "split_pdf", "_print_pdf": "print_pdf", "_generate_html": "generate_html",
    "_inline_images_enabled": "inline_images_enabled", "_inline_images_dir": "inline_images_dir",
    "_inline_images_scale": "inline_images_scale", "_inline_images_margin": "inline_images_margin",
    "_inline_images_auto_scale": "inline_images_auto_scale",
    "_date_grouping_enabled": "date_grouping_enabled", "_festival_in_date_header": "festival_in_date_header",
    "_summer_mode": "summer_mode", "_summer_separator_style": "summer_separator_style",
}
_PATH_TYPES = ("file", "savefile", "dir")


def _get(d: dict, path: tuple[str, ...]):
    for p in path:
        if not isinstance(d, dict) or p not in d:
            return None, False
        d = d[p]
    return d, True


def _set(d: dict, path: tuple[str, ...], value) -> None:
    for p in path[:-1]:
        d = d.setdefault(p, {})
    d[path[-1]] = value


def _abs(p: str, config_dir: str) -> str:
    if not p or os.path.isabs(p):
        return p
    cand = os.path.join(config_dir, p)
    if os.path.exists(cand):
        return cand
    try:
        from leTruc._helpers import get_resource_path
        return os.path.join(get_resource_path("."), p)
    except Exception:
        return cand


def export_config(payload: dict, dest_path: str) -> None:
    from leTruc._helpers import _project_defaults
    from misenpageur.misenpageur.config import Config

    data = asdict(Config.from_yaml(_project_defaults()["config"]))
    for f in schema.FIELDS:
        if f.cfg and f.key in payload:
            _set(data, f.cfg, payload[f.key])
    # champs à traitement particulier
    sep = payload.get("date_separator_type", "ligne")
    data.setdefault("date_line", {})["enabled"] = sep == "ligne"
    data.setdefault("date_box", {})["enabled"] = sep == "box"
    spacing = payload.get("date_spacing")
    if spacing is not None:
        data["date_spaceBefore"] = data["date_spaceAfter"] = float(spacing)
    dfn = payload.get("date_font_name", SAME_AS_BODY)
    data["date_font_name"] = None if dfn == SAME_AS_BODY else dfn
    data["skip_cover"] = not payload.get("generate_cover", True)
    data["input_file"] = payload.get("input_file", "")
    data["input_file_2"] = payload.get("input_file_2") or None
    # extras historiques
    for extra, key in _EXTRAS.items():
        if key in payload:
            data[extra] = payload[key]
    data["_abbreviations_enabled"] = dict(payload.get("abbreviations_enabled") or {})
    wp = payload.get("wordpress")
    if isinstance(wp, dict):
        data["_wordpress"] = _wordpress_safe(wp)

    Path(dest_path).parent.mkdir(parents=True, exist_ok=True)
    with open(dest_path, "w", encoding="utf-8") as fh:
        json.dump(data, fh, indent=2, ensure_ascii=False, default=str)


_WP_SAFE_KEYS = ("publish", "page_url", "status", "article", "number", "article_url",
                 "anciens", "anciens_url", "anciens_status")


def _wordpress_safe(wp: dict) -> dict:
    """Options WordPress sans identifiant ni mot de passe."""
    return {k: wp[k] for k in _WP_SAFE_KEYS if k in wp}


def import_config(path: str) -> dict:
    with open(path, "r", encoding="utf-8") as fh:
        if path.lower().endswith(".json"):
            raw = json.load(fh)
        else:
            import yaml
            raw = yaml.safe_load(fh) or {}
    config_dir = os.path.dirname(os.path.abspath(path))
    out: dict = {}

    for f in schema.FIELDS:
        if not f.cfg:
            continue
        val, found = _get(raw, f.cfg)
        if found and val is not None:
            out[f.key] = _abs(val, config_dir) if (f.type in _PATH_TYPES and isinstance(val, str)) else val

    # traitements particuliers
    line, has_line = _get(raw, ("date_line", "enabled"))
    box, has_box = _get(raw, ("date_box", "enabled"))
    if has_line or has_box:
        out["date_separator_type"] = "ligne" if line else ("box" if box else "aucun")
    if "date_spaceBefore" in raw:
        out["date_spacing"] = raw["date_spaceBefore"]
    if "date_font_name" in raw:
        out["date_font_name"] = raw["date_font_name"] or SAME_AS_BODY
    if "skip_cover" in raw:
        out["generate_cover"] = not raw["skip_cover"]
    if raw.get("input_file"):
        out["input_file"] = _abs(raw["input_file"], config_dir)
    if raw.get("input_file_2"):
        out["input_file_2"] = _abs(raw["input_file_2"], config_dir)
    for extra, key in _EXTRAS.items():
        if extra in raw and raw[extra] is not None:
            v = raw[extra]
            f = schema.FIELDS_BY_KEY.get(key)
            out[key] = _abs(v, config_dir) if (f and f.type in _PATH_TYPES and isinstance(v, str)) else v
    if isinstance(raw.get("_abbreviations_enabled"), dict):
        out["abbreviations_enabled"] = raw["_abbreviations_enabled"]
    if isinstance(raw.get("_wordpress"), dict):
        out["wordpress"] = _wordpress_safe(raw["_wordpress"])
    return out
```

Note sur les tests : `test_cles_absentes_ne_sont_pas_renvoyees` exige que `import_config` ne renvoie que les clés présentes ; ne rien ajouter par défaut. `test_aller_retour` pour `wordpress` : la valeur de test contient `page_url` et `publish`, toutes deux dans `_WP_SAFE_KEYS`.

- [ ] **Step 4: Lancer les tests**

Run: `python -m pytest leTruc/tests/test_configio.py -q`
Expected: PASS. Si `Config` n'a pas un champ utilisé (`date_spaceBefore`, `input_file_2`, …), c'est que `asdict` ne le contient pas : l'export l'ajoute quand même au dict ; l'import ne dépend pas de `Config`.

- [ ] **Step 5: Commit**

```bash
git add leTruc/web/configio.py leTruc/tests/test_configio.py
git commit -m "feat(letruc-web): import/export de config compatible avec les anciens config.json

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 5: Fenêtre pywebview, `Api` et écran ① « Votre fichier »

**Files:**
- Create: `leTruc/web/settings.py`, `leTruc/web/app.py`, `leTruc/web/index.html`
- Test: `leTruc/tests/test_api.py`

**Interfaces:**
- Consumes: `schema`, `service`, `inputcheck.check_input_file`, `errors.explain_error`, `_helpers._load_cfg_defaults`.
- Produces:
  - `settings.load_theme() -> str` (`"dark"`|`"light"`), `settings.save_theme(theme: str) -> None` (fichier `%APPDATA%/leTruc/settings.json`, répertoire surchargeable par la variable d'environnement `LETRUC_SETTINGS_DIR` pour les tests).
  - `Api` (méthodes appelées depuis le JS) : `get_state() -> dict` (`{"version", "schema", "groups", "defaults", "theme", "fonts", "abbreviations"}`), `set_theme(theme)`, `check_input(path) -> {"ok","message","event_count"}`, `derive_paths(input_file) -> dict`, `choose_file(kind: str) -> str | None`, `choose_dir() -> str | None`, `choose_save(default_name: str) -> str | None`, `open_path(path) -> None`.
  - `main() -> int` ouvre la fenêtre (`webview.create_window("Le Truc", index.html, js_api=Api(), width=1000, height=820)`) et branche le glisser-déposer sur `#drop` et `#drop2` : appelle `window.onFilesDropped(zoneId, paths)`.
  - Côté JS : objet global `S = {schema, defaults, values}` ; fonction `bind(root)` qui lie tout élément portant `data-key` à `S.values[key]` (checkbox → booléen, autres → chaîne) ; `api()` = `window.pywebview.api`.

- [ ] **Step 1: Écrire les tests de l'`Api` (qui échouent)**

```python
# leTruc/tests/test_api.py
from leTruc.web import settings
from leTruc.web.app import Api


def test_theme_par_defaut_et_persistance(tmp_path, monkeypatch):
    monkeypatch.setenv("LETRUC_SETTINGS_DIR", str(tmp_path))
    assert settings.load_theme() == "dark"
    settings.save_theme("light")
    assert settings.load_theme() == "light"
    settings.save_theme("bizarre")  # valeur invalide ignorée
    assert settings.load_theme() == "light"


def test_get_state(tmp_path, monkeypatch):
    monkeypatch.setenv("LETRUC_SETTINGS_DIR", str(tmp_path))
    st = Api().get_state()
    assert {"version", "schema", "groups", "defaults", "theme", "fonts", "abbreviations"} <= set(st)
    assert st["theme"] == "dark"
    assert st["defaults"]["generate_svg"] is True
    assert isinstance(st["fonts"], list) and st["fonts"]


def test_check_input_fichier_absent(tmp_path):
    r = Api().check_input(str(tmp_path / "nope.xlsx"))
    assert r["ok"] is False and r["message"]


def test_derive_paths(tmp_path):
    r = Api().derive_paths(str(tmp_path / "m.xlsx"))
    assert r["out_pdf"].endswith("m.pdf")
```

- [ ] **Step 2: Vérifier l'échec**

Run: `python -m pytest leTruc/tests/test_api.py -q`
Expected: FAIL (modules absents).

- [ ] **Step 3: Implémenter `settings.py`**

```python
# leTruc/web/settings.py
"""Seul réglage mémorisé entre deux lancements : le thème clair/sombre."""
import json
import os
from pathlib import Path

_THEMES = ("dark", "light")


def _dir() -> Path:
    env = os.environ.get("LETRUC_SETTINGS_DIR")
    if env:
        return Path(env)
    return Path(os.environ.get("APPDATA", str(Path.home()))) / "leTruc"


def load_theme() -> str:
    try:
        t = json.loads((_dir() / "settings.json").read_text(encoding="utf-8")).get("theme")
        return t if t in _THEMES else "dark"
    except (OSError, ValueError):
        return "dark"


def save_theme(theme: str) -> None:
    if theme not in _THEMES:
        return
    d = _dir()
    d.mkdir(parents=True, exist_ok=True)
    (d / "settings.json").write_text(json.dumps({"theme": theme}), encoding="utf-8")
```

- [ ] **Step 4: Implémenter `app.py`**

La version vient de `leTruc.__init__` si elle expose `__version__`, sinon `"1.10.0"` (vérifier avec `grep -n "version" leTruc/__init__.py bidul.spec`).

```python
# leTruc/web/app.py
"""Fenêtre pywebview de Le Truc : classe Api (appelée depuis le JS) et point d'entrée main()."""
import json
import logging
import os
import subprocess
import sys
from pathlib import Path

from . import schema, service, settings
from .errors import explain_error
from .inputcheck import check_input_file

log = logging.getLogger(__name__)
_WEB = Path(__file__).parent / "index.html"
_INPUT_EXTS = {".xlsx", ".xls", ".csv"}
_VERSION = "1.10.0"


def _window():
    import webview
    return webview.windows[0]


def _js(call: str, *args) -> None:
    """Appelle une fonction globale de la page (sûr depuis n'importe quel thread)."""
    try:
        _window().evaluate_js(f"window.{call}(" + ", ".join(json.dumps(a) for a in args) + ")")
    except Exception:
        log.exception("evaluate_js(%s) a échoué", call)


class Api:
    """Méthodes appelées depuis le JS (window.pywebview.api.*)."""

    def __init__(self):
        self._run = service.RunManager()
        self._last_kwargs: dict = {}

    # ---- état initial ----
    def get_state(self) -> dict:
        try:
            from leTruc._helpers import _load_cfg_defaults
            cfg_defaults = _load_cfg_defaults()
        except Exception:
            log.exception("Défauts de config.yml illisibles")
            cfg_defaults = {}
        try:
            from misenpageur.misenpageur.font_discovery import get_available_font_names
            fonts = list(get_available_font_names())
        except Exception:
            fonts = []
        if not fonts:
            fonts = ["Arial", "Arial Narrow", "Courier New", "Helvetica", "Times New Roman"]
        try:
            from misenpageur.misenpageur.abbreviations import get_default_abbreviations
            abbreviations = {k: {"description": v.get("description", k), "enabled": bool(v.get("enabled", False))}
                             for k, v in get_default_abbreviations().items() if isinstance(v, dict)}
        except Exception:
            abbreviations = {}
        return {"version": _VERSION, "schema": schema.schema_for_js(), "groups": schema.GROUPS,
                "defaults": schema.build_defaults(cfg_defaults), "theme": settings.load_theme(),
                "fonts": fonts, "abbreviations": abbreviations}

    def set_theme(self, theme: str) -> None:
        settings.save_theme(theme)

    # ---- fichier d'entrée ----
    def check_input(self, path: str) -> dict:
        r = check_input_file(path)
        return {"ok": r.ok, "message": r.message, "event_count": r.event_count}

    def derive_paths(self, input_file: str) -> dict:
        return service.derive_paths(input_file)

    # ---- dialogues natifs ----
    def choose_file(self, kind: str = "any") -> str | None:
        import webview
        types = {"input": ("Tableaux (*.xlsx;*.xls;*.csv)",), "image": ("Images (*.png;*.jpg;*.jpeg)",),
                 "svg": ("SVG (*.svg)",), "any": ("Tous les fichiers (*.*)",)}[kind if kind in
                                                                               ("input", "image", "svg") else "any"]
        res = _window().create_file_dialog(webview.OPEN_DIALOG, file_types=types)
        return res[0] if res else None

    def choose_dir(self) -> str | None:
        import webview
        res = _window().create_file_dialog(webview.FOLDER_DIALOG)
        return res[0] if res else None

    def choose_save(self, default_name: str = "") -> str | None:
        import webview
        res = _window().create_file_dialog(webview.SAVE_DIALOG, save_filename=default_name)
        if not res:
            return None
        return res if isinstance(res, str) else res[0]

    def open_path(self, path: str) -> None:
        if not path or not os.path.exists(path):
            return
        if sys.platform.startswith("win"):
            os.startfile(path)  # noqa: S606 - chemin choisi par l'utilisateur / produit par le pipeline
        else:
            subprocess.Popen(["xdg-open", path])


def _dropped_paths(event: dict) -> list[str]:
    files = (event or {}).get("dataTransfer", {}).get("files", []) or []
    return [f["pywebviewFullPath"] for f in files
            if f.get("pywebviewFullPath") and Path(f["pywebviewFullPath"]).suffix.lower() in _INPUT_EXTS]


def main() -> int:
    try:
        import webview
    except ImportError:
        print("pywebview n'est pas installé : pip install pywebview", file=sys.stderr)
        return 1
    api = Api()
    window = webview.create_window("Le Truc", str(_WEB), js_api=api, width=1000, height=820)

    def _wire_drop(*_):
        from webview.dom import DOMEventHandler
        for zone in ("drop", "drop2"):
            el = window.dom.get_element("#" + zone)
            if el is None:
                continue

            def handler(event, zone=zone):
                paths = _dropped_paths(event)
                if paths:
                    _js("onFilesDropped", zone, paths)

            el.on("drop", DOMEventHandler(handler, prevent_default=True))

    window.events.loaded += _wire_drop
    webview.start()
    return 0


if __name__ == "__main__":
    sys.exit(main())
```

- [ ] **Step 5: Lancer les tests de l'Api**

Run: `python -m pytest leTruc/tests/test_api.py -q`
Expected: PASS.

- [ ] **Step 6: Écrire `index.html` (squelette + thème + bloc ①)**

Copier les variables CSS de `C:\Users\thiba\repos\tapageur\tapageur\gui\web\index.html` (`:root` et `[data-theme="dark"]`, règles `fieldset`, `legend`, `#drop`, `button`, `#header`) en tête de la feuille de style. Structure :

```html
<!DOCTYPE html>
<html lang="fr" data-theme="dark">
<head>
<meta charset="utf-8">
<title>Le Truc</title>
<style>
  /* ← coller ici :root, [data-theme="dark"], body, h1, fieldset, legend, #drop, button, #header de tapageur */
  main { max-width: 900px; margin: 0 auto; }
  .row { display: flex; gap: 8px; align-items: center; margin: 6px 0; flex-wrap: wrap; }
  .row label.grow { flex: 1; }
  input[type=text], input[type=number], select, textarea { background: var(--panel-bg); color: var(--text);
    border: 1px solid var(--border); border-radius: 4px; padding: 5px 8px; }
  input[type=text].wide, textarea { flex: 1; min-width: 200px; }
  .ok { color: #48bb78; } .err { color: var(--warning); }
  .hint { color: var(--muted); font-size: 12px; }
  .invalid { border-color: var(--warning) !important; }
  details.block > summary { cursor: pointer; font-weight: 600; color: var(--accent-dark); }
  .tag { font-weight: 400; color: var(--muted); font-size: 12px; margin-left: 8px; }
  .hidden { display: none !important; }
</style>
</head>
<body>
<main>
  <div id="header">
    <h1>Le Truc <span id="version" class="tag"></span> — Crée ton Bidul</h1>
    <div>
      <button id="btn-advanced">⚙ Réglages avancés</button>
      <button id="theme-toggle" title="Thème clair / sombre">☀</button>
    </div>
  </div>

  <fieldset id="step1">
    <legend>① Votre fichier</legend>
    <div id="drop">Glissez le tableau du mois ici (Excel ou CSV) — ou cliquez pour le choisir</div>
    <div id="input-status" class="hint"></div>
    <div class="row">
      <label><input type="checkbox" data-key="summer_mode"> 🌞 Mode Bidul d'été (fusionne 2 fichiers)</label>
    </div>
    <div id="summer-extra" class="hidden">
      <div id="drop2">Glissez le 2ᵉ fichier ici — ou cliquez pour le choisir</div>
      <div id="input2-status" class="hint"></div>
      <div class="row"><label>Séparation des mois :
        <select data-key="summer_separator_style">
          <option value="banner">Gros bandeau MOIS</option>
          <option value="inline">Mois ajouté à chaque date</option></select></label></div>
    </div>
  </fieldset>

  <!-- ② et ③ : Tâches 6 et 7 -->
  <div id="step2-anchor"></div>
  <div id="step3-anchor"></div>
</main>
<!-- panneau avancé : Tâche 8 -->
<script>
const S = { schema: [], defaults: {}, values: {}, fonts: [], abbreviations: {} };
const api = () => window.pywebview.api;

function bind(root) {
  root.querySelectorAll('[data-key]').forEach(el => {
    const k = el.dataset.key;
    const isBool = el.type === 'checkbox';
    if (k in S.values) { if (isBool) el.checked = !!S.values[k]; else el.value = S.values[k] ?? ''; }
    el.addEventListener(isBool || el.tagName === 'SELECT' ? 'change' : 'input', () => {
      S.values[k] = isBool ? el.checked : el.value;
      el.classList.remove('invalid');
      onValueChanged(k);
    });
  });
}
function setValue(k, v) {          // modifie une valeur et met à jour les éléments liés
  S.values[k] = v;
  document.querySelectorAll(`[data-key="${k}"]`).forEach(el => {
    if (el.type === 'checkbox') el.checked = !!v; else el.value = v ?? '';
  });
  onValueChanged(k);
}
let pathsAuto = true;               // les sorties suivent le fichier d'entrée tant que l'utilisateur n'y touche pas
function onValueChanged(k) {
  if (k === 'summer_mode') document.getElementById('summer-extra').classList.toggle('hidden', !S.values.summer_mode);
  if (typeof refreshVisibility === 'function') refreshVisibility();
}

async function setInput(zone, path) {
  const key = zone === 'drop2' ? 'input_file_2' : 'input_file';
  setValue(key, path);
  const st = document.getElementById(zone === 'drop2' ? 'input2-status' : 'input-status');
  st.textContent = 'Vérification…'; st.className = 'hint';
  const r = await api().check_input(path);
  const name = path.split(/[\\/]/).pop();
  st.textContent = r.ok ? `✔ ${name} — ${r.message}` : `✖ ${r.message}`;
  st.className = r.ok ? 'ok' : 'err';
  if (zone === 'drop' && r.ok && pathsAuto) {
    const d = await api().derive_paths(path);
    for (const [k, v] of Object.entries(d)) setValue(k, v);
  }
}
window.onFilesDropped = (zone, paths) => setInput(zone, paths[0]);

function wireDrop(zoneId) {
  const el = document.getElementById(zoneId);
  el.addEventListener('click', async () => { const p = await api().choose_file('input'); if (p) setInput(zoneId, p); });
  el.addEventListener('dragover', e => { e.preventDefault(); el.classList.add('over'); });
  el.addEventListener('dragleave', () => el.classList.remove('over'));
  el.addEventListener('drop', () => el.classList.remove('over'));
}

function setTheme(t) {
  document.documentElement.dataset.theme = t;
  document.getElementById('theme-toggle').textContent = t === 'dark' ? '☀' : '🌙';
}

window.addEventListener('pywebviewready', async () => {
  const st = await api().get_state();
  S.schema = st.schema; S.defaults = st.defaults; S.values = { ...st.defaults };
  S.fonts = st.fonts; S.abbreviations = st.abbreviations; S.groups = st.groups;
  document.getElementById('version').textContent = 'v' + st.version;
  setTheme(st.theme);
  document.getElementById('theme-toggle').onclick = () => {
    const t = document.documentElement.dataset.theme === 'dark' ? 'light' : 'dark';
    setTheme(t); api().set_theme(t);
  };
  wireDrop('drop'); wireDrop('drop2');
  bind(document);
  if (typeof initStep2 === 'function') initStep2();
  if (typeof initAdvanced === 'function') initAdvanced();
});
</script>
</body>
</html>
```

(Remplacer le commentaire « coller ici » par les vraies règles CSS de tapageur ; le reste est complet.)

- [ ] **Step 7: Vérification manuelle**

Run (PowerShell) : `python -m leTruc.web.app`
Vérifier : la fenêtre s'ouvre en thème sombre ; le bouton ☀ bascule et le thème est conservé après relance ; déposer un `.xlsx` valide de `biduleur/tapages/` affiche « ✔ … N événements détectés » ; déposer un fichier invalide affiche une erreur claire ; cocher « Mode Bidul d'été » révèle la 2ᵉ zone.

- [ ] **Step 8: Commit**

```bash
git add leTruc/web/settings.py leTruc/web/app.py leTruc/web/index.html leTruc/tests/test_api.py
git commit -m "feat(letruc-web): fenêtre pywebview, Api et bloc ① Votre fichier

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 6: Bloc ② « Options du mois » (couverture, Cucaracha, titre, fichiers à créer)

**Files:**
- Modify: `leTruc/web/index.html` (remplacer `<div id="step2-anchor">` ; ajouter `initStep2`)
- Modify: `leTruc/web/app.py` (méthode `get_image_preview`)
- Test: `leTruc/tests/test_api.py` (ajout)

**Interfaces:**
- Consumes: `S`, `bind`, `setValue`, `api()` (Task 5).
- Produces:
  - `Api.get_image_preview(path: str, max_px: int = 160) -> str` — data URL PNG (`""` si illisible).
  - JS : `initStep2()` ; `pickInto(key, kind)` (ouvre un dialogue et fait `setValue(key, chemin)`) ; champs liés par `data-key` : `cover_image`, `auteur_couv`, `auteur_couv_url`, `cucaracha_type`, `cucaracha_value`, `poster_title`, `font_size_mode`, `font_size_forced`, `print_pdf`, `generate_svg`, `generate_html`, `out_pdf`.

- [ ] **Step 1: Test de `get_image_preview` (échoue)**

```python
# à ajouter dans leTruc/tests/test_api.py
def test_get_image_preview(tmp_path):
    from PIL import Image
    p = tmp_path / "a.png"
    Image.new("RGB", (400, 300), "red").save(p)
    url = Api().get_image_preview(str(p), 100)
    assert url.startswith("data:image/png;base64,")
    assert Api().get_image_preview(str(tmp_path / "absent.png")) == ""
```

Run: `python -m pytest leTruc/tests/test_api.py::test_get_image_preview -q` → FAIL.

- [ ] **Step 2: Implémenter `get_image_preview` dans `Api`**

```python
    def get_image_preview(self, path: str, max_px: int = 160) -> str:
        import base64
        import io
        try:
            from PIL import Image
            with Image.open(path) as im:
                im.thumbnail((max_px, max_px))
                buf = io.BytesIO()
                im.convert("RGB").save(buf, "PNG")
            return "data:image/png;base64," + base64.b64encode(buf.getvalue()).decode()
        except Exception:
            return ""
```

Run: `python -m pytest leTruc/tests/test_api.py -q` → PASS.

- [ ] **Step 3: Ajouter le bloc ② dans `index.html`**

Remplacer `<div id="step2-anchor"></div>` par :

```html
<fieldset id="step2">
  <legend>② Options du mois</legend>

  <div class="row"><strong>Couverture</strong>
    <span class="hint">(case « Avec couverture » : ⚙ Réglages avancés › Mise en page)</span></div>
  <div id="cover-extra">
    <div class="row">
      <img id="cover-thumb" alt="" style="max-height:64px;display:none;border-radius:4px">
      <input type="text" class="wide" data-key="cover_image" placeholder="Image de couverture">
      <button onclick="pickInto('cover_image','image')">Choisir…</button>
    </div>
    <div class="row">
      <input type="text" data-key="auteur_couv" placeholder="Auteur de la photo">
      <input type="text" class="wide" data-key="auteur_couv_url" placeholder="URL de l'auteur (https://…)">
    </div>
  </div>

  <div class="row"><strong>Cucaracha</strong>
    <label><input type="radio" name="cuca" value="none"> Rien</label>
    <label><input type="radio" name="cuca" value="text"> Texte</label>
    <label><input type="radio" name="cuca" value="image"> Image</label></div>
  <div id="cuca-text" class="hidden">
    <textarea data-key="cucaracha_value" rows="3" style="width:100%"></textarea>
    <div class="hint">Le texte est réduit automatiquement pour tenir dans l'encart.</div></div>
  <div id="cuca-image" class="hidden row">
    <input type="text" class="wide" id="cuca-image-path" placeholder="Image du Cucaracha">
    <button onclick="pickCucaImage()">Choisir…</button></div>

  <div class="row"><label class="grow"><strong>Titre du poster</strong> (obligatoire)
    <input type="text" class="wide" data-key="poster_title" placeholder="ex. L'AGENDA DE FÉVRIER"></label></div>
  <div class="row"><strong>Taille de police</strong>
    <label><input type="radio" name="fsm" value="auto"> Automatique</label>
    <label><input type="radio" name="fsm" value="forced"> Forcée</label>
    <input type="text" size="5" data-key="font_size_forced" id="fs-forced" class="hidden"> <span id="fs-unit" class="hidden">pt</span></div>

  <div class="row"><strong>Fichiers à créer</strong></div>
  <div class="row">
    <label><input type="checkbox" checked disabled> PDF</label>
    <label><input type="checkbox" data-key="print_pdf"> PDF d'impression</label>
    <label><input type="checkbox" data-key="generate_svg"> SVG éditables (Inkscape)</label>
    <label><input type="checkbox" data-key="generate_html"> Fichiers HTML</label></div>
  <div class="row"><span class="hint">Dossier de sortie :</span>
    <span id="out-dir" class="hint grow"></span>
    <button onclick="changeOutDir()">Changer</button></div>

  <div id="step2-blocks"><!-- Stories et WordPress : Tâche 9 --></div>
</fieldset>
```

Ajouter dans le `<script>` :

```js
async function pickInto(key, kind) {
  const p = await api().choose_file(kind);
  if (p) setValue(key, p);
}
async function pickCucaImage() {
  const p = await api().choose_file('image');
  if (p) { document.getElementById('cuca-image-path').value = p; S.values.cucaracha_value = p; }
}
async function changeOutDir() {
  const d = await api().choose_dir();
  if (!d || !S.values.out_pdf) return;
  const name = S.values.out_pdf.split(/[\\/]/).pop();
  pathsAuto = false;
  const sep = d.includes('\\') ? '\\' : '/';
  setValue('out_pdf', d + sep + name);
  setValue('out_html', d + sep + name.replace(/\.pdf$/i, '.html'));
  setValue('out_agenda_html', d + sep + name.replace(/\.pdf$/i, '.agenda.html'));
  setValue('out_svg_dir', d + sep + 'svgs');
  setValue('stories_output_dir', d + sep + 'stories');
}
async function refreshCoverThumb() {
  const img = document.getElementById('cover-thumb');
  const p = S.values.cover_image;
  const url = p ? await api().get_image_preview(p, 160) : '';
  img.src = url; img.style.display = url ? '' : 'none';
}
function refreshStep2() {
  document.getElementById('cover-extra').classList.toggle('hidden', !S.values.generate_cover);
  const cuca = S.values.cucaracha_type;
  document.getElementById('cuca-text').classList.toggle('hidden', cuca !== 'text');
  document.getElementById('cuca-image').classList.toggle('hidden', cuca !== 'image');
  const forced = S.values.font_size_mode === 'forced';
  document.getElementById('fs-forced').classList.toggle('hidden', !forced);
  document.getElementById('fs-unit').classList.toggle('hidden', !forced);
  const out = S.values.out_pdf || '';
  document.getElementById('out-dir').textContent = out ? out.replace(/[\\/][^\\/]*$/, '') : '(déduit du fichier)';
}
function initStep2() {
  for (const [name, key] of [['cuca', 'cucaracha_type'], ['fsm', 'font_size_mode']]) {
    document.querySelectorAll(`input[name=${name}]`).forEach(r => {
      r.checked = r.value === S.values[key];
      r.addEventListener('change', () => { S.values[key] = r.value; refreshStep2(); });
    });
  }
  refreshStep2(); refreshCoverThumb();
}
```

Dans `onValueChanged(k)` (Task 5) ajouter : `if (typeof refreshStep2 === 'function') refreshStep2(); if (k === 'cover_image') refreshCoverThumb();`.

Note : quand `cucaracha_type == "image"`, `cucaracha_value` contient le chemin de l'image ; quand on change de type, vider `S.values.cucaracha_value` (dans le handler du radio : `if (key === 'cucaracha_type') { S.values.cucaracha_value = ''; document.querySelector('[data-key=cucaracha_value]').value = ''; document.getElementById('cuca-image-path').value = ''; }`).

- [ ] **Step 4: Vérification manuelle**

Run: `python -m leTruc.web.app`. Vérifier : décocher « Avec couverture » (⚙ › Mise en page) masque l'image/auteur/URL ; choisir une image affiche la miniature ; les radios Cucaracha basculent texte/image ; « Forcée » révèle le champ taille ; après dépôt d'un fichier, « Dossier de sortie » affiche son dossier ; « Changer » met à jour le dossier.

- [ ] **Step 5: Commit**

```bash
git add leTruc/web/index.html leTruc/web/app.py leTruc/tests/test_api.py
git commit -m "feat(letruc-web): bloc ② Options du mois (couverture avec URL, Cucaracha, titre, sorties)

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 7: Bloc ③ « Création » : lancement, progression, Stop, fin, erreurs

**Files:**
- Modify: `leTruc/web/app.py` (`start_run`, `stop_run`)
- Modify: `leTruc/web/index.html` (bloc ③, écran de fin)
- Test: `leTruc/tests/test_api.py` (ajout)

**Interfaces:**
- Consumes: `service.build_pipeline_kwargs`, `service.RunManager`, `service.list_outputs`, `errors.explain_error`, `app._js`.
- Produces:
  - `Api.start_run(payload: dict) -> dict` — `{"ok": True}` ou `{"ok": False, "errors": {clé: message}}` ou `{"ok": False, "error": str}` si déjà en cours.
  - `Api.stop_run() -> None`.
  - Appels vers la page : `window.onProgress(step:int, total:int, text:str)` et `window.onDone(ok:bool, message:str, outputs:list[dict], headline:str, detail:str)`.
  - JS : `startRun()`, `stopRun()`, `showErrors(errors)` (surligne le champ `data-key` fautif, ouvre le panneau avancé si le champ n'est pas sur l'écran principal), `copyDetail()`.

- [ ] **Step 1: Test de `start_run` / `stop_run` (échoue)**

```python
# à ajouter dans leTruc/tests/test_api.py
import threading

from leTruc.web import schema, service


def test_start_run_erreurs_de_champ(tmp_path):
    p = schema.build_defaults({})
    r = Api().start_run(p)  # pas de fichier d'entrée ni de titre
    assert r["ok"] is False and "input_file" in r["errors"] and "poster_title" in r["errors"]


def test_start_run_lance_et_notifie(tmp_path, monkeypatch):
    f = tmp_path / "m.xlsx"
    f.write_text("x")
    sent, done = [], threading.Event()
    from leTruc.web import app as appmod
    monkeypatch.setattr(appmod, "_js", lambda call, *a: (sent.append((call, a)), call == "onDone" and done.set()))

    def runner(q, stop_event=None, **kw):
        q.put(("start", 2)); q.put(("status", "Étape 1/2", 1, None)); q.put(("final", True, "Terminé"))

    api = Api()
    api._run = service.RunManager(runner=runner)
    p = schema.build_defaults({})
    p.update({"input_file": str(f), "poster_title": "T"})
    assert api.start_run(p) == {"ok": True}
    assert done.wait(5)
    assert [c for c, _ in sent] == ["onProgress", "onProgress", "onDone"]
    assert sent[-1][1][0] is True
```

Run: `python -m pytest leTruc/tests/test_api.py -q` → FAIL.

- [ ] **Step 2: Implémenter dans `Api`**

```python
    # ---- création ----
    def start_run(self, payload: dict) -> dict:
        if self._run.running:
            return {"ok": False, "error": "Une création est déjà en cours."}
        kwargs, errors = service.build_pipeline_kwargs(payload)
        if errors:
            return {"ok": False, "errors": errors}
        self._last_kwargs = dict(kwargs)
        total = {"n": 0}

        def on_event(ev: dict) -> None:
            if ev["type"] == "start":
                total["n"] = ev["total"]
                _js("onProgress", 0, ev["total"], "Démarrage…")
            elif ev["type"] == "status":
                _js("onProgress", ev["step"], total["n"], ev["text"])
            else:
                ex = explain_error(None if ev["ok"] else ev["message"])
                outputs = service.list_outputs(self._last_kwargs) if ev["ok"] else []
                _js("onDone", ev["ok"], ev["message"], outputs, ex.headline, ex.detail)

        self._run.start(kwargs, on_event)
        return {"ok": True}

    def stop_run(self) -> None:
        self._run.stop()
```

Run: `python -m pytest leTruc/tests/test_api.py -q` → PASS.

- [ ] **Step 3: Bloc ③ dans `index.html`**

Remplacer `<div id="step3-anchor"></div>` par :

```html
<fieldset id="step3">
  <legend>③ Création</legend>
  <div class="row">
    <button id="run" onclick="startRun()" style="flex:1">🚀 Créer le Bidul !</button>
    <button id="stop" onclick="stopRun()" class="hidden" style="background:#c53030;color:#fff">⏹ Stop</button>
  </div>
  <progress id="bar" value="0" max="1" class="hidden" style="width:100%"></progress>
  <div id="step-line" class="hint"></div>
  <div id="result" class="hidden">
    <div id="summary"></div>
    <div id="err-box" class="hidden">
      <div id="err-headline" class="err"></div>
      <details><summary>Détail technique</summary><pre id="err-detail" style="white-space:pre-wrap"></pre></details>
      <button onclick="copyDetail()">Copier le détail</button>
    </div>
    <div class="row" id="open-buttons"></div>
  </div>
</fieldset>
<div class="row" id="footer">
  <button onclick="doImport()">📂 Importer config</button>
  <button onclick="doExport()">💾 Exporter config</button>
</div>
```

CSS : `#summary .alert { color: var(--warning); }` (reprendre `#summary` de tapageur). JS :

```js
function payload() {
  const p = { ...S.values };
  if (typeof collectExtras === 'function') Object.assign(p, collectExtras());
  return p;
}
async function startRun() {
  document.querySelectorAll('.invalid').forEach(e => e.classList.remove('invalid'));
  const r = await api().start_run(payload());
  if (!r.ok) {
    if (r.errors) showErrors(r.errors);
    else alert(r.error || 'Impossible de lancer la création.');
    return;
  }
  document.getElementById('run').classList.add('hidden');
  document.getElementById('stop').classList.remove('hidden');
  document.getElementById('stop').disabled = false;
  document.getElementById('bar').classList.remove('hidden');
  document.getElementById('bar').value = 0;
  document.getElementById('result').classList.add('hidden');
  document.getElementById('step-line').textContent = 'Démarrage du processus…';
}
function stopRun() {
  document.getElementById('stop').disabled = true;
  document.getElementById('step-line').textContent = 'Arrêt en cours…';
  api().stop_run();
}
function showErrors(errors) {
  let first = null;
  for (const [k, msg] of Object.entries(errors)) {
    document.querySelectorAll(`[data-key="${k}"]`).forEach(el => {
      el.classList.add('invalid'); el.title = msg; first = first || el;
    });
  }
  const lines = Object.entries(errors).map(([k, m]) => `• ${labelOf(k)} : ${m}`).join('\n');
  alert('Vérifiez ces champs :\n\n' + lines);
  if (first) {
    if (typeof openAdvancedFor === 'function' && first.closest('#advanced')) openAdvancedFor(first);
    first.scrollIntoView({ block: 'center' }); first.focus();
  }
}
function labelOf(k) { const f = S.schema.find(x => x.key === k); return f ? (f.label || k) : k; }

window.onProgress = (step, total, text) => {
  const bar = document.getElementById('bar');
  bar.max = Math.max(total, 1); bar.value = step;
  document.getElementById('step-line').textContent = total ? `Étape ${step}/${total} : ${text}` : text;
};
window.onDone = (ok, message, outputs, headline, detail) => {
  document.getElementById('run').classList.remove('hidden');
  document.getElementById('stop').classList.add('hidden');
  const bar = document.getElementById('bar'); bar.value = bar.max;
  document.getElementById('result').classList.remove('hidden');
  const sum = document.getElementById('summary'); sum.innerHTML = '';
  const errBox = document.getElementById('err-box');
  const interrupted = !ok && /interrompu/i.test(message);
  document.getElementById('step-line').textContent = ok ? 'Terminé avec succès.' : (interrupted ? 'Interrompu.' : 'Échec.');
  if (ok || interrupted) {
    errBox.classList.add('hidden');
    for (const line of message.split('\n')) {
      const d = document.createElement('div'); d.textContent = line;
      if (/⚠|NON publié|NON mis à jour/.test(line)) d.className = 'alert';
      sum.appendChild(d);
    }
  } else {
    errBox.classList.remove('hidden');
    document.getElementById('err-headline').textContent = headline;
    document.getElementById('err-detail').textContent = detail;
    sum.textContent = '';
  }
  const ob = document.getElementById('open-buttons'); ob.innerHTML = '';
  for (const o of outputs) {
    const b = document.createElement('button');
    b.textContent = o.kind === 'file' ? `Ouvrir le ${o.label}` : `Ouvrir le dossier ${o.label}`;
    b.onclick = () => api().open_path(o.path); ob.appendChild(b);
  }
  const pdf = outputs.find(o => o.label === 'PDF');
  if (pdf) {
    const b = document.createElement('button'); b.textContent = 'Ouvrir le dossier';
    b.onclick = () => api().open_path(pdf.path.replace(/[\\/][^\\/]*$/, '')); ob.appendChild(b);
  }
  if (ok && typeof rain === 'function') rain();
};
function copyDetail() {
  const t = document.getElementById('err-headline').textContent + '\n\n' + document.getElementById('err-detail').textContent;
  navigator.clipboard.writeText(t);
}
```

Animation de victoire (canvas léger) : ajouter `<canvas id="rain" class="hidden" style="position:fixed;inset:0;pointer-events:none"></canvas>` et :

```js
function rain() {
  const c = document.getElementById('rain'); c.classList.remove('hidden');
  c.width = innerWidth; c.height = innerHeight;
  const g = c.getContext('2d'), colors = ['#d938d3', '#63b3ed', '#f6ad55', '#68d391'];
  const cards = Array.from({ length: 40 }, () => ({ x: Math.random() * c.width, y: -Math.random() * c.height,
    v: 2 + Math.random() * 4, w: 14 + Math.random() * 14, col: colors[Math.floor(Math.random() * 4)] }));
  let frames = 0;
  (function tick() {
    g.clearRect(0, 0, c.width, c.height);
    for (const k of cards) { k.y += k.v; g.fillStyle = k.col; g.fillRect(k.x, k.y, k.w, k.w * 1.4); }
    if (++frames < 180) requestAnimationFrame(tick); else c.classList.add('hidden');
  })();
}
```

`doImport` / `doExport` : définis en Task 8 (placeholders interdits → les boutons du pied de page sont ajoutés en Task 8 ; **retirer `<div id="footer">` de ce Task**).

- [ ] **Step 4: Vérification manuelle complète**

Run: `python -m leTruc.web.app`. Cas : (a) bouton sans fichier → alerte « Vérifiez ces champs » et champs en rouge ; (b) un vrai fichier + titre → création d'un PDF, barre et « Étape n/N : … » progressent, résumé + boutons « Ouvrir le PDF », « Ouvrir le dossier » ; (c) Stop en cours de route → « Interrompu » ; (d) provoquer une erreur (fichier d'entrée sans colonnes valides) → phrase simple + détail replié + « Copier le détail ».

- [ ] **Step 5: Commit**

```bash
git add leTruc/web/app.py leTruc/web/index.html leTruc/tests/test_api.py
git commit -m "feat(letruc-web): bloc ③ Création (progression, Stop, résumé, erreurs lisibles)

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 8: Panneau « Réglages avancés » généré depuis le schéma + import/export de config

**Files:**
- Modify: `leTruc/web/app.py` (`import_config`, `export_config`)
- Modify: `leTruc/web/index.html` (panneau, rendu générique, pied de page)
- Test: `leTruc/tests/test_api.py` (ajout)

**Interfaces:**
- Consumes: `configio.import_config/export_config`, `S.schema`, `S.groups`, `S.fonts`, `S.abbreviations`.
- Produces:
  - `Api.import_config() -> dict | None` — ouvre un dialogue, renvoie `{"values": payload partiel}` ou `{"error": str}`, ou `None` si annulé.
  - `Api.export_config(payload: dict) -> dict` — dialogue d'enregistrement ; renvoie `{"ok": True, "path": str}` ou `{"ok": False, "error": str}` ou `None` si annulé.
  - JS : `initAdvanced()`, `renderField(f)`, `refreshVisibility()`, `openAdvancedFor(el)`, `collectExtras()` → `{abbreviations_enabled, wordpress?}`, `applyValues(partial)`, `doImport()`, `doExport()`, `resetDefaults()`.

- [ ] **Step 1: Tests (échouent)**

```python
# à ajouter dans leTruc/tests/test_api.py
def test_export_config_via_api(tmp_path, monkeypatch):
    from leTruc.web import app as appmod
    dest = tmp_path / "out.json"

    class FakeWin:
        def create_file_dialog(self, *a, **k):
            return str(dest)

    monkeypatch.setattr(appmod, "_window", lambda: FakeWin())
    p = schema.build_defaults({})
    p.update({"poster_title": "T"})
    r = Api().export_config(p)
    assert r == {"ok": True, "path": str(dest)} and dest.exists()


def test_import_config_via_api(tmp_path, monkeypatch):
    import json
    from leTruc.web import app as appmod
    src = tmp_path / "in.json"
    src.write_text(json.dumps({"auteur_couv": "Zoé"}), encoding="utf-8")

    class FakeWin:
        def create_file_dialog(self, *a, **k):
            return [str(src)]

    monkeypatch.setattr(appmod, "_window", lambda: FakeWin())
    assert Api().import_config() == {"values": {"auteur_couv": "Zoé"}}
```

Run: `python -m pytest leTruc/tests/test_api.py -q` → FAIL.

- [ ] **Step 2: Implémenter dans `Api`**

```python
    # ---- config ----
    def import_config(self) -> dict | None:
        import webview
        from . import configio
        res = _window().create_file_dialog(webview.OPEN_DIALOG,
                                           file_types=("Configuration (*.json;*.yml;*.yaml)",))
        if not res:
            return None
        try:
            return {"values": configio.import_config(res[0])}
        except Exception as e:
            log.exception("Import de config impossible")
            return {"error": f"Impossible de lire ce fichier de configuration : {e}"}

    def export_config(self, payload: dict) -> dict | None:
        import webview
        from . import configio
        res = _window().create_file_dialog(webview.SAVE_DIALOG, save_filename="config.json")
        if not res:
            return None
        dest = res if isinstance(res, str) else res[0]
        try:
            configio.export_config(payload, dest)
            return {"ok": True, "path": dest}
        except Exception as e:
            log.exception("Export de config impossible")
            return {"ok": False, "error": str(e)}
```

Run: `python -m pytest leTruc/tests/test_api.py -q` → PASS.

- [ ] **Step 3: Panneau avancé dans `index.html`**

HTML (avant `<script>`) :

```html
<div id="advanced" class="hidden" style="position:fixed;top:0;right:0;bottom:0;width:min(560px,100%);background:var(--bg);
     border-left:3px solid var(--accent);box-shadow:-4px 0 12px rgba(0,0,0,.3);overflow:auto;padding:16px;z-index:10">
  <div class="row"><h2 style="margin:0;flex:1">Réglages avancés</h2>
    <label><input type="checkbox" id="expert-mode"> Mode expert</label>
    <button onclick="closeAdvanced()">✕ Fermer</button></div>
  <div id="adv-tabs" class="row"></div>
  <div id="adv-body"></div>
  <div class="row"><button onclick="resetDefaults()">Rétablir les réglages d'origine</button></div>
</div>
<div class="row" id="footer">
  <button onclick="doImport()">📂 Importer config</button>
  <button onclick="doExport()">💾 Exporter config</button>
</div>
```

JS :

```js
const SPECIAL_TABS = { abbr: 'Abréviations', wordpress: 'WordPress' };   // wordpress rempli en Tâche 9
let currentTab = null, expertMode = false;

function renderField(f) {
  const wrap = document.createElement('div');
  wrap.className = 'row'; wrap.dataset.field = f.key;
  if (f.level === 'expert') wrap.dataset.level = 'expert';
  const label = document.createElement('label'); label.textContent = f.label; label.style.minWidth = '210px';
  let input;
  if (f.type === 'bool') {
    input = document.createElement('input'); input.type = 'checkbox';
    wrap.appendChild(input); wrap.appendChild(label); label.style.minWidth = '0';
  } else {
    if (f.type === 'choice') {
      input = document.createElement('select');
      for (const c of f.choices) { const o = document.createElement('option'); o.value = c; o.textContent = c; input.appendChild(o); }
    } else if (f.type === 'font') {
      input = document.createElement('input'); input.type = 'text'; input.setAttribute('list', 'fonts-list');
    } else if (f.type === 'color') {
      input = document.createElement('input'); input.type = 'color';
    } else if (f.type === 'text') {
      input = document.createElement('textarea'); input.rows = 3;
    } else {
      input = document.createElement('input'); input.type = 'text';
      if (['file', 'savefile', 'dir', 'str'].includes(f.type)) input.className = 'wide';
    }
    wrap.appendChild(label); wrap.appendChild(input);
    if (['file', 'savefile', 'dir'].includes(f.type)) {
      const b = document.createElement('button'); b.textContent = 'Choisir…';
      b.onclick = async () => {
        let p;
        if (f.type === 'dir') p = await api().choose_dir();
        else if (f.type === 'savefile') p = await api().choose_save((S.values[f.key] || '').split(/[\\/]/).pop());
        else p = await api().choose_file(/svg/i.test(f.key) ? 'svg' : (/image|png|cover/i.test(f.key) ? 'image' : 'any'));
        if (p) { if (f.key.startsWith('out_') || f.key.endsWith('_dir')) pathsAuto = false; setValue(f.key, p); }
      };
      wrap.appendChild(b);
    }
  }
  input.dataset.key = f.key;
  if (f.help) { wrap.title = f.help; }
  return wrap;
}

function buildAdvanced() {
  const dl = document.createElement('datalist'); dl.id = 'fonts-list';
  S.fonts.forEach(n => { const o = document.createElement('option'); o.value = n; dl.appendChild(o); });
  document.body.appendChild(dl);

  const tabs = document.getElementById('adv-tabs'), body = document.getElementById('adv-body');
  const groups = { ...S.groups, abbr: SPECIAL_TABS.abbr };
  if (SPECIAL_TABS.wordpress) groups.wordpress = SPECIAL_TABS.wordpress;
  for (const [g, title] of Object.entries(groups)) {
    const b = document.createElement('button'); b.textContent = title; b.dataset.tab = g;
    b.onclick = () => showTab(g); tabs.appendChild(b);
    const pane = document.createElement('div'); pane.dataset.pane = g; pane.className = 'hidden';
    if (g === 'abbr') pane.appendChild(buildAbbreviations());
    else if (g === 'wordpress') { if (typeof buildWordpressPane === 'function') pane.appendChild(buildWordpressPane()); }
    else S.schema.filter(f => f.group === g).forEach(f => pane.appendChild(renderField(f)));
    body.appendChild(pane);
  }
  bind(body);
  showTab(Object.keys(groups)[0]);
}

function showTab(g) {
  currentTab = g;
  document.querySelectorAll('#adv-body [data-pane]').forEach(p => p.classList.toggle('hidden', p.dataset.pane !== g));
  document.querySelectorAll('#adv-tabs button').forEach(b => b.style.borderColor = b.dataset.tab === g ? 'var(--accent)' : '');
}
function openAdvancedFor(el) {
  document.getElementById('advanced').classList.remove('hidden');
  const pane = el.closest('[data-pane]'); if (pane) showTab(pane.dataset.pane);
}
function closeAdvanced() { document.getElementById('advanced').classList.add('hidden'); }

function refreshVisibility() {
  document.querySelectorAll('#adv-body [data-field]').forEach(w => {
    const f = S.schema.find(x => x.key === w.dataset.field);
    let show = true;
    if (f.level === 'expert' && !expertMode) show = false;
    if (f.visible_if && S.values[f.visible_if.key] !== f.visible_if.equals) show = false;
    w.classList.toggle('hidden', !show);
  });
  // un onglet sans champ visible est masqué
  document.querySelectorAll('#adv-tabs button').forEach(b => {
    const pane = document.querySelector(`#adv-body [data-pane="${b.dataset.tab}"]`);
    const fields = pane ? pane.querySelectorAll('[data-field]') : [];
    const any = !fields.length || [...fields].some(w => !w.classList.contains('hidden'));
    b.classList.toggle('hidden', !any);
  });
}

// ---- abréviations ----
S.abbrState = {};
function buildAbbreviations() {
  const box = document.createElement('div');
  const top = document.createElement('div'); top.className = 'row';
  for (const [label, val] of [['Tout cocher', true], ['Tout décocher', false]]) {
    const b = document.createElement('button'); b.textContent = label;
    b.onclick = () => box.querySelectorAll('input[type=checkbox]').forEach(c => { c.checked = val; S.abbrState[c.dataset.abbr] = val; });
    top.appendChild(b);
  }
  box.appendChild(top);
  for (const [k, v] of Object.entries(S.abbreviations)) {
    S.abbrState[k] = v.enabled;
    const row = document.createElement('div'); row.className = 'row';
    const c = document.createElement('input'); c.type = 'checkbox'; c.checked = v.enabled; c.dataset.abbr = k;
    c.onchange = () => { S.abbrState[k] = c.checked; };
    const l = document.createElement('label'); l.textContent = v.description;
    row.appendChild(c); row.appendChild(l); box.appendChild(row);
  }
  return box;
}
function collectExtras() {
  const extras = { abbreviations_enabled: { ...S.abbrState } };
  if (typeof collectWordpress === 'function') extras.wordpress = collectWordpress();
  return extras;
}

// ---- import / export / reset ----
function applyValues(partial) {
  for (const [k, v] of Object.entries(partial)) {
    if (k === 'abbreviations_enabled') {
      for (const [a, on] of Object.entries(v)) {
        S.abbrState[a] = on;
        const c = document.querySelector(`input[data-abbr="${a}"]`); if (c) c.checked = on;
      }
    } else if (k === 'wordpress') {
      if (typeof applyWordpress === 'function') applyWordpress(v);
    } else if (k in S.defaults) {
      if (k.startsWith('out_') || k.endsWith('_dir')) pathsAuto = false;
      setValue(k, v);
    }
  }
  if (partial.cucaracha_type) {
    document.querySelectorAll('input[name=cuca]').forEach(r => r.checked = r.value === S.values.cucaracha_type);
  }
  if (partial.font_size_mode) {
    document.querySelectorAll('input[name=fsm]').forEach(r => r.checked = r.value === S.values.font_size_mode);
  }
  if (partial.input_file) setInput('drop', partial.input_file);
  if (partial.input_file_2) setInput('drop2', partial.input_file_2);
  refreshStep2(); refreshVisibility();
}
async function doImport() {
  const r = await api().import_config();
  if (!r) return;
  if (r.error) { alert(r.error); return; }
  applyValues(r.values);
}
async function doExport() {
  const r = await api().export_config(payload());
  if (!r) return;
  alert(r.ok ? 'Configuration enregistrée :\n' + r.path : 'Export impossible : ' + r.error);
}
function resetDefaults() {
  if (!confirm('Rétablir tous les réglages d\'origine ?')) return;
  pathsAuto = true;
  applyValues({ ...S.defaults, input_file: S.values.input_file, input_file_2: S.values.input_file_2,
                poster_title: S.values.poster_title });
}
function initAdvanced() {
  buildAdvanced();
  document.getElementById('btn-advanced').onclick = () => document.getElementById('advanced').classList.toggle('hidden');
  document.getElementById('expert-mode').onchange = e => { expertMode = e.target.checked; refreshVisibility(); };
  refreshVisibility();
}
```

Attention : `applyValues` appelle `setInput` pour `input_file`, qui appelle `derive_paths` et écraserait des sorties importées si `pathsAuto` est vrai : dans `applyValues`, positionner `pathsAuto = false` avant `setInput` quand le partiel contient `out_pdf`.

- [ ] **Step 4: Vérification manuelle**

Run: `python -m leTruc.web.app`. Cas : ⚙ ouvre le panneau, les onglets Mise en page / Dates / Cucaracha / Abréviations / Sorties s'affichent ; « Mode expert » révèle l'onglet Expert et les champs marge / espacement ; choisir « boîte » dans Dates révèle la couleur ; Exporter config puis Importer ce même fichier restaure les valeurs ; importer un vrai ancien `config.json` (ex. celui d'un run debug précédent) renseigne fichier d'entrée, titre, polices, abréviations ; créer un PDF en ayant changé la police du corps → la police est appliquée ; une valeur invalide (`abc` dans une marge) → champ rouge + ouverture du bon onglet.

- [ ] **Step 5: Commit**

```bash
git add leTruc/web/app.py leTruc/web/index.html leTruc/tests/test_api.py
git commit -m "feat(letruc-web): réglages avancés générés depuis le schéma, import/export de config

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 9: Blocs repliés Stories Instagram et Publier sur WordPress

**Files:**
- Create: `leTruc/web/wordpress_ui.py`
- Modify: `leTruc/web/service.py` (appel de `wordpress_ui` dans `build_pipeline_kwargs`)
- Modify: `leTruc/web/app.py` (`get_wordpress_state`, `save_wordpress_credentials`, `suggest_article_url`)
- Modify: `leTruc/web/index.html` (blocs repliés dans `#step2-blocks`, onglet WordPress)
- Test: `leTruc/tests/test_wordpress_ui.py`, `leTruc/tests/test_service.py` (ajout)

**Interfaces:**
- Consumes: `publisher.wordpress` (`WordPressConfig(site_url, user, password, page_id)`, `parse_page_url`, `load_config`, `save_config`), `publisher.wordpress_anciens.parse_page_ref`, `publisher.wordpress_article.slug_from_url`, `leTruc.wordpress_panel.collect_wordpress` (référence de comportement : à reproduire sur un dict).
- Produces:
  - `wordpress_ui.collect(wp: dict, cover_image: str) -> tuple[dict | None, dict | None]` — `(agenda, issue)` comme `collect_wordpress`, lève `ValueError` (message lisible) ; `wp` : `{"publish","page_url","status","article","number","article_url","anciens","anciens_url","anciens_status","user","password"}`. Écrit les identifiants via `wp.save_config` (échec disque = simple avertissement).
  - `wordpress_ui.options_for_debug(wp: dict) -> dict` — le dict sans `user` ni `password`.
  - `service.build_pipeline_kwargs` : si `payload["wordpress"]` a `publish`, `article` ou `anciens` vrai, ajoute `wordpress_publish`, `wordpress_issue`, `wordpress_options` ; en cas de `ValueError`, `errors["wordpress"] = str(e)`.
  - `Api.get_wordpress_state() -> dict` (`{"user","password_saved": bool, "page_url": …}` lus depuis `wp.load_config`, **sans renvoyer le mot de passe**), `Api.suggest_article_url(page_url: str, number: str, input_file: str) -> str`.
  - JS : `buildWordpressPane()`, `collectWordpress()`, `applyWordpress(d)`.

- [ ] **Step 1: Étudier le comportement de référence**

Lire `leTruc/wordpress_panel.py` en entier (`create_wordpress_section`, `_autofill_article_url`, `collect_wordpress`, `wordpress_to_dict`, `apply_wordpress_dict`) et `publisher/wordpress.py:44-100` (`WordPressConfig`, `load_config`, `save_config`). Noter la convention d'URL de l'article (`_autofill_article_url`) et les valeurs par défaut de `DEFAULT_ANCIENS_URL`.

- [ ] **Step 2: Tests de `wordpress_ui` (échouent)**

```python
# leTruc/tests/test_wordpress_ui.py
import pytest

from leTruc.web import wordpress_ui

PAGE = "https://exemple.fr/wp-admin/post.php?post=42&action=edit"


@pytest.fixture(autouse=True)
def _no_disk(monkeypatch):
    from publisher import wordpress as wp
    monkeypatch.setattr(wp, "save_config", lambda cfg, *a, **k: None)


def _wp(**over):
    d = {"publish": True, "page_url": PAGE, "status": "draft", "article": False, "number": "",
         "article_url": "", "anciens": False, "anciens_url": "", "anciens_status": "draft",
         "user": "bob", "password": "abcd efgh"}
    d.update(over)
    return d


def test_publier_agenda_seul():
    agenda, issue = wordpress_ui.collect(_wp(), "")
    assert agenda["status"] == "draft" and agenda["cfg"].page_id == 42
    assert issue is None


def test_rien_de_coche():
    assert wordpress_ui.collect(_wp(publish=False), "") == (None, None)


def test_numero_invalide():
    with pytest.raises(ValueError, match="numéro"):
        wordpress_ui.collect(_wp(article=True, number="abc"), "x.png")


def test_article_exige_la_couverture(tmp_path):
    with pytest.raises(ValueError, match="couverture"):
        wordpress_ui.collect(_wp(article=True, number="319"), str(tmp_path / "absente.png"))


def test_article_ok(tmp_path):
    cover = tmp_path / "c.png"
    cover.write_text("x")
    agenda, issue = wordpress_ui.collect(_wp(article=True, number="319"), str(cover))
    assert issue["number"] == 319 and issue["article"] is True


def test_options_sans_secret():
    out = wordpress_ui.options_for_debug(_wp())
    assert "user" not in out and "password" not in out and out["publish"] is True
```

Run: `python -m pytest leTruc/tests/test_wordpress_ui.py -q` → FAIL.

- [ ] **Step 3: Implémenter `wordpress_ui.py`**

```python
# leTruc/web/wordpress_ui.py
"""Validation des options WordPress de la page (équivalent de leTruc/wordpress_panel.collect_wordpress, sans Tk)."""
import logging
import os

from publisher import wordpress as wp
from publisher.wordpress_anciens import parse_page_ref

log = logging.getLogger(__name__)


def options_for_debug(w: dict) -> dict:
    return {k: v for k, v in w.items() if k not in ("user", "password")}


def collect(w: dict, cover_image: str) -> tuple[dict | None, dict | None]:
    """Renvoie (agenda, numéro) ; None si non coché. Lève ValueError avec un message lisible."""
    if not (w.get("publish") or w.get("article") or w.get("anciens")):
        return None, None
    site_url, page_id = wp.parse_page_url(str(w.get("page_url", "")))
    cfg = wp.WordPressConfig(site_url, str(w.get("user", "")).strip(), str(w.get("password", "")).strip(), page_id)
    cfg.validate()
    issue = None
    if w.get("article") or w.get("anciens"):
        number = str(w.get("number", "")).strip()
        if not number.isdigit() or int(number) <= 0:
            raise ValueError("Le numéro du Bidul doit être un nombre (ex. 319).")
        if not cover_image or not os.path.isfile(cover_image):
            raise ValueError("L'article / les anciens numéros nécessitent la photo de couverture.")
        anciens = None
        if w.get("anciens"):
            parse_page_ref(str(w.get("anciens_url", "")))
            anciens = {"url": str(w["anciens_url"]).strip(), "status": w.get("anciens_status", "draft")}
        slug = None
        if w.get("article"):
            from publisher.wordpress_article import slug_from_url
            slug = slug_from_url(str(w.get("article_url", ""))) or None
        issue = {"cfg": cfg, "number": int(number), "article": bool(w.get("article")), "anciens": anciens,
                 "slug": slug}
    try:
        wp.save_config(cfg)
    except OSError as e:
        log.warning("Identifiants WordPress non mémorisés : %s", e)
    agenda = {"cfg": cfg, "status": w.get("status", "draft")} if w.get("publish") else None
    return agenda, issue
```

Si un test échoue parce que les messages de `parse_page_url` / `validate` diffèrent, ajuster les `match=` des tests sur les messages réels (ne pas modifier `publisher/`).

Run: `python -m pytest leTruc/tests/test_wordpress_ui.py -q` → PASS.

- [ ] **Step 4: Brancher dans `service.build_pipeline_kwargs`**

Test (à ajouter à `test_service.py`) :

```python
def test_wordpress_incoherent_signale_une_erreur(tmp_path):
    _, errors = service.build_pipeline_kwargs(_payload(tmp_path, wordpress={
        "publish": True, "page_url": "pas une url", "user": "", "password": ""}))
    assert "wordpress" in errors


def test_wordpress_decoche_n_ajoute_rien(tmp_path):
    kwargs, errors = service.build_pipeline_kwargs(_payload(tmp_path, wordpress={"publish": False}))
    assert errors == {} and "wordpress_publish" not in kwargs
```

Dans `build_pipeline_kwargs`, juste avant `return` (et après le bloc abréviations) :

```python
    wpd = payload.get("wordpress")
    if isinstance(wpd, dict) and (wpd.get("publish") or wpd.get("article") or wpd.get("anciens")):
        from . import wordpress_ui
        try:
            kwargs["wordpress_publish"], kwargs["wordpress_issue"] = wordpress_ui.collect(
                wpd, kwargs.get("cover_image", ""))
            kwargs["wordpress_options"] = wordpress_ui.options_for_debug(wpd)
        except ValueError as e:
            errors["wordpress"] = str(e)
        except Exception as e:  # WordPressError (URL / identifiants invalides…)
            errors["wordpress"] = str(e)
```

Run: `python -m pytest leTruc/tests -q` → PASS.

- [ ] **Step 5: Méthodes `Api` WordPress**

```python
    # ---- WordPress ----
    def get_wordpress_state(self) -> dict:
        """Identifiants mémorisés (le mot de passe n'est jamais renvoyé à la page)."""
        try:
            from publisher import wordpress as wp
            cfg = wp.load_config()
            return {"user": cfg.user, "password_saved": bool(cfg.password), "page_url": wp.page_edit_url(
                cfg.site_url, cfg.page_id) if cfg.site_url and cfg.page_id else ""}
        except Exception:
            return {"user": "", "password_saved": False, "page_url": ""}

    def suggest_article_url(self, page_url: str, number: str, input_file: str) -> str:
        """URL conventionnelle de l'article du mois (même règle que leTruc/wordpress_panel._autofill_article_url)."""
        return ""  # remplacée à l'étape 6 par la logique lue à l'étape 1
```

Remplacer le corps de `suggest_article_url` par la logique exacte de `_autofill_article_url` (lue à l'étape 1), exprimée sur des chaînes. Le test correspondant (à écrire dans `test_api.py` avec un cas réel tiré de cette fonction) doit vérifier le résultat pour `PAGE`, `number="319"` et un fichier `202602_…xlsx`.

Si `WordPressConfig` n'a pas les attributs `user`/`password`/`site_url`/`page_id`, adapter `get_wordpress_state` aux noms réels vus à l'étape 1.

- [ ] **Step 6: Blocs repliés et onglet WordPress dans `index.html`**

Dans `#step2-blocks` :

```html
<details class="block" id="blk-stories">
  <summary>📸 Stories Instagram <span class="tag" id="tag-stories"></span></summary>
  <div class="row"><label><input type="checkbox" data-key="generate_stories"> Créer les images Stories</label></div>
  <div class="row"><label>Police <input type="text" list="fonts-list" data-key="stories_font_name"></label>
    <label>Taille <input type="text" size="4" data-key="stories_font_size"></label>
    <label>Texte <input type="color" data-key="stories_font_color"></label></div>
  <div class="row"><label><input type="radio" name="sbg" value="color"> Fond uni</label>
    <label><input type="radio" name="sbg" value="image"> Image</label>
    <input type="color" data-key="stories_bg_color">
    <input type="text" class="wide" data-key="stories_bg_image" placeholder="Image de fond">
    <button onclick="pickInto('stories_bg_image','image')">Choisir…</button></div>
</details>

<details class="block" id="blk-wp">
  <summary>🌐 Publier sur WordPress <span class="tag" id="tag-wp">désactivé</span></summary>
  <div class="row"><label><input type="checkbox" id="wp-publish"> Publier l'agenda</label>
    <label><input type="checkbox" id="wp-article"> Brouillon de l'article du mois</label>
    <label><input type="checkbox" id="wp-anciens"> Page des anciens numéros</label></div>
  <div class="row hidden" id="wp-number-row"><label>N° du Bidul <input type="text" size="5" id="wp-number"></label>
    <label>Statut <select id="wp-status"><option value="draft">Brouillon</option><option value="publish">Publié</option></select></label></div>
  <div class="hint">Identifiants, URL de la page et de l'article : ⚙ Réglages avancés › WordPress.</div>
</details>
```

JS (à ajouter) :

```js
const WP = { publish: false, page_url: '', status: 'draft', article: false, number: '', article_url: '',
             anciens: false, anciens_url: '', anciens_status: 'draft', user: '', password: '' };
SPECIAL_TABS.wordpress = 'WordPress';

function refreshBlocks() {
  const g = S.values;
  document.getElementById('tag-stories').textContent = g.generate_stories
    ? `activées · ${g.stories_bg_type === 'image' ? 'fond image' : 'fond ' + g.stories_bg_color} · ${g.stories_font_name} ${g.stories_font_size}` : 'désactivées';
  const parts = [WP.publish && 'agenda', WP.article && 'article', WP.anciens && 'anciens numéros'].filter(Boolean);
  document.getElementById('tag-wp').textContent = parts.length ? parts.join(' + ') : 'désactivé';
  document.getElementById('wp-number-row').classList.toggle('hidden', !(WP.article || WP.anciens));
}
function initBlocks() {
  document.querySelectorAll('input[name=sbg]').forEach(r => {
    r.checked = r.value === S.values.stories_bg_type;
    r.onchange = () => { S.values.stories_bg_type = r.value; refreshBlocks(); };
  });
  const map = { 'wp-publish': 'publish', 'wp-article': 'article', 'wp-anciens': 'anciens' };
  for (const [id, k] of Object.entries(map)) {
    const el = document.getElementById(id); el.checked = WP[k];
    el.onchange = () => { WP[k] = el.checked; refreshBlocks(); suggestArticleUrl(); };
  }
  document.getElementById('wp-number').oninput = e => { WP.number = e.target.value; suggestArticleUrl(); };
  document.getElementById('wp-status').onchange = e => { WP.status = e.target.value; WP.anciens_status = e.target.value; };
  refreshBlocks();
}
function buildWordpressPane() {
  const box = document.createElement('div');
  const field = (label, id, key, type = 'text') => {
    const r = document.createElement('div'); r.className = 'row';
    r.innerHTML = `<label style="min-width:210px">${label}</label><input class="wide" type="${type}" id="${id}">`;
    box.appendChild(r);
    r.querySelector('input').oninput = e => { WP[key] = e.target.value; };
  };
  field('URL de la page de l\'agenda', 'wp-page-url', 'page_url');
  field('Identifiant', 'wp-user', 'user');
  field('Mot de passe d\'application', 'wp-password', 'password', 'password');
  field('URL de l\'article du mois', 'wp-article-url', 'article_url');
  field('URL des anciens numéros', 'wp-anciens-url', 'anciens_url');
  api().get_wordpress_state().then(st => {
    document.getElementById('wp-user').value = WP.user = st.user || '';
    document.getElementById('wp-page-url').value = WP.page_url = st.page_url || '';
    if (st.password_saved) document.getElementById('wp-password').placeholder = '(mémorisé)';
  });
  return box;
}
async function suggestArticleUrl() {
  if (!(WP.article && WP.number)) return;
  const u = await api().suggest_article_url(WP.page_url, WP.number, S.values.input_file || '');
  if (u && !WP._articleEdited) {
    WP.article_url = u;
    const el = document.getElementById('wp-article-url'); if (el) el.value = u;
  }
}
function collectWordpress() { return { ...WP }; }
function applyWordpress(d) {
  Object.assign(WP, d);
  for (const [id, k] of [['wp-publish', 'publish'], ['wp-article', 'article'], ['wp-anciens', 'anciens']])
    document.getElementById(id).checked = !!WP[k];
  document.getElementById('wp-number').value = WP.number || '';
  document.getElementById('wp-status').value = WP.status || 'draft';
  for (const [id, k] of [['wp-page-url', 'page_url'], ['wp-article-url', 'article_url'], ['wp-anciens-url', 'anciens_url']]) {
    const el = document.getElementById(id); if (el) el.value = WP[k] || '';
  }
  refreshBlocks();
}
```

Dans `initStep2()` ajouter `initBlocks();` ; dans `onValueChanged` ajouter `if (typeof refreshBlocks === 'function') refreshBlocks();`. Le mot de passe saisi reste dans `WP.password` et est envoyé à `start_run`, mais l'export de config passe par `configio._wordpress_safe` qui l'écarte (test existant).

Rappel : retirer des Stories les champs correspondants de l'onglet « Sorties » : le schéma les garde (`stories_output_dir`) mais pas les champs `stories_*` du groupe `stories`, qui ne sont pas dans `GROUPS` donc non rendus dans le panneau.

- [ ] **Step 7: Vérification manuelle**

Run: `python -m leTruc.web.app`. Cas : le bloc Stories se déplie/replie et son résumé suit les réglages ; décocher « Créer les images Stories » → pas de dossier `stories` après création ; WordPress : cocher « Publier l'agenda » met à jour l'étiquette ; N° apparaît avec article/anciens ; identifiants mémorisés affichés « (mémorisé) » ; exporter la config et vérifier avec `grep -i password config.json` qu'aucun secret n'y figure ; sur un **brouillon** de test, créer un Bidul avec « Publier l'agenda » en brouillon (ou, à défaut d'accès au site, vérifier l'erreur lisible WordPress).

- [ ] **Step 8: Commit**

```bash
git add leTruc/web/wordpress_ui.py leTruc/web/service.py leTruc/web/app.py leTruc/web/index.html leTruc/tests/test_wordpress_ui.py leTruc/tests/test_service.py leTruc/tests/test_api.py
git commit -m "feat(letruc-web): blocs repliés Stories Instagram et WordPress

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 10: Guide utilisateur, packaging, bascule du lanceur

**Files:**
- Modify: `run_gui.py`, `leTruc/requirements.txt`, `bidul.spec`, `.github/workflows/bidul.release.yml` (si nécessaire), `README.md`
- Modify: `leTruc/web/app.py` et `leTruc/web/index.html` (bouton « ❓ Comment ça marche ? »)

**Interfaces:**
- Consumes: `leTruc.web.app.main`, contenu de `leTruc/menu.py:_get_user_guide_content()`.
- Produces: `Api.get_user_guide() -> str` ; l'exécutable PyInstaller démarre l'interface web.

- [ ] **Step 1: Guide utilisateur**

Extraire le texte de `_get_user_guide_content()` dans `leTruc/menu.py:234` (fonction pure retournant une chaîne). Ajouter dans `Api` :

```python
    def get_user_guide(self) -> str:
        try:
            from leTruc.menu import _get_user_guide_content
            return _get_user_guide_content()
        except Exception:
            log.exception("Guide utilisateur indisponible")
            return "Le guide utilisateur est indisponible."
```

Si `leTruc/menu.py` importe Tk au niveau module et casse l'import sans Tk, copier le texte du guide dans `leTruc/web/guide.py` (`GUIDE = """…"""`) et importer depuis là (le texte sera de toute façon nécessaire à l'étape 3).

Dans `index.html`, au pied de page : `<button onclick="showGuide()">❓ Comment ça marche ?</button>` et

```js
async function showGuide() {
  const t = await api().get_user_guide();
  const w = document.createElement('div');
  w.style.cssText = 'position:fixed;inset:0;background:var(--bg);z-index:20;overflow:auto;padding:24px';
  w.innerHTML = '<button onclick="this.parentNode.remove()">✕ Fermer</button><pre style="white-space:pre-wrap;font-family:inherit"></pre>';
  w.querySelector('pre').textContent = t;
  document.body.appendChild(w);
}
```

- [ ] **Step 2: Dépendances**

`leTruc/requirements.txt` :

```
pywebview>=5.0
pythonnet
clr_loader
Pillow
tkinterdnd2
```
(`tkinterdnd2` reste jusqu'à la Task 11.)

- [ ] **Step 3: `bidul.spec`**

Ouvrir `bidul.spec` et `C:\Users\thiba\repos\tapageur\tapageur.spec`. Dans `bidul.spec` : ajouter aux `datas` `('leTruc/web/index.html', 'leTruc/web')` (et `leTruc/web/guide.py` n'a pas besoin de data : c'est un module) ; ajouter aux `hiddenimports` `'clr', 'clr_loader', 'webview.platforms.edgechromium', 'leTruc.web.app'` ; ajouter la collecte du paquet `webview` exactement comme dans `tapageur.spec` (`collect_all('webview')` ou équivalent utilisé là-bas, recopié tel quel).

- [ ] **Step 4: Bascule du lanceur**

`run_gui.py` :

```python
import sys
from leTruc.web.app import main

if __name__ == '__main__':
    sys.exit(main())
```

`leTruc/main.py` reste inchangé jusqu'à la Task 11.

- [ ] **Step 5: Construire et tester l'exécutable**

```powershell
pip install -r leTruc/requirements.txt
pip install pyinstaller==6.6.0
pyinstaller bidul.spec --clean --noconfirm
```
Lancer `dist\…\*.exe` (nom lu dans `bidul.spec`) : la fenêtre s'ouvre, une création complète d'un PDF aboutit, le glisser-déposer fonctionne, le bouton ❓ affiche le guide. Corriger `bidul.spec` si un module manque (message `ModuleNotFoundError` dans la console de l'exe).

- [ ] **Step 6: CI**

Vérifier `.github/workflows/bidul.release.yml` : l'étape d'installation lit déjà `leTruc/requirements.txt`. Ajouter une note dans `README.md` : « Prérequis Windows : runtime WebView2 (déjà présent sur Windows 11 ; sur Windows 10, installer « Evergreen WebView2 Runtime » de Microsoft). »

- [ ] **Step 7: Commit**

```bash
git add run_gui.py leTruc/requirements.txt bidul.spec leTruc/web/app.py leTruc/web/index.html README.md
git add leTruc/web/guide.py   # seulement si créé à l'étape 1
git commit -m "feat(letruc-web): guide utilisateur, packaging pywebview et bascule du lanceur

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

### Task 11: Revue de parité puis retrait de Tkinter

**Files:**
- Delete: `leTruc/app.py`, `leTruc/widgets.py`, `leTruc/callbacks.py`, `leTruc/tooltips.py`, `leTruc/victory.py`, `leTruc/wordpress_panel.py`, `leTruc/menu.py` (après reprise du guide), `leTruc/main.py`
- Modify: `leTruc/_helpers.py` (retirer `tkinter`, `save_current_config_from_app`, `load_and_apply_config`), `leTruc/requirements.txt`, `bidul.spec`, `CLAUDE.md`, `README.md`, `RELEASE_NOTES.md`, `TODO.md`
- Test: `leTruc/tests/test_parity.py`

**Interfaces:**
- Consumes: tout ce qui précède.
- Produces: dépôt sans dépendance à Tkinter pour Le Truc.

- [ ] **Step 1: Test de parité (avant toute suppression)**

Ce test compare les variables Tk de l'ancien `app.py` aux champs du schéma ; il échoue tant qu'un réglage manque.

```python
# leTruc/tests/test_parity.py
import re
from pathlib import Path

from leTruc.web import schema

APP = Path(__file__).resolve().parents[1] / "app.py"

# variables Tk de l'ancienne interface sans équivalent direct (dérivées, internes ou remplacées)
_IGNORED = {"result_queue", "status_var", "wp_publish_var", "wp_url_var", "wp_user_var", "wp_password_var",
            "wp_status_var", "wp_number_var", "wp_article_var", "wp_article_url_var", "wp_anciens_var",
            "wp_anciens_url_var", "wp_anciens_status_var"}
_RENAMED = {"input_var": "input_file", "input2_var": "input_file_2", "pdf_var": "out_pdf", "html_var": "out_html",
            "agenda_var": "out_agenda_html", "svg_output_var": "out_svg_dir",
            "stories_output_var": "stories_output_dir", "cover_var": "cover_image",
            "auteur_var": "auteur_couv", "auteur_url_var": "auteur_couv_url", "ours_png_var": "ours_background_png",
            "ours_svg_var": "ours_svg_file", "logos_var": "logos_dir", "logos_padding_var": "logos_padding_mm",
            "logos_svg_var": "logos_svg_file", "logos_print_svg_var": "logos_print_svg_file",
            "margin_var": "page_margin_mm", "date_separator_var": "date_separator_type",
            "date_align_var": "date_alignment", "alpha_var": "background_alpha",
            "safety_factor_var": "font_size_safety_factor", "cucaracha_font_var": "cucaracha_text_font",
            "cucaracha_value_var": "cucaracha_value", "chapeau_icon_var": "chapeau_icon_enabled",
            "free_icon_var": "free_icon_enabled", "font_size_forced_var": "font_size_forced",
            "font_size_mode_var": "font_size_mode", "poster_design_var": "poster_design",
            "stories_alpha_var": "stories_alpha", "summer_separator_style_var": "summer_separator_style"}


def test_chaque_variable_tk_a_un_champ_du_schema():
    names = set(re.findall(r"self\.(\w+_var)\b\s*=\s*tk\.", APP.read_text(encoding="utf-8")))
    keys = {f.key for f in schema.FIELDS}
    missing = []
    for n in sorted(names - _IGNORED):
        key = _RENAMED.get(n, n[:-4])  # "xxx_var" → "xxx"
        if key not in keys:
            missing.append(f"{n} → {key}")
    assert missing == [], "réglages Tk sans équivalent dans le schéma : " + ", ".join(missing)
```

Run: `python -m pytest leTruc/tests/test_parity.py -q`
Expected au premier passage : possible FAIL listant des variables oubliées ; pour chacune, soit ajouter un `Field` dans `schema.py` (et son contrôle dans la page si nécessaire), soit l'ajouter à `_IGNORED`/`_RENAMED` avec la justification en commentaire. Itérer jusqu'au PASS. Passer ensuite en revue champ par champ : chaque `*_var` doit apparaître soit sur l'écran principal, soit dans le panneau, soit dans « Expert ».

- [ ] **Step 2: Commit de la parité**

```bash
git add leTruc/tests/test_parity.py leTruc/web/schema.py leTruc/web/index.html
git commit -m "test(letruc-web): parité des réglages entre l'ancienne interface et le schéma

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

- [ ] **Step 3: Dernière vérification d'une création complète**

Avec l'interface web, créer un Bidul réel (mêmes entrée/options qu'un run Tkinter récent) et comparer visuellement le PDF produit avec celui de l'ancienne interface (même fichier d'entrée).

- [ ] **Step 4: Retirer Tkinter de `_helpers.py`**

```bash
grep -n "tkinter\|messagebox\|filedialog\|save_embedded_template\|save_current_config_from_app\|load_and_apply_config" leTruc/_helpers.py
```
Supprimer l'import `from tkinter import messagebox, filedialog` ; supprimer `save_embedded_template` (utilise `filedialog`) après vérification qu'aucun appelant restant ne l'utilise (les liens de téléchargement du modèle de la page ① sont à brancher : voir Step 5) ; supprimer `save_current_config_from_app` et `load_and_apply_config` (remplacées par `configio`).

- [ ] **Step 5: Liens « modèle CSV / XLSX » de l'écran ①**

Lire `save_embedded_template` avant suppression (assets embarqués). Le déplacer dans `leTruc/web/service.py` sous la forme `copy_template(kind: str, dest: str) -> None` (même source de fichiers, sans dialogue), ajouter `Api.download_template(kind)` (dialogue d'enregistrement + copie) et deux liens dans le bloc ① : `<a href="#" onclick="api().download_template('csv')">modèle CSV</a>` / `'xlsx'`. Test dans `test_service.py` : `copy_template("csv", tmp_path/"m.csv")` produit un fichier non vide.

- [ ] **Step 6: Supprimer les fichiers Tkinter**

```bash
git rm leTruc/app.py leTruc/widgets.py leTruc/callbacks.py leTruc/tooltips.py leTruc/victory.py leTruc/wordpress_panel.py leTruc/menu.py leTruc/main.py
```
(`leTruc/test_parity` référence `app.py` : déplacer le test de parité vers une liste figée de clés — remplacer `APP.read_text` par un `_EXPECTED_KEYS` en dur, ou supprimer `test_parity.py` maintenant que sa mission est accomplie. Choix : **supprimer `test_parity.py`**.)

```bash
git rm leTruc/tests/test_parity.py
```

- [ ] **Step 7: Dépendances, spec, documentation**

- `leTruc/requirements.txt` : retirer `tkinterdnd2`.
- `bidul.spec` : retirer `tkinterdnd2` des `datas`/`hiddenimports`, retirer `leTruc/assets` seulement si plus utilisé (`LesArtsServices.ico` sert à l'icône de l'exe : le conserver).
- `CLAUDE.md` : remplacer la description « Tkinter GUI » de `leTruc/` par « pywebview (HTML/JS) » et mettre à jour le tableau des fichiers clés (`leTruc/web/app.py`, `schema.py`, `service.py`, `configio.py`).
- `README.md`, `RELEASE_NOTES.md` (nouvelle version majeure de l'interface), `TODO.md` : documenter la nouvelle interface et le prérequis WebView2.

- [ ] **Step 8: Suite de tests et build final**

```powershell
python -m pytest leTruc/tests misenpageur/tests -q
pyinstaller bidul.spec --clean --noconfirm
```
Expected: tests PASS ; l'exécutable démarre et crée un PDF.

- [ ] **Step 9: Commit**

```bash
git add leTruc/_helpers.py leTruc/requirements.txt bidul.spec CLAUDE.md README.md RELEASE_NOTES.md TODO.md leTruc/web/service.py leTruc/web/app.py leTruc/web/index.html leTruc/tests/test_service.py
git commit -m "refactor(letruc): retrait de l'interface Tkinter, remplacée par l'interface web

Co-Authored-By: Claude Sonnet 5.5 <noreply@anthropic.com>"
```

---

## Self-Review (couverture de la spec)

| Exigence de la spec | Tâche |
|---|---|
| Socle pywebview, look tapageur, thème sombre par défaut, thème mémorisé | 5 |
| ① fichier, glisser-déposer, contrôle « N événements », mode été, liens modèle | 5, 11 (liens) |
| ② couverture (image, auteur, **URL de l'auteur**), Cucaracha, titre, taille, fichiers à créer (PDF / impression / SVG / HTML), dossier de sortie | 6 |
| Blocs repliés Stories et WordPress avec état résumé | 9 |
| ③ création, Stop, progression, journal détaillé | 7 (le « journal détaillé replié » est couvert par la ligne d'étape + `detail` d'erreur ; pas de flux de log séparé) |
| Fin : résumé, ouvrir PDF/dossier, alertes WordPress, animation | 7 |
| Erreurs lisibles + détail replié + copier | 1, 7 |
| Réglages avancés générés depuis le schéma, onglets, mode expert, rétablir | 2, 8 |
| Abréviations | 8 |
| Import/export config compatible, sans secrets WordPress | 4, 8, 9 |
| Identifiants WordPress | 9 |
| Packaging (spec, CI, requirements, WebView2) | 10 |
| Retrait de Tkinter, mise à jour de la doc | 11 |
| Tests : service, configio, schéma (clés = paramètres de run_pipeline), errors, inputcheck | 1–4, 9 |

Cohérence des noms vérifiée : `build_pipeline_kwargs`, `derive_paths`, `list_outputs`, `RunManager.start/stop/running`, `Api.start_run/stop_run/check_input/derive_paths/get_state/import_config/export_config`, `wordpress_ui.collect/options_for_debug`, JS `setValue/bind/pickInto/showErrors/collectExtras/applyValues`.

Points ouverts à trancher à l'exécution (signalés dans les tâches) : noms exacts des attributs de `WordPressConfig` (Task 9, étape 1), logique exacte de l'URL d'article (Task 9, étapes 1 et 5), source des modèles CSV/XLSX (Task 11, étape 5).
