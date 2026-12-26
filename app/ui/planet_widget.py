"""任务星球：替代 checkbox 的发光行星控件。"""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QColor, QPainter, QRadialGradient
from PyQt6.QtWidgets import QWidget


class PlanetWidget(QWidget):
    """未开始灰蓝 · 悬停淡紫脉冲 · 完成金色恒星。"""

    toggled = pyqtSignal(bool)

    PENDING = QColor(100, 130, 180)
    ACTIVE = QColor(160, 120, 220)
    DONE = QColor(255, 210, 80)
    DONE_GLOW = QColor(255, 230, 140)

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setFixedSize(22, 22)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self._checked = False
        self._hover = False
        self._active = False
        self._pulse = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_pulse)
        self._timer.start(40)

    def isChecked(self) -> bool:
        return self._checked

    def setChecked(self, checked: bool) -> None:
        if self._checked != checked:
            self._checked = checked
            self.toggled.emit(self._checked)
            self.update()

    def set_active(self, active: bool) -> None:
        self._active = active
        self.update()

    def _on_pulse(self) -> None:
        if self._checked:
            return
        self._pulse = (self._pulse + 0.04) % math.tau
        if self._hover or self._active:
            self.update()

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            self.setChecked(not self._checked)
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        cx, cy = self.width() / 2, self.height() / 2

        if self._checked:
            pulse = 1.0 + math.sin(self._pulse * 2) * 0.08
            r = 7 * pulse
            glow = QRadialGradient(cx, cy, r * 2.2)
            glow.setColorAt(0.0, self.DONE)
            glow.setColorAt(0.45, self.DONE_GLOW)
            c0 = QColor(self.DONE_GLOW)
            c0.setAlpha(60)
            glow.setColorAt(1.0, c0)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(glow)
            painter.drawEllipse(QPointF(cx, cy), r * 2.0, r * 2.0)
            painter.setBrush(self.DONE)
            painter.drawEllipse(QPointF(cx, cy), r, r)
        else:
            pulse_amt = 0.0
            if self._hover or self._active:
                pulse_amt = math.sin(self._pulse) * 0.15 + 0.1
            r = 6 + pulse_amt
            base = self.ACTIVE if (self._hover or self._active) else self.PENDING
            rg = QRadialGradient(cx - 1.5, cy - 1.5, r * 1.6)
            lighter = QColor(base)
            lighter.setAlpha(255)
            darker = QColor(base.darker(130))
            rg.setColorAt(0.0, lighter)
            rg.setColorAt(0.7, base)
            rg.setColorAt(1.0, darker)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(rg)
            painter.drawEllipse(QPointF(cx, cy), r, r)

        painter.end()
