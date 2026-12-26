"""应用配置读写。"""

from __future__ import annotations

import json
import os
import tempfile
import re
from copy import deepcopy
from pathlib import Path
from typing import Any

CONFIG_DIR = Path.home() / ".desktop_todo"
CONFIG_FILE = CONFIG_DIR / "config.json"

DEFAULT_CONFIG: dict[str, Any] = {
    "api_key": "",
    "api_base": "https://api.deepseek.com",
    "model": "deepseek-chat",
    "theme": "forest",
    "waves": True,
    "scene_motion": True,
    "compact_mode": False,
    "size_chosen": False,
    "task_font": 15,
    "dock_edge": "right",
    "window_width": 760,
    "window_height": 900,
    "peek_size": 14,
    "opacity": 0.92,
    "blur_color": "#66404040",
    "always_on_top": True,
    "auto_hide": True,
    "celebration_enabled": True,
    "celebration_style": "firefly",
    "motto_enabled": False,
    "motto_text": "咱们先拿出一样作业开始写好不好~✦",
    "motto_full": "",
    "motto_icon": "✨",
    "task_groups": [],
    "tasks": [],
    "archived_tasks": [],
}


def ensure_config_dir() -> None:
    CONFIG_DIR.mkdir(parents=True, exist_ok=True)


def load_config() -> dict[str, Any]:
    ensure_config_dir()
    if not CONFIG_FILE.exists():
        save_config(deepcopy(DEFAULT_CONFIG))
        return deepcopy(DEFAULT_CONFIG)
    with CONFIG_FILE.open("r", encoding="utf-8") as f:
        data = json.load(f)
    merged = deepcopy(DEFAULT_CONFIG)
    merged.update(data)
    if merged.get("theme") == "forest" and merged.get("celebration_style") == "both":
        merged["celebration_style"] = "firefly"
    # 把旧版默认尺寸升级到更适合显示任务的大小，保留用户改过的窗口尺寸。
    if (data.get("window_width"), data.get("window_height")) in ((340, 520), (460, 740)) and not data.get("size_chosen"):
        merged["window_width"] = DEFAULT_CONFIG["window_width"]
        merged["window_height"] = DEFAULT_CONFIG["window_height"]
        save_config(merged)
    return normalize_motto(merged)


def normalize_motto(config: dict[str, Any]) -> dict[str, Any]:
    """将误填在短句里的长文迁移到 motto_full。"""
    full = str(config.get("motto_full", "")).strip()
    short = str(config.get("motto_text", "")).strip()
    if full or not short:
        return config
    if len(short) <= 40 and "\n" not in short:
        return config

    config["motto_full"] = short
    lines = [line.strip() for line in short.replace("\r\n", "\n").split("\n") if line.strip()]
    if len(lines) > 1:
        config["motto_text"] = lines[-1]
    else:
        sentences = [s.strip() for s in re.split(r"(?<=[。！？!?~])", short) if s.strip()]
        config["motto_text"] = sentences[-1] if sentences else short[:36] + "…"
    return config


def save_config(config: dict[str, Any]) -> None:
    ensure_config_dir()
    with tempfile.NamedTemporaryFile(
        "w", dir=CONFIG_DIR, suffix=".json", encoding="utf-8", delete=False
    ) as f:
        try:
            json.dump(config, f, ensure_ascii=False, indent=2)
            f.close()
            os.replace(f.name, CONFIG_FILE)
        finally:
            f.close()
            Path(f.name).unlink(missing_ok=True)
