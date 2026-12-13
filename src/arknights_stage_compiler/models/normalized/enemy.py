from typing import Any, Literal

from pydantic import BaseModel, ConfigDict


class DefinedValue(BaseModel):
    source_present: bool
    defined: bool | None
    value: Any = None
    source_key: str | None = None


class EnemyBlackboardEntry(BaseModel):
    key: str
    value: Any = None
    value_str: Any = None
    additional_data: dict[str, Any] = {}


class EnemySkill(BaseModel):
    prefab_key: str | None = None
    priority: int | None = None
    cooldown: float | None = None
    initial_cooldown: float | None = None
    sp_cost: int | None = None
    blackboard: list[EnemyBlackboardEntry] | None = None
    additional_data: dict[str, Any] = {}


class EnemyProfile(BaseModel):
    attributes_present: bool
    attributes: dict[str, DefinedValue]
    prefab_key: DefinedValue
    name: DefinedValue
    description: DefinedValue
    apply_way: DefinedValue
    motion: DefinedValue
    enemy_tags: DefinedValue
    life_point_reduce: DefinedValue
    level_type: DefinedValue
    range_radius: DefinedValue
    num_of_extra_drops: DefinedValue
    view_radius: DefinedValue
    not_count_in_total: DefinedValue
    talent_blackboard: DefinedValue
    skills: DefinedValue
    sp_data: DefinedValue
    additional_data: dict[str, DefinedValue] = {}


class EnemyDefinition(BaseModel):
    model_config = ConfigDict(extra="forbid")

    key: str
    origin: Literal["enemy_database", "stage_inline"]
    source_path: str
    database_level: int | None = None
    base_profile: EnemyProfile
    effective_profile: EnemyProfile
    stage_overrides: EnemyProfile | None = None
    stage_inline_profile: EnemyProfile | None = None
    applied_overrides: list[str] = []


class UnresolvedEnemyReference(BaseModel):
    key: str
    requested_level: int | None = None
    origin: Literal["enemy_database", "stage_inline"]
    reason: str
