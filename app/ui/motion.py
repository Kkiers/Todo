import math

from PyQt6.QtCore import QPointF, QRectF, QElapsedTimer, Qt, QTimer, QVariantAnimation
from PyQt6.QtGui import QColor, QLinearGradient, QPainter, QPainterPath, QPen
from PyQt6.QtWidgets import QSizePolicy, QWidget


class SkyRibbon(QWidget):
    def __init__(self, name, palette, enabled, parent):
        super().__init__(parent)
        self.name = name
        self.ink = QColor(palette["accent"])
        self.light = QColor(palette["text"])
        self.enabled = enabled
        self.setFixedHeight(28)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Fixed)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.clock = QElapsedTimer()
        self.clock.start()
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.update)

    def set_animated(self, enabled):
        self.enabled = enabled
        if enabled and self.isVisible():
            self.timer.start()
        else:
            self.timer.stop()
        self.update()

    def showEvent(self, event):
        self.set_animated(self.enabled)

    def hideEvent(self, event):
        self.timer.stop()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width = max(1, self.width())
        seconds = self.clock.elapsed() / 1000 if self.timer.isActive() else 0
        painter.setPen(QPen(self.ink, 1.4))
        if self.name == "forest":
            for index in range(7):
                left = (seconds*21 + index*19) % (width+50) - 25
                height = 12 + 6*math.sin(seconds*0.8 + index*0.9)
                wing = 4*math.sin(seconds*5 + index)
                bird = QPainterPath(QPointF(left-5, height-wing))
                bird.quadTo(left-2, height-2, left, height+2)
                bird.quadTo(left+2, height-2, left+5, height-wing)
                painter.drawPath(bird)
        elif self.name == "light":
            for index in range(8):
                left = (seconds*13 + index*47) % (width+14) - 7
                height = 13 + 6*math.sin(seconds+index)
                painter.save()
                painter.translate(left, height)
                painter.rotate(24*math.sin(seconds+index)+30)
                painter.drawLine(QPointF(0, 5), QPointF(0, -1))
                for offset in (-4, -2, 0, 2, 4):
                    painter.drawLine(QPointF(0,-1), QPointF(offset, -5+abs(offset)/2))
                painter.restore()
        elif self.name == "cosmos":
            for index in range(4):
                orbit = QRectF(width*(index+.1)/4, 5+index%2*3, width*.21, 12)
                painter.setOpacity(.35)
                painter.drawEllipse(orbit)
                angle = seconds*(1+index*.13)+index
                center = orbit.center()
                planet = QPointF(center.x()+orbit.width()*.5*math.cos(angle),
                                 center.y()+orbit.height()*.5*math.sin(angle))
                painter.setOpacity(1)
                painter.setBrush(self.light)
                painter.drawEllipse(planet, 2.4, 2.4)
                painter.setBrush(Qt.BrushStyle.NoBrush)
        else:
            for index in range(3):
                curtain = QPainterPath()
                for left in range(0, width+6, 5):
                    height = 10+index*3+6*math.sin(left*.043+seconds+index*.65)
                    if left:
                        curtain.lineTo(left,height)
                    else:
                        curtain.moveTo(left,height)
                curtain.lineTo(width,28)
                curtain.lineTo(0,28)
                gradient = QLinearGradient(0,6,0,28)
                tint = QColor(self.ink if index != 1 else self.light)
                tint.setAlpha(120)
                gradient.setColorAt(0,tint)
                tint.setAlpha(0)
                gradient.setColorAt(1,tint)
                painter.fillPath(curtain,gradient)


class TaskFlourish(QWidget):
    def __init__(self, parent, origin, color, completed):
        super().__init__(parent)
        self.color = QColor(color)
        self.completed = completed
        self.progress = 0
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        self.setGeometry(origin.x()-64, origin.y()-48, 128, 96)
        self.animation = QVariantAnimation(self)
        self.animation.setStartValue(0.0)
        self.animation.setEndValue(1.0)
        self.animation.setDuration(950 if completed else 680)
        self.animation.valueChanged.connect(self.advance)
        self.animation.finished.connect(self.deleteLater)
        self.show()
        self.raise_()
        self.animation.start()

    def advance(self, progress):
        self.progress = progress
        self.update()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.translate(64,48)
        phase = self.progress
        spread = 1-(1-phase)**2
        painter.setOpacity(1-phase)
        painter.setPen(QPen(self.color,1.6))
        radius = 3+spread*27
        painter.drawEllipse(QPointF(),radius,radius*.65)
        for index in range(10):
            angle = index*math.tau/10 + phase*.35
            distance = 6+spread*(35 if self.completed else 19)
            left = math.cos(angle)*distance
            height = math.sin(angle)*distance*.7 - phase*8
            painter.drawLine(QPointF(left-2,height),QPointF(left+2,height))
            if self.completed:
                painter.drawLine(QPointF(left,height-2),QPointF(left,height+2))
