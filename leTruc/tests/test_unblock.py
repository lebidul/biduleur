import sys

import pytest

from leTruc.web.unblock import unblock_bundled_files


@pytest.mark.skipif(sys.platform != "win32", reason="Zone.Identifier : Windows seulement")
def test_retire_le_marquage_internet(tmp_path):
    dll = tmp_path / "pythonnet" / "runtime" / "Python.Runtime.dll"
    dll.parent.mkdir(parents=True)
    dll.write_bytes(b"x")
    with open(str(dll) + ":Zone.Identifier", "w") as f:
        f.write("[ZoneTransfer]\nZoneId=3\n")
    assert unblock_bundled_files(str(tmp_path)) == 1
    assert not __import__("os").path.exists(str(dll) + ":Zone.Identifier")
    assert unblock_bundled_files(str(tmp_path)) == 0  # idempotent


def test_sans_dossier_ne_leve_pas(tmp_path):
    assert unblock_bundled_files(str(tmp_path / "absent")) == 0
