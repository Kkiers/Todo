"""完整寄语浮层：信件式排版，点击 💌 打开。"""

from __future__ import annotations

import re
from typing import Any

from PyQt6.QtCore import Qt
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QFrame,
    QGraphicsDropShadowEffect,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.ui import theme


def split_paragraphs(text: str) -> list[str]:
    """空行分段；若无空行则按单换行或句号拆段。"""
    text = text.replace("\r\n", "\n").strip()
    if not text:
        return []

    parts = [p.strip() for p in re.split(r"\n\s*\n", text) if p.strip()]
    if len(parts) > 1:
        return parts

    lines = [line.strip() for line in text.split("\n") if line.strip()]
    if len(lines) > 1:
        return lines

    sentences = [s.strip() for s in re.split(r"(?<=[。！？!?~])", text) if s.strip()]
    if len(sentences) > 1:
        return sentences

    return [text]


class MottoLetterPopup(QFrame):
    """浮在主窗口上的寄语卡片。"""

    def __init__(self, parent: QWidget | None = None):
        super().__init__(
            parent,
            Qt.WindowType.Popup | Qt.WindowType.FramelessWindowHint,
        )
        self.setObjectName("mottoLetterPopup")
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self._palette: dict[str, Any] = theme.get_palette(None)

        outer = QVBoxLayout(self)
        outer.setContentsMargins(12, 12, 12, 12)

        self.card = QFrame()
        self.card.setObjectName("mottoLetterCard")
        card_layout = QVBoxLayout(self.card)
        card_layout.setContentsMargins(16, 14, 16, 14)
        card_layout.setSpacing(10)

        header = QHBoxLayout()
        header.setSpacing(8)
        self.header_icon = QLabel()
        self.header_icon.setObjectName("mottoLetterHeaderIcon")
        self.header_title = QLabel("写给自己的话")
        self.header_title.setObjectName("mottoLetterTitle")
        header.addWidget(self.header_icon)
        header.addWidget(self.header_title)
        header.addStretch()
        close_btn = QPushButton("×")
        close_btn.setObjectName("mottoLetterClose")
        close_btn.setFixedSize(24, 24)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.hide)
        header.addWidget(close_btn)
        card_layout.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("mottoLetterScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setMaximumHeight(280)

        self.body = QWidget()
        self.body.setObjectName("mottoLetterBody")
        self.body_layout = QVBoxLayout(self.body)
        self.body_layout.setContentsMargins(0, 0, 4, 0)
        self.body_layout.setSpacing(12)
        self.body_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.body)
        card_layout.addWidget(self.scroll)

        outer.addWidget(self.card)

        shadow = QGraphicsDropShadowEffect(self.card)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 6)
        shadow.setColor(Qt.GlobalColor.black)
        self.card.setGraphicsEffect(shadow)

    def update_theme(self, palette: dict[str, Any]) -> None:
        self._palette = palette
        self.setStyleSheet(theme.motto_letter_qss(palette))

    def show_letter(self, anchor: QWidget, icon: str, full_text: str) -> None:
        self.header_icon.setText(icon)
        self._rebuild_body(full_text)
        self.update_theme(self._palette)

        self.adjustSize()
        width = max(anchor.width(), 280)
        self.setFixedWidth(width + 24)

        global_pos = anchor.mapToGlobal(anchor.rect().bottomLeft())
        self.move(global_pos.x() - 12, global_pos.y() + 6)
        self.show()
        self.raise_()

    def _rebuild_body(self, full_text: str) -> None:
        while self.body_layout.count():
            item = self.body_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        paragraphs = split_paragraphs(full_text)
        for index, paragraph in enumerate(paragraphs):
            row = QHBoxLayout()
            row.setSpacing(10)
            row.setContentsMargins(0, 0, 0, 0)

            quote = QFrame()
            quote.setObjectName("mottoLetterQuote")
            quote.setFixedWidth(3)
            row.addWidget(quote, 0, Qt.AlignmentFlag.AlignTop)

            label = QLabel(paragraph)
            label.setObjectName("mottoLetterParagraph")
            label.setWordWrap(True)
            label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            font = label.font()
            font.setPointSize(13 if index == 0 else 12)
            font.setWeight(QFont.Weight.DemiBold if index == 0 else QFont.Weight.Normal)
            label.setFont(font)
            row.addWidget(label, 1)

            wrap = QWidget()
            wrap.setLayout(row)
            self.body_layout.addWidget(wrap)
