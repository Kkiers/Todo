"""设置对话框。"""

from __future__ import annotations

import re

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtGui import QFont
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
    QFontComboBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QVBoxLayout,
    QTextEdit,
    QWidget,
)

from app.config import load_config, save_config
from app.ui import theme
from app.ui.motto_banner import MOTTO_ICONS


class SettingsDialog(QDialog):
    settings_saved = pyqtSignal(dict)

    THEME_OPTIONS = [
        ("月光森林", "forest"),
        ("星河深空", "cosmos"),
        ("浅色", "light"),
        ("深色", "dark"),
        *((values[0], key) for key, values in theme.SCENES.items()),
    ]

    BLUR_PRESETS = [
        ("灰色磨砂", "#66404040"),
        ("深色磨砂", "#99000000"),
        ("浅灰磨砂", "#88CCCCCC"),
        ("蓝灰磨砂", "#66405060"),
        ("暖灰磨砂", "#66505040"),
    ]

    CELEBRATION_OPTIONS = [
        ("关闭", "off"),
        ("萤火微光", "firefly"),
        ("烟花绽放", "firework"),
        ("纸屑飞舞", "confetti"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self._config = load_config()
        self._loading = True
        self.setWindowTitle("设置")
        self.setMinimumWidth(420)
        self.setMinimumHeight(360)
        self._build_ui()
        self._load_values()
        self._apply_theme()
        self._clamp_dialog_height()

    def _clamp_dialog_height(self) -> None:
        screen = QApplication.primaryScreen()
        if screen:
            max_h = max(420, int(screen.availableGeometry().height() * 0.82))
            self.setMaximumHeight(max_h)
            self.resize(460, min(620, max_h))
        else:
            self.setMaximumHeight(560)
            self.resize(440, 520)

    def _section(self, layout: QVBoxLayout, title: str, description: str) -> QFormLayout:
        heading = QLabel(title)
        heading.setObjectName("settingsSectionTitle")
        layout.addWidget(heading)
        detail = QLabel(description)
        detail.setObjectName("hintLabel")
        detail.setWordWrap(True)
        layout.addWidget(detail)
        form = QFormLayout()
        form.setSpacing(10)
        form.setFieldGrowthPolicy(QFormLayout.FieldGrowthPolicy.AllNonFixedFieldsGrow)
        layout.addLayout(form)
        return form

    def _build_ui(self) -> None:
        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 14, 16, 12)
        layout.setSpacing(10)

        scroll = QScrollArea()
        scroll.setObjectName("settingsScroll")
        scroll.setWidgetResizable(True)
        scroll.setFrameShape(QFrame.Shape.NoFrame)
        scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)

        scroll_content = QWidget()
        scroll_content.setObjectName("settingsScrollContent")
        scroll_layout = QVBoxLayout(scroll_content)
        scroll_layout.setContentsMargins(0, 0, 6, 0)
        scroll_layout.setSpacing(9)

        appearance = self._section(
            scroll_layout, "外观", "主题决定场景、窗口轮廓和配色。浅色与深色主题使用规整圆角。"
        )
        self.theme_combo = QComboBox()
        for label, _ in self.THEME_OPTIONS:
            self.theme_combo.addItem(label)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        appearance.addRow("主题", self.theme_combo)

        self.task_family = QFontComboBox()
        appearance.addRow("任务字体", self.task_family)
        self.task_font_spin = QSpinBox()
        self.task_font_spin.setRange(12, 36)
        self.task_font_spin.setSuffix(" px")
        appearance.addRow("字号", self.task_font_spin)
        self.font_preview = QLabel("把今天想做的一件事写下来")
        self.font_preview.setWordWrap(True)
        appearance.addRow("预览", self.font_preview)
        self.task_family.currentFontChanged.connect(self._preview_font)
        self.task_font_spin.valueChanged.connect(self._preview_font)

        self.opacity_spin = QDoubleSpinBox()
        self.opacity_spin.setRange(0.5, 1.0)
        self.opacity_spin.setSingleStep(0.05)
        appearance.addRow("窗口不透明度", self.opacity_spin)

        self.task_shade = QSpinBox()
        self.task_shade.setRange(0, 100)
        self.task_shade.setSuffix("%")
        appearance.addRow("场景任务底色", self.task_shade)
        self.waves_check = QCheckBox("使用主题专属窗口轮廓")
        self.motion_check = QCheckBox("开启环境动画")
        self.compact_check = QCheckBox("精简显示，留出更多任务空间")
        appearance.addRow("", self.waves_check)
        appearance.addRow("", self.motion_check)
        appearance.addRow("", self.compact_check)

        window = self._section(
            scroll_layout, "窗口行为", "设置停靠位置、隐藏方式和窗口尺寸。"
        )
        self.dock_combo = QComboBox()
        self.dock_combo.addItems(["上边缘", "下边缘", "左边缘", "右边缘"])
        window.addRow("停靠位置", self.dock_combo)

        size_row = QHBoxLayout()
        self.width_spin = QSpinBox()
        self.width_spin.setRange(400, max(900, self.screen().availableGeometry().width(), int(self._config.get("window_width", 460))))
        self.width_spin.setSuffix(" px")
        self.height_spin = QSpinBox()
        self.height_spin.setRange(520, max(1400, self.screen().availableGeometry().height(), int(self._config.get("window_height", 740))))
        self.height_spin.setSuffix(" px")
        size_row.addWidget(self.width_spin)
        size_row.addWidget(QLabel("×"))
        size_row.addWidget(self.height_spin)
        window.addRow("窗口尺寸", size_row)

        self.peek_spin = QSpinBox()
        self.peek_spin.setRange(4, 24)
        self.peek_spin.setSuffix(" px")
        window.addRow("隐藏后露出", self.peek_spin)

        self.always_top_check = QCheckBox("窗口始终置顶")
        self.auto_hide_check = QCheckBox("鼠标离开后自动隐藏到边缘")
        window.addRow("", self.always_top_check)
        window.addRow("", self.auto_hide_check)

        blur_row = QHBoxLayout()
        self.blur_combo = QComboBox()
        self.blur_combo.addItem("跟随主题")
        for label, _ in self.BLUR_PRESETS:
            self.blur_combo.addItem(label)
        self.blur_combo.addItem("自定义")
        self.blur_combo.currentIndexChanged.connect(self._select_blur_preset)
        self.blur_custom = QLineEdit()
        self.blur_custom.setPlaceholderText("#AARRGGBB")
        self.blur_custom.textEdited.connect(self._custom_blur_changed)
        blur_row.addWidget(self.blur_combo, 2)
        blur_row.addWidget(self.blur_custom, 1)
        window.addRow("磨砂配色", blur_row)
        self.blur_hint = QLabel("场景主题使用动态背景，磨砂配色只用于浅色与深色主题。")
        self.blur_hint.setObjectName("hintLabel")
        self.blur_hint.setWordWrap(True)
        window.addRow("", self.blur_hint)

        ai = self._section(
            scroll_layout, "AI 拆分", "手动建组和添加任务无需密钥。这里仅影响 AI 拆分与整理。"
        )
        key_row = QHBoxLayout()
        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setPlaceholderText("sk-...")
        self.show_key_btn = QPushButton("显示")
        self.show_key_btn.setCheckable(True)
        self.show_key_btn.setFixedWidth(58)
        self.show_key_btn.toggled.connect(self._toggle_api_key)
        key_row.addWidget(self.api_key_edit, 1)
        key_row.addWidget(self.show_key_btn)
        ai.addRow("API Key", key_row)

        self.api_base_edit = QLineEdit()
        ai.addRow("API 地址", self.api_base_edit)
        self.model_edit = QLineEdit()
        ai.addRow("模型", self.model_edit)

        feedback = self._section(
            scroll_layout, "鼓励反馈", "完成任务时给出适量反馈，签名用于首页的短句和寄语。"
        )
        self.celebration_check = QCheckBox("完成任务时播放庆祝特效")
        feedback.addRow("", self.celebration_check)
        self.celebration_combo = QComboBox()
        for label, _ in self.CELEBRATION_OPTIONS[1:]:
            self.celebration_combo.addItem(label)
        self.celebration_check.toggled.connect(self._sync_controls)
        feedback.addRow("庆祝样式", self.celebration_combo)

        self.motto_check = QCheckBox("显示个性签名")
        self.motto_check.toggled.connect(self._sync_controls)
        feedback.addRow("", self.motto_check)
        self.motto_edit = QLineEdit()
        self.motto_edit.setPlaceholderText("横幅上显示的一句短话…")
        feedback.addRow("短句", self.motto_edit)
        self.motto_full_edit = QTextEdit()
        self.motto_full_edit.setPlaceholderText("完整寄语，空一行表示新段落")
        self.motto_full_edit.setMinimumHeight(100)
        self.motto_full_edit.setMaximumHeight(160)
        feedback.addRow("完整寄语", self.motto_full_edit)
        self.motto_icon_combo = QComboBox()
        for icon in MOTTO_ICONS:
            self.motto_icon_combo.addItem(icon)
        feedback.addRow("签名图标", self.motto_icon_combo)

        privacy = QLabel("API Key 只保存在本机用户目录 ~/.desktop_todo/config.json")
        privacy.setObjectName("hintLabel")
        privacy.setWordWrap(True)
        scroll_layout.addWidget(privacy)
        scroll_layout.addStretch(1)
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

        self.error_label = QLabel()
        self.error_label.setObjectName("settingsError")
        self.error_label.setWordWrap(True)
        self.error_label.hide()
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("保存")
        buttons.button(QDialogButtonBox.StandardButton.Cancel).setText("取消")
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_values(self) -> None:
        c = self._config
        theme_idx = next(
            (i for i, (_, v) in enumerate(self.THEME_OPTIONS) if v == c.get("theme", "forest")),
            0,
        )
        self.theme_combo.setCurrentIndex(theme_idx)

        self.api_key_edit.setText(c.get("api_key", ""))
        self.api_base_edit.setText(c.get("api_base", "https://api.deepseek.com"))
        self.model_edit.setText(c.get("model", "deepseek-chat"))

        edge_map = {"top": 0, "bottom": 1, "left": 2, "right": 3}
        self.dock_combo.setCurrentIndex(edge_map.get(c.get("dock_edge", "right"), 3))

        self.width_spin.setValue(int(c.get("window_width", 460)))
        self.height_spin.setValue(int(c.get("window_height", 740)))
        self.task_family.setCurrentFont(QFont(c.get("task_font_family") or "Microsoft YaHei UI"))
        self.task_font_spin.setValue(int(c.get("task_font", 15)))
        self.peek_spin.setValue(int(c.get("peek_size", 8)))
        self.task_shade.setValue(c.get("forest_task_shade", 28))
        self.opacity_spin.setValue(float(c.get("opacity", 0.92)))
        self.always_top_check.setChecked(bool(c.get("always_on_top", True)))
        self.auto_hide_check.setChecked(bool(c.get("auto_hide", True)))
        self.celebration_check.setChecked(bool(c.get("celebration_enabled", True)))

        style = c.get("celebration_style", "firefly")
        style_map = {"firefly": 0, "firework": 1, "confetti": 2, "both": 1, "off": 0}
        self.celebration_combo.setCurrentIndex(style_map.get(style, 0))

        self.waves_check.setChecked(bool(c.get("waves", True)))
        self.motion_check.setChecked(bool(c.get("scene_motion", True)))
        self.compact_check.setChecked(bool(c.get("compact_mode", False)))
        self.motto_check.setChecked(bool(c.get("motto_enabled", False)))
        self.motto_edit.setText(c.get("motto_text", "咱们先拿出一样作业开始写好不好~✦"))
        self.motto_full_edit.setPlainText(c.get("motto_full", ""))
        icon = c.get("motto_icon", "✨")
        if icon in MOTTO_ICONS:
            self.motto_icon_combo.setCurrentIndex(MOTTO_ICONS.index(icon))

        blur_color = c.get("blur_color", theme.get_palette(self._current_theme_name())["blur_color"])
        theme_blur = theme.get_palette(self._current_theme_name())["blur_color"]
        matching = next((i for i, (_, color) in enumerate(self.BLUR_PRESETS)
                         if color.lower() == blur_color.lower()), -1)
        if blur_color.lower() == theme_blur.lower():
            self.blur_combo.setCurrentIndex(0)
            self.blur_custom.clear()
        elif matching >= 0:
            self.blur_combo.setCurrentIndex(matching + 1)
            self.blur_custom.clear()
        else:
            self.blur_combo.setCurrentIndex(len(self.BLUR_PRESETS) + 1)
            self.blur_custom.setText(blur_color)
        self._loading = False
        self._sync_controls()

    def _select_blur_preset(self, index: int) -> None:
        del index
        self._sync_controls()
        if not self._loading:
            self._clear_error()

    def _custom_blur_changed(self, text: str) -> None:
        del text
        self._clear_error()

    def _current_theme_name(self) -> str:
        index = max(0, self.theme_combo.currentIndex())
        return self.THEME_OPTIONS[index][1]

    def _preview_font(self):
        style = theme.task_type_style({"task_font_family": self.task_family.currentFont().family(),
                                      "task_font": self.task_font_spin.value()})
        self.font_preview.setStyleSheet(style)

    def _apply_theme(self) -> None:
        self.setStyleSheet(theme.dialog_qss(theme.get_palette(self._current_theme_name())))

    def _on_theme_changed(self) -> None:
        self._apply_theme()
        self._sync_controls()

    def _toggle_api_key(self, visible: bool) -> None:
        self.api_key_edit.setEchoMode(
            QLineEdit.EchoMode.Normal if visible else QLineEdit.EchoMode.Password
        )
        self.show_key_btn.setText("隐藏" if visible else "显示")

    def _sync_controls(self) -> None:
        immersive = self._current_theme_name() in theme.SCENE_THEMES
        if hasattr(self, "waves_check"):
            self.task_shade.setEnabled(immersive)
            self.waves_check.setEnabled(immersive)
        blur_enabled = not immersive
        if hasattr(self, "blur_combo"):
            self.blur_combo.setEnabled(blur_enabled)
            custom_index = len(self.BLUR_PRESETS) + 1
            self.blur_custom.setEnabled(
                blur_enabled and self.blur_combo.currentIndex() == custom_index
            )
            self.blur_hint.setVisible(immersive)
        if hasattr(self, "celebration_combo"):
            self.celebration_combo.setEnabled(self.celebration_check.isChecked())
        if hasattr(self, "motto_edit"):
            enabled = self.motto_check.isChecked()
            self.motto_edit.setEnabled(enabled)
            self.motto_full_edit.setEnabled(enabled)
            self.motto_icon_combo.setEnabled(enabled)

    def _clear_error(self) -> None:
        if hasattr(self, "error_label"):
            self.error_label.clear()
            self.error_label.hide()

    def _show_error(self, message: str, widget: QWidget) -> None:
        self.error_label.setText(message)
        self.error_label.show()
        widget.setFocus()

    def _selected_blur_color(self) -> str | None:
        if self._current_theme_name() in theme.SCENE_THEMES:
            return self._config.get("blur_color", "#66404040")
        index = self.blur_combo.currentIndex()
        if index == 0:
            return theme.get_palette(self._current_theme_name())["blur_color"]
        if 1 <= index <= len(self.BLUR_PRESETS):
            return self.BLUR_PRESETS[index - 1][1]
        custom = self.blur_custom.text().strip()
        if re.fullmatch(r"#[0-9a-fA-F]{6}([0-9a-fA-F]{2})?", custom):
            return custom
        self._show_error("自定义磨砂颜色需要填写 #RRGGBB 或 #AARRGGBB。", self.blur_custom)
        return None

    def _save(self) -> None:
        self._clear_error()
        api_base = self.api_base_edit.text().strip() or "https://api.deepseek.com"
        if not api_base.startswith(("http://", "https://")):
            self._show_error("API 地址需要以 http:// 或 https:// 开头。", self.api_base_edit)
            return
        blur_color = self._selected_blur_color()
        if blur_color is None:
            return

        edge_values = ["top", "bottom", "left", "right"]
        style_values = ["firefly", "firework", "confetti"]
        celebration_style = style_values[max(0, self.celebration_combo.currentIndex())]

        self._config = load_config()
        self._config.update(
            {
                "theme": self._current_theme_name(),
                "waves": self.waves_check.isChecked(),
                "scene_motion": self.motion_check.isChecked(),
                "compact_mode": self.compact_check.isChecked(),
                "size_chosen": True,
                "api_key": self.api_key_edit.text().strip(),
                "api_base": api_base,
                "model": self.model_edit.text().strip() or "deepseek-chat",
                "dock_edge": edge_values[max(0, self.dock_combo.currentIndex())],
                "window_width": self.width_spin.value(),
                "window_height": self.height_spin.value(),
                "task_font": self.task_font_spin.value(),
                "task_font_family": self.task_family.currentFont().family(),
                "peek_size": self.peek_spin.value(),
                "opacity": self.opacity_spin.value(),
                "forest_task_shade": self.task_shade.value(),
                "blur_color": blur_color,
                "always_on_top": self.always_top_check.isChecked(),
                "auto_hide": self.auto_hide_check.isChecked(),
                "celebration_enabled": self.celebration_check.isChecked(),
                "celebration_style": celebration_style,
                "motto_enabled": self.motto_check.isChecked(),
                "motto_text": self.motto_edit.text().strip(),
                "motto_full": self.motto_full_edit.toPlainText().strip(),
                "motto_icon": self.motto_icon_combo.currentText(),
            }
        )
        save_config(self._config)
        saved_config = dict(self._config)
        self.accept()
        self.settings_saved.emit(saved_config)
