"""统一主题系统：集中定义深/浅两套调色板，并生成各处 QSS。

所有界面样式都应从这里取，避免颜色/圆角/间距散落在各文件里。
"""

from __future__ import annotations

from typing import Any

# 每套主题是一组设计 token。新增主题时按同样的键补齐即可。
COSMOS_THEME: dict[str, Any] = {
    "panel_bg": "rgba(255, 255, 255, {alpha})",
    "text": "#F5F7FF",
    "text_muted": "#B4C0E0",
    "text_faint": "#8E9BB8",
    "accent": "#7EB4FF",
    "accent_text": "#0B1026",
    "accent_hover": "#A0C8FF",
    "border": "rgba(255, 255, 255, 0.15)",
    "field_bg": "rgba(8, 12, 32, 0.65)",
    "field_border": "rgba(255, 255, 255, 0.18)",
    "btn_bg": "rgba(255, 255, 255, 0.10)",
    "btn_hover": "rgba(255, 255, 255, 0.16)",
    "icon_hover": "rgba(126, 180, 255, 0.18)",
    "card_bg": "transparent",
    "card_hover": "#2D3868",
    "card_border": "rgba(255, 255, 255, 0.20)",
    "task_area_bg": "#131832",
    "check_border": "rgba(255, 255, 255, 0.30)",
    "check_bg": "rgba(255, 255, 255, 0.05)",
    "track": "rgba(255, 255, 255, 0.08)",
    "scrollbar": "rgba(255, 255, 255, 0.18)",
    "scrollbar_hover": "rgba(255, 255, 255, 0.30)",
    "danger": "#FF8A8A",
    "danger_bg": "rgba(255, 120, 120, 0.16)",
    "blur_color": "#88141B3A",
    "motto_grad_start": "rgba(100, 80, 200, 0.22)",
    "motto_grad_end": "rgba(40, 60, 140, 0.12)",
    "motto_border": "rgba(140, 120, 255, 0.25)",
    "motto_icon_bg": "rgba(126, 180, 255, 0.22)",
    "motto_icon_border": "rgba(126, 180, 255, 0.45)",
    "motto_bg": "#1E2754",
    "motto_letter_bg": "#1A2248",
    "motto_header": "#C8D4F0",
    "motto_text": "#FFFFFF",
    "task_text": "#FFFFFF",
    "star_gold": "#FFD666",
    "glass": True,
    # 设置对话框专用（实色深底，避免玻璃 panel_bg 白底 + 浅字不可读）
    "dialog_bg": "#121833",
    "dialog_field_bg": "#222B54",
    "dialog_field_border": "rgba(255, 255, 255, 0.32)",
    "dialog_label": "#FFFFFF",
    "dialog_hint": "#B8C4E0",
    "dialog_btn_bg": "rgba(255, 255, 255, 0.12)",
    "dialog_btn_hover": "rgba(255, 255, 255, 0.20)",
}

THEMES: dict[str, dict[str, Any]] = {
    "cosmos": COSMOS_THEME,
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
        "motto_icon_bg": "rgba(90, 160, 255, 0.22)",
        "motto_icon_border": "rgba(90, 160, 255, 0.40)",
        "motto_bg": "#2A2A2C",
        "motto_letter_bg": "#2C2C2E",
        "motto_header": "#9A9A9E",
        "motto_text": "#ECECEC",
        "glass": False,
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
        "motto_icon_bg": "rgba(10, 132, 255, 0.14)",
        "motto_icon_border": "rgba(10, 132, 255, 0.32)",
        "motto_bg": "#F0F0F4",
        "motto_letter_bg": "#FAFAFC",
        "motto_header": "#6C6C70",
        "motto_text": "#1C1C1E",
        "glass": False,
    },
}

THEMES["light"].update(text="#202A37", text_muted="#596878", accent="#2564CC",
                       task_area_bg="#FFFFFF", panel_bg="rgba(243,245,248,{alpha})")
THEMES["dark"].update(task_area_bg="#25282E", text_muted="#AFB7C5")
THEMES["forest"] = dict(
    THEMES["dark"], forest=True, text="#EDFFF2", text_muted="#B2D3CC",
    text_faint="#A4C6C1", accent="#92EBCB", accent_text="#102C36",
    accent_hover="#BFFFF0", panel_bg="rgba(16,44,54,{alpha})",
    field_bg="rgba(22,61,68,0.96)", task_area_bg="rgba(10,40,47,0.88)", motto_bg="#165258",
    motto_letter_bg="#102C36", card_bg="transparent", card_hover="rgba(27,70,73,0.38)",
    star_gold="#FFDF93", check_border="#7BAAA3", danger="#FFAC9B",
)
from app.ui.fantasy import SCENES

SCENE_THEMES = ("forest", "cosmos", *SCENES)
for name, (_, background, field, accent) in SCENES.items():
    THEMES[name] = dict(THEMES["dark"], text="#f4f2ef", accent=accent, accent_text=background,
                        accent_hover="#ffffff", panel_bg="transparent", field_bg=field,
                        card_bg="transparent", card_hover="rgba(128,145,157,0.23)",
                        text_muted="#c3c9c9", task_area_bg=background)

DEFAULT_THEME = "forest"


def is_cosmos_theme(name: str | None) -> bool:
    """是否为星河主题（仅星河启用深空背景、玻璃面板等）。"""
    return (name or DEFAULT_THEME) == "cosmos"


def is_cosmos(p: dict[str, Any]) -> bool:
    return bool(p.get("glass"))


def get_palette(name: str | None) -> dict[str, Any]:
    """按名称取调色板，三套主题互不覆盖。"""
    key = name or DEFAULT_THEME
    return THEMES.get(key, THEMES[DEFAULT_THEME])


def panel_bg(p: dict[str, Any], opacity: float) -> str:
    """根据不透明度生成面板背景色（opacity 0.5–1.0 → alpha 0–255）。"""
    alpha = max(0, min(255, int(opacity * 255)))
    return p["panel_bg"].format(alpha=alpha)


def _dialog_bg(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_bg", "#121833")
    return p["panel_bg"].format(alpha=255)


def _dialog_field_bg(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_field_bg", p.get("card_bg", "#222B54"))
    return p["field_bg"]


def _dialog_field_border(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_field_border", p["field_border"])
    return p["field_border"]


def _dialog_label(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_label", "#FFFFFF")
    return p["text"]


def _dialog_hint(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_hint", p["text_muted"])
    return p["text_faint"]


def _dialog_btn_bg(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_btn_bg", p["btn_bg"])
    return p["btn_bg"]


def _dialog_btn_hover(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_btn_hover", p["btn_hover"])
    return p["btn_hover"]


def _dialog_dropdown_bg(p: dict[str, Any]) -> str:
    if is_cosmos(p):
        return p.get("dialog_field_bg", p.get("card_bg", "#222B54"))
    return p["panel_bg"].format(alpha=255)


def panel_qss(p: dict[str, Any], opacity: float) -> str:
    """主面板完整样式表。"""
    if is_cosmos(p):
        panel_block = """
    QFrame#panel {
        background: transparent;
        border: none;
        border-radius: 28px;
    }"""
    else:
        panel_block = f"""
    QFrame#panel {{
        background: {panel_bg(p, opacity)};
        border: 1px solid {p['border']};
        border-radius: 14px;
    }}"""
    return f"""{panel_block}
    QLabel {{
        background: transparent;
        color: {p['text']};
    }}
    QLabel#titleLabel {{
        color: {p['text']};
        font-size: 16px;
        font-weight: 600;
        letter-spacing: 0.5px;
    }}
    QLabel#starsLabel {{
        color: {p.get('star_gold', '#FFD666')};
        font-size: 11px;
        font-weight: 500;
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
    QLabel#taskTitleLabel {{
        background: transparent;
    }}
    QWidget#forestScene {{ background: transparent; }}
    QWidget#taskViewport {{ border: none; }}
    QLineEdit {{
        background: {p['field_bg']};
        border: 1px solid {p['field_border']};
        border-radius: 9px;
        padding: 8px 11px;
        color: {p['text']};
        font-size: 13px;
        selection-background-color: {p['accent']};
    }}
    QLineEdit:focus, QTextEdit:focus {{
        border: 1px solid {p['accent']};
    }}
    QWidget:focus, QPushButton:focus, QCheckBox:focus, QLineEdit:focus {{
        outline: 1px solid {p['accent']};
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
    QLabel#taskTitleLabel {{ font-family: "Microsoft YaHei UI"; font-size: 15px; }}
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
        border-radius: 14px;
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


def _motto_letter_bg(p: dict[str, Any]) -> str:
    if p.get("motto_letter_bg"):
        return p["motto_letter_bg"]
    if is_cosmos(p):
        return p.get("dialog_bg", "#1A2248")
    return p["panel_bg"].format(alpha=252)


def motto_qss(p: dict[str, Any]) -> str:
    """个性签名横幅样式。"""
    motto_bg = p.get("motto_bg", p.get("card_bg", p["field_bg"]))
    motto_header = p.get("motto_header", p["text_muted"])
    motto_text = p.get("motto_text", p["text"])
    return f"""
    QLabel#mottoHeader {{
        color: {motto_header};
        font-size: 10px;
        font-weight: 600;
        letter-spacing: 1px;
        background: transparent;
    }}
    QFrame#mottoBanner {{
        background: {motto_bg};
        border: 1px solid {p['motto_border']};
        border-radius: 14px;
    }}
    QWidget#mottoDisplay {{
        background: transparent;
    }}
    QLabel#mottoIconBadge {{
        background: {p['motto_icon_bg']};
        border: 1px solid {p['motto_icon_border']};
        border-radius: 13px;
        font-size: 13px;
        color: {motto_text};
    }}
    QLabel#mottoText {{
        color: {motto_text};
        font-size: 12px;
        font-style: italic;
        font-weight: 500;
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
        color: {motto_text};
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
        color: {motto_text};
    }}
    QPushButton#mottoLetterBtn:hover {{
        background: {p['icon_hover']};
        border: 1px solid {p['accent']};
    }}
    """


def motto_letter_qss(p: dict[str, Any]) -> str:
    """完整寄语浮层样式。"""
    letter_bg = _motto_letter_bg(p)
    motto_text = p.get("motto_text", p["text"])
    motto_header = p.get("motto_header", p["text_muted"])
    return f"""
    QFrame#mottoLetterPopup {{
        background: transparent;
    }}
    QFrame#mottoLetterCard {{
        background: {letter_bg};
        border: 1px solid {p['motto_border']};
        border-radius: 14px;
    }}
    QLabel#mottoLetterHeaderIcon {{
        font-size: 16px;
        background: transparent;
        color: {motto_text};
    }}
    QLabel#mottoLetterTitle {{
        color: {motto_header};
        font-size: 13px;
        font-weight: 600;
        background: transparent;
    }}
    QPushButton#mottoLetterClose {{
        background: transparent;
        border: none;
        border-radius: 6px;
        color: {motto_header};
        font-size: 16px;
        padding: 0;
    }}
    QPushButton#mottoLetterClose:hover {{
        background: {p['icon_hover']};
        color: {motto_text};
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
        color: {motto_text};
        font-size: 13px;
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


def task_group_qss(p: dict[str, Any]) -> str:
    """任务组标题样式。"""
    return f"""
    QWidget#taskGroupHeader {{
        background: transparent;
    }}
    QLabel#taskGroupTitle {{
        color: {p['text']};
        font-size: 14px;
        font-weight: 600;
        background: transparent;
    }}
    QLabel#taskGroupTitle[complete="true"] {{
        color: {p.get('star_gold', '#FFD666')};
    }}
    QLabel#taskGroupProgress {{
        color: {p['text_muted']};
        font-size: 11px;
        background: transparent;
    }}
    QLabel#taskGroupComplete {{
        color: {p.get('star_gold', '#FFD666')};
        font-size: 10px;
        font-style: italic;
        background: transparent;
    }}
    QFrame#taskGroupDivider {{
        color: {p['border']};
        background: {p['border']};
        border: none;
        max-height: 1px;
    }}
    QLabel#groupToggleBtn {{
        color: {p['text_muted']};
        font-size: 11px;
        background: transparent;
    }}
    QLabel#groupToggleBtn:hover {{
        color: {p['text']};
    }}
    QPushButton#groupAddBtn {{
        background: transparent;
        border: none;
        border-radius: 6px;
        color: {p['text_muted']};
        font-size: 16px;
        font-weight: bold;
    }}
    QPushButton#groupAddBtn:hover {{
        background: {p['icon_hover']};
        color: {p['accent']};
    }}
    QLineEdit#groupAddField {{
        background: {p['field_bg']};
        border: 1px solid {p['accent']};
        border-radius: 8px;
        padding: 6px 10px;
        color: {p['text']};
        font-size: 12px;
        margin: 2px 0;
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
    radius = 12 if is_cosmos(p) else 10
    title_weight = "500" if is_cosmos(p) else "normal"
    title_color = p.get("task_text", p["text"]) if is_cosmos(p) else p["text"]
    return f"""
    QWidget#taskCard {{
        background: {p['card_bg']};
        border: 1px solid {p['card_border']};
        border-radius: {radius}px;
    }}
    QWidget#taskCard:hover {{
        background: {p['card_hover']};
        border: 1px solid {p.get('border', p['card_border'])};
    }}
    QLabel#taskTitleLabel {{
        color: {title_color} !important;
        font-size: 13px;
        font-weight: {title_weight};
        background-color: transparent;
    }}
    QTextEdit#editField {{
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


def task_label_qss(p: dict[str, Any], done: bool, size: int = 15) -> str:
    """任务标题颜色：未完成强制纯白，完成态金色（!important 压过全局 QLabel）。"""
    if done:
        color = p.get("star_gold", "#FFD666") if is_cosmos(p) else p.get("text_faint", p["text"])
        weight = "normal"
    else:
        color = "#FFFFFF" if is_cosmos(p) else p["text"]
        weight = "600" if is_cosmos(p) else "normal"
    return (
        f"color: {color}; "
        f"font-size: {int(size)}px; "
        f"font-weight: {weight}; "
        f"background-color: transparent;"
    )


def group_header_controls_qss(p: dict[str, Any]) -> dict[str, str]:
    """返回分组标题行各控件的独立 QSS（直接 setStyleSheet，不被父级覆盖）。"""
    return {
        "toggle": (
            f"QLabel {{ color: {p['text_muted']}; font-size: 11px; background: transparent;"
            f" border: none; padding: 0; }}"
            f"QLabel:hover {{ color: {p['text']}; }}"
        ),
        "add_btn": (
            f"QPushButton {{ color: {p['text_muted']}; font-size: 16px; font-weight: bold;"
            f" background: transparent; border: none; border-radius: 6px; padding: 0; }}"
            f"QPushButton:hover {{ color: {p['accent']}; background: {p['icon_hover']}; }}"
        ),
        "add_field": (
            f"QTextEdit#groupAddField {{ background: {p['field_bg']}; border: 1px solid {p['accent']};"
            f" border-radius: 10px; padding: 8px 10px; color: {p['text']}; font-size: 14px; margin: 2px 0; }}"
            f"QTextEdit#groupAddField:focus {{ border: 1px solid {p['accent_hover']}; }}"
        ),
    }


def apply_task_title_palette(label, palette: dict[str, Any], done: bool) -> None:
    """QPalette 双保险，确保标题色不被祖先 QSS 覆盖。"""
    from PyQt6.QtGui import QColor, QPalette

    if is_cosmos(palette):
        hex_color = palette.get("star_gold", "#FFD666") if done else "#FFFFFF"
    else:
        hex_color = palette.get("text_faint", palette["text"]) if done else palette["text"]
    pal = label.palette()
    pal.setColor(QPalette.ColorRole.Text, QColor(hex_color))
    pal.setColor(QPalette.ColorRole.WindowText, QColor(hex_color))
    label.setPalette(pal)


def dialog_qss(p: dict[str, Any]) -> str:
    """设置对话框样式表；星河主题使用实色深底，避免玻璃 token 导致白底浅字。"""
    bg = _dialog_bg(p)
    field_bg = _dialog_field_bg(p)
    field_border = _dialog_field_border(p)
    label_color = _dialog_label(p)
    hint_color = _dialog_hint(p)
    btn_bg = _dialog_btn_bg(p)
    btn_hover = _dialog_btn_hover(p)
    dropdown_bg = _dialog_dropdown_bg(p)
    cosmos = is_cosmos(p)
    dialog_border = f"1px solid {p['border']}" if cosmos else "none"
    label_weight = "600" if cosmos else "normal"
    spin_btn = ""
    if cosmos:
        spin_btn = f"""
    QSpinBox::up-button, QSpinBox::down-button,
    QDoubleSpinBox::up-button, QDoubleSpinBox::down-button {{
        background: {btn_bg};
        border: none;
        width: 18px;
    }}
    QSpinBox::up-button:hover, QSpinBox::down-button:hover,
    QDoubleSpinBox::up-button:hover, QDoubleSpinBox::down-button:hover {{
        background: {btn_hover};
    }}
    QSpinBox::up-arrow, QDoubleSpinBox::up-arrow {{
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-bottom: 5px solid {label_color};
        width: 0; height: 0;
    }}
    QSpinBox::down-arrow, QDoubleSpinBox::down-arrow {{
        border-left: 4px solid transparent;
        border-right: 4px solid transparent;
        border-top: 5px solid {label_color};
        width: 0; height: 0;
    }}"""
    return f"""
    QDialog {{
        background: {bg};
        border: {dialog_border};
    }}
    QLabel {{
        color: {label_color};
        font-size: 13px;
        font-weight: {label_weight};
        background: transparent;
    }}
    QLabel#hintLabel {{
        color: {hint_color};
        font-size: 11px;
        font-weight: normal;
    }}
    QLabel#settingsSectionTitle {{
        color: {p['accent']};
        font-size: 16px;
        font-weight: 700;
        padding-top: 10px;
    }}
    QLabel#settingsError {{
        color: #FF8E86;
        background: rgba(150, 35, 35, 45);
        border: 1px solid rgba(255, 142, 134, 100);
        border-radius: 8px;
        padding: 7px 10px;
        font-size: 12px;
    }}
    QLineEdit, QComboBox, QSpinBox, QDoubleSpinBox {{
        background: {field_bg};
        border: 1px solid {field_border};
        border-radius: 8px;
        padding: 6px 9px;
        color: {label_color};
        font-size: 13px;
        font-weight: normal;
        selection-background-color: {p['accent']};
        selection-color: {p['accent_text']};
    }}
    QTextEdit {{
        background: {field_bg};
        border: 1px solid {field_border};
        border-radius: 8px;
        padding: 8px 10px;
        color: {label_color};
        font-size: 13px;
        font-weight: normal;
        selection-background-color: {p['accent']};
        selection-color: {p['accent_text']};
    }}
    QLineEdit:focus, QComboBox:focus, QSpinBox:focus, QDoubleSpinBox:focus, QTextEdit:focus {{
        border: 1px solid {p['accent']};
    }}
    QLineEdit:disabled, QComboBox:disabled, QSpinBox:disabled,
    QDoubleSpinBox:disabled, QTextEdit:disabled {{
        color: {p['text_muted']};
        background: {field_bg};
        border: 1px solid {field_border};
    }}
    QComboBox::drop-down {{
        border: none;
        width: 22px;
        background: transparent;
    }}
    QComboBox::down-arrow {{
        image: none;
        border-left: 5px solid transparent;
        border-right: 5px solid transparent;
        border-top: 6px solid {label_color};
        width: 0;
        height: 0;
        margin-right: 6px;
    }}
    QComboBox QAbstractItemView {{
        background: {dropdown_bg};
        color: {label_color};
        border: 1px solid {field_border};
        selection-background-color: {p['accent']};
        selection-color: {p['accent_text']};
        outline: none;
        padding: 4px;
    }}
    QCheckBox {{
        color: {label_color};
        font-weight: normal;
        background: transparent;
        spacing: 8px;
    }}
    QCheckBox:disabled {{
        color: {p['text_muted']};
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
    QCheckBox::indicator:disabled {{
        border: 1px solid {p['text_faint']};
        background: {field_bg};
    }}
    QPushButton {{
        background: {btn_bg};
        border: 1px solid {field_border};
        border-radius: 8px;
        color: {label_color};
        padding: 6px 16px;
        font-size: 13px;
        font-weight: normal;
    }}
    QPushButton:hover {{
        background: {btn_hover};
        border: 1px solid {p['accent']};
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
    QDialogButtonBox QPushButton {{
        min-width: 72px;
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
    {spin_btn}
    """


def archive_qss(p: dict[str, Any]) -> str:
    """归档对话框样式，三套主题均从 palette token 取色。"""
    bg = _dialog_bg(p)
    field_border = _dialog_field_border(p)
    label_color = _dialog_label(p)
    hint_color = _dialog_hint(p)
    btn_bg = _dialog_btn_bg(p)
    btn_hover = _dialog_btn_hover(p)
    cosmos = is_cosmos(p)
    dialog_border = f"1px solid {p['border']}" if cosmos else "none"
    return f"""
    QDialog {{
        background: {bg};
        border: {dialog_border};
    }}
    QLabel#archiveHeader {{
        color: {label_color};
        font-size: 14px;
        font-weight: 600;
        background: transparent;
    }}
    QLabel#archiveMeta {{
        color: {hint_color};
        font-size: 11px;
        background: transparent;
    }}
    QLabel#archiveEmpty {{
        color: {hint_color};
        font-size: 12px;
        background: transparent;
        padding: 18px 6px;
    }}
    QScrollArea#archiveScroll {{
        background: transparent;
        border: none;
    }}
    QWidget#archiveContent {{
        background: transparent;
    }}
    QWidget#archiveRow {{
        background: {p['card_bg']};
        border: 1px solid {p['card_border']};
        border-radius: 12px;
    }}
    QWidget#archiveRow:hover {{
        background: {p['card_hover']};
    }}
    QLabel#archiveTitle {{
        color: {label_color};
        font-size: 13px;
        font-weight: 500;
        background: transparent;
    }}
    QPushButton {{
        background: {btn_bg};
        border: 1px solid {field_border};
        border-radius: 8px;
        color: {label_color};
        padding: 6px 12px;
        font-size: 12px;
    }}
    QPushButton:hover {{
        background: {btn_hover};
    }}
    QPushButton:disabled {{
        color: {p['text_faint']};
    }}
    QPushButton#archiveRestoreBtn {{
        background: {p['accent']};
        border: 1px solid {p['accent']};
        color: {p['accent_text']};
        font-weight: 600;
    }}
    QPushButton#archiveRestoreBtn:hover {{
        background: {p['accent_hover']};
        border: 1px solid {p['accent_hover']};
    }}
    QPushButton#archiveDeleteBtn {{
        background: transparent;
        border: 1px solid {p['border']};
        color: {p['text_muted']};
    }}
    QPushButton#archiveDeleteBtn:hover {{
        background: {p['danger_bg']};
        border: 1px solid {p['danger']};
        color: {p['danger']};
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


def tooltip_qss(palette: dict[str, Any]) -> str:
    return (f"QToolTip {{ color: {_dialog_label(palette)}; background-color: {_dialog_bg(palette)}; "
            f"border: 1px solid {_dialog_field_border(palette)}; padding: 4px 7px; }}")


def task_type_style(config):
    import json
    family = json.dumps(config.get("task_font_family") or "Microsoft YaHei UI", ensure_ascii=False)
    return f"font-family: {family}; font-size: {int(config.get('task_font', 15))}px;"
