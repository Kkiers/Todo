"""DeepSeek API 客户端。"""

from __future__ import annotations

import json
import re
from typing import Any

import requests

SYSTEM_PROMPT = """你是一个任务规划助手。用户会描述他们想要完成的事情。
请将其分解为 3-8 个具体、可执行的小任务。
只返回 JSON 数组，每个元素格式: {"title": "任务描述"}
不要包含 markdown 代码块，只返回纯 JSON。"""


class DeepSeekError(Exception):
    pass


def _extract_json(text: str) -> list[dict[str, Any]]:
    text = text.strip()
    try:
        data = json.loads(text)
        if isinstance(data, list):
            return data
    except json.JSONDecodeError:
        pass

    match = re.search(r"\[[\s\S]*\]", text)
    if match:
        data = json.loads(match.group())
        if isinstance(data, list):
            return data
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
