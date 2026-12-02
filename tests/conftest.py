import os

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402


@pytest.fixture(autouse=True)
def carpeta_usuario_temporal(tmp_path, monkeypatch):
    """Cada test usa su propia carpeta de datos: nunca toca la config real del usuario."""
    monkeypatch.setenv("MINDWEAVER2_HOME", str(tmp_path))
    return tmp_path


@pytest.fixture(scope="session")
def app():
    return QApplication.instance() or QApplication([])
