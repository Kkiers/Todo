"""任务列表持久化。"""

from __future__ import annotations

import uuid
from typing import Any

from app.config import load_config, save_config


def _normalize_tasks(raw: list[Any]) -> list[dict[str, Any]]:
    tasks: list[dict[str, Any]] = []
    for item in raw:
        if isinstance(item, str):
            tasks.append({"id": str(uuid.uuid4()), "title": item, "done": False})
        elif isinstance(item, dict) and item.get("title"):
            tasks.append(
                {
                    "id": item.get("id") or str(uuid.uuid4()),
                    "title": str(item["title"]),
                    "done": bool(item.get("done", False)),
                }
            )
    return tasks


def load_tasks() -> list[dict[str, Any]]:
    config = load_config()
    return _normalize_tasks(config.get("tasks", []))


def save_tasks(tasks: list[dict[str, Any]]) -> None:
    config = load_config()
    config["tasks"] = tasks
    save_config(config)
