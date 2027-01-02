# Regroupement à 2 niveaux : festival > lieu > évènements

Date : 2027-01-01. Statut : à relire.

## Objectif

Quand un festival, un même jour, occupe plusieurs lieux, regrouper ses évènements par lieu
sous le sous-en-tête du festival, sans répéter le lieu, la ville et le tarif sur chaque ligne.

Cas de référence : « Festival Région en scène », mercredi 13, Bidul de janvier 2027
(8 évènements, 2 lieux).

## Rendu attendu

```
❑ Festival Région en scène
   ▸ Espace Scélia, Sargé-lès-le-Mans, 7€ / 5€
      • 9h : "Le Loup en Slip" Collectif Grand Vacarme (jeune public dès 5 ans)
      • 10h30 : "Cheminements" F.L.O.P (th. - tout public dès 6 ans)
   ▸ Espace Henri Salvador, Coulaines, de 5,50 à 17€
      • 15h : "Tinkul" Cie Croche (cirque musical)
      • 20h30 : CIE LA FRAPPÉE (spectacle musical)
```

## Règles

1. **Activation.** Le niveau « lieu » dépend de l'option existante « Regrouper par festival »
   (`festival_subgroup_enabled`). Aucune nouvelle option.
2. **Condition.** Dans un groupe festival (même date, même festival, au moins 2 évènements),
   il faut au moins 2 lieux distincts, dont au moins un avec 2 évènements ou plus.
   Sinon, le rendu actuel ne change pas.
3. **Identité d'un lieu.** Le couple (LIEU, VILLE), comparé sans tenir compte de la casse
   ni des espaces en trop. Aucun rapprochement approximatif. Un LIEU vide ne se regroupe pas.
4. **Lieu à un seul évènement.** Pas d'en-tête : l'évènement reste en `▸`, comme aujourd'hui,
   avec son lieu sur la ligne.
5. **Champs remontés.** Ce qui est commun à tout le festival reste dans l'en-tête du festival
   (comportement actuel). L'en-tête de lieu porte le lieu, la ville, puis l'heure et le tarif
   seulement s'ils sont communs à tous les évènements du lieu et non déjà remontés.
6. **Heure en tête.** Au niveau 3, l'heure restante passe en début de ligne (`9h : …`).
   Sans heure, la ligne commence par le spectacle. Le tarif non remonté reste en fin de ligne.
7. **Tri.** Dans un groupe qui a le niveau « lieu », les blocs (lieux et évènements seuls)
   sont classés par leur première heure, et les évènements d'un bloc par heure. L'heure est
   comparée comme un nombre (la première heure lue dans la cellule). Les heures illisibles
   passent à la fin, dans leur ordre d'origine.
8. **Pas d'en-tête orphelin.** Une date, un en-tête de festival ou un en-tête de lieu n'est
   jamais laissé en bas de colonne sans le premier évènement qui suit.

## Architecture

### Marqueurs

| Paragraphe | Marqueur | Type | Puce | Retrait puce / texte (`h` = `event_hanging_indent`) |
|---|---|---|---|---|
| Évènement, en-tête de festival | `❑` (actuel) | `EVENT` | ❑ | réglages actuels |
| Évènement de festival | `{{SUBEV}}` (actuel) | `SUBEVENT` | ▸ | `h` / `h + 4` |
| En-tête de lieu | `{{SUBVENUE}}` (nouveau) | `SUBVENUE` | ▸ | `h` / `h + 4` |
| Évènement d'un lieu | `{{SUBEV2}}` (nouveau) | `SUBEVENT2` | • | `h + 4` / `h + 8` |

Les espacements des nouveaux types sont ceux des évènements (`SpacingPolicy` les traite
déjà ainsi).

### Composants touchés

- `biduleur/csv_utils.py` (`parse_bidul`) : pour chaque groupe festival, détermine les blocs
  par lieu, les champs communs par lieu et l'ordre des évènements. La logique est isolée dans
  une fonction qui prend les lignes d'un groupe et rend les blocs ordonnés.
- `biduleur/event_utils.py` : émet l'en-tête de lieu avant le premier évènement d'un bloc,
  puis les évènements en `{{SUBEV2}}` avec l'heure en tête.
- `misenpageur/misenpageur/textflow.py` : classification, styles, puces et règle des
  en-têtes orphelins. La règle s'appuie sur le niveau du paragraphe suivant : un paragraphe
  suivi d'un paragraphe plus profond est un en-tête. Elle remplace le test actuel limité à
  `DATE` dans la mesure, les deux fonctions de dessin et la répartition sur deux colonnes.
- `misenpageur/misenpageur/draw_logic.py` (affiche) : compte les nouveaux types comme des
  évènements. La règle 8 est à vérifier sur l'affiche, qui utilise un autre moteur de
  placement.
- `misenpageur/misenpageur/image_builder.py` (stories) : reconnaît les nouveaux marqueurs et
  rend les 3 niveaux avec retrait et puces. Sans cela, les évènements d'un lieu perdraient
  leur rattachement. Un en-tête n'y reste pas seul en bas d'image.
- `biduleur/format_utils.py` (`_prettify_agenda_html`) : convertit les nouveaux marqueurs en
  retraits et puces pour l'agenda HTML.

## Cas limites

- Colonnes « Coups de cœur » et « FESTIVALS » : jamais regroupées (comme aujourd'hui).
- Mode Bidul d'été : la clé de groupe est la date affichée, comme aujourd'hui.
- Un bloc de lieu coupé entre deux colonnes ne répète pas son en-tête.

## Tests

Tests unitaires (pytest), écrits avant le code :

- activation : 1 lieu, 2 lieux sans doublon, 2 lieux avec doublon, LIEU vide ;
- remontée de l'heure et du tarif : communs, différents, déjà remontés au festival ;
- tri : `9h` avant `10h30` et `15h`, heure illisible à la fin ;
- option désactivée : sortie identique à l'actuelle ;
- classification et en-têtes orphelins dans `textflow` ;
- stories et agenda HTML : aucun marqueur `{{…}}` visible.

Vérification manuelle : générer le PDF, l'affiche, les stories et l'agenda HTML du Bidul de
janvier 2027 et contrôler la page du 13, y compris la largeur prise par le 3e niveau et la
taille de police obtenue.

## Hors périmètre

- Regroupement par lieu en dehors d'un festival.
- Correction du tri des heures pour le reste de l'agenda (`9h` classé après `20h30`).
- Normalisation des noms de lieux.
