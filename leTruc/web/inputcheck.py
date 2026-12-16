# leTruc/web/inputcheck.py
"""Contrôle rapide du fichier d'entrée avant de lancer la création (module pur, sans tkinter)."""
import logging
import os
from dataclasses import dataclass

from biduleur.csv_utils import _read_and_prepare_one_file

log = logging.getLogger(__name__)


@dataclass(frozen=True)
class InputCheck:
    ok: bool
    message: str
    event_count: int = 0


def _compact(text: str) -> str:
    """Retire les lignes vides des messages multi-lignes de biduleur."""
    return "\n".join(line for line in text.splitlines() if line.strip())


def check_input_file(path: str) -> InputCheck:
    if not path or not os.path.isfile(path):
        return InputCheck(False, "Fichier introuvable.")
    try:
        df, _ = _read_and_prepare_one_file(path)
    except ValueError as exc:  # messages déjà rédigés en français par biduleur
        return InputCheck(False, _compact(str(exc)))
    except Exception as exc:  # noqa: BLE001 - on ne veut jamais planter l'interface ici
        log.warning("Lecture du fichier %s impossible", path, exc_info=True)
        return InputCheck(False, f"Fichier illisible : {exc}")

    count = len(df)
    label = "événement détecté" if count == 1 else "événements détectés"
    return InputCheck(True, f"{count} {label}", count)
