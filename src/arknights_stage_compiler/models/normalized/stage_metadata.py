from pydantic import BaseModel


class StageMetadata(BaseModel):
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
    extra_condition: str | None = None
    extra_info: str | None = None
    danger_level: str | None = None
    danger_point: float | None = None
