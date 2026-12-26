"""今日宇宙讯息：星云背景 + 短句展示。"""

from __future__ import annotations

import math
import time
from typing import Any

from PyQt6.QtCore import Qt, QTimer, pyqtSignal
from PyQt6.QtGui import QBrush, QColor, QFont, QFontMetrics, QMouseEvent, QPainter, QRadialGradient
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from app.ui import theme
from app.ui.cosmic_messages import daily_cosmic_message

MOTTO_ICONS = ["✨", "🌟", "💫", "⭐", "🌌", "🪐", "☄️", "🌠", "🔭", "🌙", "🚀", "🎯"]


class MottoBanner(QFrame):
    """星云横幅：今日宇宙讯息。"""

    changed = pyqtSignal(str, str)
    letter_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("mottoBanner")
        self._palette: dict[str, Any] = theme.get_palette(None)
        self._icon = "✨"
        self._short = ""
        self._full = ""
        self._editing = False
        self._phase = 0.0

        self._timer = QTimer(self)
        self._timer.timeout.connect(self._animate)
        self._timer.start(50)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._display = QWidget()
        self._display.setObjectName("mottoDisplay")
        self._display.setFixedHeight(52)
        display_layout = QVBoxLayout(self._display)
        display_layout.setContentsMargins(12, 6, 8, 6)
        display_layout.setSpacing(2)

        header_row = QHBoxLayout()
        self.header_label = QLabel("今日宇宙讯息")
        self.header_label.setObjectName("mottoHeader")
        header_row.addWidget(self.header_label)
        header_row.addStretch()
        self.letter_btn = QPushButton("💌")
        self.letter_btn.setObjectName("mottoLetterBtn")
        self.letter_btn.setFixedSize(26, 26)
        self.letter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.letter_btn.setToolTip("阅读完整寄语")
        self.letter_btn.clicked.connect(self.letter_requested.emit)
        header_row.addWidget(self.letter_btn)
        display_layout.addLayout(header_row)

        text_row = QHBoxLayout()
        text_row.setSpacing(8)
        self.icon_badge = QLabel()
        self.icon_badge.setObjectName("mottoIconBadge")
        self.icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_badge.setFixedSize(22, 22)
        text_row.addWidget(self.icon_badge)

        self.text_label = QLabel()
        self.text_label.setObjectName("mottoText")
        self.text_label.setWordWrap(False)
        self.text_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        text_row.addWidget(self.text_label, 1)
        display_layout.addLayout(text_row)

        outer.addWidget(self._display)

        self._edit_row = QWidget()
        self._edit_row.setObjectName("mottoEditRow")
        edit_layout = QHBoxLayout(self._edit_row)
        edit_layout.setContentsMargins(8, 6, 8, 6)
        edit_layout.setSpacing(6)

        self.icon_picker = QLabel()
        self.icon_picker.setObjectName("mottoIconPicker")
        self.icon_picker.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_picker.setFixedSize(28, 28)
        self.icon_picker.setCursor(Qt.CursorShape.PointingHandCursor)
        self.icon_picker.setToolTip("点击切换图标")
        self.icon_picker.mousePressEvent = self._cycle_icon  # type: ignore[method-assign]
        edit_layout.addWidget(self.icon_picker)

        self.edit_field = QLineEdit()
        self.edit_field.setObjectName("mottoEditField")
        self.edit_field.setPlaceholderText("写一句宇宙讯息…")
        self.edit_field.returnPressed.connect(self._commit_edit)
        self.edit_field.editingFinished.connect(self._commit_edit)
        edit_layout.addWidget(self.edit_field, 1)

        self._edit_row.hide()
        outer.addWidget(self._edit_row)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("双击编辑讯息 · 💌 阅读完整寄语")

    def set_animated(self, enabled: bool) -> None:
        if enabled and self.isVisible():
            self._timer.start(50)
        else:
            self._timer.stop()

    def hideEvent(self, event) -> None:
        self._timer.stop()
        super().hideEvent(event)

    def showEvent(self, event) -> None:
        if self.parent() and hasattr(self.parent(), "config") and self.parent().config.get("scene_motion", True):
            self._timer.start(50)
        super().showEvent(event)

    def _animate(self) -> None:
        self._phase = (time.time() * 0.15) % math.tau
        self.update()

    def configure(
        self,
        short: str,
        full: str,
        icon: str,
        enabled: bool = True,
    ) -> None:
        self._short = short.strip()
        self._full = full.strip()
        self._icon = icon if icon in MOTTO_ICONS else MOTTO_ICONS[0]
        has_content = bool(self._short or self._full or enabled)
        self.setVisible(enabled and has_content)
        self.letter_btn.setVisible(bool(self._full))
        self._refresh_display()

    def update_theme(self, palette: dict[str, Any]) -> None:
        self._palette = palette
        self.setStyleSheet(theme.motto_qss(palette))

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        rect = self.rect().adjusted(1, 1, -2, -2)
        r = 14
        p = self._palette

        bg_hex = p.get("motto_bg", p.get("card_bg", "#1E2754"))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(bg_hex))
        painter.drawRoundedRect(rect, r, r)

        if theme.is_cosmos(p):
            w, h = rect.width(), rect.height()
            cx = w * 0.3 + math.sin(self._phase) * 12
            cy = h * 0.5 + math.cos(self._phase * 0.8) * 6
            rg = QRadialGradient(cx, cy, w * 0.55)
            rg.setColorAt(0.0, QColor(100, 80, 200, 38))
            rg.setColorAt(0.5, QColor(60, 90, 180, 22))
            rg.setColorAt(1.0, QColor(20, 30, 80, 0))
            painter.setBrush(QBrush(rg))
            painter.drawRoundedRect(rect, r, r)

            cx2 = w * 0.75 + math.cos(self._phase * 1.1) * 10
            rg2 = QRadialGradient(cx2, h * 0.4, w * 0.35)
            rg2.setColorAt(0.0, QColor(80, 120, 220, 28))
            rg2.setColorAt(1.0, QColor(0, 0, 0, 0))
            painter.setBrush(QBrush(rg2))
            painter.drawRoundedRect(rect, r, r)

        painter.end()
        super().paintEvent(event)

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_elided_text()

    def _refresh_display(self) -> None:
        self.icon_badge.setText(self._icon)
        self.icon_picker.setText(self._icon)
        self.edit_field.setText(self._short)
        display_text = self._short or daily_cosmic_message()
        font = self.text_label.font()
        font.setPointSize(12)
        font.setItalic(True)
        font.setWeight(QFont.Weight.Medium)
        self.text_label.setFont(font)
        self._display_text = display_text
        self._update_elided_text()

    def _update_elided_text(self) -> None:
        text = getattr(self, "_display_text", "")
        if not text:
            self.text_label.setText("")
            return
        width = self.text_label.width()
        if width <= 0:
            self.text_label.setText(text)
            return
        metrics = QFontMetrics(self.text_label.font())
        self.text_label.setText(
            metrics.elidedText(text, Qt.TextElideMode.ElideRight, width)
        )

    def _cycle_icon(self, event: QMouseEvent) -> None:
        if not self._editing:
            return
        try:
            idx = MOTTO_ICONS.index(self._icon)
        except ValueError:
            idx = 0
        self._icon = MOTTO_ICONS[(idx + 1) % len(MOTTO_ICONS)]
        self.icon_picker.setText(self._icon)

    def mouseDoubleClickEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton and self.isVisible():
            pos = event.position().toPoint()
            if not self.letter_btn.geometry().contains(pos):
                self._begin_edit()
        super().mouseDoubleClickEvent(event)

    def _begin_edit(self) -> None:
        self._editing = True
        self._display.hide()
        self._edit_row.show()
        self.edit_field.setText(self._short)
        self.icon_picker.setText(self._icon)
        self.edit_field.setFocus()
        self.edit_field.selectAll()

    def _commit_edit(self) -> None:
        if not self._editing:
            return
        self._editing = False
        self._short = self.edit_field.text().strip()
        self._edit_row.hide()
        self._display.show()
        self.setVisible(bool(self._short or self._full or True))
        self._refresh_display()
        self.changed.emit(self._short, self._icon)

    def keyPressEvent(self, event) -> None:
        if self._editing and event.key() == Qt.Key.Key_Escape:
            self._editing = False
            self._edit_row.hide()
            self._display.show()
            self._refresh_display()
            return
        super().keyPressEvent(event)
