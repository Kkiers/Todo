"""DeepSeek API 客户端。"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

SYSTEM_PROMPT = """你是一个任务规划助手。用户会描述他们想要完成的事情。
请将其分解为具体、可执行的小任务。根据用户描述的内容量，任务数量可以是 1-20 个。
每条任务 title 必须是一句独立、完整、可直接执行的动作，禁止使用 "…" 省略多条内容。
禁止把多个任务合并到一条 title 里——一个任务就是一件事。
只返回 JSON 数组，每个元素格式: {"title": "任务描述"}
不要包含 markdown 代码块，只返回纯 JSON。"""

GROUP_SYSTEM_PROMPT = """你是任务整理助手。用户有一批待办任务，请按主题、场景或领域分成 2-8 个组。
每组需要一个简短中文组名（不超过 12 个字）。
每个任务只能属于一个组，必须覆盖所有任务。

只返回 JSON 对象，格式:
{"groups": [{"title": "组名", "task_ids": ["任务id", "..."]}]}
不要 markdown 代码块，不要额外解释。"""


class DeepSeekError(Exception):
    pass


def _extract_json(text: str) -> list[dict[str, Any]]:
    data = _extract_json_value(text)
    if isinstance(data, list):
        return data
    if isinstance(data, dict) and isinstance(data.get("groups"), list):
        return data["groups"]
    raise DeepSeekError("模型返回格式无法解析，请重试。")


def _extract_json_value(text: str) -> Any:
    text = text.strip()
    if text.startswith("```"):
        text = re.sub(r"^```(?:json)?\s*", "", text)
        text = re.sub(r"\s*```$", "", text)

    try:
        return json.loads(text)
    except json.JSONDecodeError:
        pass

    for pattern in (r"\{[\s\S]*\}", r"\[[\s\S]*\]"):
        match = re.search(pattern, text)
        if match:
            try:
                return json.loads(match.group())
            except json.JSONDecodeError:
                continue
    raise DeepSeekError("模型返回格式无法解析，请重试。")


def breakdown_tasks(
    user_input: str,
    *,
    api_key: str,
    api_base: str = "https://api.deepseek.com",
    model: str = "deepseek-chat",
    timeout: int = 60,
) -> list[str]:
    if not api_key.strip():
        raise DeepSeekError("请先在设置中填写 DeepSeek API Key。")

    url = f"{api_base.rstrip('/')}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    payload = {
        "model": model,
        "messages": [
            {"role": "system", "content": SYSTEM_PROMPT},
            {"role": "user", "content": user_input},
        ],
        "temperature": 0.3,
    }

    try:
        resp = requests.post(url, headers=headers, json=payload, timeout=timeout)
    except requests.RequestException as exc:
        raise DeepSeekError(f"网络请求失败: {exc}") from exc

    if resp.status_code != 200:
        detail = resp.text[:300]
        raise DeepSeekError(f"API 错误 ({resp.status_code}): {detail}")

    body = resp.json()
    content = body["choices"][0]["message"]["content"]
    items = _extract_json(content)
    titles: list[str] = []
    for item in items:
        if isinstance(item, dict) and item.get("title"):
            titles.append(str(item["title"]).strip())
    if not titles:
        raise DeepSeekError("未解析到有效任务，请换种描述重试。")
    return titles


def group_tasks_with_ai(
    tasks: list[dict[str, Any]],
    *,
    api_key: str,
    api_base: str = "https://api.deepseek.com",
    model: str = "deepseek-chat",
    timeout: int = 90,
) -> list[dict[str, Any]]:
    """调用 AI 将现有任务按主题分组。返回 [{"title": "...", "task_ids": [...]}]。"""
    if not api_key.strip():
        raise DeepSeekError("请先在设置中填写 DeepSeek API Key。")
    if len(tasks) < 2:
        raise DeepSeekError("至少需要 2 个任务才需要分组。")

    payload_tasks = [
        {"id": str(t["id"]), "title": str(t["title"]), "done": bool(t.get("done"))}
        for t in tasks
    ]
    user_content = json.dumps({"tasks": payload_tasks}, ensure_ascii=False)

    url = f"{api_base.rstrip('/')}/v1/chat/completions"
    headers = {
        "Authorization": f"Bearer {api_key.strip()}",
        "Content-Type": "application/json",
    }
    body = {
        "model": model,
        "messages": [
            {"role": "system", "content": GROUP_SYSTEM_PROMPT},
            {"role": "user", "content": user_content},
        ],
        "temperature": 0.2,
    }

    try:
        resp = requests.post(url, headers=headers, json=body, timeout=timeout)
    except requests.RequestException as exc:
        raise DeepSeekError(f"网络请求失败: {exc}") from exc

    if resp.status_code != 200:
        detail = resp.text[:300]
        raise DeepSeekError(f"API 错误 ({resp.status_code}): {detail}")

    content = resp.json()["choices"][0]["message"]["content"]
    items = _extract_json(content)
    valid_ids = {str(t["id"]) for t in tasks}
    groups: list[dict[str, Any]] = []
    used_ids: set[str] = set()

    for item in items:
        if not isinstance(item, dict):
            continue
        title = str(item.get("title", "")).strip()
        raw_ids = item.get("task_ids") or item.get("ids") or []
        if not title or not isinstance(raw_ids, list):
            continue
        task_ids = []
        for raw_id in raw_ids:
            tid = str(raw_id)
            if tid in valid_ids and tid not in used_ids:
                task_ids.append(tid)
                used_ids.add(tid)
        if task_ids:
            groups.append({"title": title, "task_ids": task_ids})

    if not groups:
        raise DeepSeekError("AI 未返回有效分组，请重试。")

    leftover = [tid for tid in valid_ids if tid not in used_ids]
    if leftover:
        groups.append({"title": "未分类", "task_ids": leftover})

    return groups
