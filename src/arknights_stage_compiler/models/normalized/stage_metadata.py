from pydantic import BaseModel, ConfigDict


class UnlockCondition(BaseModel):
    stage_id: str
    complete_state: int | str


class ExtraCondition(BaseModel):
    index: int
    template: str
    unlock_parameters: list[str]


class ExtraStageInfo(BaseModel):
    stage_id: str
    image_id: str
    key_item_id: str | None = None
    unlock_description: str | None = None


class StageMetadata(BaseModel):
    model_config = ConfigDict(extra="forbid")

    id: str
    name: str | None = None
    code: str | None = None
    type: str
    difficulty: str
    zone_id: str
    description: str | None = None
    level_reference: str | None = None
    hard_stage_id: str | None = None
    main_stage_id: str | None = None
    six_star_stage_id: str | None = None
    is_story_only: bool
    unlock_conditions: list[UnlockCondition] = []
    extra_conditions: list[ExtraCondition] = []
    extra_info: list[ExtraStageInfo] = []
    danger_level: str | None = None
    danger_point: float | None = None
