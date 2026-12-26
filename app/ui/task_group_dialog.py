"""对话框：不依赖 AI 创建任务组和第一条任务。"""

from __future__ import annotations

from typing import Any

from PyQt6.QtWidgets import (
    QDialog,
    QDialogButtonBox,
    QLabel,
    QLineEdit,
    QTextEdit,
    QVBoxLayout,
)


class TaskGroupDialog(QDialog):
    def __init__(self, palette: dict[str, Any], parent=None):
        super().__init__(parent)
        self.setWindowTitle("新建任务组")
        self.setModal(True)
        self.resize(460, 360)
        self.group_title = ""
        self.first_task = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(22, 20, 22, 18)
        layout.setSpacing(10)

        heading = QLabel("创建任务组")
        heading.setStyleSheet(f"color: {palette['text']}; font-size: 17px; font-weight: 600;")
        layout.addWidget(heading)
        hint = QLabel("不用 AI。可以先创建空组，再随时添加任务。先做一小步也很好。")
        hint.setWordWrap(True)
        hint.setStyleSheet(f"color: {palette['text_muted']}; font-size: 12px;")
        layout.addWidget(hint)

        layout.addWidget(QLabel("任务组名称"))
        self.title_edit = QLineEdit()
        self.title_edit.setPlaceholderText("例如：准备周末旅行")
        self.title_edit.setMaxLength(60)
        layout.addWidget(self.title_edit)
        title_hint = QLabel("用一个短名字，之后更容易找到这组任务。")
        title_hint.setStyleSheet(f"color: {palette['text_muted']}; font-size: 11px;")
        layout.addWidget(title_hint)

        layout.addWidget(QLabel("第一条任务"))
        self.task_edit = QTextEdit()
        self.task_edit.setPlaceholderText("可选。写下第一条任务，长内容会自动换行")
        self.task_edit.setMinimumHeight(120)
        layout.addWidget(self.task_edit, 1)

        self.error_label = QLabel()
        self.error_label.setStyleSheet(f"color: {palette['danger']}; font-size: 11px;")
        self.error_label.hide()
        layout.addWidget(self.error_label)

        buttons = QDialogButtonBox(
            QDialogButtonBox.StandardButton.Cancel | QDialogButtonBox.StandardButton.Save
        )
        buttons.button(QDialogButtonBox.StandardButton.Save).setText("创建任务组")
        buttons.rejected.connect(self.reject)
        buttons.accepted.connect(self._accept_if_valid)
        layout.addWidget(buttons)

        field_bg = palette.get("dialog_field_bg", palette["field_bg"])
        border = palette.get("dialog_field_border", palette["field_border"])
        self.setStyleSheet(f"""
            QDialog {{ background: {palette.get('dialog_bg', palette['panel_bg'].format(alpha=1))}; color: {palette.get('dialog_label', palette['text'])}; }}
            QLineEdit, QTextEdit {{ background: {field_bg}; color: {palette['text']}; border: 1px solid {border}; border-radius: 8px; padding: 8px; selection-background-color: {palette['accent']}; }}
            QLineEdit:focus, QTextEdit:focus {{ border: 1px solid {palette['accent']}; }}
            QDialogButtonBox QPushButton {{ background: {palette['btn_bg']}; color: {palette['text']}; border: 1px solid {palette['border']}; border-radius: 8px; padding: 7px 12px; }}
        """)
        self.title_edit.setFocus()

    def _accept_if_valid(self) -> None:
        title = self.title_edit.text().strip()
        task = self.task_edit.toPlainText().strip()
        if not title:
            self.error_label.setText("请先填写任务组名称。")
            self.error_label.show()
            self.title_edit.setFocus()
            return
        self.error_label.hide()
        self.group_title = title
        self.first_task = task
        self.accept()
