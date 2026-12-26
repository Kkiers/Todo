"""每日宇宙讯息。"""

from __future__ import annotations

import datetime
import random

DAILY_MESSAGES = [
    "今天先点亮一颗星星吧",
    "银河正在形成",
    "你已经走得很远了",
    "先完成一个最小任务",
    "宇宙为你保留了这一刻",
    "每一颗星球都在等待被点亮",
    "慢慢来，星图会自己展开",
    "先许下一个愿望，然后行动",
    "深夜的星河，属于坚持的人",
    "再小的光，也能被看见",
]


def daily_cosmic_message(seed_text: str = "") -> str:
    """按日期种子返回每日讯息；用户自定义短句优先。"""
    if seed_text.strip():
        return seed_text.strip()
    day = datetime.date.today().toordinal()
    rng = random.Random(day)
    return rng.choice(DAILY_MESSAGES)
