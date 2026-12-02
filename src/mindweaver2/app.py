"""Ventana principal y lienzo básico de MindWeaver 2."""

from __future__ import annotations

import sys

from PySide6.QtCore import QPointF, Qt
from PySide6.QtGui import QAction, QBrush, QColor, QPainter, QPen
from PySide6.QtWidgets import (
    QApplication,
    QGraphicsItem,
    QGraphicsLineItem,
    QGraphicsRectItem,
    QGraphicsScene,
    QGraphicsTextItem,
    QGraphicsView,
    QMainWindow,
)

from mindweaver2 import __version__


class NodeItem(QGraphicsRectItem):
    """Un nodo del mapa: rectángulo redondeado con texto editable."""

    PADDING = 12

    def __init__(self, text: str, pos: QPointF) -> None:
        super().__init__()
        self.edges: list[EdgeItem] = []
        self.setFlags(
            QGraphicsItem.ItemIsMovable
            | QGraphicsItem.ItemIsSelectable
            | QGraphicsItem.ItemSendsGeometryChanges
        )
        self.setBrush(QBrush(QColor("#2b3445")))
        self.setPen(QPen(QColor("#6c8cff"), 2))
        self.label = QGraphicsTextItem(text, self)
        self.label.setDefaultTextColor(QColor("#e8ecf4"))
        self.label.setTextInteractionFlags(Qt.TextEditorInteraction)
        self.label.document().contentsChanged.connect(self._fit)
        self._fit()
        self.setPos(pos)

    def _fit(self) -> None:
        r = self.label.boundingRect()
        p = self.PADDING
        self.prepareGeometryChange()
        self.setRect(0, 0, r.width() + 2 * p, r.height() + 2 * p)
        self.label.setPos(p, p)
        for e in self.edges:
            e.update_line()

    def center(self) -> QPointF:
        return self.mapToScene(self.rect().center())

    def itemChange(self, change, value):  # noqa: N802 (API de Qt)
        if change == QGraphicsItem.ItemPositionHasChanged:
            for e in self.edges:
                e.update_line()
        return super().itemChange(change, value)


class EdgeItem(QGraphicsLineItem):
    """Conexión entre dos nodos."""

    def __init__(self, a: NodeItem, b: NodeItem) -> None:
        super().__init__()
        self.a, self.b = a, b
        self.setPen(QPen(QColor("#6c8cff"), 2))
        self.setZValue(-1)
        a.edges.append(self)
        b.edges.append(self)
        self.update_line()

    def update_line(self) -> None:
        self.setLine(self.a.center().x(), self.a.center().y(),
                     self.b.center().x(), self.b.center().y())


class MindMapScene(QGraphicsScene):
    def __init__(self) -> None:
        super().__init__(-2000, -2000, 4000, 4000)
        self.setBackgroundBrush(QColor("#1b2130"))
        self.root = self.add_node("Idea central", QPointF(-60, -20))

    def add_node(self, text: str, pos: QPointF, parent: NodeItem | None = None) -> NodeItem:
        node = NodeItem(text, pos)
        self.addItem(node)
        if parent is not None:
            self.addItem(EdgeItem(parent, node))
        return node

    def add_child_to_selected(self) -> NodeItem:
        selected = [i for i in self.selectedItems() if isinstance(i, NodeItem)]
        parent = selected[0] if selected else self.root
        n = sum(1 for e in parent.edges if e.a is parent)
        pos = parent.pos() + QPointF(220, -60 + 70 * n)
        child = self.add_node("Nuevo nodo", pos, parent)
        self.clearSelection()
        child.setSelected(True)
        return child


class MindMapView(QGraphicsView):
    def __init__(self, scene: MindMapScene) -> None:
        super().__init__(scene)
        self.setRenderHint(QPainter.Antialiasing)
        self.setDragMode(QGraphicsView.RubberBandDrag)
        self.setTransformationAnchor(QGraphicsView.AnchorUnderMouse)

    def wheelEvent(self, event):  # noqa: N802 (API de Qt)
        factor = 1.15 if event.angleDelta().y() > 0 else 1 / 1.15
        self.scale(factor, factor)


class MainWindow(QMainWindow):
    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle(f"MindWeaver 2 — v{__version__}")
        self.resize(1200, 800)
        self.scene = MindMapScene()
        self.view = MindMapView(self.scene)
        self.setCentralWidget(self.view)
        self.view.centerOn(self.scene.root)

        add = QAction("Agregar hijo", self)
        add.setShortcut("Tab")
        add.triggered.connect(self.scene.add_child_to_selected)
        toolbar = self.addToolBar("Principal")
        toolbar.addAction(add)
        self.statusBar().showMessage("Tab: agregar nodo hijo · rueda: zoom · doble clic en el texto: editar")


def main(argv: list[str] | None = None) -> int:
    app = QApplication(argv if argv is not None else sys.argv)
    app.setApplicationName("MindWeaver 2")
    window = MainWindow()
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
