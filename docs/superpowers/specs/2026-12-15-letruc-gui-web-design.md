# Le Truc — interface web (pywebview), sur le modèle de tapageur

Date : 2026-12-15 — Statut : design validé, en attente de relecture

## Objectif

Remplacer l'interface Tkinter de Le Truc par une interface moderne, guidée et utilisable par des personnes
peu familières avec l'outil. Le socle technique et le style visuel sont ceux de `tapageur`
(`C:\Users\thiba\repos\tapageur`, `tapageur/gui/`) : une fenêtre pywebview qui affiche une page HTML/CSS/JS
unique, avec une classe Python `Api` appelée depuis le JS.

Cas d'usage cible : chaque mois, la même recette — charger le tableau du mois, vérifier quelques options,
créer le Bidul. Les réglages techniques sont rarement touchés.

Le pipeline (`run_pipeline`, biduleur, misenpageur, publisher) n'est pas modifié.

## Constats sur l'existant (master, v1.10.0)

- `leTruc/app.py` : une page Tkinter défilante, ~70 variables `*_var`, ~13 sections de `widgets.py` (1 000 lignes).
- Tout est visible en même temps ; rien ne distingue l'essentiel de l'avancé.
- Chaque réglage est répété dans : la variable Tk, le widget, l'infobulle, `save_current_config_from_app` /
  `load_and_apply_config` (~540 lignes liées à Tk) et le paramètre de `run_pipeline`.
- `run_pipeline(status_queue, **kwargs)` est déjà séparé de l'interface (file de messages
  `('start'|'status'|'final', …)`, `stop_event`).
- Section WordPress (v1.10.0) : `leTruc/wordpress_panel.py`, identifiants dans `publisher/wordpress_credentials.json`.

## Décisions

| Sujet | Décision |
|---|---|
| Socle | pywebview (WebView2), page HTML/CSS/JS sans framework ni build, comme `tapageur` |
| Look | Variables CSS de `tapageur` copiées (cartes, accent bleu, thème sombre par défaut, bascule clair/sombre) ; pas de paquet partagé |
| Construction | Écran principal écrit à la main ; réglages avancés générés à partir d'un schéma Python |
| Écran principal | 3 blocs : ① Votre fichier, ② Options du mois, ③ Création |
| Blocs facultatifs | Stories Instagram et WordPress : blocs repliés dans ②, avec leur état résumé sur la ligne de titre |
| Réglages avancés | Volet à onglets ouvert par ⚙ dans la même fenêtre |
| Persistance | Seul le thème clair/sombre est mémorisé entre deux lancements |
| Tkinter | Retiré à la fin, une fois la parité vérifiée |

## Écran principal

Maquette de référence : `ecran-principal-tapageur-v3.html` (companion visuel de la session de design).

**En-tête :** « Le Truc » + version, bouton ⚙ Réglages avancés, bouton de thème.

**① Votre fichier**
- Zone de dépôt (glisser-déposer avec les vrais chemins disque, ou clic pour choisir).
- Contrôle immédiat : « ✔ nom — N événements détectés » ou message d'erreur clair (colonnes manquantes,
  fichier illisible, format non supporté).
- Case « Mode Bidul d'été » : révèle la 2ᵉ zone de dépôt et le choix du style de séparation entre les 2 mois.
- Liens de téléchargement du modèle CSV / XLSX.

**② Options du mois**
- Couverture : image (aperçu), auteur et URL de l'auteur. La case « Avec couverture » (cochée par défaut) est dans ⚙ › Mise en page ; décochée, elle masque ces champs.
- Cucaracha : Rien / Texte / Image ; zone de texte ; mention de la réduction automatique.
- Titre du poster (obligatoire) ; taille de police Automatique / Forcée (le champ de valeur apparaît si Forcée).
- Fichiers à créer : **PDF** (toujours, non décochable), **PDF d'impression** (décoché par défaut),
  **SVG éditables** (coché par défaut), **Fichiers HTML** (décoché par défaut) ; dossier de sortie déduit du
  fichier d'entrée (`_default_paths_from_input`), modifiable via « Changer ».
- Bloc replié **Stories Instagram** (activées par défaut) : case de création, police, taille, couleur du texte,
  fond couleur ou image ; la ligne de titre résume l'état (ex. « activées · fond blanc · Arial 45 »).
- Bloc replié **Publier sur WordPress** (désactivé par défaut) : cases Publier l'agenda / Brouillon de
  l'article du mois / Page des anciens numéros ; N° du Bidul et statut publié/brouillon apparaissent dès que
  nécessaires.

**③ Création**
- Bouton « Créer le Bidul ! » ; pendant l'exécution il devient ⏹ Stop (`stop_event` existant).
- Barre de progression + ligne d'étape (« Étape 3/6 : Création du PDF… ») ; journal détaillé replié.

**Pied de page :** Importer config, Exporter config, « Comment ça marche ? » (guide utilisateur existant).

## Réglages avancés

Volet à onglets ; les champs `expert` n'apparaissent qu'avec le mode expert (remplace le mode debug actuel
pour le masquage ; le mode debug garde son effet sur les fichiers intermédiaires).

| Onglet | Contenu |
|---|---|
| Mise en page | avec couverture (coché par défaut), police du corps, taille forcée, icônes « au chapeau » / « 0€ », regroupement par festival, design du poster, transparence du voile ; expert : marge, facteur de sécurité |
| Dates | séparateur, couleur de boîte, police, alignement, gras / italique, couleur, étiquette Bidul ; expert : espacement |
| Cucaracha | police, taille, mode (fixe / auto) et minimum du texte Cucaracha |
| Abréviations | cases générées depuis la config, Tout / Rien |
| Sorties | PDF par page, chemins de sortie (PDF, HTML, agenda HTML, dossier SVG, dossier Stories) |
| WordPress | identifiants, URL de la page de l'agenda, URL de l'article |
| Expert | Ours, Logos, images inline, fonctions expérimentales, mode debug |

Un bouton « Rétablir les réglages d'origine » recharge les défauts de `config.yml`.

### Schéma

Chaque réglage avancé est déclaré une fois dans `leTruc/web/schema.py` :

- `key` : nom exact du paramètre de `run_pipeline` (le payload JS est passé à `run_pipeline` après coercition) ;
- `config_key` : nom du champ dans les anciens `config.json` (classe `Config` de misenpageur), pour l'import
  compatible ;
- `type` : bool, str, int, float, choice, color, font, file, dir, save ;
- `label`, `help`, `group`, `default` (issu de `_load_cfg_defaults()`), `choices`, `visible_if`
  (ex. séparateur = boîte), `level` (normal / expert), bornes éventuelles.

Le JS rend le formulaire à partir du schéma renvoyé par `get_state()`. Les nombres acceptent la virgule décimale.
Une valeur invalide est signalée sur son champ et ouvre l'onglet concerné.

## Architecture

Nouveau paquet `leTruc/web/` :

| Fichier | Rôle |
|---|---|
| `index.html` | Page unique : écran principal, panneau avancé rendu depuis le schéma, CSS de tapageur |
| `app.py` | `main()` : fenêtre pywebview ; classe `Api` |
| `schema.py` | Déclaration des réglages avancés |
| `service.py` | `build_pipeline_kwargs(payload)` : validation et conversion de types (pur) ; démarrage du thread de création |
| `configio.py` | Export / import de config sur un dictionnaire ; lit les anciens `config.json` (`_input_file`, `_wordpress`, `_abbreviations_enabled`) ; n'écrit jamais d'identifiants WordPress |
| `errors.py` | `explain_error(message)` → phrase simple + détail technique (pur) — repris de `feature/letruc-gui-moderne` |
| `inputcheck.py` | `check_input_file(path)` → « N événements détectés » ou erreur (pur) — repris de `feature/letruc-gui-moderne` |

`run_gui.py` lance `leTruc.web.app.main`.

### API (JS → Python)

- `get_state()` : schéma, défauts, thème, modèle de config, liste des polices.
- `choose_file(kind)` / `choose_dir()` / `choose_save(...)` : dialogues natifs.
- `check_input(path)` : contrôle du fichier.
- `get_image_preview(path)` : miniature (data URL).
- `start_run(payload)` : valide, lance `run_pipeline` dans un thread, relaie la file de messages vers la page.
- `stop_run()` : `stop_event.set()`.
- `import_config()` / `export_config(payload)`.
- `save_wordpress_credentials(...)` : écrit `publisher/wordpress_credentials.json`.
- `open_path(path)` : ouvre le PDF ou le dossier.

### Page (Python → JS)

`window.onProgress(step, total, text)`, `window.onDone(ok, summary, outputs, alerts)`,
`window.onFilesDropped(paths)` — comme `tapageur`.

### Déroulé d'une création

1. `start_run(payload)` : `build_pipeline_kwargs` valide ; en cas d'erreur, renvoie `{errors: {key: message}}`.
2. Un thread appelle `run_pipeline(queue, **kwargs, stop_event=…)`.
3. Un thread de relais lit la file et appelle `evaluate_js` (sûr depuis un thread, comme dans `tapageur`).
4. Le message `final` déclenche `onDone`.

## Retour utilisateur

- Fin : résumé en clair (fichiers créés, alertes) avec « Ouvrir le PDF » / « Ouvrir le dossier ».
  L'animation des cartes de `VictoryWindow` est reprise en canvas léger.
- Erreurs prévues (colonnes manquantes, PDF verrouillé, WordPress 401/403) : message actuel, déjà en français.
- Erreurs inattendues : phrase simple + détail technique replié + bouton « Copier le détail ».
- Un échec WordPress n'empêche pas le PDF (comportement actuel conservé) et est listé dans les alertes.

## Packaging

- `leTruc/requirements.txt` : ajouter `pywebview`, `pythonnet`, `clr_loader` ; retirer `tkinterdnd2` à l'étape finale.
- `bidul.spec` : `hiddenimports` `clr`, `clr_loader`, `webview.platforms.edgechromium` et collecte des données de
  `webview` (comme `tapageur.spec`) ; ajouter `leTruc/web` aux `datas`.
- Prérequis : runtime WebView2 (préinstallé sur Windows 11). À mentionner dans le README.
- `.github/workflows/bidul.release.yml` installe déjà `leTruc/requirements.txt` ; vérifier que le build passe.

## Tests

- pytest (`leTruc/tests/`) :
  - `service.py` : conversion, virgule décimale, erreurs par champ, champs obligatoires ;
  - `configio.py` : import d'un ancien `config.json`, aller-retour export/import, absence de secrets ;
  - `schema.py` : chaque `key` est un paramètre de `run_pipeline` (`inspect.signature`), `config_key` valides,
    défauts cohérents avec `_load_cfg_defaults()` ;
  - `errors.py`, `inputcheck.py`.
- Vérification manuelle de la fenêtre à chaque étape (thème, glisser-déposer, création complète, Stop,
  import/export de config, WordPress sur un brouillon).

## Migration

1. **Socle** : `leTruc/web/`, fenêtre, `get_state`, écran principal, création complète d'un PDF.
2. **Réglages avancés** : schéma, rendu générique, import/export de config.
3. **Stories et WordPress** : blocs repliés et identifiants.
4. **Fin et erreurs** : écran de fin, erreurs lisibles, Stop.
5. **Packaging** : `bidul.spec`, CI, test de l'exécutable.
6. **Retrait de Tkinter** : après parité vérifiée, suppression de `app.py`, `widgets.py`, `callbacks.py`,
   `tooltips.py`, `victory.py`, `wordpress_panel.py` (logique reprise dans `service.py`), de la dépendance
   `tkinterdnd2`, et mise à jour de `CLAUDE.md`, `README.md`, `RELEASE_NOTES.md`, `TODO.md`.

Branche : `feature/letruc-gui-web`, créée depuis `master`. De l'ancienne branche `feature/letruc-gui-moderne`
(Tkinter + ttkbootstrap, abandonnée), seuls `errors.py` et `inputcheck.py` (et leurs tests) sont récupérés.

## Hors périmètre

- Modification du pipeline (biduleur, misenpageur, publisher).
- Mémorisation des réglages avancés entre deux lancements (décidé : seulement le thème).
- Paquet UI partagé avec tapageur.
- Version Mac / Linux.

## Risques

- **WebView2** : absent sur de vieux Windows 10 ; message d'erreur clair au lancement à prévoir.
- **Parité** : ~70 réglages et la section WordPress à reprendre ; le test de schéma contre la signature de
  `run_pipeline` limite les oublis, mais une revue champ par champ est prévue à l'étape 6.
- **Anciens `config.json`** : la correspondance `config_key` doit couvrir tous les champs exportés
  (`save_current_config_from_app`) ; testée sur un fichier réel.
- **Threads** : `evaluate_js` depuis le thread de relais ; une erreur d'envoi ne doit jamais interrompre la création.
- **Aperçus d'images** : servis en data URL ; taille limitée (miniatures).
