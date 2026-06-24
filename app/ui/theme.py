"""统一主题系统：集中定义深/浅两套调色板，并生成各处 QSS。

所有界面样式都应从这里取，避免颜色/圆角/间距散落在各文件里。
"""

from __future__ import annotations

from typing import Any

# 每套主题是一组设计 token。新增主题时按同样的键补齐即可。
THEMES: dict[str, dict[str, Any]] = {
    "dark": {
        "panel_bg": "rgba(28, 28, 30, {alpha})",
        "text": "#ECECEC",
        "text_muted": "#9A9A9E",
        "text_faint": "#6C6C70",
        "accent": "#5AA0FF",
        "accent_text": "#FFFFFF",
        "accent_hover": "#74B0FF",
        "border": "rgba(255, 255, 255, 0.12)",
        "field_bg": "rgba(255, 255, 255, 0.08)",
        "field_border": "rgba(255, 255, 255, 0.16)",
        "btn_bg": "rgba(255, 255, 255, 0.10)",
        "btn_hover": "rgba(255, 255, 255, 0.18)",
        "icon_hover": "rgba(255, 255, 255, 0.14)",
        "card_bg": "rgba(255, 255, 255, 0.05)",
        "card_hover": "rgba(255, 255, 255, 0.09)",
        "card_border": "rgba(255, 255, 255, 0.08)",
        "task_area_bg": "rgba(0, 0, 0, 0.28)",
        "check_border": "rgba(255, 255, 255, 0.35)",
        "check_bg": "rgba(255, 255, 255, 0.06)",
        "track": "rgba(255, 255, 255, 0.10)",
        "scrollbar": "rgba(255, 255, 255, 0.20)",
        "scrollbar_hover": "rgba(255, 255, 255, 0.32)",
        "danger": "#FF6B6B",
        "danger_bg": "rgba(255, 90, 90, 0.18)",
        "blur_color": "#66404040",
        "motto_grad_start": "rgba(90, 160, 255, 0.14)",
        "motto_grad_end": "rgba(255, 255, 255, 0.04)",
        "motto_border": "rgba(90, 160, 255, 0.22)",
        "motto_icon_bg": "rgba(90, 160, 255, 0.18)",
        "motto_icon_border": "rgba(90, 160, 255, 0.35)",
        "motto_text": "#C8DFFF",
    },
    "light": {
        "panel_bg": "rgba(250, 250, 252, {alpha})",
        "text": "#1C1C1E",
        "text_muted": "#6C6C70",
        "text_faint": "#9A9A9E",
        "accent": "#0A84FF",
        "accent_text": "#FFFFFF",
        "accent_hover": "#3D9BFF",
        "border": "rgba(0, 0, 0, 0.10)",
        "field_bg": "rgba(0, 0, 0, 0.04)",
        "field_border": "rgba(0, 0, 0, 0.14)",
        "btn_bg": "rgba(0, 0, 0, 0.05)",
        "btn_hover": "rgba(0, 0, 0, 0.10)",
        "icon_hover": "rgba(0, 0, 0, 0.08)",
        "card_bg": "rgba(0, 0, 0, 0.035)",
        "card_hover": "rgba(0, 0, 0, 0.07)",
        "card_border": "rgba(0, 0, 0, 0.06)",
        "task_area_bg": "rgba(0, 0, 0, 0.04)",
        "check_border": "rgba(0, 0, 0, 0.30)",
        "check_bg": "rgba(0, 0, 0, 0.04)",
        "track": "rgba(0, 0, 0, 0.08)",
        "scrollbar": "rgba(0, 0, 0, 0.20)",
        "scrollbar_hover": "rgba(0, 0, 0, 0.32)",
        "danger": "#E5484D",
        "danger_bg": "rgba(229, 72, 77, 0.16)",
        "blur_color": "#CCEFEFF2",
        "motto_grad_start": "rgba(10, 132, 255, 0.10)",
        "motto_grad_end": "rgba(0, 0, 0, 0.02)",
        "motto_border": "rgba(10, 132, 255, 0.18)",
        "motto_icon_bg": "rgba(10, 132, 255, 0.12)",
        "motto_icon_border": "rgba(10, 132, 255, 0.28)",
        "motto_text": "#3A6FA8",
    },
}

DEFAULT_THEME = "dark"


def get_palette(name: str | None) -> dict[str, Any]:
    """按名称取调色板，未知名回退到默认主题。"""
    return THEMES.get(name or DEFAULT_THEME, THEMES[DEFAULT_THEME])


def panel_bg(p: dict[str, Any], opacity: float) -> str:
    """根据不透明度生成面板背景色（opacity 0.5–1.0 → alpha 0–255）。"""
    alpha = max(0, min(255, int(opacity * 235)))
    return p["panel_bg"].format(alpha=alpha)


def panel_qss(p: dict[str, Any], opacity: float) -> str:
    """主面板完整样式表。"""
    return f"""
    QFrame#panel {{
        background: {panel_bg(p, opacity)};
        border: 1px solid {p['border']};
        border-radius: 14px;
    }}
    QLabel {{
        background: transparent;
        color: {p['text']};
    }}
    QLabel#titleLabel {{
        color: {p['text']};
        font-size: 14px;
        font-weight: 600;
    }}
    QLabel#statusLabel {{
        color: {p['text_muted']};
        font-size: 11px;
    }}
    QLabel#progressLabel {{
        color: {p['text_muted']};
        font-size: 11px;
    }}
    QLabel#emptyLabel {{
        color: {p['text_faint']};
        font-size: 12px;
        padding: 12px 6px;
    }}
    QLineEdit {{
        background: {p['field_bg']};
        border: 1px solid {p['field_border']};
        border-radius: 9px;
        padding: 8px 11px;
        color: {p['text']};
        font-size: 13px;
        selection-background-color: {p['accent']};
    }}
    QLineEdit:focus {{
        border: 1px solid {p['accent']};
    }}
    QPushButton {{
        background: {p['btn_bg']};
        border: 1px solid {p['border']};
        border-radius: 9px;
        color: {p['text']};
        padding: 7px 12px;
        font-size: 12px;
    }}
    QPushButton:hover {{
        background: {p['btn_hover']};
    }}
    QPushButton:disabled {{
        color: {p['text_faint']};
    }}
    QPushButton#primaryBtn {{
        background: {p['accent']};
        border: 1px solid {p['accent']};
        color: {p['accent_text']};
        font-weight: 600;
    }}
    QPushButton#primaryBtn:hover {{
        background: {p['accent_hover']};
        border: 1px solid {p['accent_hover']};
    }}
    QPushButton#primaryBtn:disabled {{
        background: {p['btn_bg']};
        border: 1px solid {p['border']};
        color: {p['text_faint']};
    }}
    QPushButton#iconBtn {{
        background: transparent;
        border: none;
        border-radius: 8px;
        color: {p['text_muted']};
        font-size: 14px;
        padding: 0;
    }}
    QPushButton#iconBtn:hover {{
        background: {p['icon_hover']};
        color: {p['text']};
    }}
    QProgressBar {{
        background: {p['track']};
        border: none;
        border-radius: 3px;
        max-height: 6px;
        min-height: 6px;
    }}
    QProgressBar::chunk {{
        background: {p['accent']};
        border-radius: 3px;
    }}
    QScrollArea#taskScroll {{
        background: {p['task_area_bg']};
        border: 1px solid {p['card_border']};
        border-radius: 10px;
    }}
    QWidget#taskViewport {{
        background: {p['task_area_bg']};
    }}
    QWidget#taskContainer {{
        background: transparent;
    }}
    QScrollArea {{
        background: transparent;
        border: none;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p['scrollbar']};
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollBar::handle:vertical:hover {{
        background: {p['scrollbar_hover']};
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollBar::add-page:vertical, QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    """


def motto_qss(p: dict[str, Any]) -> str:
    """个性签名横幅样式。"""
    return f"""
    QFrame#mottoBanner {{
        background: qlineargradient(
            x1:0, y1:0, x2:1, y2:0,
            stop:0 {p['motto_grad_start']},
            stop:1 {p['motto_grad_end']}
        );
        border: 1px solid {p['motto_border']};
        border-radius: 10px;
    }}
    QWidget#mottoDisplay {{
        background: transparent;
    }}
    QLabel#mottoIconBadge {{
        background: {p['motto_icon_bg']};
        border: 1px solid {p['motto_icon_border']};
        border-radius: 13px;
        font-size: 13px;
        color: {p['text']};
    }}
    QLabel#mottoText {{
        color: {p['motto_text']};
        font-size: 12px;
        font-style: italic;
        background: transparent;
        padding-top: 2px;
    }}
    QWidget#mottoEditRow {{
        background: transparent;
    }}
    QLabel#mottoIconPicker {{
        background: {p['motto_icon_bg']};
        border: 1px solid {p['accent']};
        border-radius: 14px;
        font-size: 14px;
    }}
    QLabel#mottoIconPicker:hover {{
        background: {p['icon_hover']};
    }}
    QLineEdit#mottoEditField {{
        background: {p['field_bg']};
        border: 1px solid {p['accent']};
        border-radius: 8px;
        padding: 5px 9px;
        color: {p['text']};
        font-size: 12px;
        font-style: italic;
    }}
    QPushButton#mottoLetterBtn {{
        background: {p['motto_icon_bg']};
        border: 1px solid {p['motto_icon_border']};
        border-radius: 8px;
        font-size: 13px;
        padding: 0;
    }}
    QPushButton#mottoLetterBtn:hover {{
        background: {p['icon_hover']};
        border: 1px solid {p['accent']};
    }}
    """


def motto_letter_qss(p: dict[str, Any]) -> str:
    """完整寄语浮层样式。"""
    return f"""
    QFrame#mottoLetterPopup {{
        background: transparent;
    }}
    QFrame#mottoLetterCard {{
        background: {p['panel_bg'].format(alpha=252)};
        border: 1px solid {p['motto_border']};
        border-radius: 14px;
    }}
    QLabel#mottoLetterHeaderIcon {{
        font-size: 16px;
        background: transparent;
    }}
    QLabel#mottoLetterTitle {{
        color: {p['text']};
        font-size: 13px;
        font-weight: 600;
        background: transparent;
    }}
    QPushButton#mottoLetterClose {{
        background: transparent;
        border: none;
        border-radius: 6px;
        color: {p['text_muted']};
        font-size: 16px;
        padding: 0;
    }}
    QPushButton#mottoLetterClose:hover {{
        background: {p['icon_hover']};
        color: {p['text']};
    }}
    QScrollArea#mottoLetterScroll {{
        background: transparent;
        border: none;
    }}
    QWidget#mottoLetterBody {{
        background: transparent;
    }}
    QFrame#mottoLetterQuote {{
        background: {p['accent']};
        border-radius: 2px;
        min-height: 18px;
    }}
    QLabel#mottoLetterParagraph {{
        color: {p['text']};
        font-size: 12px;
        line-height: 1.5;
        background: transparent;
        padding-bottom: 2px;
    }}
    QScrollBar:vertical {{
        background: transparent;
        width: 7px;
        margin: 2px;
    }}
    QScrollBar::handle:vertical {{
        background: {p['scrollbar']};
        border-radius: 3px;
        min-height: 24px;
    }}
    QScrollBar::add-line:vertical, QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    """


def checkbox_qss(p: dict[str, Any]) -> str:
    """任务行复选框样式。"""
    return f"""
    QCheckBox {{ background: transparent; }}
    QCheckBox::indicator {{
        width: 17px; height: 17px;
        border-radius: 5px;
        border: 1px solid {p['check_border']};
        background: {p['check_bg']};
    }}
    QCheckBox::indicator:hover {{
        border: 1px solid {p['accent']};
    }}
    QCheckBox::indicator:checked {{
        background: {p['accent']};
        border: 1px solid {p['accent']};
    }}
    """


def card_qss(p: dict[str, Any]) -> str:
    """单个任务卡的样式（hover 高亮）。"""
    return f"""
    QWidget#taskCard {{
        background: {p['card_bg']};
        border: 1px solid {p['card_border']};
        border-radius: 10px;
    }}
    QWidget#taskCard:hover {{
        background: {p['card_hover']};
    }}
    QLineEdit#editField {{
        background: {p['field_bg']};
        border: 1px solid {p['accent']};
        border-radius: 6px;
        padding: 3px 6px;
        color: {p['text']};
        font-size: 13px;
    }}
    QPushButton#removeBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        color: {p['text_faint']};
        font-size: 15px;
    }}
    QPushButton#removeBtn:hover {{
        background: {p['danger_bg']};
        color: {p['danger']};
    }}
    """


def task_label_qss(p: dict[str, Any], done: bool) -> str:
    """任务标题文字颜色（完成态变淡）。"""
    color = p["text_faint"] if done else p["text"]
    return f"color: {color}; font-size: 13px; background: transparent;"


def dialog_qss(p: dict[str, Any]) -> str:
    """设置对话框样式表，与主面板同源。"""
    return f"""
    QDialog {{
        background: {p['panel_bg'].format(alpha=255)};
    }}
    QLabel {{
        color: {p['text']};
        font-size: 13px;
        background: transparent;
    }}
    QLabel#hintLabel {{
        color: {p['text_faint']};
        font-size: 11px;
    }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background: {p['field_bg']};
        border: 1px solid {p['field_border']};
        border-radius: 8px;
        padding: 6px 9px;
        color: {p['text']};
        font-size: 13px;
        selection-background-color: {p['accent']};
    }}
    QTextEdit {{
        background: {p['field_bg']};
        border: 1px solid {p['field_border']};
        border-radius: 8px;
        padding: 8px 10px;
        color: {p['text']};
        font-size: 13px;
        selection-background-color: {p['accent']};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
        border: 1px solid {p['accent']};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 18px;
    }}
    QComboBox QAbstractItemView {{
        background: {p['panel_bg'].format(alpha=255)};
        color: {p['text']};
        border: 1px solid {p['border']};
        selection-background-color: {p['accent']};
        selection-color: {p['accent_text']};
        outline: none;
    }}
    QCheckBox {{
        color: {p['text']};
        background: transparent;
    }}
    QCheckBox::indicator {{
        width: 17px; height: 17px;
        border-radius: 5px;
        border: 1px solid {p['check_border']};
        background: {p['check_bg']};
    }}
    QCheckBox::indicator:checked {{
        background: {p['accent']};
        border: 1px solid {p['accent']};
    }}
    QPushButton {{
        background: {p['btn_bg']};
        border: 1px solid {p['border']};
        border-radius: 8px;
        color: {p['text']};
        padding: 6px 16px;
        font-size: 13px;
    }}
    QPushButton:hover {{
        background: {p['btn_hover']};
    }}
    QPushButton:default {{
        background: {p['accent']};
        border: 1px solid {p['accent']};
        color: {p['accent_text']};
        font-weight: 600;
    }}
    QPushButton:default:hover {{
        background: {p['accent_hover']};
        border: 1px solid {p['accent_hover']};
    }}
    QScrollArea#settingsScroll {{
        background: transparent;
        border: none;
    }}
    QWidget#settingsScrollContent {{
        background: transparent;
    }}
    QScrollArea#settingsScroll QScrollBar:vertical {{
        background: transparent;
        width: 8px;
        margin: 2px;
    }}
    QScrollArea#settingsScroll QScrollBar::handle:vertical {{
        background: {p['scrollbar']};
        border-radius: 4px;
        min-height: 28px;
    }}
    QScrollArea#settingsScroll QScrollBar::handle:vertical:hover {{
        background: {p['scrollbar_hover']};
    }}
    QScrollArea#settingsScroll QScrollBar::add-line:vertical,
    QScrollArea#settingsScroll QScrollBar::sub-line:vertical {{
        height: 0;
    }}
    QScrollArea#settingsScroll QScrollBar::add-page:vertical,
    QScrollArea#settingsScroll QScrollBar::sub-page:vertical {{
        background: transparent;
    }}
    """
