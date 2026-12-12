from pydantic import BaseModel, ConfigDict, Field


class UnlockCondition(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    stage_id: str = Field(alias="stageId")
    complete_state: int | str = Field(alias="completeState")


class StageReward(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: str
    id: str
    drop_type: str | None = Field(default=None, alias="dropType")
    occ_percent: str | None = Field(default=None, alias="occPercent")
    count: int | None = None


class StageDropInfo(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    first_pass_rewards: list[StageReward] | None = Field(default=None, alias="firstPassRewards")
    first_complete_rewards: list[StageReward] | None = Field(default=None, alias="firstCompleteRewards")
    pass_rewards: list[StageReward] | None = Field(default=None, alias="passRewards")
    complete_rewards: list[StageReward] | None = Field(default=None, alias="completeRewards")
    display_rewards: list[StageReward] | None = Field(default=None, alias="displayRewards")
    display_detail_rewards: list[StageReward] | None = Field(default=None, alias="displayDetailRewards")


class ExtraCondition(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    index: int
    template: str
    unlock_param: list[str] = Field(alias="unlockParam")


class ExtraProgressInfo(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    progress_type: str = Field(alias="progressType")
    desc_list: list[str] | dict[str, str] | None = Field(default=None, alias="descList")


class ExtraInfo(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    stage_id: str = Field(alias="stageId")
    rewards: list[StageReward]
    progress_info: ExtraProgressInfo = Field(alias="progressInfo")
    image_id: str = Field(alias="imageId")
    key_item_id: str | None = Field(default=None, alias="keyItemId")
    unlock_desc: str | None = Field(default=None, alias="unlockDesc")


class SourceStageMetadata(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    stage_type: str = Field(alias="stageType")
    difficulty: str
    performance_stage_flag: str = Field(alias="performanceStageFlag")
    diff_group: str = Field(alias="diffGroup")
    unlock_condition: list[UnlockCondition] = Field(alias="unlockCondition")
    stage_id: str = Field(alias="stageId")
    level_id: str | None = Field(alias="levelId")
    zone_id: str = Field(alias="zoneId")
    code: str | None
    name: str | None
    description: str | None
    hard_staged_id: str | None = Field(alias="hardStagedId")
    six_star_stage_id: str | None = Field(alias="sixStarStageId")
    danger_level: str | None = Field(alias="dangerLevel")
    danger_point: float = Field(alias="dangerPoint")
    loading_pic_id: str | None = Field(alias="loadingPicId")
    battle_finish_loading_pic_id: str | None = Field(alias="battleFinishLoadingPicId")
    can_practice: bool = Field(alias="canPractice")
    can_battle_replay: bool = Field(alias="canBattleReplay")
    ap_cost: int = Field(alias="apCost")
    ap_fail_return: int = Field(alias="apFailReturn")
    max_slot: int = Field(alias="maxSlot")
    et_item_id: str | None = Field(alias="etItemId")
    et_cost: int = Field(alias="etCost")
    et_fail_return: int = Field(alias="etFailReturn")
    et_button_style: str | None = Field(alias="etButtonStyle")
    ap_protect_times: int = Field(alias="apProtectTimes")
    diamond_once_drop: int = Field(alias="diamondOnceDrop")
    practice_ticket_cost: int = Field(alias="practiceTicketCost")
    daily_stage_difficulty: int = Field(alias="dailyStageDifficulty")
    exp_gain: int = Field(alias="expGain")
    gold_gain: int = Field(alias="goldGain")
    lose_exp_gain: int = Field(alias="loseExpGain")
    lose_gold_gain: int = Field(alias="loseGoldGain")
    pass_favor: int = Field(alias="passFavor")
    complete_favor: int = Field(alias="completeFavor")
    sl_progress: int = Field(alias="slProgress")
    display_main_item: str | None = Field(alias="displayMainItem")
    hilight_mark: bool = Field(alias="hilightMark")
    boss_mark: bool = Field(alias="bossMark")
    is_predefined: bool = Field(alias="isPredefined")
    is_hard_predefined: bool = Field(alias="isHardPredefined")
    is_skill_selectable_predefined: bool = Field(alias="isSkillSelectablePredefined")
    is_story_only: bool = Field(alias="isStoryOnly")
    appearance_style: str = Field(alias="appearanceStyle")
    stage_drop_info: StageDropInfo = Field(alias="stageDropInfo")
    level_map_id: str | None = Field(alias="levelMapId")
    can_use_charm: bool = Field(alias="canUseCharm")
    can_use_tech: bool = Field(alias="canUseTech")
    can_use_trap_tool: bool = Field(alias="canUseTrapTool")
    can_use_battle_performance: bool = Field(alias="canUseBattlePerformance")
    can_use_firework: bool = Field(alias="canUseFirework")
    can_multiple_battle: bool = Field(alias="canMultipleBattle")
    start_button_override_id: str | None = Field(alias="startButtonOverrideId")
    is_stage_patch: bool = Field(alias="isStagePatch")
    main_stage_id: str | None = Field(alias="mainStageId")
    extra_condition: list[ExtraCondition] | None = Field(default=None, alias="extraCondition")
    extra_info: list[ExtraInfo] | None = Field(default=None, alias="extraInfo")
    six_star_base_desc: str | None = Field(alias="sixStarBaseDesc")
    six_star_display_reward_list: list[StageReward] | None = Field(
        alias="sixStarDisplayRewardList"
    )
    advanced_rune_id_list1: list[str] = Field(alias="advancedRuneIdList1")
    advanced_rune_id_list2: list[str] = Field(alias="advancedRuneIdList2")
    use_special_size_map_preview: bool = Field(alias="useSpecialSizeMapPreview")
