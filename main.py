"""Desktop TODO 入口。"""

import sys

from PyQt6.QtCore import QAbstractNativeEventFilter, QObject
from PyQt6.QtWidgets import QApplication
from PyQt6.QtGui import QFont

from app.ui.main_window import EdgeDockWindow
from app.utils.hotkey import GlobalHotkey


class HotkeyFilter(QAbstractNativeEventFilter):
    def __init__(self, hotkey: GlobalHotkey):
        super().__init__()
        self._hotkey = hotkey

    def nativeEventFilter(self, event_type, message):
        if self._hotkey.handle_native_event(event_type, message):
            return True, 0
        return False, 0


def main() -> None:
    app = QApplication(sys.argv)
    app.setApplicationName("Desktop TODO")
    app.setFont(QFont("Microsoft YaHei UI", 10))
    app.setQuitOnLastWindowClosed(False)

    window = EdgeDockWindow()
    window.show()

    hotkey = GlobalHotkey(window.toggle_visibility)
    hotkey.register()
    app._hotkey = hotkey  # keep reference
    app._hotkey_filter = HotkeyFilter(hotkey)
    app.installNativeEventFilter(app._hotkey_filter)

    exit_code = app.exec()
    hotkey.unregister()
    sys.exit(exit_code)

if __name__ == "__main__":
    main()
