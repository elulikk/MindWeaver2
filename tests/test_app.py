import os

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

from PySide6.QtWidgets import QApplication  # noqa: E402

from mindweaver2.app import MainWindow, NodeItem  # noqa: E402


def test_window_starts_with_root_and_adds_child():
    app = QApplication.instance() or QApplication([])
    w = MainWindow()
    nodes = [i for i in w.scene.items() if isinstance(i, NodeItem)]
    assert len(nodes) == 1
    child = w.scene.add_child_to_selected()
    assert child in w.scene.items()
    assert len(w.scene.root.edges) == 1
    w.close()
    app.processEvents()
