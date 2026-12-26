"""任务标题：自绘文字色，避免被全局 QSS 覆盖。"""

from __future__ import annotations

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QColor, QFont, QPainter
from PyQt6.QtWidgets import QLabel

PENDING_COLOR = QColor("#FFFFFF")
DONE_COLOR = QColor("#FFD666")


from PyQt6.QtWidgets import QSizePolicy


class WrappedLabel(QLabel):
    def __init__(self, text="", parent=None):
        super().__init__(text, parent)
        self.setTextFormat(Qt.TextFormat.PlainText)
        self.setWordWrap(True)
        self.setSizePolicy(QSizePolicy.Policy.Ignored, QSizePolicy.Policy.Preferred)

    def heightForWidth(self, width):
        bounds = self.fontMetrics().boundingRect(0, 0, max(width-4, 1), 100000,
                                                 int(Qt.TextFlag.TextWrapAnywhere), self.text())
        return max(26, bounds.height()+6)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.setMinimumHeight(self.heightForWidth(self.width()))

    def setText(self, text):
        super().setText(text)
        self.setMinimumHeight(self.heightForWidth(self.width()))

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setPen(self.palette().windowText().color())
        painter.drawText(self.contentsRect(), int(Qt.TextFlag.TextWrapAnywhere) | int(Qt.AlignmentFlag.AlignVCenter), self.text())


class TaskTitleLabel(WrappedLabel):
    """未完成纯白、已完成金色，paintEvent 直绘，不依赖 QSS。"""

    def __init__(self, text: str = "", parent=None):
        super().__init__(text, parent)
        self.setObjectName("taskTitleLabel")
        self.setWordWrap(True)
        self._done = False
        # 屏蔽祖先 QSS 对文字色的干扰
        self.setStyleSheet("background: transparent; border: none; padding: 0;")

    def set_task_state(self, done: bool, palette: dict | None = None) -> None:
        del palette  # 星河 UI 固定高对比色，不随误选 light 主题变暗
        self._done = done
        font = self.font()
        if font.pointSize() <= 0:
            font.setPointSize(15)
        font.setStrikeOut(done)
        font.setWeight(QFont.Weight.DemiBold if not done else QFont.Weight.Normal)
        self.setFont(font)
        self.update()

    def _text_color(self) -> QColor:
        return DONE_COLOR if self._done else PENDING_COLOR

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.TextAntialiasing)
        painter.setPen(self._text_color())
        painter.setFont(self.font())
        rect = self.contentsRect()
        flags = (
            int(Qt.AlignmentFlag.AlignLeft)
            | int(Qt.AlignmentFlag.AlignVCenter)
            | int(Qt.TextFlag.TextWrapAnywhere)
        )
        painter.drawText(rect, flags, self.text())
        painter.end()
