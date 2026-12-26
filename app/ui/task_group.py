"""任务组标题组件。"""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import QFrame, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from app.ui import theme


from app.ui.task_title_label import WrappedLabel


class TaskGroupHeader(QWidget):
    """AI 分解对应一组，显示组名与完成进度。支持折叠与手动添加任务。"""

    collapse_toggled = pyqtSignal(str)   # group_id
    add_requested = pyqtSignal(str)      # group_id

    def __init__(
        self,
        group_id: str,
        title: str,
        palette: dict[str, Any],
        parent=None,
        *,
        cosmos_mode: bool = False,
    ):
        super().__init__(parent)
        self.group_id = group_id
        self._title = title
        self._palette = palette
        self._cosmos_mode = cosmos_mode
        self._done = 0
        self._total = 0
        self._collapsed = False
        self.setObjectName("taskGroupHeader")

        layout = QVBoxLayout(self)
        layout.setContentsMargins(2, 10, 2, 2)
        layout.setSpacing(4 if cosmos_mode else 6)

        # ---- 标题行：折叠按钮 + 添加按钮 + 标题 + 进度 ----
        row = QHBoxLayout()
        row.setSpacing(6)

        self.toggle_btn = QLabel("▼")
        self.toggle_btn.setObjectName("groupToggleBtn")
        self.toggle_btn.setFixedSize(18, 18)
        self.toggle_btn.setAlignment(Qt.AlignmentFlag.AlignCenter)
        self.toggle_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.toggle_btn.mousePressEvent = self._on_toggle_clicked  # type: ignore[method-assign]
        row.addWidget(self.toggle_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.add_btn = QPushButton("+")
        self.add_btn.setObjectName("groupAddBtn")
        self.add_btn.setFixedSize(22, 22)
        self.add_btn.setToolTip("在此分组添加任务")
        self.add_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.add_btn.clicked.connect(lambda: self.add_requested.emit(self.group_id))
        row.addWidget(self.add_btn, 0, Qt.AlignmentFlag.AlignVCenter)

        self.title_label = WrappedLabel()
        self.title_label.setObjectName("taskGroupTitle")
        self.title_label.setWordWrap(True)
        self.title_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.title_label.mousePressEvent = self._on_toggle_clicked  # type: ignore[method-assign]
        row.addWidget(self.title_label, 1)

        self.progress_label = QLabel("0/0")
        self.progress_label.setObjectName("taskGroupProgress")
        self.progress_label.setAlignment(
            Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter
        )
        self.progress_label.setCursor(Qt.CursorShape.PointingHandCursor)
        self.progress_label.mousePressEvent = self._on_toggle_clicked  # type: ignore[method-assign]
        row.addWidget(self.progress_label, 0)

        layout.addLayout(row)

        # ---- 完成提示（cosmos 专用） ----
        self.complete_label = QLabel()
        self.complete_label.setObjectName("taskGroupComplete")
        self.complete_label.hide()
        if cosmos_mode:
            layout.addWidget(self.complete_label)

        # ---- 分割线 ----
        self.divider = QFrame()
        self.divider.setObjectName("taskGroupDivider")
        self.divider.setFrameShape(QFrame.Shape.HLine)
        self.divider.setFixedHeight(1)
        layout.addWidget(self.divider)

        self.set_title(title)
        self.update_theme(palette)

    # ------------------------------------------------------------------
    # 折叠
    # ------------------------------------------------------------------
    def _on_toggle_clicked(self, event) -> None:
        self.collapse_toggled.emit(self.group_id)

    def set_collapsed(self, collapsed: bool) -> None:
        self._collapsed = collapsed
        self.toggle_btn.setText("▶" if collapsed else "▼")

    @property
    def collapsed(self) -> bool:
        return self._collapsed

    # ------------------------------------------------------------------
    # 主题 & 进度
    # ------------------------------------------------------------------
    def update_theme(self, palette: dict[str, Any]) -> None:
        self._palette = palette
        self.setStyleSheet(theme.task_group_qss(palette))
        styles = theme.group_header_controls_qss(palette)
        self.toggle_btn.setStyleSheet(styles["toggle"])
        self.add_btn.setStyleSheet(styles["add_btn"])
        self._apply_complete_style()

    def set_title(self, title: str) -> None:
        self._title = title
        if self._cosmos_mode:
            self.title_label.setText(f"🌌 {title}星系")
        else:
            self.title_label.setText(title)

    def set_progress(self, done: int, total: int) -> None:
        self._done = done
        self._total = total
        if self._cosmos_mode:
            self.progress_label.setText(f"{done} / {total} 星球已点亮")
            complete = total > 0 and done >= total
            self.complete_label.setVisible(complete)
            if complete:
                self.complete_label.setText("✦ 银河已形成")
        else:
            self.progress_label.setText(f"{done}/{total}")
            self.complete_label.hide()
        self._apply_complete_style()

    def _apply_complete_style(self) -> None:
        if not self._cosmos_mode:
            return
        complete = self._total > 0 and self._done >= self._total
        self.title_label.setProperty("complete", "true" if complete else "false")
        self.title_label.style().unpolish(self.title_label)
        self.title_label.style().polish(self.title_label)
