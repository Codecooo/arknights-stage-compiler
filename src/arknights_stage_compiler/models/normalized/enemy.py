from typing import Any

from pydantic import BaseModel


class Enemy(BaseModel):
    enemy_id: str
    level: int
    name: str | None = None
    description: str | None = None
    tags: list[str] = []
    level_type: str | None = None
    attributes: dict[str, Any] | None = None
    skills: list[dict[str, Any]] = []
