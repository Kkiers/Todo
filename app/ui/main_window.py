"""贴边停靠主窗口。"""

from __future__ import annotations

import uuid
from datetime import datetime
from typing import Any

from PyQt6.QtCore import (
    QEasingCurve,
    QParallelAnimationGroup,
    QPropertyAnimation,
    QPoint,
    QPointF,
    QRect,
    Qt,
    QThread,
    QTimer,
    QEvent,
    pyqtSignal,
)
from PyQt6.QtGui import QColor, QFont, QIcon, QMouseEvent, QPainter, QPixmap, QRadialGradient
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
from app.services.deepseek_client import DeepSeekError, breakdown_tasks, group_tasks_with_ai
from app.services.task_store import (
    apply_ai_grouping,
    group_is_fully_done,
    group_title_from_input,
    legacy_group_ids,
    load_archived_tasks,
    load_task_data,
    needs_legacy_ai_regroup,
    save_archived_tasks,
    save_task_data,
    sort_groups_by_completion,
)
from app.ui import theme
from app.ui.archive_dialog import ArchiveDialog
from app.ui.galaxy_background import GalaxyBackgroundWidget, GalaxyConfig
from app.ui.firework import celebrate_at
from app.ui.galaxy_progress import GalaxyOrbitProgress
from app.ui.glass_panel import GlassPanel, InkFogOverlay
from app.ui.motto_banner import MottoBanner
from app.ui.motto_letter import MottoLetterPopup
from app.ui.planet_widget import PlanetWidget
from app.ui.settings_dialog import SettingsDialog
from app.ui.star_ring import StarRingOverlay
from app.ui.task_group import TaskGroupHeader
from app.ui.task_group_dialog import TaskGroupDialog
from app.ui.task_title_label import TaskTitleLabel
from app.utils.windows_blur import apply_acrylic, clear_acrylic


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


class RegroupWorker(QThread):
    finished_ok = pyqtSignal(list)
    finished_err = pyqtSignal(str)

    def __init__(
        self,
        tasks: list[dict[str, Any]],
        config: dict[str, Any],
        scope_group_ids: set[str] | None = None,
    ):
        super().__init__()
        self.tasks = tasks
        self.config = config
        self.scope_group_ids = scope_group_ids

    def run(self) -> None:
        try:
            if self.scope_group_ids is None:
                target_tasks = self.tasks
            else:
                target_tasks = [
                    t for t in self.tasks if t.get("group_id") in self.scope_group_ids
                ]
            ai_groups = group_tasks_with_ai(
                target_tasks,
                api_key=self.config.get("api_key", ""),
                api_base=self.config.get("api_base", "https://api.deepseek.com"),
                model=self.config.get("model", "deepseek-chat"),
            )
            self.finished_ok.emit(ai_groups)
        except DeepSeekError as exc:
            self.finished_err.emit(str(exc))
        except Exception as exc:
            self.finished_err.emit(f"未知错误: {exc}")


class PeekStrip(QWidget):
    """隐藏时贴边指示：星河为小星星，浅/深色为经典细条。"""

    activated = pyqtSignal()
    _EDGE_ROTATION = {"right": 90, "left": -90, "top": 0, "bottom": 0}

    def __init__(self, *, cosmos: bool = True):
        super().__init__(None)
        self._edge = "right"
        self._cosmos = cosmos
        self._hover = False
        self.setWindowFlags(
            Qt.WindowType.FramelessWindowHint
            | Qt.WindowType.Tool
            | Qt.WindowType.WindowStaysOnTopHint
        )
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setCursor(Qt.CursorShape.PointingHandCursor)
        self.setMouseTracking(True)

    def set_cosmos(self, cosmos: bool) -> None:
        self._cosmos = cosmos
        self.update()

    def configure(self, edge: str, geometry: QRect) -> None:
        self._edge = edge
        self.setGeometry(geometry)
        self.update()

    def enterEvent(self, event) -> None:
        self._hover = True
        self.update()
        self.activated.emit()
        super().enterEvent(event)

    def leaveEvent(self, event) -> None:
        self._hover = False
        self.update()
        super().leaveEvent(event)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        self.activated.emit()
        super().mousePressEvent(event)

    def paintEvent(self, event) -> None:
        from PyQt6.QtCore import QPointF
        from PyQt6.QtGui import QLinearGradient, QPen

        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        if not self._cosmos:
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
            painter.end()
            return

        painter.fillRect(self.rect(), Qt.GlobalColor.transparent)
        cx = self.width() / 2
        cy = self.height() / 2

        if self._hover:
            tail_len = min(28, self.width() * 0.6, self.height() * 0.6)
            edge = self._edge
            if edge == "right":
                tx, ty = cx - tail_len, cy
            elif edge == "left":
                tx, ty = cx + tail_len, cy
            elif edge == "top":
                tx, ty = cx, cy + tail_len
            else:
                tx, ty = cx, cy - tail_len
            lg = QLinearGradient(cx, cy, tx, ty)
            lg.setColorAt(0.0, QColor(255, 255, 255, 220))
            lg.setColorAt(0.5, QColor(180, 200, 255, 120))
            lg.setColorAt(1.0, QColor(180, 200, 255, 0))
            pen = QPen(lg, 2)
            pen.setCapStyle(Qt.PenCapStyle.RoundCap)
            painter.setPen(pen)
            painter.drawLine(QPointF(cx, cy), QPointF(tx, ty))

        glow = QRadialGradient(cx, cy, 10)
        glow.setColorAt(0.0, QColor(255, 240, 180, 240))
        glow.setColorAt(0.5, QColor(255, 210, 90, 160))
        glow.setColorAt(1.0, QColor(255, 210, 90, 0))
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(glow)
        painter.drawEllipse(QPointF(cx, cy), 8, 8)
        painter.setBrush(QColor(255, 255, 255, 250))
        painter.drawEllipse(QPointF(cx, cy), 3, 3)
        font = QFont()
        font.setPointSize(9)
        painter.setFont(font)
        painter.setPen(QColor(255, 255, 255, 200))
        if self.width() > 20 and self.height() > 20:
            painter.drawText(self.rect(), Qt.AlignmentFlag.AlignCenter, "✦")
        painter.end()


class TaskRow(QWidget):
    changed = pyqtSignal()
    remove_requested = pyqtSignal(str)
    completed = pyqtSignal()
    uncompleted = pyqtSignal()

    def __init__(
        self,
        task: dict[str, Any],
        palette: dict[str, Any],
        config: dict[str, Any],
        galaxy: GalaxyBackgroundWidget | None = None,
        parent=None,
        *,
        cosmos_mode: bool = False,
    ):
        super().__init__(parent)
        self.task_id = task["id"]
        self.group_id = str(task.get("group_id", ""))
        self._palette = palette
        self._config = config
        self._galaxy = galaxy
        self._cosmos_mode = cosmos_mode
        self._was_done = task.get("done", False)
        self._editing = False
        self._click_timer = QTimer(self)
        self._click_timer.setSingleShot(True)
        self._click_timer.setInterval(250)
        self._click_timer.timeout.connect(self._toggle_done)
        self.setObjectName("taskCard")

        layout = QHBoxLayout(self)
        layout.setContentsMargins(10, 7, 8, 7)
        layout.setSpacing(8)

        if cosmos_mode:
            self.planet = PlanetWidget()
            self.planet.setChecked(task.get("done", False))
            self.planet.toggled.connect(self._on_toggle)
            layout.addWidget(self.planet, 0, Qt.AlignmentFlag.AlignTop)
            self.checkbox = None
        else:
            self.planet = None
            self.checkbox = QCheckBox()
            self.checkbox.setChecked(task.get("done", False))
            self.checkbox.setCursor(Qt.CursorShape.PointingHandCursor)
            self.checkbox.stateChanged.connect(self._on_checkbox_toggle)
            layout.addWidget(self.checkbox, 0, Qt.AlignmentFlag.AlignTop)

        if cosmos_mode:
            self.title_label = TaskTitleLabel(task["title"])
            tip = f"{task['title']}\n单击点亮星球 · 双击编辑"
        else:
            self.title_label = QLabel(task["title"])
            self.title_label.setWordWrap(True)
            tip = f"{task['title']}\n单击勾选 · 双击编辑"

        self.title_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_label.setToolTip(tip)
        self.title_label.mousePressEvent = self._label_clicked  # type: ignore[method-assign]
        self.title_label.mouseDoubleClickEvent = self._label_double_clicked  # type: ignore[method-assign]
        layout.addWidget(self.title_label, 1)

        self.edit_field = QLineEdit(task["title"])
        self.edit_field.setObjectName("editField")
        self.edit_field.hide()
        self.edit_field.returnPressed.connect(self._commit_edit)
        self.edit_field.editingFinished.connect(self._commit_edit)
        layout.addWidget(self.edit_field, 1)

        self.remove_btn = QPushButton("×")
        self.remove_btn.setObjectName("removeBtn")
        self.remove_btn.setFixedSize(22, 22)
        self.remove_btn.setToolTip("移除这颗星球" if cosmos_mode else "删除此任务")
        self.remove_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.remove_btn.clicked.connect(lambda: self.remove_requested.emit(self.task_id))
        layout.addWidget(self.remove_btn, 0, Qt.AlignmentFlag.AlignTop)

        qss = theme.card_qss(palette)
        if not cosmos_mode:
            qss += theme.checkbox_qss(palette)
        self.setStyleSheet(qss)
        self._apply_style()

    def update_theme(self, palette: dict[str, Any]) -> None:
        self._palette = palette
        qss = theme.card_qss(palette)
        if not self._cosmos_mode:
            qss += theme.checkbox_qss(palette)
        self.setStyleSheet(qss)
        self._apply_style()

    def _is_done(self) -> bool:
        if self._cosmos_mode and self.planet:
            return self.planet.isChecked()
        return bool(self.checkbox and self.checkbox.isChecked())

    def _set_done(self, done: bool) -> None:
        if self._cosmos_mode and self.planet:
            self.planet.setChecked(done)
        elif self.checkbox:
            self.checkbox.setChecked(done)

    def _toggle_done(self) -> None:
        self._set_done(not self._is_done())

    def _label_clicked(self, event: QMouseEvent) -> None:
        if not self._editing:
            self._click_timer.start()

    def _label_double_clicked(self, event: QMouseEvent) -> None:
        self._click_timer.stop()
        self._begin_edit()

    def _begin_edit(self) -> None:
        self._click_timer.stop()
        self._editing = True
        if self._cosmos_mode and self.planet:
            self.planet.set_active(True)
        self.edit_field.setText(self.title_label.text())
        self.title_label.hide()
        self.edit_field.show()
        self.edit_field.setFocus()
        self.edit_field.selectAll()

    def _commit_edit(self) -> None:
        if not self._editing:
            return
        self._editing = False
        if self._cosmos_mode and self.planet:
            self.planet.set_active(False)
        new_text = self.edit_field.text().strip()
        self.edit_field.hide()
        self.title_label.show()
        if new_text and new_text != self.title_label.text():
            self.title_label.setText(new_text)
            self.title_label.setToolTip(f"{new_text}\n双击编辑")
            self.edit_field.setToolTip(new_text)
            self._apply_style()
            self.changed.emit()

    def keyPressEvent(self, event) -> None:
        if self._editing and event.key() == Qt.Key.Key_Escape:
            self._click_timer.stop()
            self._editing = False
            if self._cosmos_mode and self.planet:
                self.planet.set_active(False)
            self.edit_field.hide()
            self.title_label.show()
            return
        super().keyPressEvent(event)

    def _apply_style(self) -> None:
        done = self._is_done()
        if self._cosmos_mode:
            self.title_label.set_task_state(done, self._palette)
        else:
            font = self.title_label.font()
            font.setStrikeOut(done)
            self.title_label.setFont(font)
            self.title_label.setStyleSheet(theme.task_label_qss(self._palette, done))

    def _on_checkbox_toggle(self) -> None:
        self._handle_toggle(self._is_done())

    def _on_toggle(self, checked: bool) -> None:
        self._handle_toggle(checked)

    def _handle_toggle(self, done: bool) -> None:
        newly_done = done and not self._was_done
        newly_undone = not done and self._was_done
        if newly_done:
            if self._cosmos_mode and self.planet:
                center = self.planet.rect().center()
                global_pos = self.planet.mapToGlobal(center)
                if self._galaxy:
                    local = self._galaxy.mapFromGlobal(global_pos)
                    self._galaxy.flash_near(local.x(), local.y())
            elif self.checkbox:
                global_pos = self.checkbox.mapToGlobal(self.checkbox.rect().center())
            else:
                global_pos = None
            if global_pos is not None:
                celebrate_at(
                    global_pos,
                    enabled=self._config.get("celebration_enabled", True),
                    style=self._config.get("celebration_style", "both"),
                    theme_name=self._config.get("theme", "cosmos"),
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
        return self._is_done()

    @property
    def title(self) -> str:
        return self.title_label.text()


class EdgeDockWindow(QWidget):
    EDGE_MAP = {"top": 0, "bottom": 1, "left": 2, "right": 3}

    def __init__(self):
        super().__init__()
        self.config = load_config()
        self._palette = theme.get_palette(self.config.get("theme"))
        self.tasks: list[dict[str, Any]] = []
        self.groups: list[dict[str, Any]] = []
        self.tasks, self.groups = load_task_data()
        self.archived_tasks = load_archived_tasks()
        self._pending_group_title = ""
        self._expanded = True
        self._drag_pos = None
        self._resizing = False
        self._resize_start = None
        self._worker: BreakdownWorker | None = None
        self._regroup_worker: RegroupWorker | None = None
        self._regroup_scope: set[str] | None = None
        self._auto_regroup_attempted = False
        self._collapsed_groups: set[str] = set(
            self.config.get("collapsed_groups", [])
        )
        self._active_add_field: QLineEdit | None = None
        self._active_add_group_id: str = ""
        self._anim: QPropertyAnimation | None = None
        self._slide_anim: QPropertyAnimation | None = None
        self._sliding_row: TaskRow | None = None
        self._slide_queue: list[TaskRow] = []
        self._group_slide_anim: QParallelAnimationGroup | None = None
        self._group_move_queue: list[str] = []
        self.peek_strip = PeekStrip(cosmos=theme.is_cosmos_theme(self.config.get("theme")))
        self.peek_strip.activated.connect(self.expand)
        self.galaxy_bg: GalaxyBackgroundWidget | None = None
        self.ink_fog_overlay: InkFogOverlay | None = None
        self.star_ring: StarRingOverlay | None = None
        self.orbit_progress: GalaxyOrbitProgress | None = None
        self.progress_bar: QProgressBar | None = None
        self.stars_label: QLabel | None = None
        self.archive_btn: QPushButton | None = None
        self._archive_dialog: ArchiveDialog | None = None
        self._ui_cosmos = theme.is_cosmos_theme(self.config.get("theme"))
        self._galaxy_mouse_targets: list[QWidget] = []

        self._hide_timer = QTimer(self)
        self._hide_timer.setSingleShot(True)
        self._hide_timer.timeout.connect(self.collapse)

        self._setup_window()
        self._build_ui()
        self._setup_tray()
        self._reload_tasks_ui()
        self.apply_settings()
        self._show_hint()
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self._stack_galaxy_background()
        QTimer.singleShot(200, self._apply_blur)
        QTimer.singleShot(900, self._maybe_auto_regroup_legacy)

    def _is_cosmos_ui(self) -> bool:
        return theme.is_cosmos_theme(self.config.get("theme"))

    def _setup_window(self) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.config.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.setMouseTracking(True)
        self.setMinimumSize(260, 300)

    def _build_ui(self) -> None:
        cosmos = self._is_cosmos_ui()
        self._ui_cosmos = cosmos

        if cosmos:
            self.galaxy_bg = GalaxyBackgroundWidget(self, GalaxyConfig(particle_density=3.5))
            self.ink_fog_overlay = InkFogOverlay(self)
        else:
            self.galaxy_bg = None
            self.ink_fog_overlay = None

        root = QVBoxLayout(self)
        root.setContentsMargins(18 if cosmos else 10, 16 if cosmos else 8, 18 if cosmos else 10, 16 if cosmos else 10)

        if cosmos:
            self.panel = GlassPanel()
        else:
            self.panel = QFrame()
            self.panel.setObjectName("panel")

        panel_layout = QVBoxLayout(self.panel)
        panel_layout.setContentsMargins(
            16 if cosmos else 14,
            14 if cosmos else 12,
            16 if cosmos else 14,
            16 if cosmos else 14,
        )
        panel_layout.setSpacing(10 if cosmos else 9)

        title_bar = QHBoxLayout()
        title_bar.setSpacing(6 if cosmos else 4)
        title = QLabel("✦ 我的星河" if cosmos else "Desktop TODO")
        title.setObjectName("titleLabel")
        title_bar.addWidget(title)
        title_bar.addStretch()

        if cosmos:
            self.stars_label = QLabel("✨ 已点亮 0 颗星星")
            self.stars_label.setObjectName("starsLabel")
            title_bar.addWidget(self.stars_label)
            title_bar.addSpacing(4)
        else:
            self.stars_label = None

        pin_btn = QPushButton("📌")
        pin_btn.setObjectName("iconBtn")
        pin_btn.setToolTip("切换自动隐藏")
        pin_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        pin_btn.setFixedSize(28, 28)
        pin_btn.clicked.connect(self._toggle_auto_hide)
        title_bar.addWidget(pin_btn)

        self.archive_btn = QPushButton("🗂")
        self.archive_btn.setObjectName("iconBtn")
        self.archive_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.archive_btn.setFixedSize(28, 28)
        self.archive_btn.clicked.connect(self._open_archive)
        title_bar.addWidget(self.archive_btn)
        self._update_archive_btn()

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

        progress_row = QHBoxLayout()
        progress_row.setSpacing(8)
        self.progress_label = QLabel("")
        self.progress_label.setObjectName("progressLabel")
        if cosmos:
            self.orbit_progress = GalaxyOrbitProgress()
            self.progress_bar = None
            progress_row.addWidget(self.progress_label, 0)
            progress_row.addWidget(self.orbit_progress, 1)
        else:
            self.orbit_progress = None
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
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.viewport().setObjectName("taskViewport")
        self.scroll.viewport().setAutoFillBackground(not cosmos)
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
        if cosmos:
            self.input_edit.setPlaceholderText("向宇宙许下一个计划…")
        else:
            self.input_edit.setPlaceholderText("描述你要做的事，回车自动分解任务…")
        self.input_edit.returnPressed.connect(self._on_submit)
        if cosmos:
            self.input_edit.textChanged.connect(self._on_input_changed)
        input_row.addWidget(self.input_edit, 1)

        self.send_btn = QPushButton("✨ 生成星图" if cosmos else "分解")
        self.send_btn.setObjectName("primaryBtn")
        self.send_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.send_btn.clicked.connect(self._on_submit)
        input_row.addWidget(self.send_btn)
        panel_layout.addLayout(input_row)

        clear_row = QHBoxLayout()
        clear_row.setSpacing(8)
        self.create_group_btn = QPushButton("新建任务组")
        self.create_group_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.create_group_btn.setToolTip("直接创建任务组和第一条任务，不调用 AI")
        self.create_group_btn.clicked.connect(self._create_task_group)
        clear_row.addWidget(self.create_group_btn)
        if cosmos:
            self.regroup_btn = QPushButton("智能分组")
            self.regroup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.regroup_btn.setToolTip("用 AI 整理星系")
            self.regroup_btn.clicked.connect(self._on_regroup_clicked)
            clear_row.addWidget(self.regroup_btn)
            clear_done_btn = QPushButton("清除已点亮")
            clear_all_btn = QPushButton("清空星图")
        else:
            self.regroup_btn = QPushButton("智能分组")
            self.regroup_btn.setCursor(Qt.CursorShape.PointingHandCursor)
            self.regroup_btn.setToolTip("用 AI 整理任务分组")
            self.regroup_btn.clicked.connect(self._on_regroup_clicked)
            clear_row.addWidget(self.regroup_btn)
            clear_done_btn = QPushButton("清除已完成")
            clear_all_btn = QPushButton("清空全部")
        clear_done_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_done_btn.clicked.connect(self._clear_done)
        clear_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        clear_all_btn.clicked.connect(self._clear_all)
        clear_row.addWidget(clear_done_btn)
        clear_row.addWidget(clear_all_btn)
        panel_layout.addLayout(clear_row)

        root.addWidget(self.panel)

        if cosmos:
            self.star_ring = StarRingOverlay(self.panel)
            self.star_ring.setGeometry(self.panel.rect())
        else:
            self.star_ring = None

        if cosmos:
            self._stack_galaxy_background()

        self._apply_stylesheet()

    def _destroy_ui(self) -> None:
        """切换星河/经典主题时拆除旧界面（面板类型不同，不能只换 QSS）。"""
        self._remove_galaxy_mouse_tracking()
        self._stop_star_ring()
        if self.galaxy_bg:
            self.galaxy_bg.deleteLater()
            self.galaxy_bg = None
        if self.ink_fog_overlay:
            self.ink_fog_overlay.deleteLater()
            self.ink_fog_overlay = None
        if self.star_ring:
            self.star_ring.deleteLater()
            self.star_ring = None
        if getattr(self, "motto_letter", None):
            self.motto_letter.deleteLater()
            self.motto_letter = None
        layout = self.layout()
        if layout is not None:
            while layout.count():
                item = layout.takeAt(0)
                widget = item.widget()
                if widget is not None:
                    widget.deleteLater()
            QWidget().setLayout(layout)
        self.setStyleSheet("")
        self.panel = None
        self.orbit_progress = None
        self.progress_bar = None
        self.stars_label = None
        self.archive_btn = None
        self._archive_dialog = None
        self.scroll = None
        self.task_container = None
        self.task_layout = None

    def _rebuild_ui_for_theme(self) -> None:
        """星河 ↔ 浅/深色：重建整套 UI，使布局与配色一致。"""
        self._persist_tasks()
        self._destroy_ui()
        self._ui_cosmos = self._is_cosmos_ui()
        self.peek_strip.set_cosmos(self._ui_cosmos)
        self._build_ui()
        self._reload_tasks_ui()
        self._show_hint()
        w = int(self.config.get("window_width", 340))
        h = int(self.config.get("window_height", 520))
        self.resize(w, h)
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self._stack_galaxy_background()
        self.show()
        self.raise_()
        QTimer.singleShot(100, self._apply_blur)
        if not self._expanded:
            self._show_peek_strip()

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
        if self._is_cosmos_ui():
            self.status_label.setText(
                f"隐藏后：移到屏幕{edge}边缘的 ✦ 小星星，或按 Ctrl+Alt+T，或点托盘图标唤起"
            )
        else:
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

    def resizeEvent(self, event) -> None:
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self._stack_galaxy_background()
        if self.star_ring and self.panel:
            self.star_ring.setGeometry(self.panel.rect())
        super().resizeEvent(event)

    def _on_input_changed(self, text: str) -> None:
        if self.galaxy_bg:
            glow = min(1.0, len(text.strip()) / 20.0) * 0.35
            if self.input_edit.hasFocus():
                glow = max(glow, 0.25)
            self.galaxy_bg.set_input_glow(glow)

    def _apply_stylesheet(self) -> None:
        self._palette = theme.get_palette(self.config.get("theme"))
        opacity = self.config.get("opacity", 0.92)
        qss = theme.panel_qss(self._palette, opacity)
        if isinstance(self.panel, GlassPanel):
            self.panel.set_glass_opacity(opacity)
            if self.ink_fog_overlay:
                self.ink_fog_overlay.set_opacity(opacity)
            self.setStyleSheet(qss)
            self.scroll.viewport().setStyleSheet("background: transparent; border: none;")
            self.scroll.setStyleSheet(
                f"QScrollArea#taskScroll {{ background: {self._palette['task_area_bg']}; "
                f"border: 1px solid {self._palette['card_border']}; border-radius: 14px; }}"
            )
        else:
            self.setStyleSheet("")
            self.panel.setStyleSheet(qss)
            self.scroll.viewport().setStyleSheet(
                f"background: {self._palette['task_area_bg']}; border: none;"
            )
        self._refresh_task_rows_theme()
        self._apply_motto()

    def _stack_galaxy_background(self) -> None:
        """深空背景 + 水墨雾边：置于面板之下。"""
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self.galaxy_bg.show()
            if getattr(self, "panel", None):
                self.galaxy_bg.stackUnder(self.panel)
            else:
                self.galaxy_bg.lower()
            self.galaxy_bg.update()
        if self.ink_fog_overlay and getattr(self, "panel", None):
            self.ink_fog_overlay.sync_to_panel(self.panel)
            self.ink_fog_overlay.show()
            self.ink_fog_overlay.stackUnder(self.panel)
        elif self.galaxy_bg:
            self.galaxy_bg.lower()

    def _install_galaxy_mouse_tracking(self) -> None:
        """子控件会吃掉 MouseMove，需 eventFilter 才能把坐标传给星尘背景。"""
        if not self.galaxy_bg or not getattr(self, "panel", None):
            return
        self._remove_galaxy_mouse_tracking()
        targets = [self, self.panel, *self.panel.findChildren(QWidget)]
        seen: set[int] = set()
        for widget in targets:
            try:
                wid = id(widget)
            except RuntimeError:
                continue
            if wid in seen:
                continue
            seen.add(wid)
            try:
                widget.setMouseTracking(True)
                widget.installEventFilter(self)
            except RuntimeError:
                continue
            self._galaxy_mouse_targets.append(widget)

    def _remove_galaxy_mouse_tracking(self) -> None:
        for widget in self._galaxy_mouse_targets:
            try:
                widget.removeEventFilter(self)
            except RuntimeError:
                # deleteLater 之后 C++ 对象可能已销毁，再 remove 会原生崩溃
                pass
        self._galaxy_mouse_targets.clear()

    def _forward_galaxy_mouse(self, event: QMouseEvent) -> None:
        if not self.galaxy_bg:
            return
        local = self.mapFromGlobal(event.globalPosition().toPoint())
        self.galaxy_bg.set_mouse_local(QPointF(local))

    def eventFilter(self, watched, event) -> bool:
        if self.galaxy_bg and event.type() == QEvent.Type.MouseMove:
            if isinstance(event, QMouseEvent):
                self._forward_galaxy_mouse(event)
        return super().eventFilter(watched, event)

    def _apply_blur(self) -> None:
        hwnd = int(self.winId())
        if theme.is_cosmos(self._palette):
            clear_acrylic(hwnd)
            self._stack_galaxy_background()
            return
        color = self.config.get("blur_color") or self._palette["blur_color"]
        apply_acrylic(hwnd, color)

    def _apply_motto(self) -> None:
        before_full = self.config.get("motto_full", "")
        before_short = self.config.get("motto_text", "")
        self.config = normalize_motto(self.config)
        if (
            self.config.get("motto_full") != before_full
            or self.config.get("motto_text") != before_short
        ):
            self._save_config()
        self.motto_banner.update_theme(self._palette)
        self.motto_letter.update_theme(self._palette)
        self.motto_banner.configure(
            short=self.config.get("motto_text", ""),
            full=self.config.get("motto_full", ""),
            icon=self.config.get("motto_icon", "✨"),
            enabled=self.config.get("motto_enabled", True),
        )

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

    def _save_config(self) -> None:
        """写盘前把当前任务/分组/归档同步进 config，避免过期快照覆盖已勾选/已删除/已归档的状态。"""
        self.config["tasks"] = self.tasks
        self.config["task_groups"] = self.groups
        self.config["archived_tasks"] = self.archived_tasks
        save_config(self.config)

    def _show_motto_letter(self) -> None:
        full = self.config.get("motto_full", "").strip()
        if not full:
            return
        self.motto_letter.update_theme(self._palette)
        self.motto_letter.show_letter(
            self.motto_banner,
            self.config.get("motto_icon", "✨"),
            full,
        )

    def _on_motto_changed(self, text: str, icon: str) -> None:
        self.config["motto_text"] = text
        self.config["motto_icon"] = icon
        self.config["motto_enabled"] = bool(text or self.config.get("motto_full"))
        self._save_config()
        self._apply_motto()

    def _refresh_task_rows_theme(self) -> None:
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow):
                widget.update_theme(self._palette)
            elif isinstance(widget, TaskGroupHeader):
                widget.update_theme(self._palette)

    def _peek_strip_geometry(self) -> QRect:
        screen = self._screen_rect()
        full = self._expanded_geometry()
        edge = self.config.get("dock_edge", "right")

        if self._is_cosmos_ui():
            star = 28
            cy = full.y() + (full.height() - star) // 2
            cx = full.x() + (full.width() - star) // 2
            if edge == "right":
                return QRect(screen.right() - star + 1, cy, star, star)
            if edge == "left":
                return QRect(screen.left(), cy, star, star)
            if edge == "top":
                return QRect(cx, screen.top(), star, star)
            return QRect(cx, screen.bottom() - star + 1, star, star)

        peek = int(self.config.get("peek_size", 14))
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
        self.peek_strip.set_cosmos(self._is_cosmos_ui())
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
        if self.galaxy_bg:
            self.galaxy_bg.set_mouse_local(QPointF(-9999.0, -9999.0))
        if self.config.get("auto_hide", True) and not self._is_typing():
            self._hide_timer.start(600)
        super().leaveEvent(event)

    def _is_typing(self) -> bool:
        """当前是否有任何输入框在聚焦状态。"""
        focus = QApplication.focusWidget()
        if focus is None:
            return False
        from PyQt6.QtWidgets import QAbstractSpinBox, QLineEdit, QTextEdit

        if isinstance(focus, (QLineEdit, QTextEdit, QAbstractSpinBox)):
            return True
        return False

    def _toggle_auto_hide(self) -> None:
        self.config["auto_hide"] = not self.config.get("auto_hide", True)
        self._save_config()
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
        prev_cosmos = self._ui_cosmos
        self.config = config
        new_cosmos = self._is_cosmos_ui()
        if prev_cosmos != new_cosmos:
            self._rebuild_ui_for_theme()
        else:
            self.apply_settings()
            self._reload_tasks_ui()
            if not self._expanded:
                self._show_peek_strip()

    def _cancel_task_motion(self) -> None:
        """停止任务滑动/分组动画，避免 reload 时控件悬空。"""
        self._slide_queue.clear()
        self._group_move_queue.clear()

        if self._slide_anim is not None:
            try:
                self._slide_anim.finished.disconnect()
            except TypeError:
                pass
            self._slide_anim.stop()
            self._slide_anim = None

        if self._group_slide_anim is not None:
            try:
                self._group_slide_anim.finished.disconnect()
            except TypeError:
                pass
            self._group_slide_anim.stop()
            self._group_slide_anim = None

        if self._sliding_row is not None:
            row = self._sliding_row
            self._sliding_row = None
            if row is not None:
                try:
                    if self._row_layout_index(row) < 0:
                        row.setParent(None)
                        row.deleteLater()
                    else:
                        row.setEnabled(True)
                except RuntimeError:
                    pass

        if self.task_container is not None:
            for child in self.task_container.findChildren(TaskRow):
                try:
                    if self._row_layout_index(child) < 0:
                        child.setParent(None)
                        child.deleteLater()
                except RuntimeError:
                    pass

    def _reload_tasks_ui(self) -> None:
        self._cancel_task_motion()
        self._cancel_add_field()
        if self._is_cosmos_ui():
            self._remove_galaxy_mouse_tracking()

        scroll_val = self.scroll.verticalScrollBar().value()

        while self.task_layout.count():
            item = self.task_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.tasks:
            if self._is_cosmos_ui():
                empty_text = "星图尚空，向宇宙投下一颗种子吧 ✦"
            else:
                empty_text = "还没有任务，在下方输入描述让 AI 帮你分解…"
            empty = QLabel(empty_text)
            empty.setObjectName("emptyLabel")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.task_layout.addWidget(empty)
            self._update_progress()
            if self._is_cosmos_ui():
                self._install_galaxy_mouse_tracking()
            return

        self._prune_empty_groups()
        self._sort_groups_in_memory()

        for group in self.groups:
            group_id = group["id"]
            group_tasks = [t for t in self.tasks if t.get("group_id") == group_id]
            if not group_tasks:
                continue

            undone = [t for t in group_tasks if not t.get("done")]
            done = [t for t in group_tasks if t.get("done")]
            ordered_tasks = undone + done

            header = TaskGroupHeader(
                group_id,
                group.get("title", "未命名任务组"),
                self._palette,
                self.task_container,
                cosmos_mode=self._is_cosmos_ui(),
            )
            header.collapse_toggled.connect(self._on_group_collapse_toggled)
            header.add_requested.connect(self._on_group_add_requested)
            self.task_layout.addWidget(header)
            self._update_group_header_widget(header, ordered_tasks)

            is_collapsed = group_id in self._collapsed_groups
            header.set_collapsed(is_collapsed)

            for task in ordered_tasks:
                row = TaskRow(
                    task,
                    self._palette,
                    self.config,
                    self.galaxy_bg,
                    self.task_container,
                    cosmos_mode=self._is_cosmos_ui(),
                )
                row.changed.connect(self._persist_tasks)
                row.completed.connect(lambda r=row: self._schedule_slide_to_bottom(r))
                row.uncompleted.connect(lambda r=row: self._reorder_row_instant(r))
                row.remove_requested.connect(self._remove_task)
                self.task_layout.addWidget(row)
                if is_collapsed:
                    row.setVisible(False)

        self._update_progress()
        if self._is_cosmos_ui():
            self._install_galaxy_mouse_tracking()
        self.scroll.verticalScrollBar().setValue(scroll_val)

    def _prune_empty_groups(self) -> None:
        active_ids = {t.get("group_id") for t in self.tasks}
        self.groups = [g for g in self.groups if g["id"] in active_ids]

    def _sort_groups_in_memory(self) -> None:
        self.groups = sort_groups_by_completion(self.groups, self.tasks)

    def _group_fully_done(self, group_id: str) -> bool:
        return group_is_fully_done(group_id, self.tasks)

    def _update_group_header_widget(
        self, header: TaskGroupHeader, tasks: list[dict[str, Any]]
    ) -> None:
        total = len(tasks)
        done = sum(1 for t in tasks if t.get("done"))
        header.set_progress(done, total)

    def _update_all_group_headers(self) -> None:
        tasks_by_group: dict[str, list[dict[str, Any]]] = {}
        for task in self.tasks:
            gid = task.get("group_id", "")
            tasks_by_group.setdefault(gid, []).append(task)

        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskGroupHeader):
                self._update_group_header_widget(
                    widget,
                    tasks_by_group.get(widget.group_id, []),
                )

    # ------------------------------------------------------------------
    # 分组折叠
    # ------------------------------------------------------------------
    def _on_group_collapse_toggled(self, group_id: str) -> None:
        if group_id in self._collapsed_groups:
            self._collapsed_groups.discard(group_id)
            collapsed = False
        else:
            self._collapsed_groups.add(group_id)
            collapsed = True

        # 持久化折叠状态
        self.config["collapsed_groups"] = list(self._collapsed_groups)
        self._save_config()

        # 更新 header 图标
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskGroupHeader) and widget.group_id == group_id:
                widget.set_collapsed(collapsed)
                break

        # 切换该分组下所有 TaskRow 的可见性
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow) and widget.group_id == group_id:
                widget.setVisible(not collapsed)

    # ------------------------------------------------------------------
    # 手动创建任务组
    # ------------------------------------------------------------------
    def _create_task_group(self) -> None:
        if (self._worker and self._worker.isRunning()) or (
            self._regroup_worker and self._regroup_worker.isRunning()
        ):
            self.status_label.setText("请等当前 AI 操作结束后再创建任务组。")
            return

        dialog = TaskGroupDialog(self._palette, self)
        if dialog.exec() != dialog.DialogCode.Accepted:
            return

        group_id = str(uuid.uuid4())
        self.groups.append({"id": group_id, "title": group_title_from_input(dialog.group_title)})
        self.tasks.append({
            "id": str(uuid.uuid4()),
            "title": dialog.first_task,
            "done": False,
            "group_id": group_id,
        })
        self._persist_tasks()
        self._reload_tasks_ui()
        self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum())
        self.status_label.setText("任务组已创建，可以继续添加任务。")

    # ------------------------------------------------------------------
    # 分组内手动添加任务
    # ------------------------------------------------------------------
    def _on_group_add_requested(self, group_id: str) -> None:
        # 如果已有活跃的添加输入框，先清理
        self._cancel_add_field()

        # 确保分组展开
        self._collapsed_groups.discard(group_id)
        self.config["collapsed_groups"] = list(self._collapsed_groups)
        self._save_config()
        # 更新 header 图标
        for i in range(self.task_layout.count()):
            w = self.task_layout.itemAt(i).widget()
            if isinstance(w, TaskGroupHeader) and w.group_id == group_id:
                w.set_collapsed(False)
                break
        # 显示之前折叠的任务行
        for i in range(self.task_layout.count()):
            w = self.task_layout.itemAt(i).widget()
            if isinstance(w, TaskRow) and w.group_id == group_id:
                w.setVisible(True)

        # 找到插入位置：该分组最后一个未完成任务的后面；没有则放在 header 后面
        insert_idx = -1
        for i in range(self.task_layout.count()):
            w = self.task_layout.itemAt(i).widget()
            if isinstance(w, TaskRow) and w.group_id == group_id and not w.done:
                insert_idx = i
        if insert_idx < 0:
            for i in range(self.task_layout.count()):
                w = self.task_layout.itemAt(i).widget()
                if isinstance(w, TaskGroupHeader) and w.group_id == group_id:
                    insert_idx = i
                    break
        # insert_idx 是参考位置，输入框插在它后面
        if insert_idx >= 0:
            insert_idx += 1

        palette = self._palette
        styles = theme.group_header_controls_qss(palette)
        field = QLineEdit()
        field.setObjectName("groupAddField")
        field.setPlaceholderText("输入任务标题，回车添加；空回车完成…")
        field.setStyleSheet(styles["add_field"])
        field.returnPressed.connect(self._on_add_field_return)
        field.textChanged.connect(self._follow_add_field)
        self._active_add_field = field
        self._active_add_group_id = group_id

        self.task_layout.insertWidget(insert_idx, field)
        field.setFocus()
        QTimer.singleShot(50, self._follow_add_field)

    def _follow_add_field(self) -> None:
        """让滚动区跟随活跃的添加输入框。"""
        field = self._active_add_field
        if field is None:
            return
        self.scroll.ensureWidgetVisible(field, 0, 50)

    def _cancel_add_field(self) -> None:
        """移除活跃的添加输入框（如果有的话）。"""
        field = self._active_add_field
        if field is None:
            return
        self._active_add_field = None
        self._active_add_group_id = ""
        try:
            idx = self._row_layout_index(field)  # 借用 TaskRow 版，实际对任何 widget 都适用
        except Exception:
            idx = -1
        if idx < 0:
            # fallback: 遍历找
            for i in range(self.task_layout.count()):
                if self.task_layout.itemAt(i).widget() is field:
                    idx = i
                    break
        if idx >= 0:
            self.task_layout.removeWidget(field)
        field.deleteLater()

    def _on_add_field_return(self) -> None:
        field = self._active_add_field
        if field is None:
            return
        text = field.text().strip()
        if not text:
            # 空回车 → 结束添加
            self._cancel_add_field()
            self._persist_tasks()
            return

        group_id = self._active_add_group_id
        task_id = str(uuid.uuid4())
        task_data = {"id": task_id, "title": text, "done": False, "group_id": group_id}
        self.tasks.append(task_data)

        # 找到 add field 在 layout 中的位置，在它前面插入 TaskRow
        field_idx = -1
        for i in range(self.task_layout.count()):
            if self.task_layout.itemAt(i).widget() is field:
                field_idx = i
                break

        row = TaskRow(
            task_data,
            self._palette,
            self.config,
            self.galaxy_bg,
            self.task_container,
            cosmos_mode=self._is_cosmos_ui(),
        )
        row.changed.connect(self._persist_tasks)
        row.completed.connect(lambda r=row: self._schedule_slide_to_bottom(r))
        row.uncompleted.connect(lambda r=row: self._reorder_row_instant(r))
        row.remove_requested.connect(self._remove_task)

        if field_idx >= 0:
            self.task_layout.insertWidget(field_idx, row)
        else:
            self.task_layout.addWidget(row)

        # 清空输入框准备下一条
        field.clear()
        field.setFocus()
        save_task_data(self.tasks, self.groups)
        self._update_all_group_headers()
        self._update_progress()
        QTimer.singleShot(50, self._follow_add_field)

    def _update_progress(self) -> None:
        total = len(self.tasks)
        done = sum(1 for t in self.tasks if t.get("done"))
        if self._is_cosmos_ui():
            if self.stars_label:
                self.stars_label.setText(f"✨ 已点亮 {done} 颗星星")
            if self.orbit_progress:
                self.orbit_progress.set_progress(done, total)
            if total == 0:
                self.progress_label.setText("等待第一颗星")
            else:
                self.progress_label.setText(f"银河轨道 {done}/{total}")
            if self.galaxy_bg:
                if total > 0 and done >= total:
                    self.galaxy_bg.set_brightness(1.2)
                else:
                    self.galaxy_bg.set_brightness(1.0)
        else:
            if total == 0:
                self.progress_label.setText("暂无任务")
                if self.progress_bar:
                    self.progress_bar.setValue(0)
            else:
                self.progress_label.setText(f"已完成 {done}/{total}")
                if self.progress_bar:
                    self.progress_bar.setValue(int(done / total * 100))

    def _persist_tasks(self) -> None:
        rows: list[dict[str, Any]] = []
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow):
                rows.append(
                    {
                        "id": widget.task_id,
                        "title": widget.title,
                        "done": widget.done,
                        "group_id": widget.group_id,
                    }
                )
        self.tasks = rows
        self._prune_empty_groups()
        self._sort_groups_in_memory()
        save_task_data(self.tasks, self.groups)
        self._update_all_group_headers()
        self._update_progress()

    def _task_rows(self) -> list[TaskRow]:
        rows: list[TaskRow] = []
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow):
                rows.append(widget)
        return rows

    def _group_header_index(self, group_id: str) -> int:
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskGroupHeader) and widget.group_id == group_id:
                return i
        return -1

    def _group_task_indices(self, group_id: str) -> list[int]:
        indices: list[int] = []
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow) and widget.group_id == group_id:
                indices.append(i)
        return indices

    def _last_task_index_in_group(
        self, group_id: str, exclude: TaskRow | None = None
    ) -> int:
        last = -1
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if (
                isinstance(widget, TaskRow)
                and widget.group_id == group_id
                and widget is not exclude
            ):
                last = i
        return last

    def _row_layout_index(self, row: TaskRow) -> int:
        for i in range(self.task_layout.count()):
            if self.task_layout.itemAt(i).widget() is row:
                return i
        return -1

    def _reorder_group_tasks(self, group_id: str) -> None:
        header_idx = self._group_header_index(group_id)
        if header_idx < 0:
            return

        group_rows: list[tuple[int, TaskRow]] = []
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskRow) and widget.group_id == group_id:
                group_rows.append((i, widget))

        ordered = sorted(group_rows, key=lambda item: (item[1].done, item[0]))
        for _, widget in group_rows:
            self.task_layout.removeWidget(widget)

        insert_at = header_idx + 1
        for _, widget in ordered:
            self.task_layout.insertWidget(insert_at, widget)
            insert_at += 1

        self._update_all_group_headers()
        self._persist_tasks()

    def _celebration_delay_ms(self) -> int:
        if not self.config.get("celebration_enabled", True):
            return 80
        style = self.config.get("celebration_style", "both")
        if style == "off":
            return 80
        return 200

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
            if self._group_fully_done(row.group_id):
                self._enqueue_group_move(row.group_id)
        self._process_group_move_queue()

    def _enqueue_group_move(self, group_id: str) -> None:
        if group_id and group_id not in self._group_move_queue:
            self._group_move_queue.append(group_id)

    def _process_group_move_queue(self) -> None:
        if self._slide_anim is not None or self._group_slide_anim is not None:
            return
        while self._group_move_queue:
            group_id = self._group_move_queue.pop(0)
            if self._move_group_to_bottom(group_id):
                return

    def _is_group_last_in_layout(self, group_id: str) -> bool:
        last_group_id = ""
        for i in range(self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if isinstance(widget, TaskGroupHeader):
                last_group_id = widget.group_id
        return last_group_id == group_id

    def _collect_group_widgets(self, group_id: str) -> list[QWidget]:
        header_idx = self._group_header_index(group_id)
        if header_idx < 0:
            return []

        widgets: list[QWidget] = []
        for i in range(header_idx, self.task_layout.count()):
            widget = self.task_layout.itemAt(i).widget()
            if widget is None:
                continue
            if isinstance(widget, TaskGroupHeader):
                if widget.group_id == group_id:
                    widgets.append(widget)
                elif widgets:
                    break
            elif isinstance(widget, TaskRow):
                if widget.group_id == group_id:
                    widgets.append(widget)
                elif widgets:
                    break
        return widgets

    def _move_group_to_bottom(self, group_id: str) -> bool:
        if not self._group_fully_done(group_id):
            return False
        if self._is_group_last_in_layout(group_id):
            self._sort_groups_in_memory()
            save_task_data(self.tasks, self.groups)
            return False

        widgets = self._collect_group_widgets(group_id)
        if len(widgets) < 2:
            return False

        start_geos = [widget.geometry() for widget in widgets]
        for widget in widgets:
            self.task_layout.removeWidget(widget)
            widget.setParent(self.task_container)
            widget.raise_()
            widget.setEnabled(False)

        target_y = self._layout_y_before_index(self.task_layout.count())
        delta_y = target_y - start_geos[0].y()

        self._group_slide_anim = QParallelAnimationGroup(self)
        for widget, start_geo in zip(widgets, start_geos):
            anim = QPropertyAnimation(widget, b"geometry", self)
            anim.setDuration(520)
            anim.setStartValue(start_geo)
            anim.setEndValue(
                QRect(
                    start_geo.x(),
                    start_geo.y() + delta_y,
                    start_geo.width(),
                    start_geo.height(),
                )
            )
            anim.setEasingCurve(QEasingCurve.Type.InOutCubic)
            self._group_slide_anim.addAnimation(anim)

        self._group_slide_anim.finished.connect(
            lambda: self._finish_move_group_to_bottom(group_id, widgets)
        )
        self._group_slide_anim.start()
        return True

    def _finish_move_group_to_bottom(self, group_id: str, widgets: list[QWidget]) -> None:
        for widget in widgets:
            widget.setEnabled(True)
            widget.setMaximumHeight(16777215)
            widget.setMinimumHeight(0)
            self.task_layout.addWidget(widget)

        self._group_slide_anim = None
        self._sort_groups_in_memory()
        save_task_data(self.tasks, self.groups)
        self._update_all_group_headers()
        if self.galaxy_bg and self._group_fully_done(group_id):
            self.galaxy_bg.trigger_meteor()
        self._process_group_move_queue()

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

        group_id = row.group_id
        group_indices = self._group_task_indices(group_id)
        if len(group_indices) <= 1:
            return False

        current_index = self._row_layout_index(row)
        last_in_group = group_indices[-1]
        if current_index < 0 or current_index >= last_in_group:
            return False

        start_geo = row.geometry()
        self.task_layout.removeWidget(row)
        row.setParent(self.task_container)
        row.setGeometry(start_geo)
        row.raise_()
        row.setEnabled(False)

        target_index = self._last_task_index_in_group(group_id) + 1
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
        self._update_all_group_headers()
        if self._group_fully_done(row.group_id):
            self._enqueue_group_move(row.group_id)
        self._process_slide_queue()
        self._process_group_move_queue()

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
                header_idx = self._group_header_index(row.group_id)
                insert_at = header_idx + 1 if header_idx >= 0 else self.task_layout.count()
                self.task_layout.insertWidget(insert_at, row)
            row.setEnabled(True)
            row.setMaximumHeight(16777215)
            row.setMinimumHeight(0)
            self._sliding_row = None
            self._process_slide_queue()

        if row not in self._task_rows():
            return

        self._reorder_group_tasks(row.group_id)
        if not self._group_fully_done(row.group_id):
            previous_order = [g["id"] for g in self.groups]
            self._sort_groups_in_memory()
            if [g["id"] for g in self.groups] != previous_order:
                save_task_data(self.tasks, self.groups)
                self._reload_tasks_ui()

    def _archive_tasks(self, task_dicts: list[dict[str, Any]]) -> None:
        """把任务移入归档（软删除），保留 group_title 供恢复时重建分组。"""
        if not task_dicts:
            return
        title_map = {g["id"]: g.get("title", "") for g in self.groups}
        ids = {t["id"] for t in task_dicts}
        now = datetime.now().strftime("%Y-%m-%d %H:%M")
        for t in task_dicts:
            archived = dict(t)
            archived["group_title"] = title_map.get(str(t.get("group_id", "")), "")
            archived["archived_at"] = now
            self.archived_tasks.insert(0, archived)
        self.tasks = [t for t in self.tasks if t["id"] not in ids]
        self._prune_empty_groups()
        save_task_data(self.tasks, self.groups)
        save_archived_tasks(self.archived_tasks)
        self._update_archive_btn()
        self._reload_tasks_ui()

    def _remove_task(self, task_id: str) -> None:
        task = next((t for t in self.tasks if t["id"] == task_id), None)
        if task is not None:
            self._archive_tasks([task])

    def _clear_done(self) -> None:
        done = [t for t in self.tasks if t.get("done")]
        self._archive_tasks(done)

    def _clear_all(self) -> None:
        if not self.tasks:
            return
        if QMessageBox.question(
            self, "确认", "将所有任务移入归档？之后可从归档恢复。"
        ) != QMessageBox.StandardButton.Yes:
            return
        self._archive_tasks(list(self.tasks))

    def _restore_into_active(self, task: dict[str, Any]) -> None:
        group_id = str(task.get("group_id", ""))
        if not group_id or not any(g["id"] == group_id for g in self.groups):
            group_id = str(uuid.uuid4())
            title = group_title_from_input(
                str(task.get("group_title", "") or "已恢复任务")
            )
            self.groups.append({"id": group_id, "title": title})
        self.tasks.append(
            {
                "id": task["id"],
                "title": task["title"],
                "done": bool(task.get("done", False)),
                "group_id": group_id,
            }
        )

    def _restore_archived(self, task_id: str) -> None:
        task = next((t for t in self.archived_tasks if t["id"] == task_id), None)
        if task is None:
            return
        self.archived_tasks = [t for t in self.archived_tasks if t["id"] != task_id]
        self._restore_into_active(task)
        save_archived_tasks(self.archived_tasks)
        save_task_data(self.tasks, self.groups)
        self._update_archive_btn()
        self._reload_tasks_ui()
        self._refresh_archive_dialog()

    def _restore_all_archived(self) -> None:
        if not self.archived_tasks:
            return
        for task in list(self.archived_tasks):
            self._restore_into_active(task)
        self.archived_tasks = []
        save_archived_tasks(self.archived_tasks)
        save_task_data(self.tasks, self.groups)
        self._update_archive_btn()
        self._reload_tasks_ui()
        self._refresh_archive_dialog()

    def _delete_archived(self, task_id: str) -> None:
        self.archived_tasks = [t for t in self.archived_tasks if t["id"] != task_id]
        save_archived_tasks(self.archived_tasks)
        self._update_archive_btn()
        self._refresh_archive_dialog()

    def _delete_all_archived(self) -> None:
        if not self.archived_tasks:
            return
        if QMessageBox.question(
            self, "确认", "彻底删除归档中的全部任务？此操作不可恢复。"
        ) != QMessageBox.StandardButton.Yes:
            return
        self.archived_tasks = []
        save_archived_tasks(self.archived_tasks)
        self._update_archive_btn()
        self._refresh_archive_dialog()

    def _update_archive_btn(self) -> None:
        if self.archive_btn is None:
            return
        n = len(self.archived_tasks)
        if self._is_cosmos_ui():
            tip = "星尘归档：查看/恢复被清除的星球"
        else:
            tip = "归档：查看/恢复已清除的任务"
        self.archive_btn.setToolTip(f"{tip}（{n} 项）" if n else tip)

    def _open_archive(self) -> None:
        if self._archive_dialog is not None:
            self._archive_dialog.raise_()
            self._archive_dialog.activateWindow()
            return
        self._archive_dialog = ArchiveDialog(
            self.archived_tasks,
            self._palette,
            cosmos_mode=self._is_cosmos_ui(),
            parent=self,
        )
        self._archive_dialog.restore_one.connect(self._restore_archived)
        self._archive_dialog.restore_all.connect(self._restore_all_archived)
        self._archive_dialog.delete_one.connect(self._delete_archived)
        self._archive_dialog.delete_all.connect(self._delete_all_archived)
        self._archive_dialog.finished.connect(self._on_archive_dialog_closed)
        self._archive_dialog.exec()

    def _refresh_archive_dialog(self) -> None:
        if self._archive_dialog is not None:
            self._archive_dialog.set_tasks(self.archived_tasks)

    def _on_archive_dialog_closed(self) -> None:
        self._archive_dialog = None

    def _on_submit(self) -> None:
        text = self.input_edit.text().strip()
        if not text:
            return
        if self._worker and self._worker.isRunning():
            return
        if self._regroup_worker and self._regroup_worker.isRunning():
            return

        self.send_btn.setEnabled(False)
        self.input_edit.setEnabled(False)
        self.status_label.setText("星环旋转中，正在生成星图…")
        self._pending_group_title = text
        if self.star_ring:
            self.star_ring.start()
        if self.galaxy_bg:
            self.galaxy_bg.set_input_glow(0.5)

        self._worker = BreakdownWorker(text, self.config)
        self._worker.finished_ok.connect(self._on_breakdown_ok)
        self._worker.finished_err.connect(self._on_breakdown_err)
        self._worker.start()

    def _stop_star_ring(self) -> None:
        if self.star_ring:
            self.star_ring.stop()
        if self.galaxy_bg:
            self.galaxy_bg.set_input_glow(0.0)

    def _on_breakdown_ok(self, titles: list[str]) -> None:
        self._stop_star_ring()
        self.send_btn.setEnabled(True)
        self.input_edit.setEnabled(True)
        self.input_edit.clear()
        galaxy = group_title_from_input(self._pending_group_title)
        self.status_label.setText(f"你的计划被拆解为 {len(titles)} 颗星球 · 🌌 {galaxy}星系")

        group_id = str(uuid.uuid4())
        self.groups.append(
            {
                "id": group_id,
                "title": group_title_from_input(self._pending_group_title),
            }
        )
        for title in titles:
            self.tasks.append(
                {
                    "id": str(uuid.uuid4()),
                    "title": title,
                    "done": False,
                    "group_id": group_id,
                }
            )
        self._pending_group_title = ""
        save_task_data(self.tasks, self.groups)
        self._reload_tasks_ui()

    def _on_breakdown_err(self, message: str) -> None:
        self._stop_star_ring()
        self.send_btn.setEnabled(True)
        self.input_edit.setEnabled(True)
        self.status_label.setText(message)

    def _set_regroup_busy(self, busy: bool) -> None:
        self.regroup_btn.setEnabled(not busy)
        self.send_btn.setEnabled(not busy)
        self.input_edit.setEnabled(not busy)

    def _maybe_auto_regroup_legacy(self) -> None:
        if self._auto_regroup_attempted or not self.tasks:
            return
        self._auto_regroup_attempted = True
        if not needs_legacy_ai_regroup(self.tasks, self.groups):
            return
        if not self.config.get("api_key", "").strip():
            self.status_label.setText(
                "检测到历史任务尚未分组，填写 API Key 后点「智能分组」即可自动整理"
            )
            return
        scope = legacy_group_ids(self.groups)
        self.status_label.setText("正在用 AI 整理历史任务分组…")
        self._start_ai_regroup(scope_group_ids=scope)

    def _on_regroup_clicked(self) -> None:
        if not self.tasks:
            return
        if self._regroup_worker and self._regroup_worker.isRunning():
            return

        scope = legacy_group_ids(self.groups)
        if needs_legacy_ai_regroup(self.tasks, self.groups):
            scope_group_ids: set[str] | None = scope
        elif len(self.groups) > 1:
            answer = QMessageBox.question(
                self,
                "智能分组",
                "将把全部任务重新按主题分组，现有分组会被替换。是否继续？",
            )
            if answer != QMessageBox.StandardButton.Yes:
                return
            scope_group_ids = None
        else:
            scope_group_ids = {g["id"] for g in self.groups}

        self._start_ai_regroup(scope_group_ids=scope_group_ids)

    def _start_ai_regroup(self, scope_group_ids: set[str] | None) -> None:
        if self._regroup_worker and self._regroup_worker.isRunning():
            return
        if scope_group_ids is not None:
            target_count = sum(1 for t in self.tasks if t.get("group_id") in scope_group_ids)
        else:
            target_count = len(self.tasks)
        if target_count < 2:
            self.status_label.setText("任务太少，无需分组")
            return

        self._regroup_scope = scope_group_ids
        self._set_regroup_busy(True)
        if not self.status_label.text().startswith("正在用 AI"):
            self.status_label.setText("正在用 AI 智能分组…")

        self._regroup_worker = RegroupWorker(self.tasks, self.config, scope_group_ids)
        self._regroup_worker.finished_ok.connect(self._on_regroup_ok)
        self._regroup_worker.finished_err.connect(self._on_regroup_err)
        self._regroup_worker.start()

    def _on_regroup_ok(self, ai_groups: list[dict[str, Any]]) -> None:
        scope = self._regroup_scope
        self.tasks, self.groups = apply_ai_grouping(
            self.tasks,
            self.groups,
            ai_groups,
            scope_group_ids=scope,
        )
        self._regroup_scope = None
        save_task_data(self.tasks, self.groups)
        self._reload_tasks_ui()
        self._set_regroup_busy(False)
        group_count = len(self.groups)
        self.status_label.setText(f"已整理为 {group_count} 个任务组")

    def _on_regroup_err(self, message: str) -> None:
        self._regroup_scope = None
        self._set_regroup_busy(False)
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
        if self.galaxy_bg:
            self.galaxy_bg.set_mouse_local(event.position())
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
            self._save_config()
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

