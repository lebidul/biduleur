# leTruc/web/errors.py
"""Traduit les messages d'erreur du pipeline en texte compréhensible (module pur, sans tkinter)."""
import re
from dataclasses import dataclass

_TRACEBACK_MARK = "Traceback (most recent call last)"
_KEYERROR = re.compile(r"^KeyError: ['\"](?P<col>.+)['\"]\s*$")


@dataclass(frozen=True)
class ExplainedError:
    headline: str  # phrase simple affichée à l'utilisateur
    detail: str    # détail technique à replier ("" s'il n'y en a pas)


def explain_error(message: str | None) -> ExplainedError:
    text = (message or "").strip()
    if not text:
        return ExplainedError("Une erreur inconnue est survenue.", "")

    # Les erreurs prévues (ValueError de biduleur, PermissionError…) sont déjà rédigées en français.
    if _TRACEBACK_MARK not in text:
        return ExplainedError(text, "")

    first_line = text.splitlines()[0].strip()
    match = _KEYERROR.match(first_line)
    if match:
        return ExplainedError(
            f"Une colonne attendue est introuvable dans le fichier : {match['col']}.", text
        )
    return ExplainedError(f"Une erreur inattendue est survenue ({first_line}).", text)
