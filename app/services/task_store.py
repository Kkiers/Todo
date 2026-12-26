"""任务列表与任务组持久化。"""

from __future__ import annotations

import uuid
from typing import Any

from app.config import load_config, save_config

LEGACY_GROUP_TITLE = "历史任务"


def _truncate_title(text: str, max_len: int = 28) -> str:
    cleaned = text.strip().replace("\r\n", " ").replace("\n", " ")
    while "  " in cleaned:
        cleaned = cleaned.replace("  ", " ")
    if len(cleaned) <= max_len:
        return cleaned or "未命名任务组"
    return cleaned[: max_len - 1] + "…"


def group_title_from_input(text: str) -> str:
    """从用户输入生成任务组标题。"""
    return _truncate_title(text)


def _normalize_tasks(
    raw: list[Any],
    groups: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    group_ids = {g["id"] for g in groups}
    fallback_id = groups[0]["id"] if groups else ""
    tasks: list[dict[str, Any]] = []
    for item in raw:
        if isinstance(item, str):
            tasks.append(
                {
                    "id": str(uuid.uuid4()),
                    "title": item,
                    "done": False,
                    "group_id": fallback_id,
                }
            )
        elif isinstance(item, dict) and item.get("title"):
            group_id = str(item.get("group_id") or fallback_id)
            if group_id and group_id not in group_ids:
                group_id = fallback_id
            tasks.append(
                {
                    "id": item.get("id") or str(uuid.uuid4()),
                    "title": str(item["title"]),
                    "done": bool(item.get("done", False)),
                    "group_id": group_id,
                }
            )
    return tasks


def migrate_tasks_and_groups(
    tasks: list[dict[str, Any]],
    groups: list[dict[str, Any]],
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """旧数据无 group_id 时，归入「历史任务」组。"""
    if groups:
        return tasks, groups
    if not tasks:
        return tasks, []
    group_id = str(uuid.uuid4())
    groups = [{"id": group_id, "title": LEGACY_GROUP_TITLE}]
    for task in tasks:
        task["group_id"] = group_id
    return tasks, groups


def load_task_data() -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    config = load_config()
    groups = list(config.get("task_groups", []))
    tasks = _normalize_tasks(config.get("tasks", []), groups)
    tasks, groups = migrate_tasks_and_groups(tasks, groups)
    if tasks and groups and not config.get("task_groups"):
        save_task_data(tasks, groups)
    return tasks, groups


def save_task_data(tasks: list[dict[str, Any]], groups: list[dict[str, Any]]) -> None:
    config = load_config()
    config["tasks"] = tasks
    config["task_groups"] = groups
    save_config(config)


def load_tasks() -> list[dict[str, Any]]:
    tasks, _ = load_task_data()
    return tasks


def save_tasks(tasks: list[dict[str, Any]]) -> None:
    _, groups = load_task_data()
    group_ids = {t.get("group_id") for t in tasks}
    groups = [g for g in groups if g["id"] in group_ids]
    save_task_data(tasks, groups)


def load_archived_tasks() -> list[dict[str, Any]]:
    """读取已归档任务（软删除，不参与主列表）。"""
    return list(load_config().get("archived_tasks", []))


def save_archived_tasks(tasks: list[dict[str, Any]]) -> None:
    """写回归档任务，保持与主任务数据独立。"""
    config = load_config()
    config["archived_tasks"] = tasks
    save_config(config)


def legacy_group_ids(groups: list[dict[str, Any]]) -> set[str]:
    return {g["id"] for g in groups if g.get("title") == LEGACY_GROUP_TITLE}


def needs_legacy_ai_regroup(
    tasks: list[dict[str, Any]], groups: list[dict[str, Any]]
) -> bool:
    legacy_ids = legacy_group_ids(groups)
    if not legacy_ids:
        return False
    legacy_tasks = [t for t in tasks if t.get("group_id") in legacy_ids]
    return len(legacy_tasks) >= 2


def apply_ai_grouping(
    tasks: list[dict[str, Any]],
    groups: list[dict[str, Any]],
    ai_groups: list[dict[str, Any]],
    *,
    scope_group_ids: set[str] | None = None,
) -> tuple[list[dict[str, Any]], list[dict[str, Any]]]:
    """应用 AI 分组结果。scope_group_ids 指定时只重组这些组内的任务。"""
    if scope_group_ids is None:
        scope_group_ids = {g["id"] for g in groups}

    scope_group_ids = scope_group_ids.intersection(task["group_id"] for task in tasks)
    kept_groups = [g for g in groups if g["id"] not in scope_group_ids]
    scoped_tasks = [t for t in tasks if t.get("group_id") in scope_group_ids]
    other_tasks = [t for t in tasks if t.get("group_id") not in scope_group_ids]

    if not scoped_tasks:
        return tasks, groups

    task_map = {t["id"]: t for t in scoped_tasks}
    original_order = {t["id"]: i for i, t in enumerate(tasks)}
    assigned: set[str] = set()
    new_groups = list(kept_groups)
    regrouped: list[dict[str, Any]] = []

    for item in ai_groups:
        title = group_title_from_input(str(item.get("title", "未命名任务组")))
        raw_ids = item.get("task_ids") or item.get("ids") or []
        task_ids: list[str] = []
        for raw_id in raw_ids:
            tid = str(raw_id)
            if tid in task_map and tid not in assigned:
                task_ids.append(tid)
        if not task_ids:
            continue

        group_id = str(uuid.uuid4())
        new_groups.append({"id": group_id, "title": title})
        for tid in task_ids:
            task = dict(task_map[tid])
            task["group_id"] = group_id
            regrouped.append(task)
            assigned.add(tid)

    unassigned = [task_map[tid] for tid in task_map if tid not in assigned]
    if unassigned:
        misc_id = str(uuid.uuid4())
        new_groups.append({"id": misc_id, "title": "未分类"})
        for task in unassigned:
            copied = dict(task)
            copied["group_id"] = misc_id
            regrouped.append(copied)

    regrouped.sort(key=lambda t: original_order.get(t["id"], 0))
    merged = other_tasks + regrouped
    merged.sort(key=lambda t: original_order.get(t["id"], 0))
    return merged, new_groups


def sort_groups_by_completion(
    groups: list[dict[str, Any]],
    tasks: list[dict[str, Any]],
) -> list[dict[str, Any]]:
    """未全部完成的组在前，已全部完成的组移到末尾（组内相对顺序不变）。"""
    active: list[dict[str, Any]] = []
    completed: list[dict[str, Any]] = []

    for group in groups:
        group_tasks = [t for t in tasks if t.get("group_id") == group["id"]]
        if group_tasks and all(t.get("done") for t in group_tasks):
            completed.append(group)
        else:
            active.append(group)

    return active + completed


def group_is_fully_done(
    group_id: str,
    tasks: list[dict[str, Any]],
) -> bool:
    group_tasks = [t for t in tasks if t.get("group_id") == group_id]
    return bool(group_tasks) and all(t.get("done") for t in group_tasks)
