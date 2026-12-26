"""GalaxyBackgroundWidget：深空背景引擎（粒子 / 星云 / 银河）。"""

from __future__ import annotations

import math
import random
from dataclasses import dataclass
from pathlib import Path
from PyQt6.QtGui import QPixmap

from PyQt6.QtCore import QPointF, Qt, QTimer
from PyQt6.QtGui import (
    QBrush,
    QColor,
    QLinearGradient,
    QPainter,
    QPainterPath,
    QPen,
    QRadialGradient,
)
from PyQt6.QtWidgets import QWidget

# ── 色板 ──────────────────────────────────────────────────────────────────────
SKY_TOP = QColor(0x0B, 0x10, 0x26)
SKY_MID = QColor(0x14, 0x1B, 0x3A)
SKY_BOTTOM = QColor(0x1A, 0x24, 0x55)

NEBULA_CYCLE_S = 30.0
TICK_MS = 33
TICK_DT = TICK_MS / 1000.0

PARTICLE_SIZES = (0.8, 1.0, 1.2, 1.5, 2.0, 1.4, 0.3, 0.5)
MOUSE_INFLUENCE_R = 220.0
MOUSE_GLOW_R = 180.0


@dataclass
class StarParticle:
    """星尘粒子。"""

    base_x: float
    base_y: float
    size: float
    alpha: int
    drift_phase: float
    drift_speed: float
    x: float = 0.0
    y: float = 0.0
    vx: float = 0.0
    vy: float = 0.0
    flash: float = 0.0


@dataclass
class NebulaCloud:
    """缓慢漂移的星云团。"""

    cx: float
    cy: float
    radius: float
    color: QColor
    phase: float
    drift_x: float
    drift_y: float
    aspect: float = 0.75


@dataclass
class MeteorState:
    x: float
    y: float
    vx: float
    vy: float
    life: float = 1.0


@dataclass
class GalaxyConfig:
    """背景可调参数。"""

    particle_density: float = 3.5
    nebula_count: int = 5
    milky_way_opacity: float = 0.07
    nebula_cycle_s: float = NEBULA_CYCLE_S


class GalaxyBackgroundWidget(QWidget):
    """
    窗口最底层背景组件。

    职责（绘制顺序）：
      1. 深空渐变
      2. 星云（QTimer 驱动缓慢流动）
      3. 银河带
      4. 星尘粒子（鼠标交互 + 完成眨眼）
      5. 流星（可选叠加）
    """

    def __init__(self, parent: QWidget | None = None, config: GalaxyConfig | None = None):
        super().__init__(parent)
        self.starfield = QPixmap(str(Path(__file__).with_name("stardust.png")))
        self._cfg = config or GalaxyConfig()
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

        self._time = 0.0
        self._mouse = QPointF(-9999.0, -9999.0)
        self._brightness = 1.0
        self._input_glow = 0.0

        self._particles: list[StarParticle] = []
        self._nebulae: list[NebulaCloud] = []
        self._meteor: MeteorState | None = None

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._on_tick)
        self._timer.start(TICK_MS)

    # ── 公开 API ──────────────────────────────────────────────────────────────

    def set_animated(self, enabled: bool) -> None:
        if enabled and self.isVisible():
            if not self._timer.isActive():
                self._timer.start(TICK_MS)
        else:
            self._timer.stop()

    def showEvent(self, event) -> None:
        parent = self.parent()
        if parent and getattr(parent, "config", {}).get("scene_motion", True):
            self._timer.start(TICK_MS)
        super().showEvent(event)

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def set_mouse_local(self, pos: QPointF) -> None:
        self._mouse = pos

    def set_brightness(self, factor: float) -> None:
        self._brightness = max(0.8, min(1.4, factor))

    def set_input_glow(self, amount: float) -> None:
        self._input_glow = max(0.0, min(1.0, amount))

    def flash_near(self, local_x: float, local_y: float, radius: float = 80.0) -> None:
        """完成任务：附近粒子短暂高亮（星星眨眼）。"""
        r_sq = radius * radius
        for p in self._particles:
            dx = p.x - local_x
            dy = p.y - local_y
            if dx * dx + dy * dy < r_sq:
                p.flash = 1.0

    def trigger_meteor(self) -> None:
        """星系全部完成：流星划过。"""
        w, h = self.width(), self.height()
        if w < 1 or h < 1:
            return
        self._meteor = MeteorState(
            x=-20.0,
            y=h * 0.85,
            vx=w * 0.018,
            vy=-h * 0.012,
        )

    # ── 生命周期 ────────────────────────────────────────────────────────────

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._rebuild_particles()
        self._rebuild_nebulae()

    # ── QTimer 驱动 ───────────────────────────────────────────────────────────

    def _on_tick(self) -> None:
        self._time += TICK_DT
        w, h = self.width(), self.height()
        if w < 1 or h < 1:
            return

        self._update_particles(w, h)
        self._update_meteor(w)
        self.update()

    def _update_particles(self, w: float, h: float) -> None:
        mx, my = self._mouse.x(), self._mouse.y()
        has_mouse = 0.0 <= mx <= w and 0.0 <= my <= h

        for p in self._particles:
            t = self._time * p.drift_speed + p.drift_phase
            p.x = p.base_x * w + math.sin(t) * 6.0 + math.cos(t * 0.7) * 4.0
            p.y = p.base_y * h + math.cos(t * 0.8) * 5.0 + math.sin(t * 0.5) * 3.0

            if has_mouse:
                dx = p.x - mx
                dy = p.y - my
                dist_sq = dx * dx + dy * dy
                max_r = MOUSE_INFLUENCE_R
                if 1.0 < dist_sq < max_r * max_r:
                    dist = math.sqrt(dist_sq)
                    force = (max_r - dist) / max_r * 2.4
                    p.vx += (dx / dist) * force
                    p.vy += (dy / dist) * force

            p.vx *= 0.88
            p.vy *= 0.88
            p.x += p.vx
            p.y += p.vy

            if p.flash > 0.0:
                p.flash = max(0.0, p.flash - 0.06)

    def _update_meteor(self, w: float) -> None:
        if not self._meteor:
            return
        m = self._meteor
        m.x += m.vx
        m.y += m.vy
        m.life -= 0.025
        if m.life <= 0.0 or m.x > w + 40.0:
            self._meteor = None

    # ── 初始化 ────────────────────────────────────────────────────────────────

    def _rebuild_particles(self) -> None:
        w = max(self.width(), 1)
        h = max(self.height(), 1)
        count = max(100, int(w * h / 850 * self._cfg.particle_density))
        self._particles = []
        for _ in range(count):
            x = random.uniform(0, w)
            y = random.uniform(0, h)
            self._particles.append(
                StarParticle(
                    base_x=x / w,
                    base_y=y / h,
                    x=x,
                    y=y,
                    size=random.choice(PARTICLE_SIZES),
                    alpha=random.randint(110, 245),
                    drift_phase=random.uniform(0, math.tau),
                    drift_speed=random.uniform(0.3, 0.9),
                )
            )

    def _rebuild_nebulae(self) -> None:
        w = max(self.width(), 1)
        h = max(self.height(), 1)
        palette = [
            QColor(80, 60, 180, 35),
            QColor(40, 80, 200, 30),
            QColor(120, 50, 160, 28),
            QColor(30, 100, 180, 25),
            QColor(90, 40, 140, 22),
        ]
        self._nebulae = [
            NebulaCloud(
                cx=random.uniform(0.12, 0.88) * w,
                cy=random.uniform(0.08, 0.92) * h,
                radius=random.uniform(0.32, 0.58) * min(w, h),
                color=random.choice(palette),
                phase=random.uniform(0, math.tau),
                drift_x=random.uniform(-0.08, 0.08),
                drift_y=random.uniform(-0.06, 0.06),
                aspect=random.uniform(0.65, 0.85),
            )
            for _ in range(self._cfg.nebula_count)
        ]

    # ── QPainter 绘制 ─────────────────────────────────────────────────────────

    def paintEvent(self, event) -> None:
        w, h = self.width(), self.height()
        if w < 2 or h < 2:
            return

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        br = self._brightness
        painter.drawPixmap(self.rect(), self.starfield)
        self._paint_nebulae(painter, w, h, br)
        self._paint_milky_way(painter, w, h, br)
        self._paint_particles(painter, br)
        painter.save()
        for lane in range(6):
            age = (self._time*(.22+lane*.016)+lane*.618)%1
            left = (w*(.25+(lane*.131)% .71))-age*w*.25
            top = h*(.12+(lane*.173)% .7)+age*h*.13
            head = QPointF(left,top)
            tail = head + QPointF(w*.064,-h*.029)
            gradient = QLinearGradient(head,tail)
            gradient.setColorAt(0,QColor(243,232,255))
            gradient.setColorAt(1,QColor(166,193,255,0))
            painter.setOpacity(math.sin(age*math.pi)**2)
            painter.setPen(QPen(QBrush(gradient),1.6))
            painter.drawLine(head,tail)
        painter.restore()
        self._paint_mouse_glow(painter, w, h, br)
        if self._meteor:
            self._paint_meteor(painter, self._meteor)

        painter.end()

    def _paint_sky(self, painter: QPainter, w: float, h: float, br: float) -> None:
        grad = QLinearGradient(0, 0, 0, h)
        grad.setColorAt(0.0, _brighten(SKY_TOP, br))
        grad.setColorAt(0.55, _brighten(SKY_MID, br))
        grad.setColorAt(1.0, _brighten(SKY_BOTTOM, br))
        painter.fillRect(self.rect(), grad)

    def _paint_nebulae(self, painter: QPainter, w: float, h: float, br: float) -> None:
        cycle = (self._time % self._cfg.nebula_cycle_s) / self._cfg.nebula_cycle_s * math.tau
        glow_boost = 1.0 + self._input_glow * 0.4

        painter.setPen(Qt.PenStyle.NoPen)
        for cloud in self._nebulae:
            ox = math.sin(cycle + cloud.phase) * cloud.drift_x * w
            oy = math.cos(cycle * 0.85 + cloud.phase) * cloud.drift_y * h
            cx, cy = cloud.cx + ox, cloud.cy + oy

            rg = QRadialGradient(cx, cy, cloud.radius)
            core = QColor(cloud.color)
            core.setAlpha(int(core.alpha() * br * glow_boost))
            rg.setColorAt(0.0, core)
            fade = QColor(core)
            fade.setAlpha(0)
            rg.setColorAt(1.0, fade)

            painter.setBrush(QBrush(rg))
            painter.drawEllipse(
                QPointF(cx, cy),
                cloud.radius,
                cloud.radius * cloud.aspect,
            )

    def _paint_milky_way(self, painter: QPainter, w: float, h: float, br: float) -> None:
        """左下 → 右上的淡淡银河带。"""
        path = QPainterPath()
        path.moveTo(-w * 0.05, h * 1.05)
        path.quadTo(w * 0.35, h * 0.55, w * 0.55, h * 0.35)
        path.quadTo(w * 0.75, h * 0.18, w * 1.08, -h * 0.05)

        base_alpha = int(255 * self._cfg.milky_way_opacity * br)
        lg = QLinearGradient(0, h, w, 0)
        lg.setColorAt(0.0, QColor(180, 190, 255, 0))
        lg.setColorAt(0.35, QColor(200, 210, 255, base_alpha))
        lg.setColorAt(0.55, QColor(220, 225, 255, int(base_alpha * 1.3)))
        lg.setColorAt(0.75, QColor(200, 210, 255, base_alpha))
        lg.setColorAt(1.0, QColor(180, 190, 255, 0))

        pen = QPen(QBrush(lg), 28)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)
        painter.drawPath(path)

    def _paint_particles(self, painter: QPainter, br: float) -> None:
        mx, my = self._mouse.x(), self._mouse.y()
        w, h = self.width(), self.height()
        has_mouse = 0.0 <= mx <= w and 0.0 <= my <= h
        influence_sq = MOUSE_INFLUENCE_R * MOUSE_INFLUENCE_R

        painter.setPen(Qt.PenStyle.NoPen)
        for p in self._particles:
            alpha = p.alpha
            size = p.size
            if p.flash > 0.0:
                alpha = min(255, int(alpha + p.flash * 200))
            if has_mouse:
                dx = p.x - mx
                dy = p.y - my
                dist_sq = dx * dx + dy * dy
                if dist_sq < influence_sq:
                    dist = math.sqrt(dist_sq) if dist_sq > 0.01 else 0.01
                    proximity = 1.0 - dist / MOUSE_INFLUENCE_R
                    alpha = min(255, int(alpha + proximity * 120))
                    size += proximity * 1.8
            color = QColor(220, 230, 255, int(alpha * br))
            painter.setBrush(color)
            painter.drawEllipse(QPointF(p.x, p.y), size, size)

    def _paint_mouse_glow(self, painter: QPainter, w: float, h: float, br: float) -> None:
        mx, my = self._mouse.x(), self._mouse.y()
        if not (0.0 <= mx <= w and 0.0 <= my <= h):
            return

        glow = QRadialGradient(mx, my, MOUSE_GLOW_R)
        glow.setColorAt(0.0, QColor(200, 220, 255, int(55 * br)))
        glow.setColorAt(0.35, QColor(140, 170, 255, int(28 * br)))
        glow.setColorAt(0.7, QColor(90, 120, 220, int(10 * br)))
        glow.setColorAt(1.0, QColor(90, 120, 220, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(mx, my), MOUSE_GLOW_R, MOUSE_GLOW_R)

        core = QRadialGradient(mx, my, 14)
        core.setColorAt(0.0, QColor(255, 255, 255, int(90 * br)))
        core.setColorAt(0.5, QColor(200, 220, 255, int(40 * br)))
        core.setColorAt(1.0, QColor(200, 220, 255, 0))
        painter.setBrush(core)
        painter.drawEllipse(QPointF(mx, my), 14, 14)

    def _paint_meteor(self, painter: QPainter, m: MeteorState) -> None:
        life = m.life
        tail_len = 55.0 * life
        speed = math.hypot(m.vx, m.vy) or 1.0
        tx = m.x - m.vx / speed * tail_len
        ty = m.y - m.vy / speed * tail_len

        lg = QLinearGradient(m.x, m.y, tx, ty)
        lg.setColorAt(0.0, QColor(255, 255, 255, int(220 * life)))
        lg.setColorAt(0.4, QColor(180, 200, 255, int(120 * life)))
        lg.setColorAt(1.0, QColor(180, 200, 255, 0))

        pen = QPen(QBrush(lg), 2.5)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        painter.setPen(pen)
        painter.drawLine(QPointF(m.x, m.y), QPointF(tx, ty))

        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(255, 255, 255, int(240 * life)))
        painter.drawEllipse(QPointF(m.x, m.y), 2.5, 2.5)


def _brighten(c: QColor, factor: float) -> QColor:
    return QColor(
        min(255, int(c.red() * factor)),
        min(255, int(c.green() * factor)),
        min(255, int(c.blue() * factor)),
        c.alpha(),
    )
