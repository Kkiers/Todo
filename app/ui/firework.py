"""完成任务庆祝特效：简约烟花 / 彩屑飘落。"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from typing import Any

from PyQt6.QtCore import QPoint, QPointF, QRect, Qt, QTimer
from PyQt6.QtGui import QColor, QPainter, QPen
from PyQt6.QtWidgets import QApplication, QWidget

from app.ui import theme

MAX_ACTIVE_OVERLAYS = 2
_active_overlays: list["FireworkOverlay"] = []


@dataclass
class Particle:
    x: float
    y: float
    vx: float
    vy: float
    life: float
    max_life: float
    color: QColor
    size: float
    shape: str
    angle: float = 0.0
    spin: float = 0.0
    drag: float = 0.98


def _palette_colors(palette: dict[str, Any]) -> list[QColor]:
    accent = QColor(palette["accent"])
    return [
        accent,
        QColor(255, 214, 90),
        QColor(255, 255, 255),
        QColor(255, 130, 170),
        QColor(110, 210, 150),
        QColor(170, 140, 255),
    ]


def _spawn_firework(origin: QPointF, colors: list[QColor]) -> list[Particle]:
    particles: list[Particle] = []
    for _ in range(28):
        angle = random.uniform(0, math.tau)
        speed = random.uniform(2.8, 6.5)
        life = random.uniform(0.55, 0.95)
        particles.append(
            Particle(
                x=origin.x(),
                y=origin.y(),
                vx=math.cos(angle) * speed,
                vy=math.sin(angle) * speed,
                life=life,
                max_life=life,
                color=random.choice(colors),
                size=random.uniform(1.5, 3.2),
                shape=random.choice(["dot", "spark"]),
                drag=0.96,
            )
        )
    return particles


def _spawn_confetti(origin: QPointF, colors: list[QColor]) -> list[Particle]:
    particles: list[Particle] = []
    for _ in range(38):
        angle = random.uniform(-2.4, -0.4)
        speed = random.uniform(2.0, 5.5)
        life = random.uniform(0.75, 1.25)
        particles.append(
            Particle(
                x=origin.x() + random.uniform(-16, 16),
                y=origin.y() + random.uniform(-6, 6),
                vx=math.cos(angle) * speed + random.uniform(-1.2, 1.2),
                vy=math.sin(angle) * speed,
                life=life,
                max_life=life,
                color=random.choice(colors),
                size=random.uniform(3.0, 6.0),
                shape="rect",
                angle=random.uniform(0, 360),
                spin=random.uniform(-9, 9),
                drag=0.99,
            )
        )
    return particles


class FireworkOverlay(QWidget):
    """全屏透明动画层，鼠标穿透。"""

    def __init__(self, origin: QPoint, effect_style: str, palette: dict[str, Any]):
        super().__init__(None)
        self._particles: list[Particle] = []
        self._elapsed = 0.0
        self._duration = 1.1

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
        colors = _palette_colors(palette)

        if effect_style in ("firework", "both"):
            self._particles.extend(_spawn_firework(local, colors))
        if effect_style in ("confetti", "both"):
            self._particles.extend(_spawn_confetti(local, colors))

        if effect_style == "both":
            self._duration = 1.25

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._tick)
        self._timer.start(16)

        self.show()

    def _tick(self) -> None:
        dt = 0.016
        self._elapsed += dt
        gravity = 0.18

        alive: list[Particle] = []
        for p in self._particles:
            p.life -= dt
            if p.life <= 0:
                continue
            p.vx *= p.drag
            p.vy = p.vy * p.drag + gravity
            p.x += p.vx
            p.y += p.vy
            p.angle += p.spin
            if p.shape == "confetti" or p.shape == "rect":
                p.vx += math.sin(self._elapsed * 8 + p.y * 0.05) * 0.04
            alive.append(p)

        self._particles = alive
        self.update()

        if not alive or self._elapsed >= self._duration:
            self._timer.stop()
            self.close()
            self.deleteLater()
            if self in _active_overlays:
                _active_overlays.remove(self)

    def paintEvent(self, event) -> None:
        if not self._particles:
            return
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        for p in self._particles:
            alpha = max(0, min(255, int(255 * (p.life / p.max_life))))
            color = QColor(p.color)
            color.setAlpha(alpha)

            if p.shape == "spark":
                painter.setPen(QPen(color, max(1.0, p.size * 0.8)))
                tail_x = p.x - p.vx * 2.2
                tail_y = p.y - p.vy * 2.2
                painter.drawLine(QPointF(p.x, p.y), QPointF(tail_x, tail_y))
            elif p.shape == "rect":
                painter.save()
                painter.translate(p.x, p.y)
                painter.rotate(p.angle)
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                w, h = p.size, p.size * 0.55
                painter.drawRect(QRect(int(-w / 2), int(-h / 2), int(w), int(h)))
                painter.restore()
            else:
                painter.setPen(Qt.PenStyle.NoPen)
                painter.setBrush(color)
                painter.drawEllipse(QPointF(p.x, p.y), p.size, p.size)


def celebrate_at(
    global_pos: QPoint,
    *,
    enabled: bool = True,
    style: str = "both",
    theme_name: str = "dark",
) -> None:
    """在屏幕坐标处播放庆祝动画。"""
    if not enabled or style == "off":
        return

    _active_overlays[:] = [o for o in _active_overlays if o.isVisible()]
    if len(_active_overlays) >= MAX_ACTIVE_OVERLAYS:
        oldest = _active_overlays.pop(0)
        oldest.close()
        oldest.deleteLater()

    palette = theme.get_palette(theme_name)
    overlay = FireworkOverlay(global_pos, style, palette)
    _active_overlays.append(overlay)
