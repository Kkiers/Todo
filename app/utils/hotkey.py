"""Windows 全局快捷键。"""

from __future__ import annotations

import sys
from ctypes import wintypes

if sys.platform == "win32":
    import ctypes

    user32 = ctypes.windll.user32
    MOD_CONTROL = 0x0002
    MOD_ALT = 0x0001
    WM_HOTKEY = 0x0312
    HOTKEY_ID = 0xD700
    HOTKEY_VK = 0x54  # T


class GlobalHotkey:
    """注册 Ctrl+Alt+T 全局快捷键。"""

    def __init__(self, callback):
        self.callback = callback
        self._registered = False

    def register(self) -> bool:
        if sys.platform != "win32":
            return False
        ok = user32.RegisterHotKey(None, HOTKEY_ID, MOD_CONTROL | MOD_ALT, HOTKEY_VK)
        self._registered = bool(ok)
        return self._registered

    def unregister(self) -> None:
        if sys.platform == "win32" and self._registered:
            user32.UnregisterHotKey(None, HOTKEY_ID)
            self._registered = False

    def handle_native_event(self, event_type, message) -> bool:
        if sys.platform != "win32":
            return False
        if event_type != b"windows_generic_MSG":
            return False
        msg = wintypes.MSG.from_address(int(message))
        if msg.message == WM_HOTKEY and msg.wParam == HOTKEY_ID:
            self.callback()
            return True
        return False
