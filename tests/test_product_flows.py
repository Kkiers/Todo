"""回归测试：手工建组、长任务、主题窗口轮廓、归档恢复与设置。"""

import os
os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")

import unittest
import uuid
from pathlib import Path
from unittest.mock import patch

from PyQt6.QtCore import QPoint, Qt
from PyQt6.QtTest import QTest
from PyQt6.QtWidgets import QApplication, QDialogButtonBox

from app import config
from app.config import DEFAULT_CONFIG
from app.services.task_store import load_task_data, save_task_data
from app.ui import main_window, settings_dialog, theme
from app.ui.forest import cosmos_outline, outline
from app.ui.main_window import EdgeDockWindow, TaskRow
from app.ui.settings_dialog import SettingsDialog


class ProductFlowTests(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.app = QApplication.instance() or QApplication([])

    def setUp(self):
        self.temp = Path.home() / ".codex" / "tmp" / f"todo-test-{uuid.uuid4().hex}"
        self.temp.mkdir(parents=True)
        self.addCleanup(self.temp.rmdir)
        self.addCleanup(lambda: self.config_file.unlink(missing_ok=True))
        self.config_file = self.temp / "config.json"
        self.memory = {
            "tasks": [{"id": "a", "title": "A long task that should wrap and stay visible across the full task card.", "done": False, "group_id": "g"}],
            "groups": [{"id": "g", "title": "Forest plans"}],
            "archive": [],
        }
        self.app_config = {**DEFAULT_CONFIG, "theme": "forest", "scene_motion": False, "auto_hide": False}
        self.patches = [
            patch.object(config, "CONFIG_DIR", self.temp),
            patch.object(config, "CONFIG_FILE", self.config_file),
            patch.object(main_window, "load_config", lambda: dict(self.app_config)),
            patch.object(main_window, "load_task_data", lambda: (self.memory["tasks"], self.memory["groups"])),
            patch.object(main_window, "load_archived_tasks", lambda: self.memory["archive"]),
            patch.object(main_window, "save_config", lambda value: self.app_config.update(value)),
            patch.object(main_window, "save_task_data", lambda tasks, groups: self.memory.update(tasks=tasks, groups=groups)),
            patch.object(main_window, "save_archived_tasks", lambda archived: self.memory.update(archive=archived)),
        ]
        for p in self.patches:
            p.start()
        self.window = EdgeDockWindow()
        self.window.resize(460, 740)
        self.window.show()
        self.app.processEvents()

    def tearDown(self):
        self.window.close()
        for p in reversed(self.patches):
            p.stop()

    def test_wave_is_the_actual_top_level_window_mask(self):
        mask = self.window.mask()
        self.assertFalse(mask.isEmpty())
        self.assertFalse(mask.contains(QPoint(0, self.window.height() // 2)))
        self.assertTrue(mask.contains(QPoint(self.window.width() // 2, self.window.height() // 2)))
        self.assertNotEqual(outline(460, 740, True).toFillPolygon().toPolygon(),
                            outline(460, 740, False).toFillPolygon().toPolygon())

    def test_forest_and_cosmos_have_distinct_window_shapes(self):
        self.assertNotEqual(outline(460, 740, True).toFillPolygon().toPolygon(),
                            cosmos_outline(460, 740, True).toFillPolygon().toPolygon())

    def test_empty_group_can_be_created_and_survives_reload(self):
        class Dialog:
            DialogCode = main_window.TaskGroupDialog.DialogCode
            group_title = "A quiet corner"
            first_task = ""
            def exec(self):
                return self.DialogCode.Accepted
        with patch.object(main_window, "TaskGroupDialog", lambda *a, **k: Dialog()):
            self.window._create_task_group()
        new_group = next(g for g in self.memory["groups"] if g["title"] == "A quiet corner")
        self.assertEqual(len(self.memory["tasks"]), 1)
        self.window._reload_tasks_ui()
        self.assertGreaterEqual(self.window._group_header_index(new_group["id"]), 0)

    def test_multiline_task_is_saved_and_editable(self):
        group_id = "g"
        self.window._on_group_add_requested(group_id)
        editor = self.window._active_add_field
        editor.setPlainText("Gather the notes\nThen prepare the slides")
        self.window._on_add_field_return()
        task = next(t for t in self.memory["tasks"] if t["id"] != "a")
        self.assertEqual(task["title"], "Gather the notes\nThen prepare the slides")
        row = next(r for r in self.window._task_rows() if r.task_id == task["id"])
        self.assertTrue(row.title_label.wordWrap())
        row._begin_edit()
        row.edit_field.setPlainText("Gather the notes\nThen prepare the slides\nCheck the room")
        row._commit_edit()
        self.assertIn("Check the room", next(t for t in self.memory["tasks"] if t["id"] == task["id"])["title"])

    def test_batch_restore_reuses_one_group(self):
        self.window.archived_tasks = [
            {"id": "old-1", "title": "First", "done": False, "group_id": "missing", "group_title": "Old plan"},
            {"id": "old-2", "title": "Second", "done": False, "group_id": "missing", "group_title": "Old plan"},
        ]
        self.window._restore_all_archived()
        self.assertEqual(self.app_config["archived_tasks"], [])
        restored = [t for t in self.app_config["tasks"] if t["id"].startswith("old-")]
        self.assertEqual(len(restored), 2)
        self.assertEqual(restored[0]["group_id"], restored[1]["group_id"])

    def test_checking_task_persists_completion_and_grows_fireflies(self):
        row = self.window._task_rows()[0]
        before = self.window.forest.done
        row._set_done(True)
        self.app.processEvents()
        self.assertTrue(next(t for t in self.memory["tasks"] if t["id"] == row.task_id)["done"])
        self.assertGreater(self.window.forest.done, before)
        self.assertGreater(self.window.forest.flash_until, self.window.forest.phase)
        self.assertTrue(self.window.forest.timer.isActive() is False)  # animation is disabled in this test config

    def test_settings_theme_and_celebration_labels_are_distinct(self):
        with patch.object(main_window, "load_config", lambda: dict(DEFAULT_CONFIG)):
            dialog = SettingsDialog(self.window)
        themes = [dialog.theme_combo.itemText(i) for i in range(dialog.theme_combo.count())]
        celebrations = [dialog.celebration_combo.itemText(i) for i in range(dialog.celebration_combo.count())]
        self.assertIn("月光森林", themes)
        self.assertIn("星河深空", themes)
        self.assertEqual(len(set(celebrations)), len(celebrations))
        dialog.close()

    def test_settings_save_preserves_disabled_celebration_style(self):
        saved = {}
        with (
            patch.object(settings_dialog, "load_config", lambda: dict(self.app_config)),
            patch.object(settings_dialog, "save_config", lambda value: saved.update(value)),
        ):
            dialog = SettingsDialog(self.window)
            dialog.celebration_combo.setCurrentIndex(2)
            dialog.celebration_check.setChecked(False)
            dialog._save()
        self.assertFalse(saved["celebration_enabled"])
        self.assertEqual(saved["celebration_style"], "confetti")

    def test_immersive_theme_keeps_existing_custom_blur_color(self):
        saved = {}
        base = dict(self.app_config, theme="dark", blur_color="#AA223344")
        with (
            patch.object(settings_dialog, "load_config", lambda: dict(base)),
            patch.object(settings_dialog, "save_config", lambda value: saved.update(value)),
        ):
            dialog = SettingsDialog(self.window)
            dialog.theme_combo.setCurrentIndex(0)
            dialog._save()
        self.assertEqual(saved["theme"], "forest")
        self.assertEqual(saved["blur_color"], "#AA223344")

    def test_settings_reject_invalid_custom_blur_and_api_url(self):
        saved = {}
        with (
            patch.object(settings_dialog, "load_config", lambda: dict(self.app_config)),
            patch.object(settings_dialog, "save_config", lambda value: saved.update(value)),
        ):
            dialog = SettingsDialog(self.window)
            dialog.theme_combo.setCurrentIndex(3)
            dialog.blur_combo.setCurrentIndex(len(dialog.BLUR_PRESETS) + 1)
            dialog.blur_custom.setText("#BAD")
            dialog._save()
            self.assertFalse(saved)
            self.assertIn("#RRGGBB", dialog.error_label.text())
            dialog.blur_custom.setText("#AA223344")
            dialog.api_base_edit.setText("deepseek.example.com")
            dialog._save()
            self.assertFalse(saved)
            self.assertIn("http", dialog.error_label.text())
            dialog.close()

    def test_settings_controls_follow_selected_theme(self):
        with patch.object(settings_dialog, "load_config", lambda: dict(self.app_config)):
            dialog = SettingsDialog(self.window)
        self.assertTrue(dialog.waves_check.isEnabled())
        self.assertFalse(dialog.blur_combo.isEnabled())
        dialog.theme_combo.setCurrentIndex(3)
        self.assertFalse(dialog.waves_check.isEnabled())
        self.assertTrue(dialog.blur_combo.isEnabled())
        dialog.motto_check.setChecked(False)
        self.assertFalse(dialog.motto_edit.isEnabled())
        buttons = dialog.findChild(QDialogButtonBox)
        self.assertEqual(buttons.button(QDialogButtonBox.StandardButton.Save).text(), "保存")
        self.assertEqual(buttons.button(QDialogButtonBox.StandardButton.Cancel).text(), "取消")
        dialog.close()

    def test_non_theme_settings_apply_without_rebuilding_main_panel(self):
        panel = self.window.panel
        self.window.input_edit.setPlainText("Keep this draft")
        updated = dict(self.app_config, window_width=520, task_font=19)
        self.window._on_settings_saved(updated)
        self.app.processEvents()
        self.assertIs(self.window.panel, panel)
        self.assertEqual(self.window.width(), 520)
        self.assertEqual(self.window.input_edit.toPlainText(), "Keep this draft")
        self.assertEqual(self.window._task_rows()[0].title_label.font().pixelSize(), 19)

    def test_scene_motion_setting_controls_forest_timer(self):
        self.window.forest.set_animated(True)
        self.assertTrue(self.window.forest.timer.isActive())
        self.window.forest.set_animated(False)
        self.assertFalse(self.window.forest.timer.isActive())

    def test_wave_toggle_updates_the_real_window_mask_without_resize(self):
        before = self.window.mask()
        self.window.config["waves"] = False
        self.window._apply_window_mask()
        rounded = self.window.mask()
        self.assertNotEqual(before, rounded)
        self.assertTrue(rounded.contains(QPoint(0, self.window.height() // 2)))

    def test_theme_switch_rebuilds_the_scene_widget(self):
        updated = dict(self.app_config, theme="dark")
        self.window._on_settings_saved(updated)
        self.app.processEvents()
        self.assertIsNone(self.window.forest)
        self.assertEqual(self.window.config["theme"], "dark")
        self.assertEqual(len(self.window._task_rows()), 1)

    def test_manual_hide_works_when_auto_hide_is_disabled(self):
        self.window.config["auto_hide"] = False
        self.window._hide_window()
        self.assertFalse(self.window._expanded)
        QTest.qWait(260)
        self.assertTrue(self.window.peek_strip.isVisible())

    def test_cancelled_ai_breakdown_keeps_the_plan_text(self):
        self.window.input_edit.setPlainText("Write a long plan")
        self.window._pending_group_title = "Write a long plan"
        self.window._on_breakdown_err("Network unavailable")
        self.assertEqual(self.window.input_edit.toPlainText(), "Write a long plan")
        self.assertTrue(self.window.send_btn.isEnabled())

    def test_config_writes_atomically_and_keeps_user_sized_window(self):
        config.CONFIG_FILE.write_text('{"window_width": 510, "window_height": 690}', encoding="utf-8")
        loaded = config.load_config()
        self.assertEqual((loaded["window_width"], loaded["window_height"]), (510, 690))
        config.save_config(loaded)
        self.assertEqual(config.load_config()["window_width"], 510)
        self.assertEqual(list(self.temp.glob("*.json")), [self.config_file])


if __name__ == "__main__":
    unittest.main()
