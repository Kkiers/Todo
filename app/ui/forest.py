"""月光林地。静景缓存，只有萤火随时间变化。"""
import math
from functools import lru_cache
from pathlib import Path
from PyQt6.QtGui import QCursor, QRegion, QTransform

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPixmap, QPolygonF, QRadialGradient)
from PyQt6.QtWidgets import QWidget


@lru_cache(maxsize=1)
def canopy():
    return QPixmap(str(Path(__file__).with_name("canopy.png")))


@lru_cache(maxsize=16)
def woodland_edges(width, height, edge):
    if edge == "top":
        body = QPainterPath(QPointF(126, 0))
        body.lineTo(772, 0)
        body.cubicTo(833,0,861,42,854,195)
    else:
        body = QPainterPath(QPointF(135, 55))
        body.cubicTo(310,25,600,47,769,67)
        body.quadTo(869,73,854,195)
    body.cubicTo(833,377,869,570,841,672)
    body.quadTo(825,755,749,751)
    body.cubicTo(515,744,301,766,140,735)
    body.quadTo(49,721,59,624)
    body.cubicTo(74,430,44,310,61,168)
    if edge == "top":
        body.cubicTo(58,75,58,0,126,0)
    else:
        body.quadTo(61,65,135,55)
    body.closeSubpath()
    # Extend the scene to the docking edge while keeping foliage upright.
    seams = {"bottom": QRectF(135,713,618,87),
             "left": QRectF(0,160,80,474), "right": QRectF(824,160,76,474)}
    seam = QPainterPath()
    if edge in seams:
        seam.addRoundedRect(seams[edge].adjusted(-2,-2,2,2),2,2)
    body = QTransform.fromScale(width/900,height/800).map(body.united(seam))
    region = QRegion(body.toFillPolygon().toPolygon())
    leaves = canopy().scaled(width,height,Qt.AspectRatioMode.IgnoreAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)
    region = region.united(QRegion(leaves.mask()))
    return body, region


def forest_outline(w, h, organic, edge="right"):
    if organic:
        path = QPainterPath()
        path.addRegion(woodland_edges(w,h,edge)[1])
        return path
    path = QPainterPath()
    path.addRoundedRect(QRectF(0,0,w,h),22,22)
    return path


def cosmos_outline(w, h, flowing, edge=None):
    """星河主题使用流动、轻盈的波纹轮廓。"""
    path = QPainterPath()
    if not flowing:
        path.addRoundedRect(QRectF(0, 0, w, h), 22, 22)
        return path
    if edge == "top":
        path.moveTo(38, 0)
        path.lineTo(w-38, 0)
        path.quadTo(w-5, 0, w-5, 42)
    else:
        path.moveTo(38, 5)
        path.cubicTo(w*.30, 17, w*.63, -2, w-38, 6)
        path.quadTo(w-4, 8, w-5, 42)
    for inset, ratio in [(25,.18),(4,.30),(28,.43),(5,.56),(24,.70),(5,.84),(18,.94)]:
        previous = path.currentPosition()
        target = QPointF(w-inset, h*ratio)
        middle = (previous.y()+target.y())/2
        path.cubicTo(previous.x(), middle, target.x(), middle, target.x(), target.y())
    path.cubicTo(w-5, h, w*.72, h-3, w*.50, h-2)
    path.cubicTo(w*.28, h-2, 5, h, 5, h*.93)
    for inset, ratio in [(22,.82),(4,.69),(26,.55),(6,.40),(23,.26),(7,.12)]:
        previous = path.currentPosition()
        target = QPointF(inset, h*ratio)
        middle = (previous.y()+target.y())/2
        path.cubicTo(previous.x(), middle, target.x(), middle, target.x(), target.y())
    upper = 0 if edge == "top" else 5
    path.quadTo(10, upper, 38, upper)
    path.closeSubpath()
    return path


outline = forest_outline

def glow(p, x, y, radius, color):
    gradient = QRadialGradient(QPointF(x, y), radius)
    gradient.setColorAt(0, QColor(color))
    gradient.setColorAt(1, Qt.GlobalColor.transparent)
    p.setBrush(gradient)
    p.drawEllipse(QPointF(x, y), radius, radius)


class Forest(QWidget):
    def __init__(self, parent, config):
        super().__init__(parent)
        self.config = config
        self.lit = False
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.phase = self.done = self.total = 0
        self.flash_until = 0.0
        self.breath = 0.0
        self.landscape = QPixmap(str(Path(__file__).with_name("starwood.png")))
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.tick)

    def tick(self):
        self.phase += .055
        self.breath = (self.breath + .035) % math.tau
        self.update(0, 0, self.width(), self.height())

    def set_animated(self, enabled):
        if enabled and self.isVisible():
            if not self.timer.isActive():
                self.timer.start(55)
        else:
            self.timer.stop()

    def showEvent(self, event):
        self.set_animated(bool(self.config["scene_motion"]))

    def hideEvent(self, event):
        self.timer.stop()

    def progress(self, done, total, lit=False):
        self.lit = lit
        if done > self.done:
            self.flash_until = self.phase + 1.25
        self.done, self.total = done, total
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setRenderHint(QPainter.RenderHint.SmoothPixmapTransform)
        width, height = self.width(), self.height()
        edge = self.config.get("dock_edge", "right")
        shaped = self.config.get("waves", True)
        painter.save()
        painter.setClipPath(woodland_edges(width,height,edge)[0] if shaped else forest_outline(width,height,False))
        painter.drawPixmap(self.rect(), self.landscape)
        painter.save()
        painter.scale(width/900, height/800)
        painter.setPen(Qt.PenStyle.NoPen)
        local = self.mapFromGlobal(QCursor.pos())
        pointer = QPointF(local.x()*900/width, local.y()*800/height)
        interactive = self.timer.isActive() and self.rect().contains(local)
        wave = max(0, self.flash_until-self.phase) if self.config.get("celebration_enabled", True) else 0
        for index in range(330):
            water_y = 361+(index*47.31+self.phase*(4+index%5))%394
            depth = (water_y-330)/420
            center = 575+115*math.sin((water_y-310)/67)+max(0,water_y-390)*.18
            water_x = center+math.sin(index*73)*(water_y-330)*.22
            distance = math.hypot(pointer.x()-water_x,pointer.y()-water_y)
            wake = max(0,1-distance/100) if interactive else 0
            shimmer = (.5+.5*math.sin(self.phase*2.3+index*.83+water_y*.06))**3
            length = (2+depth*14)*(1+shimmer+wake)
            painter.fillRect(QRectF(water_x-length/2,water_y,length,.7+depth),
                             QColor(216,238,209,min(250,int(34+155*shimmer+50*wake))))
            if index%6 == 0 and shimmer>.66:
                painter.fillRect(QRectF(water_x-.65,water_y-3*shimmer,1.3,6*shimmer),
                                 QColor(255,247,203,int(218*shimmer)))
        for index in range(158 + min(self.done*3,36)):
            near = index%3 == 0
            left = (index*173.3+17*math.sin(self.phase*.71+index))%900
            top = (index*71.7+12*math.cos(self.phase*.61+index))%800
            if index%4 == 0:
                top = 385+(index*79.3+self.phase*4)%337
                left = 575+115*math.sin((top-310)/67)+(top-390)*.18+math.cos(index)*85
            if interactive:
                pull = .35*max(0,1-math.hypot(pointer.x()-left,pointer.y()-top)/130)
                left += (pointer.x()-left)*pull
                top += (pointer.y()-top)*pull
            pulse = (.5+.5*math.sin(self.phase*(1.5+index%4*.2)+index))**1.4
            top -= wave*(8+index%24)
            glow(painter,left,top,(8 if near else 4)+3*pulse,
                 QColor(245,224,135,min(255,int(55+138*pulse+35*wave))))
            painter.setBrush(QColor(255,245,185,int(85+160*pulse)))
            painter.drawEllipse(QPointF(left,top),1.35 if near else .72,1.1 if near else .65)
        for index in range(45):
            age = (self.phase*.042+index*.618)%1
            painter.save()
            painter.translate((index*137+age*112+18*math.sin(age*11+index))%900,75+age*630)
            painter.rotate(38*math.sin(self.phase+index)+age*90)
            painter.setBrush(QColor(174,191,143,int(109*math.sin(math.pi*age))))
            painter.drawEllipse(QRectF(-3,-1.1,6,2.2))
            painter.restore()
        if self.lit:
            glow(painter,701,327,32+3*math.sin(self.phase),QColor(255,226,147,150))
        painter.restore()
        painter.restore()
        if shaped:
            painter.drawPixmap(self.rect(),canopy())
