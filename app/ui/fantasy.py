import math

from PyQt6.QtCore import QEvent, QPointF, QRectF, Qt, QTimer
from PyQt6.QtGui import QColor, QCursor, QLinearGradient, QPainter, QPainterPath, QPen, QPolygonF, QRadialGradient
from PyQt6.QtWidgets import QApplication, QWidget


SCENES = {
    "tide": ("潮汐梦海", "#071d34", "#104c59", "#93ecdc"),
    "prism": ("琉璃秘庭", "#21172f", "#472f4b", "#f0c2a2"),
    "clock": ("发条星仪", "#221c26", "#42312b", "#f3d291"),
}


def halo(painter, center, radius, color):
    gradient = QRadialGradient(center, radius)
    gradient.setColorAt(0, QColor(color))
    gradient.setColorAt(1, Qt.GlobalColor.transparent)
    painter.setPen(Qt.PenStyle.NoPen)
    painter.setBrush(gradient)
    painter.drawEllipse(center, radius, radius)


def silhouette(width, height, name, shaped, edge):
    path = QPainterPath()
    if not shaped:
        path.addRoundedRect(QRectF(0, 0, width, height), 18, 18)
    elif name == "prism":
        bevel = min(width, height)*.045
        path.addPolygon(QPolygonF([QPointF(x,y) for x,y in [
            (bevel,0),(width-bevel,0),(width,bevel),(width,height-bevel),
            (width-bevel,height),(bevel,height),(0,height-bevel),(0,bevel)]]))
        path.closeSubpath()
    elif name == "clock":
        path.addRoundedRect(QRectF(0,0,width,height), 36, 36)
    else:
        path.moveTo(24,0)
        path.lineTo(width-24,0)
        path.quadTo(width,0,width,height*.15)
        path.cubicTo(width-22,height*.37,width+4,height*.63,width-4,height*.84)
        path.quadTo(width,height,width-26,height)
        path.lineTo(26,height)
        path.quadTo(0,height,3,height*.86)
        path.cubicTo(20,height*.58,0,height*.43,0,height*.15)
        path.quadTo(0,0,24,0)
    return path


class FantasyScene(QWidget):
    def __init__(self, parent, config):
        super().__init__(parent)
        self.config = config
        self.name = config["theme"]
        self.phase = 0.0
        self.pulses = []
        self.timer = QTimer(self)
        self.timer.setInterval(40)
        self.timer.timeout.connect(self.tick)
        self.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)

    def tick(self):
        self.phase += .04
        self.pulses = [entry for entry in self.pulses if self.phase-entry[1]<1.8]
        self.update()

    def set_animated(self, enabled):
        if enabled and self.isVisible():
            self.timer.start()
        else:
            self.timer.stop()
            self.pulses.clear()
            self.update()

    def showEvent(self, event):
        QApplication.instance().installEventFilter(self)
        self.set_animated(self.config.get("scene_motion", True))

    def hideEvent(self, event):
        QApplication.instance().removeEventFilter(self)
        self.timer.stop()

    def eventFilter(self, watched, event):
        if (event.type()==QEvent.Type.MouseButtonPress and self.timer.isActive()
                and isinstance(watched,QWidget) and watched.window() is self.parentWidget()
                and event.button()==Qt.MouseButton.LeftButton):
            point = self.mapFromGlobal(event.globalPosition().toPoint())
            if not self.pulses or self.phase != self.pulses[-1][1]:
                self.pulses = (self.pulses+[(QPointF(point),self.phase)])[-8:]
        return False

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        width,height = self.width(),self.height()
        painter.setClipPath(silhouette(width,height,self.name,self.config.get("waves",True),self.config.get("dock_edge")))
        _,top,bottom,accent = SCENES[self.name]
        sky = QLinearGradient(0,0,width,height)
        sky.setColorAt(0,QColor(top))
        sky.setColorAt(1,QColor(bottom))
        painter.fillRect(self.rect(),sky)
        pointer = self.mapFromGlobal(QCursor.pos())
        focus = QPointF(pointer) if self.timer.isActive() and self.rect().contains(pointer) else QPointF(width*.72,height*.46)
        if self.name=="tide":
            self.tide(painter,width,height,focus)
        elif self.name=="prism":
            self.prism(painter,width,height,focus)
        else:
            self.clockwork(painter,width,height,focus)
        for point,start in self.pulses:
            age=(self.phase-start)/1.8
            painter.setOpacity(1-age)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            painter.setPen(QPen(QColor(accent),1.6))
            for ring in range(1,4):
                radius=4+age*ring*35
                if self.name=="prism":
                    painter.drawPolygon(QPolygonF([point+QPointF(math.cos(angle)*radius,math.sin(angle)*radius)
                                                  for angle in (0,math.pi/2,math.pi,3*math.pi/2)]))
                else:
                    painter.drawEllipse(point,radius,radius*(.42 if self.name=="tide" else 1))

    def tide(self,painter,width,height,focus):
        for index in range(7):
            center=QPointF(width*(.12+(index*.357)%.8)+18*math.sin(self.phase*.55+index),
                           height*(.14+(index*.213)%.70)+13*math.cos(self.phase*.65+index))
            distance=focus-center
            center+=distance*(.18*max(0,1-math.hypot(distance.x(),distance.y())/170))
            radius=12+(index*7)%28+2*math.sin(self.phase*3+index)
            tint=QColor("#8de6de" if index%2 else "#cbaff5")
            halo(painter,center,radius*1.7,QColor(tint.red(),tint.green(),tint.blue(),70))
            painter.setPen(QPen(tint,1))
            painter.setBrush(QColor(tint.red(),tint.green(),tint.blue(),65))
            painter.drawChord(QRectF(center.x()-radius,center.y()-radius*.74,2*radius,1.48*radius),0,180*16)
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for strand in range(7):
                left=center.x()+(strand-3)*radius*.23
                thread=QPainterPath(QPointF(left,center.y()))
                for step in range(1,14):
                    thread.lineTo(left+step*.68*math.sin(step*.41+self.phase*2+strand*.4),
                                  center.y()+step*radius*.13)
                painter.drawPath(thread)
        painter.setPen(QPen(QColor(167,229,232,92),1))
        for index in range(80):
            painter.drawEllipse(QPointF((index*131.3+7*math.sin(self.phase+index))%width,
                                        (index*63.7-self.phase*(8+index%12))%height),1+index%3,1+index%3)

    def prism(self,painter,width,height,focus):
        colors=("#954e71","#327b84","#5d5892","#bc8357","#557796")
        center=QPointF(width*.68,height*.46)
        radius=min(width,height)*.46
        for band in range(4):
            for facet in range(20):
                points=[]
                for layer,sector in ((band,facet),(band+1,facet),(band+1,facet+1),(band,facet+1)):
                    angle=sector*math.tau/20+layer*.077
                    points.append(center+QPointF(math.cos(angle),math.sin(angle))*radius*(layer/4)**1.25)
                middle=(points[0]+points[2])*.5
                distance=focus-middle
                shine=max(0,1-math.hypot(distance.x(),distance.y())/130)
                color=QColor(colors[(facet*3+band)%len(colors)])
                color.setAlpha(int(90+67*(1+math.sin(self.phase+facet*.5+band))*.5+70*shine))
                painter.setPen(QPen(QColor(201,168,123,110),1))
                painter.setBrush(color)
                painter.drawPolygon(QPolygonF(points))
        halo(painter,center,radius*.22,"#a0ffdbad")
        for mote in range(55):
            left=(mote*131+self.phase*6)%width
            top=(mote*67-self.phase*9)%height
            painter.fillRect(QRectF(left,top,1.3,3),QColor(255,224,180,110))

    def clockwork(self,painter,width,height,focus):
        for index,(left,top,scale,teeth) in enumerate(((.7,.44,.28,36),(.96,.21,.15,24),(.39,.66,.12,18))):
            center=QPointF(width*left,height*top)
            radius=min(width,height)*scale
            painter.save()
            painter.translate(center)
            painter.rotate(self.phase*(5 if index==0 else -8))
            painter.setBrush(Qt.BrushStyle.NoBrush)
            for ratio in (.58,.87,1):
                painter.setPen(QPen(QColor(218,179,114,140),1.4))
                painter.drawEllipse(QPointF(),radius*ratio,radius*ratio)
            for tooth in range(teeth):
                painter.rotate(360/teeth)
                painter.drawLine(QPointF(radius*.9,0),QPointF(radius*1.035,0))
                if tooth%6==0:
                    painter.drawLine(QPointF(radius*.15,0),QPointF(radius*.57,0))
            painter.restore()
            angle=math.atan2(focus.y()-center.y(),focus.x()-center.x())+.12*math.sin(self.phase)
            tip=center+QPointF(math.cos(angle),math.sin(angle))*radius*.72
            painter.setPen(QPen(QColor("#e0bd81"),2))
            painter.drawLine(center,tip)
            halo(painter,tip,9,"#e6ffe0a3")
        for index in range(64):
            angle=self.phase*.12+index*2.4
            radius=min(width,height)*(.18+(index%9)*.041)
            painter.fillRect(QRectF(width*.7+math.cos(angle)*radius,height*.44+math.sin(angle)*radius*.66,2,2),
                             QColor(255,222,155,155))
