from pydantic import BaseModel, ConfigDict


class OperatorBaseModel(BaseModel):
    model_config = ConfigDict(extra="forbid")


class OperatorPhase(OperatorBaseModel):
    phase_index: int
    max_level: int


class SkillUnlock(OperatorBaseModel):
    phase: str
    level: int


class SkillRank(OperatorBaseModel):
    rank_index: int
    name: str | None = None
    description: str | None = None


class MasteryRank(OperatorBaseModel):
    mastery_index: int
    name: str | None = None
    description: str | None = None
    unlock: SkillUnlock | None = None


class OperatorSkill(OperatorBaseModel):
    skill_index: int
    skill_id: str
    name: str | None = None
    description: str | None = None
    unlock: SkillUnlock
    normal_ranks: list[SkillRank]
    mastery_ranks: list[MasteryRank]
    icon_url: str | None = None


class OperatorAssets(OperatorBaseModel):
    avatar_url: str | None = None


class Operator(OperatorBaseModel):
    schema_version: int
    operator_id: str
    name: str
    appellation: str
    rarity: int
    profession: str
    sub_profession_id: str
    position: str
    tags: list[str]
    phases: list[OperatorPhase]
    skills: list[OperatorSkill]
    assets: OperatorAssets
