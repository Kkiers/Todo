"""Windows Acrylic 磨砂背景。"""

from __future__ import annotations

import ctypes
import sys
from ctypes import wintypes


class ACCENT_POLICY(ctypes.Structure):
    _fields_ = [
        ("AccentState", ctypes.c_int),
        ("AccentFlags", ctypes.c_int),
        ("GradientColor", ctypes.c_int),
        ("AnimationId", ctypes.c_int),
    ]


class WINDOWCOMPOSITIONATTRIBDATA(ctypes.Structure):
    _fields_ = [
        ("Attribute", ctypes.c_int),
        ("Data", ctypes.POINTER(ACCENT_POLICY)),
        ("SizeOfData", ctypes.c_size_t),
    ]


ACCENT_ENABLE_ACRYLICBLURBEHIND = 4
WCA_ACCENT_POLICY = 19


def _hex_to_abgr(color_hex: str) -> int:
    color_hex = color_hex.lstrip("#")
    if len(color_hex) == 6:
        r, g, b = int(color_hex[0:2], 16), int(color_hex[2:4], 16), int(color_hex[4:6], 16)
        a = 255
    elif len(color_hex) == 8:
        a = int(color_hex[0:2], 16)
        r, g, b = int(color_hex[2:4], 16), int(color_hex[4:6], 16), int(color_hex[6:8], 16)
    else:
        a, r, g, b = 102, 64, 64, 64
    return (b << 24) | (g << 16) | (r << 8) | a


def apply_acrylic(hwnd: int, color_hex: str = "#66404040") -> bool:
    if sys.platform != "win32":
        return False
    try:
        accent = ACCENT_POLICY()
        accent.AccentState = ACCENT_ENABLE_ACRYLICBLURBEHIND
        accent.AccentFlags = 2
        accent.GradientColor = _hex_to_abgr(color_hex)
        accent.AnimationId = 0

        data = WINDOWCOMPOSITIONATTRIBDATA()
        data.Attribute = WCA_ACCENT_POLICY
        data.Data = ctypes.pointer(accent)
        data.SizeOfData = ctypes.sizeof(accent)

        set_attr = ctypes.windll.user32.SetWindowCompositionAttribute
        set_attr.argtypes = [wintypes.HWND, ctypes.POINTER(WINDOWCOMPOSITIONATTRIBDATA)]
        set_attr.restype = wintypes.BOOL
        return bool(set_attr(hwnd, ctypes.byref(data)))
    except Exception:
        return False
