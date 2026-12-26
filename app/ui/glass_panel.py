"""悬浮玻璃面板：星河主题下水墨雾感蜿蜒边缘。"""

from __future__ import annotations

import time

from PyQt6.QtCore import Qt, QTimer, QRectF
from PyQt6.QtGui import QPainter
from PyQt6.QtWidgets import QFrame, QWidget

from app.ui.ink_fog_edge import paint_ink_fog_inner, paint_ink_fog_outer


class InkFogOverlay(QWidget):
    """窗口级外层水墨雾：在面板下方，向四周晕开。"""

    BLEED = 36

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._phase = 0.0
        self._opacity = 0.92

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(60)

    def set_opacity(self, opacity: float) -> None:
        self._opacity = max(0.5, min(1.0, opacity))
        self.update()

    def _tick(self) -> None:
        self._phase = time.time() * 0.12
        self.update()

    def sync_to_panel(self, panel: QWidget) -> None:
        if not panel:
            return
        pr = panel.geometry()
        b = self.BLEED
        self.setGeometry(pr.adjusted(-b, -b, b, b))
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        b = self.BLEED
        rect = QRectF(self.rect().adjusted(b, b, -b, -b))
        paint_ink_fog_outer(
            painter,
            rect,
            phase=self._phase,
            opacity=self._opacity,
        )
        painter.end()


class GlassPanel(QFrame):
    """Vision Pro 风格玻璃拟态 + 水墨雾边。"""

    RADIUS = 28

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setObjectName("panel")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self._hover = False
        self._opacity = 0.92
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(60)

    def set_glass_opacity(self, opacity: float) -> None:
        self._opacity = max(0.5, min(1.0, opacity))
        self.update()

    def _tick(self) -> None:
        self._phase = time.time() * 0.12
        self.update()

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        rect = QRectF(self.rect().adjusted(1, 1, -1, -1))
        paint_ink_fog_inner(
            painter,
            rect,
            phase=self._phase,
            opacity=self._opacity,
            hover=self._hover,
        )
        painter.end()
        super().paintEvent(event)
