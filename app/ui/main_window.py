"""贴边停靠主窗口。"""

from __future__ import annotations

import uuid
from typing import Any

from PyQt6.QtCore import (
    QEasingCurve,
    QPropertyAnimation,
    QPoint,
    QRect,
    Qt,
    QThread,
    QTimer,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QIcon, QMouseEvent, QPainter, QPixmap
from PyQt6.QtWidgets import (
    QApplication,
    QCheckBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMenu,
    QMessageBox,
    QProgressBar,
    QPushButton,
    QScrollArea,
    QSystemTrayIcon,
    QVBoxLayout,
    QWidget,
)

from app.config import load_config, normalize_motto, save_config
from app.services.deepseek_client import DeepSeekError, breakdown_tasks
from app.services.task_store import load_tasks, save_tasks
from app.ui import theme
from app.ui.firework import celebrate_at
from app.ui.motto_banner import MottoBanner
from app.ui.motto_letter import MottoLetterPopup
from app.ui.settings_dialog import SettingsDialog
from app.utils.windows_blur import apply_acrylic


class BreakdownWorker(QThread):
    finished_ok = pyqtSignal(list)
    finished_err = pyqtSignal(str)

    def __init__(self, text: str, config: dict[str, Any]):
        super().__init__()
        self.text = text
        self.config = config

    def run(self) -> None:
        try:
            titles = breakdown_tasks(
                self.text,
                api_key=self.config.get("api_key", ""),
                api_base=self.config.get("api_base", "https://api.deepseek.com"),
                model=self.config.get("model", "deepseek-chat"),
            )
            self.finished_ok.emit(titles)
        except DeepSeekError as exc:
            self.finished_err.emit(str(exc))
        except Exception as exc:
            self.finished_err.emit(f"未知错误: {exc}")


class PeekStrip(QWidget):
    """独立边缘感应条：隐藏时贴在屏幕边缘，专门接收鼠标唤起。"""

    activated = pyqtSignal()
    _EDGE_ROTATION = {"right": 90, "left": -90, "top": 0, "bottom": 0}

    def __init__(self):
        super().__init__(None)
        self._edge = "right"
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

    def configure(self, edge: str, geometry: QRect) -> None:
        self._edge = edge
        self.setGeometry(geometry)
        self.update()

    def enterEvent(self, event) -> None:
        self.activated.emit()
        super().enterEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.activated.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(QColor(90, 160, 255, 235))
        painter.drawRoundedRect(self.rect().adjusted(1, 1, -1, -1), 4, 4)

        painter.setPen(QColor(255, 255, 255))
        font = QFont()
        font.setPointSize(7)
        font.setBold(True)
        painter.setFont(font)
        rotation = self._EDGE_ROTATION.get(self._edge, 0)
        if rotation:
            painter.translate(self.rect().center())
            painter.rotate(rotation)
            painter.drawText(QRect(-40, -6, 80, 12), Qt.AlignmentFlag.AlignCenter, "TODO")
        else:
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "TODO")


class TaskRow(QWidget):
    changed = pyqtSignal()
    remove_requested = pyqtSignal(str)
    completed = pyqtSignal()
    uncompleted = pyqtSignal()

    def __init__(self, task: dict[str, Any], palette: dict[str, Any], config: dict[str, Any], parent=None):
        super().__init__(parent)
        self.task_id = task["id"]
        self._palette = palette
        self._config = config
        self._was_done = task.get("done", False)
        self._editing = False
        self.setObjectName("taskCard")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 7, 8, 7)
        layout.setSpacing(8)

        self.checkbox = QCheckBox()
        self.checkbox.setChecked(task.get("done", False))
        self.checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
        self.checkbox.stateChanged.connect(self._on_toggle)
        layout.addWidget(self.checkbox, 0, Qt.AlignmentFlag.AlignTop)

        self.title_label = QLabel(task["title"])
        self.title_label.setWordWrap(True)
        self.title_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_label.setToolTip("单击勾选 · 双击编辑")
        self.title_label.mousePressEvent = self._label_clicked  # type: ignore[method-assign]
        self.title_label.mouseDoubleClickEvent = self._label_double_clicked  # type: ignore[method-assign]
        layout.addWidget(self.title_label, 1)

        # 行内编辑用的输入框，默认隐藏
        self.edit_field = QLineEdit(task["title"])
        self.edit_field.setObjectName("editField")
        self.edit_field.hide()
        self.edit_field.returnPressed.connect(self._commit_edit)
        self.edit_field.editingFinished.connect(self._commit_edit)
        layout.addWidget(self.edit_field, 1)

        self.remove_btn = QPushButton("×")
        self.remove_btn.setObjectName("removeBtn")
        self.remove_btn.setFixedSize(22, 22)
        self.remove_btn.setToolTip("删除此任务")
        self.remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_btn.clicked.connect(lambda: self.remove_requested.emit(self.task_id))
        layout.addWidget(self.remove_btn, 0, Qt.AlignmentFlag.AlignTop)

        self.setStyleSheet(theme.card_qss(palette) + theme.checkbox_qss(palette))
        self._apply_style()

    def update_theme(self, palette: dict[str, Any]) -> None:
        self._palette = palette
        self.setStyleSheet(theme.card_qss(palette) + theme.checkbox_qss(palette))
        self._apply_style()

    def _label_clicked(self, event: QMouseEvent) -> None:
        if not self._editing:
            self.checkbox.setChecked(not self.checkbox.isChecked())

    def _label_double_clicked(self, event: QMouseEvent) -> None:
        self._begin_edit()

    def _begin_edit(self) -> None:
        self._editing = True
        self.edit_field.setText(self.title_label.text())
        self.title_label.hide()
        self.edit_field.show()
        self.edit_field.setFocus()
        self.edit_field.selectAll()

    def _commit_edit(self) -> None:
        if not self._editing:
            return
        self._editing = False
        new_text = self.edit_field.text().strip()
        self.edit_field.hide()
        self.title_label.show()
        if new_text and new_text != self.title_label.text():
            self.title_label.setText(new_text)
            self._apply_style()
            self.changed.emit()

    def keyPressEvent(self, event) -> None:
        if self._editing and event.key() == Qt.Key.Key_Escape:
            self._editing = False
            self.edit_field.hide()
            self.title_label.show()
            return
        super().keyPressEvent(event)

    def _apply_style(self) -> None:
        done = self.checkbox.isChecked()
        font = self.title_label.font()
        font.setStrikeOut(done)
        self.title_label.setFont(font)
        self.title_label.setStyleSheet(theme.task_label_qss(self._palette, done))

    def _on_toggle(self) -> None:
        done = self.checkbox.isChecked()
        newly_done = done and not self._was_done
        newly_undone = not done and self._was_done
        if newly_done:
            center = self.checkbox.rect().center()
            global_pos = self.checkbox.mapToGlobal(center)
            celebrate_at(
                global_pos,
                enabled=self._config.get("celebration_enabled", True),
                style=self._config.get("celebration_style", "both"),
                theme_name=self._config.get("theme", "dark"),
            )
        self._was_done = done
        self._apply_style()
        self.changed.emit()
        if newly_done:
            self.completed.emit()
        elif newly_undone:
            self.uncompleted.emit()

    @property
    def done(self) -> bool:
        return self.checkbox.isChecked()

    @property
    def title(self) -> str:
        return self.title_label.text()


class EdgeDockWindow(QWidget):
    EDGE_MAP = {"top": 0, "bottom": 1, "left": 2, "right": 3}

    def __init__(self):
        super().__init__()
        self.config = load_config()
        self._palette = theme.get_palette(self.config.get("theme"))
        self.tasks: list[dict[str, Any]] = load_tasks()
        self._expanded = True
        self._drag_pos = None
        self._resizing = False
        self._resize_start = None
        self._worker: BreakdownWorker | None = None
        self._anim: QPropertyAnimation | None = None
        self._slide_anim: QPropertyAnimation | None = None
        self._sliding_row: TaskRow | None = None
        self._slide_queue: list[TaskRow] = []
        self.peek_strip = PeekStrip()
        self.peek_strip.activated.connect(self.expand)

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.collapse)

        self._setup_window()
        self._build_ui()
        self._setup_tray()
        self._reload_tasks_ui()
        self.apply_settings()
        self._show_hint()
        QTimer.singleShot(200, self._apply_blur)

    def _setup_window(self) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.config.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setMinimumSize(260, 300)

    def _build_ui(self) -> None:
        root = QVBoxLayout(self)
        root.setContentsMargins(10, 8, 10, 10)

        self.panel = QFrame()
        self.panel.setObjectName("panel")
        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(14, 12, 14, 14)
        panel_layout.setSpacing(9)

        title_bar = QHBoxLayout()
        title_bar.setSpacing(4)
        title = QLabel("Desktop TODO")
        title.setObjectName("titleLabel")
        title_bar.addWidget(title)
        title_bar.addStretch()

        pin_btn = QPushButton("📌")
        pin_btn.setObjectName("iconBtn")
        pin_btn.setToolTip("切换自动隐藏")
        pin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pin_btn.setFixedSize(28, 28)
        pin_btn.clicked.connect(self._toggle_auto_hide)
        title_bar.addWidget(pin_btn)

        settings_btn = QPushButton("⚙")
        settings_btn.setObjectName("iconBtn")
        settings_btn.setToolTip("设置")
        settings_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        settings_btn.setFixedSize(28, 28)
        settings_btn.clicked.connect(self._open_settings)
        title_bar.addWidget(settings_btn)

        close_btn = QPushButton("×")
        close_btn.setObjectName("iconBtn")
        close_btn.setFixedSize(28, 28)
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.setToolTip("隐藏到边缘（不会退出，托盘或 Ctrl+Alt+T 可唤起）")
        close_btn.clicked.connect(self.collapse)
        title_bar.addWidget(close_btn)
        panel_layout.addLayout(title_bar)

        self.motto_banner = MottoBanner()
        self.motto_banner.changed.connect(self._on_motto_changed)
        self.motto_banner.letter_requested.connect(self._show_motto_letter)
        panel_layout.addWidget(self.motto_banner)

        self.motto_letter = MottoLetterPopup(self)

        # 完成进度：文字 + 细进度条
        progress_row = QHBoxLayout()
        progress_row.setSpacing(8)
        self.progress_label = QLabel("")
        self.progress_label.setObjectName("progressLabel")
        self.progress_bar = QProgressBar()
        self.progress_bar.setTextVisible(False)
        self.progress_bar.setRange(0, 100)
        progress_row.addWidget(self.progress_label, 0)
        progress_row.addWidget(self.progress_bar, 1)
        panel_layout.addLayout(progress_row)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        panel_layout.addWidget(self.status_label)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("taskScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.viewport().setObjectName("taskViewport")
        self.scroll.viewport().setAutoFillBackground(True)
        self.task_container = QWidget()
        self.task_container.setObjectName("taskContainer")
        self.task_layout = QVBoxLayout(self.task_container)
        self.task_layout.setContentsMargins(0, 0, 4, 0)
        self.task_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.task_layout.setSpacing(6)
        self.scroll.setWidget(self.task_container)
        panel_layout.addWidget(self.scroll, 1)

        input_row = QHBoxLayout()
        input_row.setSpacing(8)
        self.input_edit = QLineEdit()
        self.input_edit.setPlaceholderText("描述你要做的事，回车自动分解任务…")
        self.input_edit.returnPressed.connect(self._on_submit)
        input_row.addWidget(self.input_edit, 1)

        self.send_btn = QPushButton("分解")
        self.send_btn.setObjectName("primaryBtn")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.clicked.connect(self._on_submit)
        input_row.addWidget(self.send_btn)
        panel_layout.addLayout(input_row)

        clear_row = QHBoxLayout()
        clear_row.setSpacing(8)
        clear_done_btn = QPushButton("清除已完成")
        clear_done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_done_btn.clicked.connect(self._clear_done)
        clear_all_btn = QPushButton("清空全部")
        clear_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_all_btn.clicked.connect(self._clear_all)
        clear_row.addWidget(clear_done_btn)
        clear_row.addWidget(clear_all_btn)
        panel_layout.addLayout(clear_row)

        root.addWidget(self.panel)
        self._apply_stylesheet()

    def _create_tray_icon(self) -> QIcon:
        pixmap = QPixmap(32, 32)
        pixmap.fill(Qt.GlobalColor.transparent)
        painter = QPainter(pixmap)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setBrush(QColor(90, 160, 255))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.drawRoundedRect(4, 4, 24, 24, 6, 6)
        painter.setPen(QColor(255, 255, 255))
        font = QFont()
        font.setBold(True)
        font.setPointSize(10)
        painter.setFont(font)
        painter.drawText(pixmap.rect(), Qt.AlignmentFlag.AlignCenter, "T")
        painter.end()
        return QIcon(pixmap)

    def _setup_tray(self) -> None:
        self.tray = QSystemTrayIcon(self._create_tray_icon(), self)
        self.tray.setToolTip("Desktop TODO")

        menu = QMenu()
        show_action = menu.addAction("显示窗口")
        show_action.triggered.connect(self.expand)
        hide_action = menu.addAction("隐藏到边缘")
        hide_action.triggered.connect(self.collapse)
        menu.addSeparator()
        quit_action = menu.addAction("退出")
        quit_action.triggered.connect(self._quit_app)
        self.tray.setContextMenu(menu)

        self.tray.activated.connect(self._on_tray_activated)
        self.tray.show()

    def _on_tray_activated(self, reason: QSystemTrayIcon.ActivationReason) -> None:
        if reason in (
            QSystemTrayIcon.ActivationReason.Trigger,
            QSystemTrayIcon.ActivationReason.DoubleClick,
        ):
            self.toggle_visibility()

    def _quit_app(self) -> None:
        self._hide_peek_strip()
        QApplication.instance().quit()

    def _edge_label(self) -> str:
        labels = {"top": "上", "bottom": "下", "left": "左", "right": "右"}
        return labels.get(self.config.get("dock_edge", "right"), "右")

    def _show_hint(self) -> None:
        edge = self._edge_label()
        self.status_label.setText(
            f"隐藏后：鼠标移到屏幕{edge}边缘细条，或按 Ctrl+Alt+T，或点托盘图标唤起"
        )
        self._update_tray_tooltip()

    def _update_tray_tooltip(self) -> None:
        edge = self._edge_label()
        state = "已展开" if self._expanded else f"已隐藏 — 移到屏幕{edge}边缘或按 Ctrl+Alt+T 唤起"
        self.tray.setToolTip(f"Desktop TODO ({state})")

    def toggle_visibility(self) -> None:
        if self._expanded:
            self.collapse()
        else:
            self.expand()

    def _apply_stylesheet(self) -> None:
        self._palette = theme.get_palette(self.config.get("theme"))
        opacity = self.config.get("opacity", 0.92)
        self.panel.setStyleSheet(theme.panel_qss(self._palette, opacity))
        self.scroll.viewport().setStyleSheet(
            f"background: {self._palette['task_area_bg']}; border: none;"
        )
        self._refresh_task_rows_theme()
        self._apply_motto()

    def _apply_motto(self) -> None:
        before_full = self.config.get("motto_full", "")
        before_short = self.config.get("motto_text", "")
        self.config = normalize_motto(self.config)
        if (
            self.config.get("motto_full") != before_full
            or self.config.get("motto_text") != before_short
        ):
            save_config(self.config)
        self.motto_banner.update_theme(self._palette)
        self.motto_letter.update_theme(self._palette)
        self.motto_banner.configure(
            short=self.config.get("motto_text", ""),
            full=self.config.get("motto_full", ""),
            icon=self.config.get("motto_icon", "✨"),
            enabled=self.config.get("motto_enabled", True),
        )

    def _show_motto_letter(self) -> None:
        full = self.config.get("motto_full", "").strip()
        if not full:
            return
        self.motto_letter.show_letter(
            self.motto_banner,
            self.config.get("motto_icon", "✨"),
            full,
        )

    def _on_motto_changed(self, text: str, icon: str) -> None:
        self.config["motto_text"] = text
        self.config["motto_icon"] = icon
        self.config["motto_enabled"] = bool(text or self.config.get("motto_full"))
        save_config(self.config)
        self._apply_motto()

    def _refresh_task_rows_theme(self) -> None:
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow):
                widget.update_theme(self._palette)

    def _apply_blur(self) -> None:
        color = self.config.get("blur_color") or self._palette["blur_color"]
        apply_acrylic(int(self.winId()), color)

    def apply_settings(self) -> None:
        self.config = load_config()
        w = int(self.config.get("window_width", 340))
        h = int(self.config.get("window_height", 520))
        self.resize(w, h)
        self._apply_stylesheet()
        self._setup_window()
        self.show()
        self.expand(immediate=True)
        QTimer.singleShot(100, self._apply_blur)

    def _peek_strip_geometry(self) -> QRect:
        screen = self._screen_rect()
        full = self._expanded_geometry()
        peek = int(self.config.get("peek_size", 14))
        edge = self.config.get("dock_edge", "right")
        margin_y = 40
        strip_h = max(120, full.height() - margin_y * 2)
        strip_w = max(120, full.width() - margin_y * 2)
        cy = full.y() + (full.height() - strip_h) // 2
        cx = full.x() + (full.width() - strip_w) // 2

        if edge == "right":
            return QRect(screen.right() - peek + 1, cy, peek, strip_h)
        if edge == "left":
            return QRect(screen.left(), cy, peek, strip_h)
        if edge == "top":
            return QRect(cx, screen.top(), strip_w, peek)
        return QRect(cx, screen.bottom() - peek + 1, strip_w, peek)

    def _show_peek_strip(self) -> None:
        if not self.config.get("auto_hide", True):
            return
        geo = self._peek_strip_geometry()
        edge = self.config.get("dock_edge", "right")
        self.peek_strip.configure(edge, geo)
        self.peek_strip.show()
        self.peek_strip.raise_()

    def _hide_peek_strip(self) -> None:
        self.peek_strip.hide()

    def _screen_rect(self) -> QRect:
        screen = QApplication.primaryScreen()
        return screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)

    def _expanded_geometry(self) -> QRect:
        screen = self._screen_rect()
        edge = self.config.get("dock_edge", "right")
        w, h = self.width(), self.height()
        margin = 0

        if edge == "right":
            return QRect(screen.right() - w + 1, screen.center().y() - h // 2, w, h)
        if edge == "left":
            return QRect(screen.left() - 1, screen.center().y() - h // 2, w, h)
        if edge == "top":
            return QRect(screen.center().x() - w // 2, screen.top() - 1, w, h)
        return QRect(screen.center().x() - w // 2, screen.bottom() - h + 1, w, h)

    def _collapsed_geometry(self) -> QRect:
        full = self._expanded_geometry()
        peek = int(self.config.get("peek_size", 8))
        edge = self.config.get("dock_edge", "right")

        if edge == "right":
            return QRect(full.right() - peek + 1, full.y(), full.width(), full.height())
        if edge == "left":
            return QRect(full.left() - full.width() + peek, full.y(), full.width(), full.height())
        if edge == "top":
            return QRect(full.x(), full.top() - full.height() + peek, full.width(), full.height())
        return QRect(full.x(), full.bottom() - peek, full.width(), full.height())

    def _animate_to(self, target: QRect, immediate: bool = False) -> None:
        if self._anim:
            try:
                self._anim.finished.disconnect(self._on_anim_finished)
            except TypeError:
                pass
            self._anim.stop()
        if immediate:
            self.setGeometry(target)
            if not self._expanded:
                self._show_peek_strip()
            return
        self._anim = QPropertyAnimation(self, b"geometry")
        self._anim.setDuration(220)
        self._anim.setStartValue(self.geometry())
        self._anim.setEndValue(target)
        self._anim.setEasingCurve(QEasingCurve.Type.OutCubic)
        self._anim.finished.connect(self._on_anim_finished)
        self._anim.start()

    def _on_anim_finished(self) -> None:
        if not self._expanded:
            self._show_peek_strip()

    def expand(self, immediate: bool = False) -> None:
        self._expanded = True
        self._hide_timer.stop()
        self._hide_peek_strip()
        self._animate_to(self._expanded_geometry(), immediate=immediate)
        self.show()
        self.raise_()
        self.activateWindow()
        self._update_tray_tooltip()

    def collapse(self) -> None:
        if not self.config.get("auto_hide", True):
            self.status_label.setText("已固定显示，点 📌 可开启自动隐藏")
            return
        self._expanded = False
        self._hide_peek_strip()
        self._animate_to(self._collapsed_geometry())
        self._update_tray_tooltip()

    def enterEvent(self, event) -> None:
        self._hide_timer.stop()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        if self.config.get("auto_hide", True):
            self._hide_timer.start(600)
        super().leaveEvent(event)

    def _toggle_auto_hide(self) -> None:
        self.config["auto_hide"] = not self.config.get("auto_hide", True)
        save_config(self.config)
        if self.config["auto_hide"]:
            self.status_label.setText("已开启贴边自动隐藏")
        else:
            self.status_label.setText("已固定显示，窗口不会自动隐藏")
            self.expand()
        self._update_tray_tooltip()

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self)
        dlg.settings_saved.connect(self._on_settings_saved)
        dlg.exec()

    def _on_settings_saved(self, config: dict[str, Any]) -> None:
        self.config = config
        self.apply_settings()
        self._reload_tasks_ui()  # 主题可能变化，重建任务卡以应用新调色板
        if not self._expanded:
            self._show_peek_strip()

    def _reload_tasks_ui(self) -> None:
        while self.task_layout.count():
            item = self.task_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.tasks:
            empty = QLabel("还没有任务，在下方输入描述让 AI 帮你分解吧")
            empty.setObjectName("emptyLabel")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.task_layout.addWidget(empty)
            self._update_progress()
            return

        undone = [t for t in self.tasks if not t.get("done")]
        done = [t for t in self.tasks if t.get("done")]
        self.tasks = undone + done

        for task in self.tasks:
            row = TaskRow(task, self._palette, self.config, self.task_container)
            row.changed.connect(self._persist_tasks)
            row.completed.connect(lambda r=row: self._schedule_slide_to_bottom(r))
            row.uncompleted.connect(lambda r=row: self._reorder_row_instant(r))
            row.remove_requested.connect(self._remove_task)
            self.task_layout.addWidget(row)
        self._update_progress()

    def _update_progress(self) -> None:
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t.get("done"))
        if total == 0:
            self.progress_label.setText("暂无任务")
            self.progress_bar.setValue(0)
        else:
            self.progress_label.setText(f"已完成 {done}/{total}")
            self.progress_bar.setValue(int(done / total * 100))

    def _persist_tasks(self) -> None:
        rows = []
        for i in range(self.task_layout.count()):
            w = self.task_layout.itemAt(i).widget()
            if isinstance(w, TaskRow):
                rows.append(
                    {
                        "id": w.task_id,
                        "title": w.title,
                        "done": w.done,
                    }
                )
        self.tasks = rows
        save_tasks(self.tasks)
        self._update_progress()

    def _task_rows(self) -> list[TaskRow]:
        rows: list[TaskRow] = []
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow):
                rows.append(widget)
        return rows

    def _row_layout_index(self, row: TaskRow) -> int:
        for i in range(self.task_layout.count()):
            if self.task_layout.itemAt(i).widget() is row:
                return i
        return -1

    def _celebration_delay_ms(self) -> int:
        if not self.config.get("celebration_enabled", True):
            return 80
        style = self.config.get("celebration_style", "both")
        if style == "off":
            return 80
        return 1250 if style == "both" else 1100

    def _schedule_slide_to_bottom(self, row: TaskRow) -> None:
        delay = self._celebration_delay_ms()

        def enqueue() -> None:
            if row not in self._task_rows() or not row.done:
                return
            if row not in self._slide_queue:
                self._slide_queue.append(row)
            self._process_slide_queue()

        QTimer.singleShot(delay, enqueue)

    def _process_slide_queue(self) -> None:
        if self._slide_anim is not None:
            return
        while self._slide_queue:
            row = self._slide_queue.pop(0)
            if self._slide_row_to_bottom(row):
                return

    def _layout_y_before_index(self, index: int, skip: QWidget | None = None) -> int:
        y = 0
        spacing = self.task_layout.spacing()
        for i in range(index):
            widget = self.task_layout.itemAt(i).widget()
            if widget and widget is not skip and widget.isVisible():
                y += widget.height() + spacing
        return y

    def _slide_row_to_bottom(self, row: TaskRow) -> bool:
        if not row or not row.done or row.parent() is None:
            return False

        rows = self._task_rows()
        if row not in rows or len(rows) <= 1:
            return False

        current_index = self._row_layout_index(row)
        if current_index < 0 or current_index >= len(rows) - 1:
            return False

        start_geo = row.geometry()
        self.task_layout.removeWidget(row)
        row.setParent(self.task_container)
        row.setGeometry(start_geo)
        row.raise_()
        row.setEnabled(False)

        target_index = self.task_layout.count()
        target_y = self._layout_y_before_index(target_index)
        end_geo = QRect(start_geo.x(), target_y, start_geo.width(), start_geo.height())

        self._sliding_row = row
        self._slide_anim = QPropertyAnimation(row, b"geometry", self)
        self._slide_anim.setDuration(480)
        self._slide_anim.setStartValue(start_geo)
        self._slide_anim.setEndValue(end_geo)
        self._slide_anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
        self._slide_anim.finished.connect(
            lambda: self._finish_slide_to_bottom(row, target_index)
        )
        self._slide_anim.start()
        return True

    def _finish_slide_to_bottom(self, row: TaskRow, target_index: int) -> None:
        if row.parent() is None:
            self._slide_anim = None
            self._sliding_row = None
            self._process_slide_queue()
            return
        row.setEnabled(True)
        row.setMaximumHeight(16777215)
        row.setMinimumHeight(0)
        self.task_layout.insertWidget(target_index, row)
        self._sliding_row = None
        self._slide_anim = None
        self._persist_tasks()
        self.scroll.ensureWidgetVisible(row, 0, 60)
        self._process_slide_queue()

    def _reorder_row_instant(self, row: TaskRow) -> None:
        if row in self._slide_queue:
            self._slide_queue = [r for r in self._slide_queue if r is not row]

        if self._sliding_row is row:
            if self._slide_anim:
                try:
                    self._slide_anim.finished.disconnect()
                except TypeError:
                    pass
                self._slide_anim.stop()
                self._slide_anim = None
            if self._row_layout_index(row) < 0:
                self.task_layout.addWidget(row)
            row.setEnabled(True)
            row.setMaximumHeight(16777215)
            row.setMinimumHeight(0)
            self._sliding_row = None
            self._process_slide_queue()

        rows = self._task_rows()
        if row not in rows:
            return

        ordered = [(i, w) for i, w in enumerate(rows)]
        ordered.sort(key=lambda item: (item[1].done, item[0]))
        sorted_rows = [w for _, w in ordered]

        for widget in sorted_rows:
            self.task_layout.removeWidget(widget)
        for widget in sorted_rows:
            self.task_layout.addWidget(widget)
        self._persist_tasks()

    def _remove_task(self, task_id: str) -> None:
        self.tasks = [t for t in self.tasks if t["id"] != task_id]
        save_tasks(self.tasks)
        self._reload_tasks_ui()

    def _clear_done(self) -> None:
        self.tasks = [t for t in self.tasks if not t.get("done")]
        save_tasks(self.tasks)
        self._reload_tasks_ui()

    def _clear_all(self) -> None:
        if QMessageBox.question(self, "确认", "确定清空所有任务？") == QMessageBox.StandardButton.Yes:
            self.tasks = []
            save_tasks(self.tasks)
            self._reload_tasks_ui()

    def _on_submit(self) -> None:
        text = self.input_edit.text().strip()
        if not text:
            return
        if self._worker and self._worker.isRunning():
            return

        self.send_btn.setEnabled(False)
        self.input_edit.setEnabled(False)
        self.status_label.setText("正在向 DeepSeek 请求任务分解…")

        self._worker = BreakdownWorker(text, self.config)
        self._worker.finished_ok.connect(self._on_breakdown_ok)
        self._worker.finished_err.connect(self._on_breakdown_err)
        self._worker.start()

    def _on_breakdown_ok(self, titles: list[str]) -> None:
        self.send_btn.setEnabled(True)
        self.input_edit.setEnabled(True)
        self.input_edit.clear()
        self.status_label.setText(f"已添加 {len(titles)} 个任务")

        for title in titles:
            self.tasks.append({"id": str(uuid.uuid4()), "title": title, "done": False})
        save_tasks(self.tasks)
        self._reload_tasks_ui()

    def _on_breakdown_err(self, message: str) -> None:
        self.send_btn.setEnabled(True)
        self.input_edit.setEnabled(True)
        self.status_label.setText(message)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            if self._hit_resize_zone(pos):
                self._resizing = True
                self._resize_start = (pos, self.width(), self.height())
            elif pos.y() < 40:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        pos = event.position().toPoint()
        if self._resizing and self._resize_start:
            delta = pos - self._resize_start[0]
            edge = self.config.get("dock_edge", "right")
            if edge in ("left", "right"):
                new_w = max(260, self._resize_start[1] + (delta.x() if edge == "left" else -delta.x()))
                self.resize(new_w, self.height())
            else:
                new_h = max(300, self._resize_start[2] + (delta.y() if edge == "top" else -delta.y()))
                self.resize(self.width(), new_h)
            self.config["window_width"] = self.width()
            self.config["window_height"] = self.height()
            save_config(self.config)
            if self._expanded:
                self.setGeometry(self._expanded_geometry())
        elif self._drag_pos and event.buttons() & Qt.MouseButton.LeftButton:
            new_pos = event.globalPosition().toPoint() - self._drag_pos
            self.move(new_pos)
        elif self._hit_resize_zone(pos):
            edge = self.config.get("dock_edge", "right")
            if edge in ("left", "right"):
                self.setCursor(Qt.CursorShape.SizeHorCursor)
            else:
                self.setCursor(Qt.CursorShape.SizeVerCursor)
        else:
            self.unsetCursor()
        super().mouseMoveEvent(event)

    def mouseReleaseEvent(self, event: QMouseEvent) -> None:
        self._drag_pos = None
        self._resizing = False
        self._resize_start = None
        super().mouseReleaseEvent(event)

    def _hit_resize_zone(self, pos) -> bool:
        edge = self.config.get("dock_edge", "right")
        zone = 12
        if edge == "right":
            return pos.x() <= zone
        if edge == "left":
            return pos.x() >= self.width() - zone
        if edge == "top":
            return pos.y() >= self.height() - zone
        return pos.y() <= zone

