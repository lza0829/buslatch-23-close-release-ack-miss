"""模块共享基件：异常、时钟、发号。独立成块避免主链与关释臂循环导入。"""
from __future__ import annotations

import uuid
from datetime import datetime, timezone


class 闩异常(Exception):
    pass


def 现在() -> str:
    return datetime.now(timezone.utc).strftime("%Y-%m-%dT%H:%M:%SZ")


def 新号(前缀: str) -> str:
    return f"{前缀}-{uuid.uuid4().hex[:10]}"
