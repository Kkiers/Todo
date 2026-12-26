"""水墨雾感边缘：蜿蜒深浅、像云一样晕开的窗口轮廓。"""

from __future__ import annotations

import math

from PyQt6.QtCore import QPointF, QRect, QRectF, Qt
from PyQt6.QtGui import QBrush, QColor, QLinearGradient, QPainter, QPainterPath, QPen, QRadialGradient

# 与深空 / 玻璃 tint 同源
INK_DEEP = (11, 16, 38)
INK_MID = (28, 42, 88)
INK_LIGHT = (72, 92, 150)
INK_WISP = (160, 180, 220)


def _lerp(a: float, b: float, t: float) -> float:
    return a + (b - a) * t


def _wave(offset: float, phase: float, freq: float = 2.4) -> float:
    return (
        math.sin(offset * freq + phase) * 0.55
        + math.sin(offset * freq * 1.7 + phase * 1.3) * 0.30
        + math.cos(offset * freq * 0.6 + phase * 0.8) * 0.15
    )


def _as_rectf(rect: QRectF | QRect) -> QRectF:
    return rect if isinstance(rect, QRectF) else QRectF(rect)


def build_wavy_path(
    rect: QRectF | QRect,
    *,
    amplitude: float = 6.0,
    phase: float = 0.0,
    inset: float = 0.0,
    samples: int = 36,
) -> QPainterPath:
    """沿矩形四边生成蜿蜒闭合路径。"""
    r = _as_rectf(rect).adjusted(inset, inset, -inset, -inset)
    x0, y0, x1, y1 = r.left(), r.top(), r.right(), r.bottom()
    w = max(r.width(), 1.0)
    h = max(r.height(), 1.0)
    amp_x = amplitude * min(1.0, w / 280.0)
    amp_y = amplitude * min(1.0, h / 400.0)

    path = QPainterPath()

    def top_y(t: float) -> float:
        return y0 + amp_y * _wave(t * 3.2, phase)

    def right_x(t: float) -> float:
        return x1 + amp_x * _wave(t * 3.2 + 1.0, phase + 0.6)

    def bottom_y(t: float) -> float:
        return y1 + amp_y * _wave(t * 3.2 + 2.0, phase + 1.2)

    def left_x(t: float) -> float:
        return x0 + amp_x * _wave(t * 3.2 + 3.0, phase + 1.8)

    path.moveTo(x0, top_y(0.0))
    for i in range(1, samples + 1):
        t = i / samples
        path.lineTo(_lerp(x0, x1, t), top_y(t))
    for i in range(1, samples + 1):
        t = i / samples
        path.lineTo(right_x(t), _lerp(y0, y1, t))
    for i in range(1, samples + 1):
        t = i / samples
        path.lineTo(_lerp(x1, x0, t), bottom_y(t))
    for i in range(1, samples + 1):
        t = i / samples
        path.lineTo(left_x(t), _lerp(y1, y0, t))
    path.closeSubpath()
    return path


def _sample_path_points(path: QPainterPath, count: int) -> list[QPointF]:
    length = path.length()
    if length <= 0:
        return []
    return [path.pointAtPercent(i / count) for i in range(count)]


def _ink_color(rgb: tuple[int, int, int], alpha: int) -> QColor:
    r, g, b = rgb
    return QColor(r, g, b, max(0, min(255, alpha)))


def _paint_fog_layers(
    painter: QPainter,
    rect: QRectF,
    phase: float,
    opacity: float,
) -> None:
    """多层晕染：由外向内，深浅交替。"""
    layers = (
        (34, INK_WISP, 0.35, 10.0),
        (26, INK_LIGHT, 0.55, 7.5),
        (18, INK_MID, 0.75, 5.5),
        (10, INK_DEEP, 0.95, 3.5),
    )
    painter.setPen(Qt.PenStyle.NoPen)
    for expand, rgb, depth, amp in layers:
        path = build_wavy_path(
            rect,
            amplitude=amp,
            phase=phase * (0.9 + depth * 0.15),
            inset=-expand,
        )
        alpha = int((14 + depth * 22) * opacity)
        painter.setBrush(_ink_color(rgb, alpha))
        painter.drawPath(path)


def _paint_edge_clouds(
    painter: QPainter,
    rect: QRectF,
    phase: float,
    opacity: float,
) -> None:
    """沿轮廓撒水墨雾团，形成深深浅浅的云感。"""
    outer = build_wavy_path(rect, amplitude=8.0, phase=phase, inset=-4)
    points = _sample_path_points(outer, 48)
    painter.setPen(Qt.PenStyle.NoPen)

    for i, pt in enumerate(points):
        t = i / max(len(points) - 1, 1)
        breath = 0.35 + 0.65 * (math.sin(t * math.tau * 2.1 + phase * 1.4) * 0.5 + 0.5)
        depth = 0.4 + 0.6 * (math.sin(t * math.tau * 3.3 + phase * 0.7 + i * 0.2) * 0.5 + 0.5)

        if depth < 0.45:
            rgb = INK_WISP
        elif depth < 0.72:
            rgb = INK_LIGHT
        else:
            rgb = INK_MID

        radius = 10.0 + breath * 22.0
        alpha = int((10 + depth * 38 + breath * 18) * opacity)
        rg = QRadialGradient(pt, radius)
        core = _ink_color(rgb, alpha)
        fade = _ink_color(rgb, 0)
        rg.setColorAt(0.0, core)
        rg.setColorAt(0.45, _ink_color(rgb, int(alpha * 0.55)))
        rg.setColorAt(1.0, fade)
        painter.setBrush(QBrush(rg))
        painter.drawEllipse(pt, radius, radius * (0.75 + breath * 0.35))


def _paint_inner_glass(
    painter: QPainter,
    rect: QRectF,
    phase: float,
    opacity: float,
    hover: bool,
) -> None:
    """面板内侧玻璃：核心可读，边缘仍带一点雾。"""
    path = build_wavy_path(rect, amplitude=4.5, phase=phase * 0.85, inset=2)
    glass_alpha = int(24 + opacity * 38)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(_ink_color(INK_DEEP, glass_alpha))
    painter.drawPath(path)

    highlight = int(5 + opacity * 5)
    top_grad_path = build_wavy_path(rect, amplitude=3.5, phase=phase * 0.7, inset=3)
    # 顶部淡高光
    bounds = top_grad_path.boundingRect()

    lg = QLinearGradient(bounds.topLeft(), bounds.bottomLeft())
    lg.setColorAt(0.0, QColor(255, 255, 255, highlight))
    lg.setColorAt(0.35, QColor(255, 255, 255, max(0, highlight // 2)))
    lg.setColorAt(1.0, QColor(255, 255, 255, 0))
    painter.setBrush(lg)
    painter.drawPath(top_grad_path)

    border_alpha = 42 if not hover else 62
    painter.setBrush(Qt.BrushStyle.NoBrush)
    edge = build_wavy_path(rect, amplitude=5.0, phase=phase, inset=1.5)
    painter.setPen(QPen(QColor(255, 255, 255, border_alpha), 1.2))
    painter.drawPath(edge)

    if hover:
        glow = build_wavy_path(rect, amplitude=6.0, phase=phase + 0.3, inset=-1)
        painter.setPen(QPen(QColor(126, 180, 255, 38), 2.0))
        painter.drawPath(glow)


def paint_ink_fog_outer(
    painter: QPainter,
    rect: QRectF | QRect,
    *,
    phase: float = 0.0,
    opacity: float = 0.92,
) -> None:
    """外层雾晕：在面板外围，像水墨晕开。"""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    rf = _as_rectf(rect)
    _paint_fog_layers(painter, rf, phase, opacity)
    _paint_edge_clouds(painter, rf, phase, opacity)
    painter.restore()


def paint_ink_fog_inner(
    painter: QPainter,
    rect: QRectF | QRect,
    *,
    phase: float = 0.0,
    opacity: float = 0.92,
    hover: bool = False,
) -> None:
    """内侧玻璃：保证内容区可读。"""
    painter.save()
    painter.setRenderHint(QPainter.RenderHint.Antialiasing)
    _paint_inner_glass(painter, _as_rectf(rect), phase, opacity, hover)
    painter.restore()


def paint_ink_fog_panel(
    painter: QPainter,
    rect: QRectF | QRect,
    *,
    phase: float = 0.0,
    opacity: float = 0.92,
    hover: bool = False,
) -> None:
    """绘制整块水墨雾感面板（由外向内）。"""
    paint_ink_fog_outer(painter, rect, phase=phase, opacity=opacity)
    paint_ink_fog_inner(painter, rect, phase=phase, opacity=opacity, hover=hover)

