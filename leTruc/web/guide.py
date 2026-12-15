# leTruc/web/guide.py
"""Texte du guide utilisateur (sans dépendance à Tkinter)."""

GUIDE = """
╔══════════════════════════════════════════════════════════════════════════════╗
║                         GUIDE UTILISATEUR - LE BIDUL                         ║
╚══════════════════════════════════════════════════════════════════════════════╝

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                              1. DÉMARRAGE RAPIDE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

1. Glissez-déposez votre fichier Excel (.xls/.xlsx) ou CSV dans la zone prévue
   Année, mois et numéro du Bidul se remplissent d'après le nom du fichier
   (AAAAMM_…) ; vous pouvez les corriger. Le titre du poster est proposé
   (« Le Bidul décembre 2026 ») et reste modifiable ; ces valeurs servent aussi
   à l'article WordPress. En mode été, le mois est le premier des deux
   (juillet et août partagent un seul numéro).
2. Vérifiez ou renseignez le titre du poster
3. Vérifiez le chemin de sortie du PDF
4. Cliquez sur "🚀 Créer le Bidul !"

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                           2. FORMAT DU FICHIER D'ENTRÉE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Votre fichier Excel/CSV doit contenir les colonnes suivantes :

  • DATE       : Date de l'événement (ex: "15/01/2025")
  • LIEU       : Nom du lieu (ex: "Le Mans")
  • EVENEMENT  : Description de l'événement
  • INACTIF    : Mettre "x" pour exclure un événement (optionnel)

Conseil : Une ligne par événement, triez par date avant import.

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                              3. OPTIONS DE MISE EN PAGE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

TAILLE DE POLICE
  • Auto (recommandé) : La taille s'ajuste automatiquement au contenu
  • Forcée : Définissez une taille fixe (attention aux dépassements)

SÉPARATEURS DE DATES
  • Ligne : Trait horizontal après la date
  • Aucun : Pas de séparation visuelle

IMAGE DE COUVERTURE
  • Glissez une image pour personnaliser le poster
  • Formats acceptés : JPG, PNG
  • L'opacité est ajustable avec le curseur "Alpha"

LOGOS PARTENAIRES
  • Dossier : Indiquez un dossier contenant les logos (PNG/JPG)
  • SVG : Utilisez un fichier SVG pré-composé pour un contrôle précis

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                               4. FONCTIONNALITÉS AVANCÉES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

ICÔNES AUTOMATIQUES
  • "au chapeau" : Cochez pour remplacer par l'icône 🎩
  • "0€" : Cochez pour remplacer par l'icône gratuit

ABRÉVIATIONS
  • Activez les abréviations pour réduire la longueur du texte
  • Exemples : "Saint-" → "St-", "Association" → "Asso."
  • Permet d'augmenter la taille de police automatique

BOÎTE CUCARACHA
  • Zone de texte libre en bas du poster
  • Peut contenir du texte ou une image

STORIES INSTAGRAM
  • Génère des images 1080x1920 pour chaque page
  • Personnalisez la police, couleur et fond

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                                5. MODE DEBUG
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Activez le "Mode Debug" pour :
  • Sauvegarder tous les fichiers intermédiaires (HTML, config)
  • Horodater les fichiers de sortie
  • Faciliter le diagnostic en cas de problème
  • Exporter/importer des configurations

Boutons disponibles en mode debug :
  • "📂 Importer config" : Charger une configuration précédente
  • "🔄 Reset config" : Revenir aux paramètres par défaut

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                              6. FICHIERS DE SORTIE
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

Le Bidul génère plusieurs fichiers :

  bidul.pdf          Le document PDF principal (poster multi-pages)
  bidul.impression.pdf  PDF d'impression (case « Fichiers d'impression (pdf + .svg) »,
                     cochée par défaut ; crée aussi les SVG d'impression)
  bidul/             Dossier contenant les fichiers SVG par page
  stories/           Images PNG pour Instagram Stories
  bidul.agenda.html  Agenda HTML (case « Agenda HTML », décochée par défaut)

Dans ⚙ Réglages avancés › Sorties : « Créer aussi les SVG du PDF normal » et
« Créer aussi le fichier HTML intermédiaire » (tous deux décochés par défaut).

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                              7. RACCOURCIS & ASTUCES
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  • Glisser-déposer fonctionne pour tous les champs de fichier
  • Le bouton "⏹ Stop" permet d'interrompre le traitement
  • Utilisez la molette pour faire défiler l'interface
  • Les infobulles apparaissent au survol des options

━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━
                                  BESOIN D'AIDE ?
━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━━

  📧 Consultez le dépôt GitHub pour signaler un bug ou poser une question
  🔗 https://github.com/lebidul/bidul.biduleur

"""


def get_guide() -> str:
    return GUIDE
