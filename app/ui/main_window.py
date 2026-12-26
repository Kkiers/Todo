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
from PyQt6.QtGui import QColor, QFont, QIcon, QMouseEvent, QPainter, QPixmap, QRadialGradient, QRegion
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
    QSizePolicy,
    QSystemTrayIcon,
    QTextEdit,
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
from app.ui.fantasy import FantasyScene, SCENES, silhouette
from app.ui.motion import SkyRibbon, TaskFlourish
from app.ui.forest import Forest, cosmos_outline, forest_outline, woodland_edges
from app.ui.galaxy_progress import GalaxyOrbitProgress
from app.ui.glass_panel import GlassPanel, InkFogOverlay
from app.ui.motto_banner import MottoBanner
from app.ui.motto_letter import MottoLetterPopup
from app.ui.planet_widget import PlanetWidget
from app.ui.settings_dialog import SettingsDialog
from app.ui.star_ring import StarRingOverlay
from app.ui.task_group import TaskGroupHeader
from app.ui.task_group_dialog import TaskGroupDialog
from app.ui.task_title_label import TaskTitleLabel, WrappedLabel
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


class ResizeHandle(QLabel):
    def __init__(self, window):
        super().__init__("⤢")
        self.host = window
        self.origin = None
        self.setFixedSize(24, 24)
        self.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.setAccessibleName("调整窗口大小")
        self.setToolTip("拖动可调整窗口宽度和高度")

    def configure(self, edge):
        self.horizontal = -1 if edge == "right" else 1
        self.vertical = -1 if edge == "bottom" else 1
        cursor = Qt.CursorShape.SizeFDiagCursor if self.horizontal == self.vertical else Qt.CursorShape.SizeBDiagCursor
        self.setCursor(cursor)
        self.setText("↘" if self.horizontal == self.vertical else ("↙" if self.horizontal < 0 else "↗"))

    def mousePressEvent(self, event):
        if event.button() == Qt.MouseButton.LeftButton:
            self.origin = event.globalPosition().toPoint()
            self.initial_size = self.host.size()
            self.host._hide_timer.stop()
            event.accept()

    def mouseMoveEvent(self, event):
        if self.origin is None:
            return
        delta = event.globalPosition().toPoint() - self.origin
        screen = self.host._screen_rect()
        width = min(screen.width(), self.initial_size.width() + self.horizontal * delta.x())
        height = min(screen.height(), self.initial_size.height() + self.vertical * delta.y())
        self.host.resize(width, height)
        self.host.setGeometry(self.host._expanded_geometry())
        event.accept()

    def mouseReleaseEvent(self, event):
        if self.origin is not None and event.button() == Qt.MouseButton.LeftButton:
            self.origin = None
            self.host._save_window_size()
            event.accept()


class TaskRow(QWidget):
    changed = pyqtSignal()
    remove_requested = pyqtSignal(str)
    hovered = pyqtSignal(float)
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
        self._click_timer.setInterval(QApplication.doubleClickInterval())
        self._click_timer.timeout.connect(self._toggle_done)
        self._done_callback = None
        self._done_dismiss = None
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
        else:
            self.title_label = WrappedLabel(task["title"])
            self.title_label.setWordWrap(True)
            self.title_label.setMinimumHeight(26)


        title_font = self.title_label.font()
        title_font.setPixelSize(int(config.get("task_font", 15)))
        self.title_label.setFont(title_font)
        self.title_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_label.setToolTip("单击切换完成状态，双击编辑")
        self.title_label.mousePressEvent = self._label_clicked  # type: ignore[method-assign]
        self.title_label.mouseDoubleClickEvent = self._label_double_clicked  # type: ignore[method-assign]
        layout.addWidget(self.title_label, 1)

        self.edit_field = QTextEdit()
        self.edit_field.setObjectName("editField")
        self.edit_field.setPlainText(task["title"])
        self.edit_field.setMinimumHeight(72)
        self.edit_field.setMaximumHeight(150)
        self.edit_field.installEventFilter(self)
        self.edit_field.setToolTip("多行任务可完整编辑。Ctrl+Enter 保存，Esc 放弃本次修改。")
        self.edit_field.hide()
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

    def enterEvent(self, event):
        self.hovered.emit(event.position().x() / max(1, self.width()))
        super().enterEvent(event)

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
        self.edit_field.setPlainText(self.title_label.text())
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
        new_text = self.edit_field.toPlainText().strip()
        self.edit_field.hide()
        self.title_label.show()
        if new_text and new_text != self.title_label.text():
            self.title_label.setText(new_text)
            self.edit_field.setPlainText(new_text)

            self.edit_field.setToolTip(new_text)
            self._apply_style()
            self.changed.emit()

    def eventFilter(self, watched, event) -> bool:
        if watched is self.edit_field:
            if event.type() == QEvent.Type.KeyPress:
                if event.key() == Qt.Key.Key_Escape:
                    self._editing = False
                    self.edit_field.setPlainText(self.title_label.text())
                    self.edit_field.hide()
                    self.title_label.show()
                    return True
                if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    self._commit_edit()
                    return True
            if event.type() == QEvent.Type.FocusOut:
                QTimer.singleShot(0, self._commit_after_focus_change)
        return super().eventFilter(watched, event)

    def _commit_after_focus_change(self) -> None:
        if self._editing and QApplication.focusWidget() is not self.edit_field:
            self._commit_edit()

    def keyPressEvent(self, event) -> None:
        if self._editing and event.key() == Qt.Key.Key_Escape:
            self._click_timer.stop()
            self._editing = False
            if self._cosmos_mode and self.planet:
                self.planet.set_active(False)
            self.edit_field.setText(self.title_label.text())
            self.edit_field.hide()
            self.title_label.show()
            return
        super().keyPressEvent(event)

    def _apply_style(self) -> None:
        done = self._is_done()
        if self._cosmos_mode:
            self.title_label.setStyleSheet(
                f"background: transparent; border: none; padding: 0; font-size: {int(self._config.get('task_font',15))}px;")
            self.title_label.set_task_state(done, self._palette)
        else:
            font = self.title_label.font()
            font.setStrikeOut(done)
            self.title_label.setFont(font)
            self.title_label.setStyleSheet(theme.task_label_qss(self._palette, done, self._config.get("task_font", 15)))
        self.title_label.setStyleSheet(self.title_label.styleSheet() + theme.task_type_style(self._config))
        self.edit_field.setStyleSheet(theme.task_type_style(self._config))

    def _on_checkbox_toggle(self) -> None:
        self._handle_toggle(self._is_done(), completed=self._done_callback, dismissed=self._done_dismiss)

    def _on_toggle(self, checked: bool) -> None:
        self._handle_toggle(checked, completed=self._done_callback, dismissed=self._done_dismiss)

    def _handle_toggle(self, done: bool, *, completed=None, dismissed=None) -> None:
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
                    theme_name=self._config.get("theme", "forest"),
                )
        self._was_done = done
        self._apply_style()
        if newly_done:
            if completed:
                completed(self)
            else:
                self.completed.emit()
        elif newly_undone:
            if dismissed:
                dismissed(self)
            else:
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
        self._manual_hidden = False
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
        self._active_add_field: QTextEdit | None = None
        self._active_add_group_id: str = ""
        self._status_timer = QTimer(self)
        self._status_timer.setSingleShot(True)
        self._status_timer.timeout.connect(self._clear_status)
        self._resize_write_timer = QTimer(self)
        self._resize_write_timer.setSingleShot(True)
        self._resize_write_timer.timeout.connect(self._save_window_size)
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
        self._hide_timer.timeout.connect(self._auto_collapse)

        self._setup_window()
        self.forest = None
        self.fantasy = None
        self._build_ui()
        self._setup_tray()
        self._reload_tasks_ui()
        self.apply_settings()
        self._show_hint()
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self.galaxy_bg.set_animated(bool(self.config.get("scene_motion", True)))
            self._stack_galaxy_background()
        QTimer.singleShot(200, self._apply_blur)

    def _is_cosmos_ui(self) -> bool:
        return theme.is_cosmos_theme(self.config.get("theme"))

    def _setup_window(self) -> None:
        flags = Qt.WindowType.FramelessWindowHint | Qt.WindowType.Tool
        if self.config.get("always_on_top", True):
            flags |= Qt.WindowType.WindowStaysOnTopHint
        self.setWindowFlags(flags)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, self.config.get("theme") in theme.SCENE_THEMES)
        self.setMouseTracking(True)
        self.setMinimumSize(400, 520)

    def _build_ui(self) -> None:
        cosmos = self._is_cosmos_ui()
        self._ui_cosmos = cosmos

        self.galaxy_bg = GalaxyBackgroundWidget(self, GalaxyConfig(particle_density=3.5)) if cosmos else None
        self.ink_fog_overlay = None

        root = QVBoxLayout(self)
        shaped = self.config.get("theme") in theme.SCENE_THEMES
        if shaped and self.config.get("waves", True):
            root.setContentsMargins(26, 10, 26, 24)
        else:
            root.setContentsMargins(6, 6, 6, 6)
        root.setSpacing(0)

        self.panel = QFrame()
        self.panel.setObjectName("panel")
        if shaped:
            self.panel.setStyleSheet("background: transparent; border: none;")

        panel_layout = QVBoxLayout(self.panel)
        self._update_panel_margins()
        panel_layout.setSpacing(6)

        title_bar = QHBoxLayout()
        title_bar.setSpacing(6 if cosmos else 4)
        labels = {"cosmos": "银河渡口", "forest": "星苔林地", "light": "晴日手记", "dark": "夜间手记"}
        labels.update({name: values[0] for name, values in SCENES.items()})
        title = QLabel(labels.get(self.config["theme"], "任务"))
        title.setStyleSheet(f"color: {self._palette['text']}; background: transparent; "
                           "font: 22px 'SimSun'; border: none;")
        title_bar.addWidget(title)
        self.sky_ribbon = SkyRibbon(self.config["theme"], self._palette,
                                    self.config.get("scene_motion", True), self.panel)
        title_bar.addWidget(self.sky_ribbon, 1)
        self.stars_label = None
        theme_btn = QPushButton(dict(forest="森林", cosmos="星河", light="浅色", dark="深色").get(self.config["theme"], "主题"))
        theme_menu = QMenu(theme_btn)
        for caption, value in SettingsDialog.THEME_OPTIONS:
            action = theme_menu.addAction(caption)
            action.setCheckable(True)
            action.setChecked(value == self.config["theme"])
            action.triggered.connect(lambda checked=False, name=value: self._choose_theme(name))
        theme_btn.setMenu(theme_menu)
        title_bar.addWidget(theme_btn)
        settings_btn = QPushButton("外观")
        settings_btn.setToolTip("外观与设置")
        settings_btn.clicked.connect(self._open_settings)
        title_bar.addWidget(settings_btn)
        panel_layout.addLayout(title_bar)

        self.motto_banner = MottoBanner()
        self.motto_banner.changed.connect(self._on_motto_changed)
        self.motto_banner.letter_requested.connect(self._show_motto_letter)
        panel_layout.addWidget(self.motto_banner)
        self.forest = Forest(self, self.config) if self.config.get("theme") == "forest" else None
        if self.forest:
            self.forest.setObjectName("forestScene")
            self.forest.setGeometry(self.rect())
            self.forest.lower()
        self.fantasy = FantasyScene(self, self.config) if self.config["theme"] in SCENES else None
        if self.fantasy:
            self.fantasy.setGeometry(self.rect())
            self.fantasy.lower()
        self.motto_letter = MottoLetterPopup(self)

        self.progress_label = QLabel()
        self.progress_label.setObjectName("progressLabel")
        self.orbit_progress = None
        self.progress_bar = None
        panel_layout.addWidget(self.progress_label)

        self.status_label = QLabel("")
        self.status_label.setObjectName("statusLabel")
        self.status_label.setWordWrap(True)
        panel_layout.addWidget(self.status_label)
        self.status_label.hide()

        self.scroll = QScrollArea()
        self.scroll.setObjectName("taskScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setSizePolicy(QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Expanding)
        self.scroll.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground, self.config.get("theme") == "forest")
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.scroll.viewport().setObjectName("taskViewport")
        self.scroll.viewport().setAutoFillBackground(not cosmos and self.config.get("theme") != "forest")
        if shaped:
            self.scroll.setStyleSheet("background: transparent; border: none;")
            self.scroll.viewport().setStyleSheet("background: transparent; border: none;")
            self.scroll.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.scroll.viewport().setAutoFillBackground(False)
        self.task_container = QWidget()
        self.task_container.setObjectName("taskContainer")
        if shaped:
            self.task_container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
            self.task_container.setStyleSheet("background: transparent;")
        self.task_layout = QVBoxLayout(self.task_container)
        self.task_layout.setContentsMargins(0, 0, 4, 0)
        self.task_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.task_layout.setSpacing(4)
        self.scroll.setWidget(self.task_container)
        panel_layout.addWidget(self.scroll, 1)
        if self.forest:
            self.forest.lower()

        composer = QFrame()
        composer.setObjectName("composer")
        input_row = QHBoxLayout(composer)
        input_row.setContentsMargins(8, 2, 5, 2)
        input_row.setSpacing(8)
        self.input_edit = QTextEdit()
        self.input_edit.setAcceptRichText(False)
        self.input_edit.setTabChangesFocus(True)
        self.input_edit.setObjectName("groupAddField")
        self.input_edit.setStyleSheet(theme.group_header_controls_qss(theme.get_palette(self.config["theme"]))["add_field"])
        self.input_edit.setFixedHeight(38)
        self.input_edit.setPlaceholderText("随手记一件事…  Ctrl+Enter 添加")
        self.input_edit.installEventFilter(self)
        self.input_edit.document().documentLayout().documentSizeChanged.connect(
            lambda size: self.input_edit.setFixedHeight(max(38, min(116, int(size.height())+10))))
        if cosmos:
            self.input_edit.textChanged.connect(lambda: self._on_input_changed(self.input_edit.toPlainText()))
        input_row.addWidget(self.input_edit, 1)

        self.quick_btn = QPushButton("添加")
        self.quick_btn.setObjectName("primaryBtn")
        self.quick_btn.clicked.connect(self._quick_add)
        input_row.addWidget(self.quick_btn)
        action_row = input_row
        self.more_btn = QPushButton("•••")
        self.more_btn.setAccessibleName("更多操作")
        self.more_btn.setToolTip("新建任务组、归档和窗口操作")
        self.more_btn.setObjectName("iconBtn")
        self.more_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.more_menu = QMenu(self.more_btn)
        self.create_group_btn = self.more_menu.addAction("新建任务组…")
        self.create_group_btn.triggered.connect(self._create_task_group)
        self.send_btn = self.more_menu.addAction("AI 拆分输入的计划")
        self.send_btn.triggered.connect(self._on_submit)
        self.archive_btn = self.more_menu.addAction("打开归档")
        self.archive_btn.triggered.connect(self._open_archive)
        self.regroup_action = self.more_menu.addAction("用 AI 整理任务组")
        self.regroup_action.triggered.connect(self._on_regroup_clicked)
        self.clear_done_action = self.more_menu.addAction("归档已完成任务")
        self.clear_done_action.triggered.connect(self._clear_done)
        self.clear_all_action = self.more_menu.addAction("归档全部任务")
        self.clear_all_action.triggered.connect(self._clear_all)
        self.more_menu.addSeparator()
        self.expand_area_btn = self.more_menu.addAction("展开任务区")
        self.expand_area_btn.triggered.connect(self._toggle_workspace_size)
        self.more_menu.addAction("切换自动隐藏").triggered.connect(self._toggle_auto_hide)
        self.more_menu.addAction("隐藏到边缘").triggered.connect(self._hide_window)
        self.more_btn.setMenu(self.more_menu)
        action_row.addWidget(self.more_btn)
        self.resize_handle = ResizeHandle(self)
        self._grip_footer = action_row
        self._grip_header = title_bar
        self._position_resize_handle()
        panel_layout.addWidget(composer)

        self.regroup_btn = self.regroup_action
        self._update_archive_btn()

        root.addWidget(self.panel)

        if cosmos:
            self.star_ring = StarRingOverlay(self.panel)
            self.star_ring.setGeometry(self.panel.rect())
        else:
            self.star_ring = None

        if cosmos:
            self._stack_galaxy_background()

        self._apply_stylesheet()
        if self.forest:
            self.forest.lower()
            self.scroll.raise_()
        self._apply_compact_mode(self.config.get("compact_mode", False))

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
        if self.fantasy:
            self.fantasy.hide()
            self.fantasy.deleteLater()
            self.fantasy = None
        if self.forest:
            self.forest.hide()
            self.forest.deleteLater()
            self.forest = None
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
                    widget.hide()
                    widget.deleteLater()
            QWidget().setLayout(layout)
        self.setStyleSheet("")
        self.panel = None
        self.orbit_progress = None
        self.progress_bar = None
        self.stars_label = None
        self.archive_btn = None
        self.more_menu = None
        self.more_btn = None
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
        w = int(self.config.get("window_width", 460))
        h = int(self.config.get("window_height", 740))
        self.resize(min(w, self._screen_rect().width()), min(h, self._screen_rect().height()))
        self._update_panel_margins()
        self._apply_window_mask()
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self._stack_galaxy_background()
        self._apply_compact_mode(self.config.get("compact_mode", False))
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
        hide_action.triggered.connect(self._hide_window)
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
        self.peek_strip.setToolTip("移入展开任务窗口，也可以按 Ctrl+Alt+T")
        self._update_tray_tooltip()

    def _update_tray_tooltip(self) -> None:
        edge = self._edge_label()
        state = "已展开" if self._expanded else f"已隐藏 — 移到屏幕{edge}边缘或按 Ctrl+Alt+T 唤起"
        self.tray.setToolTip(f"Desktop TODO ({state})")

    def toggle_visibility(self) -> None:
        if self._expanded:
            self._hide_window()
        else:
            self.expand()

    def _update_panel_margins(self):
        if getattr(self, "panel", None) and self.panel.layout():
            inset = max(10, min(54, (self.width()-370)//9))
            top = 10 if self.config.get("dock_edge") == "top" else max(24,min(72,self.height()//10))
            self.panel.layout().setContentsMargins(inset, top, inset, max(30,self.height()//15))

    def resizeEvent(self, event) -> None:
        self._update_panel_margins()
        if self.galaxy_bg:
            self.galaxy_bg.setGeometry(self.rect())
            self._stack_galaxy_background()
        if self.star_ring and self.panel:
            self.star_ring.setGeometry(self.panel.rect())
        if self.fantasy:
            self.fantasy.setGeometry(self.rect())
            self.fantasy.lower()
        if self.forest:
            self.forest.setGeometry(self.rect())
            self.forest.lower()
        self._apply_window_mask()
        super().resizeEvent(event)

    def _apply_window_mask(self) -> None:
        current_theme = self.config.get("theme")
        if current_theme in theme.SCENE_THEMES:
            shaped = bool(self.config.get("waves", True))
            if current_theme == "forest" and shaped:
                self.setMask(woodland_edges(self.width(), self.height(), self.config.get("dock_edge","right"))[1])
                return
            if current_theme in SCENES:
                path = silhouette(self.width(),self.height(),current_theme,shaped,self.config.get("dock_edge"))
            elif current_theme == "forest":
                path = forest_outline(self.width(), self.height(), shaped, self.config.get("dock_edge","right"))
            else:
                path = cosmos_outline(self.width(), self.height(), shaped, self.config.get("dock_edge"))
            self.setMask(QRegion(path.toFillPolygon().toPolygon()))
        else:
            self.clearMask()

    def _on_input_changed(self, text: str) -> None:
        if self.galaxy_bg:
            glow = min(1.0, len(text.strip()) / 20.0) * 0.35
            if self.input_edit.hasFocus():
                glow = max(glow, 0.25)
            self.galaxy_bg.set_input_glow(glow)

    def _apply_stylesheet(self) -> None:
        self._palette = theme.get_palette(self.config.get("theme"))
        opacity = self.config.get("opacity", 0.92)
        app = QApplication.instance()
        tooltip_style = theme.tooltip_qss(self._palette)
        if app.styleSheet() != tooltip_style:
            app.setStyleSheet(tooltip_style)
        qss = theme.panel_qss(self._palette, opacity)
        if self.config.get("theme") in theme.SCENE_THEMES:
            qss += "\nQFrame#panel { background: transparent; border: none; }\n"
        qss += f"\nQLabel#taskTitleLabel {{ font-size: {int(self.config.get('task_font', 15))}px; }}\n"
        if isinstance(self.panel, GlassPanel):
            self.panel.set_glass_opacity(opacity)
            if self.ink_fog_overlay:
                self.ink_fog_overlay.set_opacity(opacity)
            self.setStyleSheet(qss)
            self.scroll.viewport().setStyleSheet("background: transparent; border: none;")
            if self.config.get("theme") == "forest":
                self.scroll.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                self.scroll.viewport().setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                self.scroll.viewport().setAutoFillBackground(False)
                self.task_container.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                self.scroll.setStyleSheet("QScrollArea#taskScroll { background: transparent; border: none; }")
                self.scroll.viewport().setStyleSheet("background: transparent; border: none;")
            else:
                self.scroll.setStyleSheet(
                    f"QScrollArea#taskScroll {{ background: {self._palette['task_area_bg']}; "
                    f"border: 1px solid {self._palette['card_border']}; border-radius: 14px; }}"
                )
        else:
            self.setStyleSheet("")
            if self.config.get("theme") in theme.SCENE_THEMES:
                self.panel.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
                self.panel.setStyleSheet(qss)
                self.scroll.setStyleSheet("QScrollArea#taskScroll { background: transparent; border: none; }")
                self.scroll.viewport().setStyleSheet("background: transparent; border: none;")
            else:
                self.panel.setStyleSheet(qss)
                self.scroll.viewport().setStyleSheet(
                    f"background: {self._palette['task_area_bg']}; border: none;"
                )
        if self.config.get("theme") in theme.SCENE_THEMES:
            alpha = round(255 * self.config.get("forest_task_shade", 28) / 100)
            self.scroll.viewport().setStyleSheet(f"background-color: rgba(10, 30, 32, {alpha}); border: none;")
        input_style = theme.group_header_controls_qss(self._palette)["add_field"]
        self.input_edit.setStyleSheet(input_style + "QTextEdit#groupAddField {" + theme.task_type_style(self.config) + "}")
        self.input_edit.setStyleSheet("QTextEdit#groupAddField {background: transparent; border: none; padding: 3px; color: "
                                      + self._palette["text"] + "; " + theme.task_type_style(self.config) + "}")
        composer = self.panel.findChild(QFrame, "composer")
        composer.setStyleSheet("QFrame#composer {background: "+ self._palette["field_bg"] +
                               "; border: 1px solid "+self._palette["card_border"]+"; border-radius: 20px;}")
        self._refresh_task_rows_theme()
        self._apply_motto()
        if self.fantasy:
            self.fantasy.setGeometry(self.rect())
            self.fantasy.show()
            self.fantasy.lower()
        if self.forest:
            self.forest.setGeometry(self.rect())
            self.forest.set_animated(bool(self.config.get("scene_motion", True)))
            self.forest.show()
            self.forest.lower()
        self._apply_compact_mode(self.config.get("compact_mode", False))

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
        if watched is getattr(self, "input_edit", None) and event.type() == QEvent.Type.KeyPress:
            if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                self._quick_add()
                return True
        if self.galaxy_bg and event.type() == QEvent.Type.MouseMove:
            if isinstance(event, QMouseEvent):
                self._forward_galaxy_mouse(event)
        if watched is self._active_add_field:
            if event.type() == QEvent.Type.KeyPress:
                if event.key() == Qt.Key.Key_Escape:
                    self._cancel_add_field()
                    return True
                if event.key() in (Qt.Key.Key_Return, Qt.Key.Key_Enter) and event.modifiers() & Qt.KeyboardModifier.ControlModifier:
                    self._on_add_field_return()
                    return True
            if event.type() == QEvent.Type.FocusOut and self._active_add_field is not None:
                QTimer.singleShot(0, self._commit_add_if_focus_left)
        return super().eventFilter(watched, event)

    def _commit_add_if_focus_left(self) -> None:
        field = self._active_add_field
        if field is not None and QApplication.focusWidget() is not field:
            self._on_add_field_return()

    def _apply_blur(self) -> None:
        hwnd = int(self.winId())
        if theme.is_cosmos(self._palette) or self.config.get("theme") == "forest":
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
        self.motto_banner.setVisible(bool(self.config.get("motto_enabled", False)) and not self.config.get("compact_mode", False))
        self.motto_banner.configure(
            short=self.config.get("motto_text", ""),
            full=self.config.get("motto_full", ""),
            icon=self.config.get("motto_icon", "✨"),
            enabled=self.config.get("motto_enabled", True),
        )

    def apply_settings(self) -> None:
        self.config = load_config()
        w = int(self.config.get("window_width", 460))
        h = int(self.config.get("window_height", 740))
        self.resize(min(w, self._screen_rect().width()), min(h, self._screen_rect().height()))
        self._apply_window_mask()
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

    def _show_peek_strip(self, force: bool = False) -> None:
        if not force and not self.config.get("auto_hide", True):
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
        screen = self.screen() or QApplication.primaryScreen()
        return screen.availableGeometry() if screen else QRect(0, 0, 1920, 1080)

    def _expanded_geometry(self) -> QRect:
        screen = self._screen_rect()
        edge = self.config.get("dock_edge", "right")
        w, h = self.width(), self.height()
        margin = 0

        if edge == "right":
            return QRect(screen.right() - w + 1, screen.center().y() - h // 2, w, h)
        if edge == "left":
            return QRect(screen.left(), screen.center().y() - h // 2, w, h)
        if edge == "top":
            return QRect(screen.center().x() - w // 2, screen.top(), w, h)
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
        return QRect(full.x(), full.bottom() - peek + 1, full.width(), full.height())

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
            self._show_peek_strip(force=self._manual_hidden)
            self._update_tray_tooltip()

    def expand(self, immediate: bool = False) -> None:
        self._scene_motion(True)
        self._expanded = True
        self._manual_hidden = False
        self._hide_timer.stop()
        self._hide_peek_strip()
        self._animate_to(self._expanded_geometry(), immediate=immediate)
        self.show()
        self.raise_()
        self.activateWindow()
        self._update_tray_tooltip()

    def _auto_collapse(self):
        if (self.config.get("auto_hide", True) and self.resize_handle.origin is None and not self._is_typing()
                and not QApplication.activeModalWidget() and not QApplication.activePopupWidget()):
            self.collapse()

    def _scene_motion(self, visible):
        for scene in (self.forest, self.galaxy_bg, self.orbit_progress, self.motto_banner, self.sky_ribbon, self.fantasy):
            if scene:
                scene.set_animated(visible and self.config.get("scene_motion", True))

    def collapse(self) -> None:
        self._scene_motion(False)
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
        if self.config.get("auto_hide", True) and not self._is_typing() and self.resize_handle.origin is None:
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

    def _hide_window(self) -> None:
        self._manual_hidden = True
        self.collapse()

    def _clear_status(self) -> None:
        self.status_label.clear()
        self.status_label.hide()
        if self.panel and self.layout():
            self.layout().activate()

    def _set_status(self, message: str, timeout_ms: int = 5000) -> None:
        self._status_timer.stop()
        self.status_label.setText(message)
        self.status_label.setVisible(not bool(self.config.get("compact_mode", False)))
        self._status_timer.start(timeout_ms)

    def _apply_compact_mode(self, enabled: bool) -> None:
        if not hasattr(self, "motto_banner"):
            return
        self.motto_banner.set_animated(bool(self.config.get("scene_motion", True)))
        self.motto_banner.setVisible(bool(self.config.get("motto_enabled", False)) and not enabled)
        self.stars_label.setVisible(not enabled) if self.stars_label else None
        self.status_label.setVisible(not enabled and bool(self.status_label.text()))
        self.more_btn.setVisible(True)
        if self.panel and self.layout():
            self.layout().activate()

    def _toggle_workspace_size(self):
        previous = getattr(self, "_workspace_restore_size", None)
        if previous is None:
            self._workspace_restore_size = self.size()
            self.resize(self._screen_rect().size())
            self.expand_area_btn.setText("还原")
        else:
            self.resize(previous)
            self._workspace_restore_size = None
            self.expand_area_btn.setText("展开")
        self.setGeometry(self._expanded_geometry())

    def _position_resize_handle(self):
        edge = self.config.get("dock_edge", "right")
        self._grip_header.removeWidget(self.resize_handle)
        self._grip_footer.removeWidget(self.resize_handle)
        layout = self._grip_header if edge == "bottom" else self._grip_footer
        layout.insertWidget(0 if edge == "right" else layout.count(), self.resize_handle)
        self.resize_handle.configure(edge)

    def _save_window_size(self) -> None:
        self._workspace_restore_size = None
        self.expand_area_btn.setText("展开")
        self.config["window_width"] = self.width()
        self.config["window_height"] = self.height()
        self.config["size_chosen"] = True
        self._save_config()

    def _toggle_auto_hide(self) -> None:
        self.config["auto_hide"] = not self.config.get("auto_hide", True)
        self._save_config()
        if self.config["auto_hide"]:
            self._set_status("已开启贴边自动隐藏")
        else:
            self._set_status("已固定显示，窗口不会自动隐藏")
            self.expand()
        self._update_tray_tooltip()

    def _choose_theme(self, name):
        if name != self.config["theme"]:
            self._on_settings_saved(dict(self.config, theme=name))
            self._save_config()

    def _open_settings(self) -> None:
        dlg = SettingsDialog(self)
        dlg.settings_saved.connect(self._on_settings_saved)
        dlg.exec()

    def _on_settings_saved(self, config: dict[str, Any]) -> None:
        self._workspace_restore_size = None
        self.expand_area_btn.setText("展开")
        previous_theme = self.config.get("theme")
        draft = self.input_edit.toPlainText()
        self.config = config
        self._palette = theme.get_palette(config["theme"])
        self._setup_window()
        if previous_theme == config.get("theme"):
            self._position_resize_handle()
            self._update_panel_margins()
        if previous_theme != config.get("theme"):
            self._rebuild_ui_for_theme()
            self.input_edit.setPlainText(draft)
        else:
            self.resize(min(config["window_width"], self._screen_rect().width()),
                        min(config["window_height"], self._screen_rect().height()))
            for scene in (self.forest, self.galaxy_bg, self.orbit_progress, self.motto_banner, self.sky_ribbon, self.fantasy):
                if scene and hasattr(scene, "config"):
                    scene.config = self.config
            self._apply_window_mask()
            self._apply_stylesheet()
            self._apply_motto()
            self._apply_compact_mode(bool(config.get("compact_mode", False)))
            self._reload_tasks_ui()
            self._scene_motion(True)
            QTimer.singleShot(100, self._apply_blur)
        self.expand(immediate=True)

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
        self._cancel_add_field(commit=True)
        if self._is_cosmos_ui():
            self._remove_galaxy_mouse_tracking()

        scroll_val = self.scroll.verticalScrollBar().value()

        while self.task_layout.count():
            item = self.task_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        if not self.tasks and not self.groups:
            empty = QLabel("这里还很安静。先建一个任务组，写下第一件小事吧。" if self.config.get("theme") == "forest" else "还没有任务。新建一个任务组，或让 AI 帮你拆分计划。")
            empty.setObjectName("emptyLabel")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.task_layout.addWidget(empty)
            self._update_progress()
            if not self.groups:
                if self._is_cosmos_ui():
                    self._install_galaxy_mouse_tracking()
                return

        self._prune_empty_groups()
        self._sort_groups_in_memory()

        for group in self.groups:
            group_id = group["id"]
            group_tasks = [t for t in self.tasks if t.get("group_id") == group_id]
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
                row._done_callback = lambda r=row: self._on_task_toggled(r)
                row._done_dismiss = lambda r=row: self._on_task_undone(r)
                row.hovered.connect(self.sky_ribbon.respond)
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
        # 空任务组是合法状态，保留它们以便用户稍后继续添加任务。
        valid_ids = {str(g.get("id", "")) for g in self.groups}
        self.tasks = [t for t in self.tasks if str(t.get("group_id", "")) in valid_ids]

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
        title = dialog.group_title.strip()
        self.groups.append({"id": group_id, "title": title})
        task_text = dialog.first_task.strip()
        if task_text:
            self.tasks.append({"id": str(uuid.uuid4()), "title": task_text,
                               "done": False, "group_id": group_id})
        save_task_data(self.tasks, self.groups)
        self._reload_tasks_ui()
        self.scroll.verticalScrollBar().setValue(self.scroll.verticalScrollBar().maximum())
        self._set_status("\u4efb\u52a1\u7ec4\u5df2\u521b\u5efa\uff0c\u53ef\u4ee5\u7ee7\u7eed\u6dfb\u52a0\u4efb\u52a1\u3002", 3500)
        header_index = self._group_header_index(group_id)
        if header_index >= 0:
            header = self.task_layout.itemAt(header_index).widget()
            self.scroll.ensureWidgetVisible(header)
            self._task_flourish(header)
        if not task_text:
            self._on_group_add_requested(group_id)

    # ------------------------------------------------------------------
    # 分组内手动添加任务
    # ------------------------------------------------------------------
    def _on_group_add_requested(self, group_id: str) -> None:
        # 如果已有活跃的添加输入框，先清理
        self._cancel_add_field(commit=True)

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
        field = QTextEdit()
        field.setObjectName("groupAddField")
        field.setPlaceholderText("写下任务，按 Ctrl+Enter 保存。Esc 放弃。可输入多行内容")
        field.setMinimumHeight(68)
        field.setMaximumHeight(150)
        field.setStyleSheet(styles["add_field"] + "QTextEdit#groupAddField {" + theme.task_type_style(self.config) + "}")
        field.installEventFilter(self)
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

    def _cancel_add_field(self, *, commit: bool = False) -> None:
        """移除输入框，可在界面刷新或切换分组时先保存已有文字。"""
        field = self._active_add_field
        if field is None:
            return
        if commit and field.toPlainText().strip():
            self._on_add_field_return()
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
        text = field.toPlainText().strip()
        if not text:
            self._cancel_add_field()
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
        row._done_callback = lambda r=row: self._on_task_toggled(r)
        row._done_dismiss = lambda r=row: self._on_task_undone(r)
        row.hovered.connect(self.sky_ribbon.respond)
        row.changed.connect(self._persist_tasks)
        row.completed.connect(lambda r=row: self._schedule_slide_to_bottom(r))
        row.uncompleted.connect(lambda r=row: self._reorder_row_instant(r))
        row.remove_requested.connect(self._remove_task)

        if field_idx >= 0:
            self.task_layout.insertWidget(field_idx, row)
        else:
            self.task_layout.addWidget(row)

        # 保存后关闭编辑框，避免鼠标离开时误取消正在输入的任务。
        self._active_add_field = None
        self._active_add_group_id = ""
        self.task_layout.removeWidget(field)
        field.deleteLater()
        save_task_data(self.tasks, self.groups)
        self._update_all_group_headers()
        self._update_progress()
        self.task_layout.activate()
        self._task_flourish(row)
        QTimer.singleShot(50, self._follow_add_field)

    def _task_flourish(self, widget, completed=False):
        setting = "celebration_enabled" if completed else "scene_motion"
        if not widget or not widget.isVisible() or not self._expanded or not self.config.get(setting, True):
            return
        viewport = self.scroll.viewport()
        point = widget.mapTo(viewport, QPoint(22, widget.height() // 2))
        if viewport.rect().contains(point):
            TaskFlourish(viewport, point, self._palette["accent"], completed)

    def _on_task_toggled(self, row: TaskRow) -> None:
        self._task_flourish(row, completed=True)
        self._set_task_done(row, True)
        self._schedule_slide_to_bottom(row)

    def _on_task_undone(self, row: TaskRow) -> None:
        self._set_task_done(row, False)
        self._reorder_row_instant(row)

    def _set_task_done(self, row: TaskRow, done: bool) -> None:
        for task in self.tasks:
            if task.get("id") == row.task_id:
                task["done"] = done
                task["title"] = row.title
                break
        save_task_data(self.tasks, self.groups)
        self._update_all_group_headers()
        self._update_progress()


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
        self.progress_label.setText(f"今日任务　{done} / {total} 已完成")
        if self.forest:
            self.forest.progress(done, total, any(self._group_fully_done(group["id"]) for group in self.groups))
            if self.stars_label:
                self.stars_label.setText("溪谷的灯亮了" if self.forest.lit else
                                         "萤火来啦" if done else "从一件小事开始")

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
        if not rows and not self.groups:
            self.tasks = []
        else:
            row_map = {task["id"]: task for task in rows}
            self.tasks = [row_map.get(task.get("id"), task) for task in self.tasks]
            present = {task["id"] for task in self.tasks}
            self.tasks.extend(task for task in rows if task["id"] not in present)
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
        self._save_config()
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

    def _restore_into_active(self, task: dict[str, Any], group_map: dict[str, str] | None = None) -> None:
        group_map = group_map if group_map is not None else {}
        original_id = str(task.get("group_id", ""))
        group_id = group_map.get(original_id, "")
        if not group_id:
            if original_id and any(g["id"] == original_id for g in self.groups):
                group_id = original_id
            else:
                group_id = original_id or str(uuid.uuid4())
                title = str(task.get("group_title", "") or "已恢复任务")
                self.groups.append({"id": group_id, "title": title})
            group_map[original_id] = group_id
        if any(t.get("id") == task.get("id") for t in self.tasks):
            return
        self.tasks.append({"id": task["id"], "title": task["title"],
                           "done": bool(task.get("done", False)), "group_id": group_id})

    def _restore_archived(self, task_id: str) -> None:
        task = next((t for t in self.archived_tasks if t["id"] == task_id), None)
        if task is None:
            return
        self.archived_tasks = [t for t in self.archived_tasks if t["id"] != task_id]
        self._restore_into_active(task)
        self._save_config()
        self._update_archive_btn()
        self._reload_tasks_ui()
        self._refresh_archive_dialog()

    def _restore_all_archived(self) -> None:
        if not self.archived_tasks:
            return
        group_map: dict[str, str] = {}
        for task in list(self.archived_tasks):
            self._restore_into_active(task, group_map)
        self.archived_tasks = []
        self._save_config()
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

    def _quick_add(self):
        title = self.input_edit.toPlainText().strip()
        if not title or not self.input_edit.isEnabled():
            self.input_edit.setFocus()
            return
        group = next((item for item in self.groups if item["title"] == "随手记"), None)
        if not group:
            group = {"id": str(uuid.uuid4()), "title": "随手记"}
            self.groups.insert(0, group)
        self._collapsed_groups.discard(group["id"])
        task = {"id": str(uuid.uuid4()), "title": title, "done": False, "group_id": group["id"]}
        self.tasks.insert(0, task)
        save_task_data(self.tasks, self.groups)
        self.input_edit.clear()
        self._reload_tasks_ui()
        row = next(item for item in self._task_rows() if item.task_id == task["id"])
        self.task_layout.activate()
        self.scroll.ensureVisible(0, max(0, row.y()-42), 0, 40)
        self._task_flourish(row)
        self.input_edit.setFocus()

    def _on_submit(self) -> None:
        text = self.input_edit.toPlainText().strip()
        if not text:
            return
        if self._worker and self._worker.isRunning():
            return
        if self._regroup_worker and self._regroup_worker.isRunning():
            return

        self.send_btn.setEnabled(False)
        self.input_edit.setEnabled(False)
        self._set_status("星环旋转中，正在生成星图…")
        self._pending_group_title = text
        if self.star_ring and self.config.get("scene_motion", True):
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
        galaxy = group_title_from_input(self._pending_group_title)
        self._set_status(f"你的计划被拆解为 {len(titles)} 条任务，已放进「{galaxy}」。", 7000)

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
        self.input_edit.clear()

    def _on_breakdown_err(self, message: str) -> None:
        self._stop_star_ring()
        self.send_btn.setEnabled(True)
        self.input_edit.setEnabled(True)
        self._set_status(message, 10000)

    def _set_regroup_busy(self, busy: bool) -> None:
        self.regroup_btn.setEnabled(not busy)
        self.create_group_btn.setEnabled(not busy)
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
        self._set_status("正在用 AI 整理历史任务分组…")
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
            self._set_status("正在用 AI 智能分组…")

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
        self._set_status(f"已整理为 {group_count} 个任务组")

    def _on_regroup_err(self, message: str) -> None:
        self._regroup_scope = None
        self._set_regroup_busy(False)
        self._set_status(message, 10000)

    def mousePressEvent(self, event: QMouseEvent) -> None:
        if event.button() == Qt.MouseButton.LeftButton:
            pos = event.position().toPoint()
            if self._hit_resize_zone(pos):
                self._resizing = True
                self._resize_start = (event.globalPosition().toPoint(), self.width(), self.height())
            elif pos.y() < 40:
                self._drag_pos = event.globalPosition().toPoint() - self.frameGeometry().topLeft()
        super().mousePressEvent(event)

    def mouseMoveEvent(self, event: QMouseEvent) -> None:
        if self.galaxy_bg:
            self.galaxy_bg.set_mouse_local(event.position())
        pos = event.position().toPoint()
        if self._resizing and self._resize_start:
            delta = event.globalPosition().toPoint() - self._resize_start[0]
            edge = self.config.get("dock_edge", "right")
            if edge in ("left", "right"):
                new_w = max(260, self._resize_start[1] + (delta.x() if edge == "left" else -delta.x()))
                self.resize(new_w, self.height())
            else:
                new_h = max(300, self._resize_start[2] + (delta.y() if edge == "top" else -delta.y()))
                self.resize(self.width(), new_h)
            self.config["window_width"] = self.width()
            self.config["window_height"] = self.height()
            self._resize_write_timer.start(300)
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
        if self._resize_write_timer.isActive():
            self._resize_write_timer.stop()
            self._save_window_size()
        super().mouseReleaseEvent(event)

    def _hit_resize_zone(self, pos) -> bool:
        edge = self.config.get("dock_edge", "right")
        zone = 46 if self.config.get("waves", True) and self.config.get("theme") in theme.SCENE_THEMES else 12
        if edge == "right":
            return pos.x() <= zone and 145 <= pos.y() <= self.height()-65
        if edge == "left":
            return pos.x() >= self.width() - zone and 145 <= pos.y() <= self.height()-65
        if edge == "top":
            return pos.y() >= self.height() - zone
        return pos.y() <= zone

