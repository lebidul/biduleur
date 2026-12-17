# bidul.spec
import os
import sys
from PyInstaller.utils.hooks import collect_all
from PyInstaller.building.build_main import Analysis, PYZ, EXE, COLLECT

BASE_DIR = os.getcwd()

entry_script = os.path.join(BASE_DIR, 'run_gui.py')
ICON_PATH = os.path.join(BASE_DIR, 'biduleur.ico')
VERSION_FILE = os.path.join(BASE_DIR, 'bidul_version_info.txt')

# On ajoute nos dossiers de code source comme des "données".
# PyInstaller va les copier tels quels dans le dossier final.
datas = [
    ('misenpageur/assets', 'misenpageur/assets'),
    ('misenpageur/config.yml', 'misenpageur'),
    ('misenpageur/layout.yml', 'misenpageur'),
    ('biduleur/templates', 'biduleur/templates'),
    ('bin/win64', 'bin/win64'),
    ('biduleur', 'biduleur'), # Copier le dossier biduleur
    ('biduleur/templates', 'biduleur/templates'),
    ('misenpageur', 'misenpageur'), # Copier le dossier misenpageur
    ('leTruc/assets', 'leTruc/assets'),
    ('leTruc/web/index.html', 'leTruc/web'),
]

# On n'a plus besoin de `hiddenimports` pour nos modules,
# car ils seront trouvés directement comme des dossiers.
# hiddenimports = ['svglib', 'lxml', 'lxml._elementpath', 'pandas', 'openpyxl', 'rectpack']
hiddenimports = ['lxml', 'lxml._elementpath', 'pandas', 'openpyxl', 'rectpack', 'leTruc.web.app']

binaries = []

if sys.platform == "win32":
    # Backend pywebview Windows = EdgeChromium via pythonnet (paquets séparés
    # non ramenés par collect_all) -> à déclarer, sinon ImportError au run.
    hiddenimports += ["clr", "clr_loader", "webview.platforms.edgechromium"]
# Collecter proprement le paquet webview (binaires / data cachés).
# pythonnet / clr_loader : DLL (Python.Runtime.dll, ClrLoader.dll...) a embarquer,
# sinon "Failed to resolve Python.Runtime.Loader.Initialize" au lancement de l'exe.
_pkgs = ["webview"]
if sys.platform == "win32":
    _pkgs += ["pythonnet", "clr_loader"]
for pkg in _pkgs:
    d, b, h = collect_all(pkg)
    datas += d; binaries += b; hiddenimports += h

a = Analysis(
    [entry_script],
    pathex=[BASE_DIR],
    binaries=binaries,
    datas=datas,
    hiddenimports=hiddenimports,
    hookspath=[],
    runtime_hooks=[],
    excludes=[],
    noarchive=False,
)
pyz = PYZ(a.pure, a.zipped_data, cipher=None)

exe = EXE(
        pyz,
        a.scripts,
        name='bidul',
        console=False,
        icon=ICON_PATH,
        version=VERSION_FILE
        )

coll = COLLECT(
        exe,
        a.binaries,
        a.zipfiles,
        a.datas,
        name='bidul'
        )