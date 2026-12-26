"""月光林地。静景缓存，只有萤火随时间变化。"""
import math
from functools import lru_cache
from pathlib import Path
from PyQt6.QtGui import QTransform

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPixmap, QPolygonF, QRadialGradient)
from PyQt6.QtWidgets import QWidget


@lru_cache(maxsize=16)
def woodland_edges(width, height, edge):
    sideways = edge in ("left", "right")
    across, depth = (height, width) if sideways else (width, height)
    body = QPainterPath()
    body.moveTo(17, 0)
    body.lineTo(across-17, 0)
    body.quadTo(across-14, depth*.45, across-20, depth-18)
    body.quadTo(across-22, depth-4, across-44, depth-4)
    body.lineTo(44, depth-4)
    body.quadTo(18, depth-4, 18, depth-24)
    body.quadTo(25, depth*.55, 17, 0)
    body.closeSubpath()
    wood = QPainterPath()
    wood.setFillRule(Qt.FillRule.WindingFill)
    for side in (0, 1):
        def point(inset, distance):
            return QPointF(across-inset if side else inset, depth*distance)
        for start in (.05,.29,.54,.76):
            branch = QPainterPath(point(22,start))
            branch.quadTo(point(8,start+.06),point(9,start+.13))
            branch.quadTo(point(11,start+.16),point(4,start+.19))
            branch.quadTo(point(14,start+.16),point(13,start+.12))
            branch.quadTo(point(14,start+.09),point(25,start+.055))
            branch.closeSubpath()
            fork = QPainterPath(point(12,start+.13))
            fork.quadTo(point(2,start+.11),point(1,start+.075))
            fork.quadTo(point(5,start+.105),point(13,start+.12))
            fork.closeSubpath()
            wood = wood.united(branch).united(fork)
    transform = {"top": QTransform(), "bottom": QTransform(1,0,0,-1,0,height),
                 "left": QTransform(0,1,1,0,0,0),
                 "right": QTransform(0,1,-1,0,width,0)}[edge]
    return transform.map(body.united(wood)), transform.map(wood)


def forest_outline(w, h, organic, edge="right"):
    if organic:
        return woodland_edges(w,h,edge)[0]
    path = QPainterPath()
    path.addRoundedRect(QRectF(0,0,w,h),22,22)
    return path


def cosmos_outline(w, h, flowing):
    """星河主题使用流动、轻盈的波纹轮廓。"""
    path = QPainterPath()
    if not flowing:
        path.addRoundedRect(QRectF(0, 0, w, h), 22, 22)
        return path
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
    path.quadTo(10, 5, 38, 5)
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
        painter.setClipPath(forest_outline(width,height,shaped,edge))
        painter.drawPixmap(self.rect(), self.landscape)
        painter.save()
        painter.scale(width/900, height/800)
        painter.setPen(Qt.PenStyle.NoPen)
        for index in range(180):
            water_y = 366+(index*47+self.phase*5)%383
            center = 575+115*math.sin((water_y-310)/67)+max(0,water_y-390)*.18
            water_x = center+math.sin(index*73)*(water_y-330)*.22
            light = (1+math.sin(self.phase+index))*.5
            painter.fillRect(QRectF(water_x, water_y, 2+light*9, 1),
                             QColor(213,226,186,int(25+light*61)))
        for index in range(76 + min(self.done*2,24)):
            left = (index*173.3+10*math.sin(self.phase*.5+index))%900
            top = (index*71.7+7*math.cos(self.phase*.65+index))%800
            pulse = (1+math.sin(self.phase*1.6+index))*.5
            glow(painter,left,top,3+3*pulse,QColor(245,229,155,int(85*pulse)))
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
        if shaped:
            painter.fillPath(woodland_edges(width,height,edge)[1], QColor("#45584b"))
