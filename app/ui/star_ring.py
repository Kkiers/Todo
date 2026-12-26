"""AI 分解时的旋转星环加载动画。"""

from __future__ import annotations

import math

from PyQt6.QtCore import Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QWidget


class StarRingOverlay(QWidget):
    """面板中央旋转星环，约 3 秒。"""

    DURATION_MS = 3000

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.hide()
        self._angle = 0.0
        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)

    def start(self) -> None:
        self._angle = 0.0
        self.show()
        self.raise_()
        self._timer.start(33)

    def stop(self) -> None:
        self._timer.stop()
        self.hide()

    def _tick(self) -> None:
        self._angle = (self._angle + 2.5) % 360
        self.update()

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2
        r = min(self.width(), self.height()) * 0.12

        for i in range(3):
            radius = r + i * 8
            alpha = 180 - i * 40
            pen = QPen(QColor(180, 200, 255, alpha), 1.5 - i * 0.2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            start = int((self._angle + i * 40) * 16)
            span = int(120 * 16)
            painter.drawArc(
                int(cx - radius),
                int(cy - radius),
                int(radius * 2),
                int(radius * 2),
                start,
                span,
            )

        for i in range(6):
            a = math.radians(self._angle + i * 60)
            px = cx + math.cos(a) * (r + 14)
            py = cy + math.sin(a) * (r + 14)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(QColor(255, 220, 120, 200))
            painter.drawEllipse(int(px - 2), int(py - 2), 4, 4)

        painter.end()
