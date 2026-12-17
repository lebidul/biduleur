"""Retire le marquage « téléchargé depuis Internet » (Zone.Identifier) des DLL embarquées.

Windows pose ce marquage sur tout ce que l'Explorateur extrait d'un zip téléchargé. Le runtime
.NET Framework refuse alors de charger Python.Runtime.dll (pythonnet) et l'exe plante au
démarrage. On retire le flux avant que pywebview/pythonnet ne chargent ces DLL.
"""
from __future__ import annotations

import os
import sys

_PACKAGES = ("pythonnet", "clr_loader", "webview")


def unblock_bundled_files(base_dir: str | None = None) -> int:
    """Supprime le flux Zone.Identifier des fichiers des paquets .NET. Renvoie le nombre retiré.

    Sans effet hors Windows ; ne lève jamais (le démarrage ne doit pas en dépendre).
    """
    if sys.platform != "win32":
        return 0
    base = base_dir or getattr(sys, "_MEIPASS", None)
    if not base:
        return 0
    removed = 0
    for pkg in _PACKAGES:
        for root, _dirs, files in os.walk(os.path.join(base, pkg)):
            for name in files:
                try:
                    os.remove(os.path.join(root, name) + ":Zone.Identifier")
                    removed += 1
                except OSError:
                    pass  # pas de marquage (cas normal) ou fichier non modifiable
    return removed
