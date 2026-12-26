"""完成任务庆祝特效：超新星爆发（宇宙主题）。"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any, Callable

from PyQt6.QtCore import QPoint, QPointF, QRect, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget

from app.ui import theme

MAX_ACTIVE_OVERLAYS = 2
_active_overlays: list["SupernovaOverlay"] = []


@dataclass
class Spark:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    size: float
    color: QColor


def _spawn_supernova(origin: QPointF) -> list[Spark]:
    sparks: list[Spark] = []
    colors = [
        QColor(255, 220, 100),
        QColor(255, 240, 180),
        QColor(255, 255, 255),
        QColor(200, 220, 255),
    ]
    for _ in range(16):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(1.5, 4.5)
        life = random.uniform(0.35, 0.75)
        sparks.append(
            Spark(
                x=origin.x(),
                y=origin.y(),
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                life=life,
                max_life=life,
                size=random.uniform(1.0, 2.5),
                color=random.choice(colors),
            )
        )
    return sparks


class SupernovaOverlay(QWidget):
    """超新星：0.8 秒克制爆发。"""

    DURATION = 0.8

    def __init__(self, origin: QPoint, palette: dict[str, Any]):
        super().__init__(None)
        self._sparks: list[Spark] = []
        self._elapsed = 0.0
        self._core_flash = 1.0

        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
            | Qt.WindowType.WindowTransparentForInput
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setAttribute(Qt.WidgetAttribute.WA_ShowWithoutActivating)

        screen = QApplication.screenAt(origin)
        geom = screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)
        self.setGeometry(geom)

        local = QPointF(origin.x() - geom.x(), origin.y() - geom.y())
        self._origin = local
        self._sparks = _spawn_supernova(local)
        self._palette = palette

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)
        self.show()

    def _tick(self) -> None:
        dt = 0.016
        self._elapsed += dt
        self._core_flash = max(0, self._core_flash - dt * 2.5)

        alive: list[Spark] = []
        for s in self._sparks:
            s.life -= dt
            if s.life <= 0:
                continue
            s.vx *= 0.94
            s.vy = s.vy * 0.94 + 0.06
            s.x += s.vx
            s.y += s.vy
            alive.append(s)
        self._sparks = alive
        self.update()

        if self._elapsed >= self.DURATION:
            self._timer.stop()
            self.close()
            self.deleteLater()
            if self in _active_overlays:
                _active_overlays.remove(self)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if self._core_flash > 0:
            rg = QRadialGradient(self._origin, 18)
            gold = QColor(255, 220, 100, int(180 * self._core_flash))
            rg.setColorAt(0.0, gold)
            c1 = QColor(255, 220, 100, 0)
            rg.setColorAt(1.0, c1)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(rg)
            painter.drawEllipse(self._origin, 20, 20)

        for s in self._sparks:
            alpha = max(0, min(255, int(255 * (s.life / s.max_life))))
            c = QColor(s.color)
            c.setAlpha(alpha)
            painter.setPen(Qt.PenStyle.NoPen)
            painter.setBrush(c)
            painter.drawEllipse(QPointF(s.x, s.y), s.size, s.size)

        painter.end()


def celebrate_at(
    global_pos: QPoint,
    *,
    enabled: bool = True,
    style: str = "both",
    theme_name: str = "cosmos",
    on_flash: Callable[[], None] | None = None,
) -> None:
    """在屏幕坐标处播放超新星庆祝。"""
    if not enabled or style == "off":
        return

    if on_flash:
        on_flash()

    _active_overlays[:] = [o for o in _active_overlays if o.isVisible()]
    if len(_active_overlays) >= MAX_ACTIVE_OVERLAYS:
        oldest = _active_overlays.pop(0)
        oldest.close()
        oldest.deleteLater()

    palette = theme.get_palette(theme_name)
    overlay = SupernovaOverlay(global_pos, palette)
    _active_overlays.append(overlay)
