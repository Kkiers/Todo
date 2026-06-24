"""个性签名横幅：短句展示 + 💌 打开完整寄语。"""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont, QFontMetrics, QMouseEvent
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QLineEdit, QPushButton, QVBoxLayout, QWidget

from app.ui import theme

MOTTO_ICONS = ["✨", "🌟", "🎉", "💫", "⭐", "🚀", "🔥", "💪", "🌈", "🎯", "🏆", "☀️"]


class MottoBanner(QFrame):
    """标题栏下方单行短句；完整长文通过 💌 浮层阅读。"""

    changed = pyqtSignal(str, str)
    letter_requested = pyqtSignal()

    def __init__(self, parent: QWidget | None = None):
        super().__init__(parent)
        self.setObjectName("mottoBanner")
        self._palette: dict[str, Any] = theme.get_palette("dark")
        self._icon = "✨"
        self._short = ""
        self._full = ""
        self._editing = False

        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.setSpacing(0)

        self._display = QWidget()
        self._display.setObjectName("mottoDisplay")
        self._display.setFixedHeight(38)
        display_layout = QHBoxLayout(self._display)
        display_layout.setContentsMargins(10, 0, 8, 0)
        display_layout.setSpacing(8)

        self.icon_badge = QLabel()
        self.icon_badge.setObjectName("mottoIconBadge")
        self.icon_badge.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.icon_badge.setFixedSize(26, 26)
        display_layout.addWidget(self.icon_badge)

        self.text_label = QLabel()
        self.text_label.setObjectName("mottoText")
        self.text_label.setWordWrap(False)
        self.text_label.setAlignment(
            Qt.AlignmentFlag.AlignLeft | Qt.AlignmentFlag.AlignVCenter
        )
        display_layout.addWidget(self.text_label, 1)

        self.letter_btn = QPushButton("💌")
        self.letter_btn.setObjectName("mottoLetterBtn")
        self.letter_btn.setFixedSize(28, 28)
        self.letter_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.letter_btn.setToolTip("阅读完整寄语")
        self.letter_btn.clicked.connect(self.letter_requested.emit)
        display_layout.addWidget(self.letter_btn)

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
        self.edit_field.setPlaceholderText("写一句简短的激励语…")
        self.edit_field.returnPressed.connect(self._commit_edit)
        self.edit_field.editingFinished.connect(self._commit_edit)
        edit_layout.addWidget(self.edit_field, 1)

        self._edit_row.hide()
        outer.addWidget(self._edit_row)

        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setToolTip("双击编辑短句 · 💌 阅读完整寄语")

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
        has_content = bool(self._short or self._full)
        self.setVisible(enabled and has_content)
        self.letter_btn.setVisible(bool(self._full))
        self._refresh_display()

    def update_theme(self, palette: dict[str, Any]) -> None:
        self._palette = palette
        self.setStyleSheet(theme.motto_qss(palette))

    def resizeEvent(self, event) -> None:
        super().resizeEvent(event)
        self._update_elided_text()

    def _refresh_display(self) -> None:
        self.icon_badge.setText(self._icon)
        self.icon_picker.setText(self._icon)
        self.edit_field.setText(self._short)
        font = self.text_label.font()
        font.setPointSize(12)
        font.setItalic(True)
        font.setWeight(QFont.Weight.Medium)
        self.text_label.setFont(font)
        self._update_elided_text()

    def _update_elided_text(self) -> None:
        if not self._short:
            self.text_label.setText("")
            return
        width = self.text_label.width()
        if width <= 0:
            self.text_label.setText(self._short)
            return
        metrics = QFontMetrics(self.text_label.font())
        self.text_label.setText(
            metrics.elidedText(self._short, Qt.TextElideMode.ElideRight, width)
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
        self.setToolTip("回车保存短句 · Esc 取消 · 完整寄语请在设置中编辑")

    def _commit_edit(self) -> None:
        if not self._editing:
            return
        self._editing = False
        self._short = self.edit_field.text().strip()
        self._edit_row.hide()
        self._display.show()
        self.setVisible(bool(self._short or self._full))
        self._refresh_display()
        self.setToolTip("双击编辑短句 · 💌 阅读完整寄语")
        self.changed.emit(self._short, self._icon)

    def keyPressEvent(self, event) -> None:
        if self._editing and event.key() == Qt.Key.Key_Escape:
            self._editing = False
            self._edit_row.hide()
            self._display.show()
            self._refresh_display()
            self.setToolTip("双击编辑短句 · 💌 阅读完整寄语")
            return
        super().keyPressEvent(event)
