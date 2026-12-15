# -*- coding: utf-8 -*-
"""Recherche de la plus grande taille de police pour laquelle tout le contenu tient.

Le prédicat `fits(fs) -> bool` n'est pas strictement monotone (sauts de colonne,
paragraphes qui changent de nombre de lignes, regroupement date + événement) :
une bissection seule peut s'arrêter sur un "faux plafond" et laisser de la place
en bas de la dernière colonne. On procède donc en deux temps :

1. bissection jusqu'à `epsilon` (précision de la taille) ;
2. balayage vers le haut sur `scan_range` pt par pas de `scan_step` pt, pour
   récupérer une taille plus grande qui tient malgré la non-monotonie, puis
   raffinement local par bissection.

Le résultat est toujours une taille pour laquelle `fits` a retourné True
(ou `lo` si aucune ne convient). Déterministe, sans état global.
"""
from __future__ import annotations

from typing import Callable


def find_best_font_size(
        fits: Callable[[float], bool],
        lo: float,
        hi: float,
        epsilon: float = 0.005,
        scan_range: float = 0.4,
        scan_step: float = 0.02,
        max_iter: int = 40,
) -> float:
    cache: dict[float, bool] = {}

    def ok(fs: float) -> bool:
        key = round(fs, 4)
        if key not in cache:
            cache[key] = bool(fits(key))
        return cache[key]

    def rd(fs: float) -> float:
        # Valeur exactement identique à celle transmise à `fits` (voir `ok`).
        return round(fs, 4)

    epsilon = max(1e-4, float(epsilon))
    best = lo
    a, b = lo, hi
    for _ in range(max_iter):
        mid = (a + b) / 2.0
        if ok(mid):
            best, a = rd(mid), mid
        else:
            b = mid
        if abs(b - a) < epsilon:
            break

    # Balayage vers le haut : une taille plus grande peut tenir malgré un échec intermédiaire.
    if scan_range > 0 and scan_step > 0:
        base = best
        n_steps = int(round(scan_range / scan_step))
        for k in range(1, n_steps + 1):
            fs = base + k * scan_step
            if fs > hi:
                break
            if rd(fs) > best and ok(fs):
                best = rd(fs)
        # Raffinement local au-dessus du meilleur point trouvé.
        if best > base:
            a, b = best, min(hi, best + scan_step)
            for _ in range(max_iter):
                if abs(b - a) < epsilon:
                    break
                mid = (a + b) / 2.0
                if ok(mid):
                    best, a = rd(mid), mid
                else:
                    b = mid
    return best


def find_best_leading_stretch(
        fits: Callable[[float], bool],
        max_stretch: float = 0.05,
        step: float = 0.0025,
) -> float:
    """Plus grand facteur d'interligne dans [1, 1 + max_stretch] pour lequel `fits` est vrai.

    Balayage du haut vers le bas (le prédicat n'est pas strictement monotone) ;
    déterministe. Retourne 1.0 si `max_stretch` <= 0 ou si aucun facteur > 1 ne convient.
    """
    if max_stretch <= 0 or step <= 0:
        return 1.0
    n = int(round(max_stretch / step))
    for k in range(n, 0, -1):
        f = round(1.0 + min(max_stretch, k * step), 6)
        if f > 1.0 and fits(f):
            return f
    return 1.0


def resolve_leading_stretch(cfg, forced: bool, simulate: Callable[[float], bool]) -> float:
    """Facteur d'étirement de l'interligne à appliquer (1.0 = aucun).

    Jamais d'étirement en mode taille forcée ni si désactivé / max <= 0.
    `simulate(k)` indique si tout tient avec l'interligne multiplié par k.
    """
    if forced:
        return 1.0
    if not getattr(cfg, 'leading_stretch_enabled', True):
        return 1.0
    max_stretch = getattr(cfg, 'leading_stretch_max', 0.0)
    if max_stretch <= 0:
        return 1.0
    return find_best_leading_stretch(simulate, max_stretch)
