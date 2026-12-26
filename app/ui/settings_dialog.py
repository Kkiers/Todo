"""设置对话框。"""

from __future__ import annotations

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QDoubleSpinBox,
    QFormLayout,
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
        ("浅色", "light"),
        ("深色", "dark"),
        ("星河深空", "cosmos"),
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
        ("超新星", "both"),
        ("超新星", "firework"),
        ("超新星", "confetti"),
    ]

    def __init__(self, parent=None):
        super().__init__(parent)
        self.setWindowTitle("设置")
        self.setMinimumWidth(420)
        self.setMinimumHeight(360)
        self._config = load_config()
        self._build_ui()
        self._load_values()
        self._apply_theme()
        self._clamp_dialog_height()

    def _clamp_dialog_height(self) -> None:
        screen = QApplication.primaryScreen()
        if screen:
            max_h = int(screen.availableGeometry().height() * 0.82)
            self.setMaximumHeight(max(max_h, 420))
            self.resize(440, min(520, max_h))
        else:
            self.setMaximumHeight(560)
            self.resize(440, 520)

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
        scroll_layout.setContentsMargins(0, 0, 4, 0)
        scroll_layout.setSpacing(8)

        form = QFormLayout()
        form.setSpacing(10)

        self.theme_combo = QComboBox()
        for label, _ in self.THEME_OPTIONS:
            self.theme_combo.addItem(label)
        self.theme_combo.currentIndexChanged.connect(self._on_theme_changed)
        form.addRow("主题", self.theme_combo)

        self.api_key_edit = QLineEdit()
        self.api_key_edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.api_key_edit.setPlaceholderText("sk-...")
        form.addRow("DeepSeek API Key", self.api_key_edit)

        self.api_base_edit = QLineEdit()
        form.addRow("API 地址", self.api_base_edit)

        self.model_edit = QLineEdit()
        form.addRow("模型", self.model_edit)

        self.dock_combo = QComboBox()
        self.dock_combo.addItems(["上边缘", "下边缘", "左边缘", "右边缘"])
        form.addRow("停靠位置", self.dock_combo)

        self.width_spin = QSpinBox()
        self.width_spin.setRange(260, 600)
        form.addRow("窗口宽度", self.width_spin)

        self.height_spin = QSpinBox()
        self.height_spin.setRange(300, 900)
        form.addRow("窗口高度", self.height_spin)

        self.peek_spin = QSpinBox()
        self.peek_spin.setRange(4, 24)
        form.addRow("隐藏时露出宽度", self.peek_spin)

        self.opacity_spin = QDoubleSpinBox()
        self.opacity_spin.setRange(0.5, 1.0)
        self.opacity_spin.setSingleStep(0.05)
        form.addRow("窗口不透明度", self.opacity_spin)

        blur_row = QHBoxLayout()
        self.blur_combo = QComboBox()
        for label, _ in self.BLUR_PRESETS:
            self.blur_combo.addItem(label)
        self.blur_custom = QLineEdit()
        self.blur_custom.setPlaceholderText("#AARRGGBB")
        blur_row.addWidget(self.blur_combo, 2)
        blur_row.addWidget(self.blur_custom, 1)
        form.addRow("磨砂配色", blur_row)

        self.always_top_check = QCheckBox("窗口始终置顶")
        form.addRow("", self.always_top_check)

        self.auto_hide_check = QCheckBox("鼠标离开后自动隐藏到边缘")
        form.addRow("", self.auto_hide_check)

        self.celebration_check = QCheckBox("完成任务时播放庆祝特效")
        form.addRow("", self.celebration_check)

        self.celebration_combo = QComboBox()
        for label, _ in self.CELEBRATION_OPTIONS[1:]:
            self.celebration_combo.addItem(label)
        self.celebration_check.toggled.connect(self._on_celebration_toggled)
        form.addRow("庆祝特效样式", self.celebration_combo)

        self.motto_check = QCheckBox("显示个性签名")
        form.addRow("", self.motto_check)

        self.motto_edit = QLineEdit()
        self.motto_edit.setPlaceholderText("横幅上显示的一句短话…")
        form.addRow("短句标语", self.motto_edit)

        self.motto_full_edit = QTextEdit()
        self.motto_full_edit.setPlaceholderText(
            "完整寄语（空行分段）。例如：\n\n第一段…\n\n第二段…"
        )
        self.motto_full_edit.setMinimumHeight(110)
        self.motto_full_edit.setMaximumHeight(180)
        form.addRow("完整寄语", self.motto_full_edit)

        motto_hint = QLabel("短句显示在横幅；完整寄语点 💌 阅读。空一行 = 新段落。")
        motto_hint.setObjectName("hintLabel")
        motto_hint.setWordWrap(True)
        form.addRow("", motto_hint)

        self.motto_icon_combo = QComboBox()
        for icon in MOTTO_ICONS:
            self.motto_icon_combo.addItem(icon)
        form.addRow("签名图标", self.motto_icon_combo)

        hint = QLabel("提示：API Key 保存在本地用户目录 ~/.desktop_todo/config.json")
        hint.setObjectName("hintLabel")
        hint.setWordWrap(True)

        scroll_layout.addLayout(form)
        scroll_layout.addWidget(hint)
        scroll.setWidget(scroll_content)
        layout.addWidget(scroll, 1)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel
        )
        buttons.accepted.connect(self._save)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def _load_values(self) -> None:
        c = self._config
        theme_idx = next(
            (i for i, (_, v) in enumerate(self.THEME_OPTIONS) if v == c.get("theme", "cosmos")),
            2,
        )
        self.theme_combo.setCurrentIndex(theme_idx)

        self.api_key_edit.setText(c.get("api_key", ""))
        self.api_base_edit.setText(c.get("api_base", "https://api.deepseek.com"))
        self.model_edit.setText(c.get("model", "deepseek-chat"))

        edge_map = {"top": 0, "bottom": 1, "left": 2, "right": 3}
        self.dock_combo.setCurrentIndex(edge_map.get(c.get("dock_edge", "right"), 3))

        self.width_spin.setValue(int(c.get("window_width", 340)))
        self.height_spin.setValue(int(c.get("window_height", 520)))
        self.peek_spin.setValue(int(c.get("peek_size", 8)))
        self.opacity_spin.setValue(float(c.get("opacity", 0.92)))
        self.always_top_check.setChecked(bool(c.get("always_on_top", True)))
        self.auto_hide_check.setChecked(bool(c.get("auto_hide", True)))
        self.celebration_check.setChecked(bool(c.get("celebration_enabled", True)))

        style = c.get("celebration_style", "both")
        style_map = {"firework": 0, "confetti": 1, "both": 2, "off": 0}
        self.celebration_combo.setCurrentIndex(style_map.get(style, 2))
        self._on_celebration_toggled()

        self.motto_check.setChecked(bool(c.get("motto_enabled", True)))
        self.motto_edit.setText(c.get("motto_text", "咱们先拿出一样作业开始写好不好~✦"))
        self.motto_full_edit.setPlainText(c.get("motto_full", ""))
        icon = c.get("motto_icon", "✨")
        if icon in MOTTO_ICONS:
            self.motto_icon_combo.setCurrentIndex(MOTTO_ICONS.index(icon))

        blur_color = c.get("blur_color", "#66404040")
        self.blur_custom.setText(blur_color)
        for i, (_, color) in enumerate(self.BLUR_PRESETS):
            if color.lower() == blur_color.lower():
                self.blur_combo.setCurrentIndex(i)
                break

    def _current_theme_name(self) -> str:
        return self.THEME_OPTIONS[self.theme_combo.currentIndex()][1]

    def _apply_theme(self) -> None:
        self.setStyleSheet(theme.dialog_qss(theme.get_palette(self._current_theme_name())))

    def _on_theme_changed(self) -> None:
        self._apply_theme()
        # 若磨砂色仍是某主题的默认值，切换主题时自动换成新主题的默认磨砂色
        current = self.blur_custom.text().strip().lower()
        theme_defaults = {p["blur_color"].lower() for p in theme.THEMES.values()}
        if not current or current in theme_defaults:
            self.blur_custom.setText(theme.get_palette(self._current_theme_name())["blur_color"])

    def _on_celebration_toggled(self) -> None:
        enabled = self.celebration_check.isChecked()
        self.celebration_combo.setEnabled(enabled)

    def _save(self) -> None:
        edge_values = ["top", "bottom", "left", "right"]
        custom = self.blur_custom.text().strip()
        if custom.startswith("#"):
            blur_color = custom
        else:
            blur_color = self.BLUR_PRESETS[self.blur_combo.currentIndex()][1]

        style_values = ["firework", "confetti", "both"]
        celebration_enabled = self.celebration_check.isChecked()
        celebration_style = (
            style_values[self.celebration_combo.currentIndex()]
            if celebration_enabled
            else "off"
        )

        self._config.update(
            {
                "theme": self._current_theme_name(),
                "api_key": self.api_key_edit.text().strip(),
                "api_base": self.api_base_edit.text().strip() or "https://api.deepseek.com",
                "model": self.model_edit.text().strip() or "deepseek-chat",
                "dock_edge": edge_values[self.dock_combo.currentIndex()],
                "window_width": self.width_spin.value(),
                "window_height": self.height_spin.value(),
                "peek_size": self.peek_spin.value(),
                "opacity": self.opacity_spin.value(),
                "blur_color": blur_color,
                "always_on_top": self.always_top_check.isChecked(),
                "auto_hide": self.auto_hide_check.isChecked(),
                "celebration_enabled": celebration_enabled,
                "celebration_style": celebration_style,
                "motto_enabled": self.motto_check.isChecked(),
                "motto_text": self.motto_edit.text().strip(),
                "motto_full": self.motto_full_edit.toPlainText().strip(),
                "motto_icon": self.motto_icon_combo.currentText(),
            }
        )
        save_config(self._config)
        self.settings_saved.emit(self._config)
        self.accept()
