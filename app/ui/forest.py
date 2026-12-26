"""月光林地。静景缓存，只有萤火随时间变化。"""
import math
import random

from PyQt6.QtCore import QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import (QColor, QLinearGradient, QPainter, QPainterPath,
                         QPen, QPixmap, QPolygonF, QRadialGradient)
from PyQt6.QtWidgets import QWidget


def forest_outline(w, h, organic):
    """森林主题使用树冠与山脊构成的顶层窗口轮廓。"""
    path = QPainterPath()
    if not organic:
        path.addRoundedRect(QRectF(0, 0, w, h), 22, 22)
        return path

    path.moveTo(50, 7)
    path.cubicTo(w*.18, 1, w*.24, 20, w*.34, 11)
    path.cubicTo(w*.45, -1, w*.55, 17, w*.66, 8)
    path.cubicTo(w*.78, -1, w*.86, 10, w-46, 7)
    path.cubicTo(w-15, 4, w-5, 19, w-7, 52)
    path.cubicTo(w-10, h*.18, w-28, h*.23, w-13, h*.31)
    path.cubicTo(w+2, h*.39, w-34, h*.48, w-16, h*.58)
    path.cubicTo(w-2, h*.67, w-27, h*.76, w-10, h*.87)
    path.cubicTo(w-5, h*.92, w-9, h*.96, w-42, h-14)
    path.cubicTo(w*.82, h-3, w*.76, h-28, w*.64, h-15)
    path.cubicTo(w*.55, h-5, w*.49, h-35, w*.38, h-19)
    path.cubicTo(w*.28, h-4, w*.21, h-29, w*.10, h-12)
    path.cubicTo(13, h-5, 5, h-24, 8, h*.89)
    path.cubicTo(13, h*.79, 28, h*.72, 14, h*.62)
    path.cubicTo(-1, h*.52, 30, h*.43, 13, h*.34)
    path.cubicTo(2, h*.26, 24, h*.18, 10, h*.11)
    path.cubicTo(3, 30, 14, 8, 50, 7)
    path.closeSubpath()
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
        self.cache = None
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

    def resizeEvent(self, event):
        self.cache = None

    def progress(self, done, total, lit=False):
        self.lit = lit
        if done > self.done:
            self.flash_until = self.phase + 1.25
        self.done, self.total = done, total
        self.update()

    def landscape(self, p):
        rng = random.Random(37)
        w, h = self.width(), self.height()
        p.setPen(Qt.PenStyle.NoPen)
        sky = QLinearGradient(0, 0, 0, 174)
        for t, c in [(0, "#102439"), (.35, "#175269"), (.58, "#82C5B2"),
                     (.68, "#FFD79D"), (.72, "#48878A"), (1, "#0B2932")]:
            sky.setColorAt(t, QColor(c))
        p.fillRect(self.rect(), sky)
        p.setBrush(QColor(210, 242, 225, 14))
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF((math.sin(self.breath*.25)+1)*w*.18, 33, 88, 12))
        p.drawEllipse(QRectF((math.sin(self.breath*.18+2)+1)*w*.27, 56, 114, 10))
        for _ in range(84):
            p.setBrush(QColor(220, 255, 249, rng.randrange(55, 205)))
            p.drawEllipse(QPointF(rng.random()*w, rng.random()*91), .8, .8)
        moon = w*.65
        glow(p, moon, 77, 65, "#99FFF0B7")
        p.setBrush(QColor("#FFF4CF"))
        p.drawEllipse(QPointF(moon, 77), 20, 20)

        def polygon(points, color):
            p.setBrush(QColor(color))
            p.drawPolygon(QPolygonF([QPointF(*v) for v in points]))

        def pine(x, y, size, color):
            p.fillRect(QRectF(x-1, y-size*.67, 2, size*.7), QColor(color))
            for j in range(6):
                a = size*(.045+j*.027)
                b = y-size*(1-j*.122)
                polygon([(x, b), (x-a, b+size*.30), (x, b+size*.25),
                         (x+a, b+size*.30)], color)

        for layer, color in enumerate(("#508681", "#286367", "#10454D")):
            points = []
            for x in range(0, w+6, 4):
                y = 101+layer*9+math.sin(x*.027+layer)*7-32*(x/w-.58)**2
                points.append((x, y))
                pine(x, y, rng.uniform(5, 23), color)
            polygon(points+[(w, 125), (0, 125)], color)
        shimmer = QColor(147, 245, 213, int(14 + (math.sin(self.breath) + 1) * 8))
        p.setBrush(shimmer)
        p.setPen(Qt.PenStyle.NoPen)
        p.drawEllipse(QRectF(w*.28, 104, w*.48, 64))
        for _ in range(105):
            x, y = rng.gauss(moon, 20), rng.uniform(125, 163)
            p.fillRect(QRectF(x, y, rng.uniform(1, 15), .8), QColor(255, 233, 169, 100))
        for side in (0, 1):
            edge = side*w
            sign = 1 if not side else -1
            reach = w*(.54 if not side else .27)
            polygon([(edge, 100), (edge+sign*reach, 134), (edge, 165)], "#0A343B")
            for j in range(18):
                t = rng.random()
                pine(edge+sign*t*reach, 116+18*t, (1-t)*rng.uniform(45, 114)+9, "#092F38")
        x = w*.43
        p.fillRect(QRectF(x-16, 110, 31, 18), QColor("#442F32"))
        polygon([(x-21, 112), (x-8, 96), (x+10, 96), (x+21, 112)], "#112D35")
        p.fillRect(QRectF(x+7, 92, 4, 9), QColor("#17373A"))
        for _ in range(55):
            x = rng.random()*w
            pine(x, 191, rng.uniform(12, 39), "#0B2932")

    def animate_lake(self, painter):
        moon = self.width()*.65
        cabin = self.width()*.43
        for index in range(38):
            angle = self.phase*2+index*4.7
            width = 7+5*math.sin(angle)
            left = moon+28*math.cos(index*13)+math.sin(angle)*4
            painter.fillRect(QRectF(left, 126+index%32, width, 1),
                             QColor(255,238,179, int(95+85*math.sin(angle))))
        for offset in (-11, -4, 7):
            painter.fillRect(QRectF(cabin+offset, 114, 4, 8),
                             QColor("#FFE295" if self.lit else "#947458"))
        if self.lit:
            for index in range(6):
                age = (self.phase*.28+index/6)%1
                painter.setBrush(QColor(255,247,221,int(85*(1-age))))
                painter.drawEllipse(QPointF(cabin+9+age*13+math.sin(age*9)*3,92-age*34),
                                    2+age*4, 2+age*3)
        for index in range(12):
            age = (self.phase*.08+index*.31)%1
            painter.save()
            painter.translate((12 if index%2 else self.width()-22)+math.sin(age*15+index)*12,
                              age*self.height())
            painter.rotate(360*age+index*71)
            painter.setBrush(QColor(223,206,121,120))
            painter.drawEllipse(QRectF(-5,-2,10,4))
            painter.restore()
        if self.timer.isActive() and self.phase < self.flash_until:
            age = 1-(self.flash_until-self.phase)/1.25
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(255,235,151,int(210*(1-age))), 1.5))
            painter.drawEllipse(QPointF(moon,144), age*69, age*14)
            painter.setPen(Qt.PenStyle.NoPen)
            for index in range(20):
                glow(painter, moon+age*105*math.sin(index*8),
                     144-age*(33+index*4), 6, QColor(255,240,140,int(255*(1-age))))

    def paintEvent(self, event):
        if self.cache is None:
            self.cache = QPixmap(self.size()*self.devicePixelRatioF())
            self.cache.setDevicePixelRatio(self.devicePixelRatioF())
            self.cache.fill(Qt.GlobalColor.transparent)
            layer = QPainter(self.cache)
            layer.setRenderHint(QPainter.RenderHint.Antialiasing)
            self.landscape(layer)
            layer.end()
        p = QPainter(self)
        p.setRenderHint(QPainter.RenderHint.Antialiasing)
        p.setClipPath(outline(self.width(), self.height(), self.config.get("waves", True)))
        p.drawPixmap(0, 0, self.cache)
        p.setPen(Qt.PenStyle.NoPen)
        # Clouds drift in the foreground so environmental motion stays visible.
        p.setBrush(QColor(210, 242, 225, 24))
        p.drawEllipse(QRectF((math.sin(self.breath*.25)+1)*self.width()*.18,
                             35, 88, 12))
        p.drawEllipse(QRectF((math.sin(self.breath*.18+2)+1)*self.width()*.27,
                             57, 114, 10))
        self.animate_lake(p)
        if self.lit:
            pulse = int(90 + (math.sin(self.breath) + 1) * 65)
            glow(p, self.width()*.43, 115, 42 + math.sin(self.breath)*7,
                 QColor(255, 220, 126, pulse))
        count = 6 + min(42, self.done*4)
        for i in range(count):
            t = self.phase+i*8.34
            x = 26+(i*.618 % 1)*(self.width()-52)+math.cos(t*.7)*10
            y = 122 + math.sin(i*42)*24 + math.sin(t)*9
            burst = self.timer.isActive() and self.phase < self.flash_until and i < 18
            glow(p, x, y, (14 if burst else 8)+math.sin(t)*4, "#DDFCE49A" if burst else "#AFEDFA79")
            p.setBrush(QColor("#FFF3BD" if burst else "#FFFDAA"))
            p.drawEllipse(QPointF(x, y), 2.0 if burst else 1.4, 2.0 if burst else 1.4)
            if burst:
                glow(p, x, y, 19, "#6EF8D98B")
