from typing import Any

from pydantic import BaseModel, ConfigDict, Field, model_validator


class SourceEnemy(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    key: str
    name: str | None = None
    description: str | None = None
    prefab_key: Any = Field(default=None, alias="prefabKey")
    attributes: dict[str, Any] | None = None
    enemy_tags: list[str] | None = Field(default=None, alias="enemyTags")
    apply_way: Any = Field(default=None, alias="applyWay")
    motion: Any = None
    life_point_reduce: Any = Field(default=None, alias="lifePointReduce")
    level_type: str | None = Field(default=None, alias="levelType")
    range_radius: Any = Field(default=None, alias="rangeRadius")
    num_of_extra_drops: Any = Field(default=None, alias="numOfExtraDrops")
    view_radius: Any = Field(default=None, alias="viewRadius")
    not_count_in_total: Any = Field(default=None, alias="notCountInTotal")
    talent_blackboard: list[dict[str, Any]] | None = Field(
        default=None, alias="talentBlackboard"
    )
    skills: list[dict[str, Any]] | None = None
    sp_data: dict[str, Any] | None = Field(default=None, alias="spData")


class SourceDefinedValue(BaseModel):
    model_config = ConfigDict(extra="allow")

    m_defined: bool
    m_value: Any


class SourceEnemyDatabaseRecord(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    level: int
    enemy_data: dict[str, Any] = Field(alias="enemyData")


class SourceEnemyDatabaseEntry(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")

    key: str = Field(alias="Key")
    value: list[SourceEnemyDatabaseRecord] = Field(alias="Value")


class SourceEnemyDatabase(BaseModel):
    model_config = ConfigDict(extra="allow")

    enemies: list[SourceEnemyDatabaseEntry]

    @model_validator(mode="after")
    def reject_duplicate_levels(self) -> SourceEnemyDatabase:
        seen: set[tuple[str, int]] = set()
        for entry in self.enemies:
            for record in entry.value:
                identity = (entry.key, record.level)
                if identity in seen:
                    raise ValueError(
                        f"Duplicate enemy database record for "
                        f"{entry.key!r} level {record.level}"
                    )
                seen.add(identity)
        return self
