from pydantic import BaseModel, ConfigDict, Field


class SourceOperatorBaseModel(BaseModel):
    model_config = ConfigDict(populate_by_name=True, extra="allow")


class SourceUnlockCondition(SourceOperatorBaseModel):
    phase: str
    level: int


class SourceMasteryCost(SourceOperatorBaseModel):
    unlock_cond: SourceUnlockCondition | None = Field(
        default=None,
        alias="unlockCond",
    )
    lvl_up_time: int | None = Field(default=None, alias="lvlUpTime")
    level_up_cost: list[dict[str, object]] | None = Field(
        default=None,
        alias="levelUpCost",
    )


class SourceOperatorSkill(SourceOperatorBaseModel):
    skill_id: str = Field(alias="skillId")
    unlock_cond: SourceUnlockCondition = Field(alias="unlockCond")
    level_up_cost_cond: list[SourceMasteryCost] | None = Field(
        default=None,
        alias="levelUpCostCond",
    )
    override_token_key: str | None = Field(
        default=None,
        alias="overrideTokenKey",
    )


class SourcePhase(SourceOperatorBaseModel):
    max_level: int = Field(alias="maxLevel")


class SourceCharacter(SourceOperatorBaseModel):
    name: str
    appellation: str
    description: str | None = None
    rarity: str
    profession: str
    sub_profession_id: str = Field(alias="subProfessionId")
    position: str
    tag_list: list[str] | None = Field(default=None, alias="tagList")
    is_not_obtainable: bool = Field(alias="isNotObtainable")
    is_sp_char: bool = Field(alias="isSpChar")
    phases: list[SourcePhase]
    skills: list[SourceOperatorSkill] | None = None


class SourceSkillLevel(SourceOperatorBaseModel):
    name: str | None = None
    description: str | None = None
    range_id: str | None = Field(default=None, alias="rangeId")


class SourceSkill(SourceOperatorBaseModel):
    levels: list[SourceSkillLevel] | None = None
