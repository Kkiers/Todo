"""银河轨道进度：替代普通进度条。"""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPen
from PyQt6.QtWidgets import QWidget


class GalaxyOrbitProgress(QWidget):
    """○────●────○ 轨道节点，完成时节点亮起，全满时流光。"""

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedHeight(22)
        self._done = 0
        self._total = 0
        self._flow = 0.0
        self._all_done = False

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(50)

    def set_animated(self, enabled: bool) -> None:
        if enabled and self.isVisible():
            self._timer.start(50)
        else:
            self._timer.stop()

    def showEvent(self, event) -> None:
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        if not self._all_done:
            self._timer.stop()
        super().hideEvent(event)

    def set_progress(self, done: int, total: int) -> None:
        self._done = max(0, done)
        self._total = max(0, total)
        self._all_done = total > 0 and done >= total
        self.update()

    def _animate(self) -> None:
        if self._all_done:
            self._flow = (self._flow + 0.04) % 1.0
            self.update()

    def paintEvent(self, event) -> None:
        if self._total <= 0:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        w, h = self.width(), self.height()
        cy = h / 2
        margin = 14
        x0, x1 = margin, w - margin

        track_color = QColor(255, 255, 255, 25)
        painter.setPen(QPen(track_color, 1.5, Qt.PenStyle.SolidLine, Qt.PenCapStyle.RoundCap))
        painter.drawLine(int(x0), int(cy), int(x1), int(cy))

        n = self._total
        if n == 1:
            positions = [x0 + (x1 - x0) / 2]
        else:
            positions = [x0 + (x1 - x0) * i / (n - 1) for i in range(n)]

        for i, px in enumerate(positions):
            lit = i < self._done
            if lit:
                if self._all_done:
                    t = (self._flow + i / n) % 1.0
                    glow = 0.7 + math.sin(t * math.tau) * 0.3
                    color = QColor(255, 220, 100, int(200 * glow))
                else:
                    color = QColor(255, 210, 90, 200)
                painter.setPen(Qt.PenStyle.NoPen)
                rg = QLinearGradient(px - 4, cy - 4, px + 4, cy + 4)
                rg.setColorAt(0, color)
                c2 = QColor(color)
                c2.setAlpha(80)
                rg.setColorAt(1, c2)
                painter.setBrush(rg)
                painter.drawEllipse(QPointF(px, cy), 4.5, 4.5)
            else:
                painter.setPen(QPen(QColor(255, 255, 255, 50), 1))
                painter.setBrush(QColor(255, 255, 255, 15))
                painter.drawEllipse(QPointF(px, cy), 3, 3)

        if self._all_done and self._done > 0:
            lg = QLinearGradient(x0, cy, x1, cy)
            pos = self._flow
            lg.setColorAt(max(0, pos - 0.15), QColor(255, 220, 100, 0))
            lg.setColorAt(pos, QColor(255, 240, 160, 120))
            lg.setColorAt(min(1, pos + 0.15), QColor(255, 220, 100, 0))
            pen = QPen(QBrush(lg), 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(int(x0), int(cy), int(x1), int(cy))

        painter.end()
