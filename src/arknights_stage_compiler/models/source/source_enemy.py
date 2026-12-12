from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class SourceEnemy(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    key: str
    name: str | None = None
    description: str | None = None
    attributes: dict[str, Any] | None = None
    enemy_tags: list[str] | None = Field(default=None, alias="enemyTags")
    level_type: str | None = Field(default=None, alias="levelType")
    skills: list[dict[str, Any]] | None = None
