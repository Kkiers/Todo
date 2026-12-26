"""归档任务对话框：查看、恢复或彻底删除已清除的任务。"""

from __future__ import annotations

from typing import Any

from PyQt6.QtCore import Qt, pyqtSignal
from PyQt6.QtWidgets import (
    QDialog,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QVBoxLayout,
    QWidget,
)

from app.ui import theme


class ArchiveDialog(QDialog):
    """展示归档任务；恢复/彻底删除均通过信号交回主窗口处理。"""

    restore_one = pyqtSignal(str)
    restore_all = pyqtSignal()
    delete_one = pyqtSignal(str)
    delete_all = pyqtSignal()

    def __init__(
        self,
        tasks: list[dict[str, Any]],
        palette: dict[str, Any],
        *,
        cosmos_mode: bool = False,
        parent=None,
    ):
        super().__init__(parent)
        self._palette = palette
        self._cosmos_mode = cosmos_mode
        self.setObjectName("archiveDialog")
        self.setWindowTitle("任务归档" if not cosmos_mode else "星尘归档")
        self.setWindowFlags(self.windowFlags() | Qt.WindowType.WindowStaysOnTopHint)
        self.resize(340, 440)

        root = QVBoxLayout(self)
        root.setContentsMargins(16, 16, 16, 16)
        root.setSpacing(12)

        header = QHBoxLayout()
        title = QLabel("🗂 任务归档" if not cosmos_mode else "🗂 星尘归档")
        title.setObjectName("archiveHeader")
        header.addWidget(title)
        header.addStretch()
        self.count_label = QLabel("")
        self.count_label.setObjectName("archiveMeta")
        header.addWidget(self.count_label)
        root.addLayout(header)

        self.scroll = QScrollArea()
        self.scroll.setObjectName("archiveScroll")
        self.scroll.setWidgetResizable(True)
        self.scroll.setHorizontalScrollBarPolicy(Qt.ScrollBarPolicy.ScrollBarAlwaysOff)
        self.scroll.setFrameShape(QFrame.Shape.NoFrame)
        self.content = QWidget()
        self.content.setObjectName("archiveContent")
        self.list_layout = QVBoxLayout(self.content)
        self.list_layout.setContentsMargins(0, 0, 4, 0)
        self.list_layout.setSpacing(8)
        self.list_layout.setAlignment(Qt.AlignmentFlag.AlignTop)
        self.scroll.setWidget(self.content)
        root.addWidget(self.scroll, 1)

        btns = QHBoxLayout()
        btns.setSpacing(8)
        self.restore_all_btn = QPushButton("全部恢复")
        self.restore_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.restore_all_btn.clicked.connect(lambda: self.restore_all.emit())
        self.delete_all_btn = QPushButton("清空归档")
        self.delete_all_btn.setObjectName("archiveDeleteBtn")
        self.delete_all_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        self.delete_all_btn.clicked.connect(lambda: self.delete_all.emit())
        close_btn = QPushButton("关闭")
        close_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        close_btn.clicked.connect(self.accept)
        btns.addWidget(self.restore_all_btn)
        btns.addWidget(self.delete_all_btn)
        btns.addStretch()
        btns.addWidget(close_btn)
        root.addLayout(btns)

        self.setStyleSheet(theme.archive_qss(palette))
        self.set_tasks(tasks)

    def set_tasks(self, tasks: list[dict[str, Any]]) -> None:
        """刷新归档列表内容。"""
        while self.list_layout.count():
            item = self.list_layout.takeAt(0)
            if item.widget():
                item.widget().deleteLater()

        n = len(tasks)
        self.count_label.setText(f"{n} 项" if n else "")
        self.restore_all_btn.setEnabled(n > 0)
        self.delete_all_btn.setEnabled(n > 0)

        if n == 0:
            empty = QLabel(
                "归档为空，被清除的任务会先到这里"
                if not self._cosmos_mode
                else "星尘归档为空，被清除的星球会先回到这里"
            )
            empty.setObjectName("archiveEmpty")
            empty.setWordWrap(True)
            empty.setAlignment(Qt.AlignmentFlag.AlignCenter)
            self.list_layout.addWidget(empty)
            return

        for task in tasks:
            self.list_layout.addWidget(self._build_row(task))

    def _build_row(self, task: dict[str, Any]) -> QWidget:
        row = QWidget()
        row.setObjectName("archiveRow")

        layout = QHBoxLayout(row)
        layout.setContentsMargins(10, 8, 8, 8)
        layout.setSpacing(8)

        text_col = QVBoxLayout()
        text_col.setSpacing(3)
        title = QLabel(str(task.get("title", "")))
        title.setObjectName("archiveTitle")
        title.setWordWrap(True)
        text_col.addWidget(title)

        meta_parts = []
        group_title = str(task.get("group_title", "")).strip()
        if group_title:
            meta_parts.append(group_title)
        archived_at = str(task.get("archived_at", "")).strip()
        if archived_at:
            meta_parts.append(archived_at)
        if bool(task.get("done", False)):
            meta_parts.append("已完成")
        meta = QLabel(" · ".join(meta_parts))
        meta.setObjectName("archiveMeta")
        meta.setWordWrap(True)
        text_col.addWidget(meta)
        layout.addLayout(text_col, 1)

        task_id = str(task.get("id", ""))
        restore_btn = QPushButton("恢复")
        restore_btn.setObjectName("archiveRestoreBtn")
        restore_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        restore_btn.clicked.connect(
            lambda _checked=False, tid=task_id: self.restore_one.emit(tid)
        )
        delete_btn = QPushButton("删除")
        delete_btn.setObjectName("archiveDeleteBtn")
        delete_btn.setCursor(Qt.CursorShape.PointingHandCursor)
        delete_btn.clicked.connect(
            lambda _checked=False, tid=task_id: self.delete_one.emit(tid)
        )
        layout.addWidget(restore_btn)
        layout.addWidget(delete_btn)

        return row
