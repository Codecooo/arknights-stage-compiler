from typing import Any

from pydantic import BaseModel, ConfigDict, Field

from arknights_stage_compiler.models.source.source_enemy import SourceEnemy


class SourceLevelOptions(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    character_limit: int = Field(default=0, alias="characterLimit")
    max_life_point: int = Field(default=0, alias="maxLifePoint")
    initial_cost: int = Field(default=0, alias="initialCost")
    max_cost: int = Field(default=0, alias="maxCost")
    cost_increase_time: float = Field(default=0.0, alias="costIncreaseTime")
    move_multiplier: float = Field(default=1.0, alias="moveMultiplier")
    steering_enabled: bool = Field(default=False, alias="steeringEnabled")
    reachable_check_ignore_start_tile: bool = Field(default=False, alias="reachableCheckIgnoreStartTile")
    is_training_level: bool = Field(default=False, alias="isTrainingLevel")
    is_hard_training_level: bool = Field(default=False, alias="isHardTrainingLevel")
    is_predefined_cards_selectable: bool = Field(default=False, alias="isPredefinedCardsSelectable")
    display_rest_time: bool = Field(default=False, alias="displayRestTime")
    max_play_time: float = Field(default=-1.0, alias="maxPlayTime")
    function_disable_mask: int | str = Field(default=0, alias="functionDisableMask")
    config_black_board: Any = Field(default=None, alias="configBlackBoard")


class SourceMapTile(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    tile_key: str = Field(alias="tileKey")
    height_type: int | str = Field(default=0, alias="heightType")
    buildable_type: int | str = Field(default=0, alias="buildableType")
    passable_mask: int | str = Field(default=0, alias="passableMask")
    player_side_mask: int | str = Field(default=0, alias="playerSideMask")
    blackboard: list[Any] | dict[str, Any] | None = None
    effects: list[Any] | dict[str, Any] | None = None


class SourceMapData(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    map: list[list[int]]
    tiles: list[SourceMapTile]
    block_edges: list[Any] | dict[str, Any] | None = Field(default=None, alias="blockEdges")
    tags: list[Any] | dict[str, Any] | None = None
    effects: list[Any] | dict[str, Any] | None = None
    layer_rects: list[Any] | dict[str, Any] | None = Field(default=None, alias="layerRects")


class SourceBlackboardEntry(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key: str
    value: int | float | str | bool | None = None
    value_str: str | None = Field(default=None, alias="valueStr")



class SourceLevelRune(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    difficulty_mask: int | str = Field(alias="difficultyMask")
    key: str
    profession_mask: int | str = Field(alias="professionMask")
    buildable_mask: int | str = Field(alias="buildableMask")
    blackboard: list[SourceBlackboardEntry]


class GridPosition(BaseModel):
    row: int
    col: int


class Vector2(BaseModel):
    x: float
    y: float


class RouteCheckpoint(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    type: int | str = 0
    time: float = 0.0
    position: GridPosition | None = None
    reach_offset: Vector2 | None = Field(default=None, alias="reachOffset")
    randomize_reach_offset: bool = Field(default=False, alias="randomizeReachOffset")
    reach_distance: float = Field(default=0.0, alias="reachDistance")


class SourceLevelRoute(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    motion_mode: int | str = Field(default=0, alias="motionMode")
    start_position: GridPosition | None = Field(default=None, alias="startPosition")
    end_position: GridPosition | None = Field(default=None, alias="endPosition")
    spawn_random_range: Vector2 | None = Field(default=None, alias="spawnRandomRange")
    spawn_offset: Vector2 | None = Field(default=None, alias="spawnOffset")
    checkpoints: list[RouteCheckpoint] | None = None
    allow_diagonal_move: bool = Field(default=False, alias="allowDiagonalMove")
    visit_every_tile_center: bool = Field(default=False, alias="visitEveryTileCenter")
    visit_every_node_center: bool = Field(default=False, alias="visitEveryNodeCenter")
    visit_every_check_point: bool = Field(default=False, alias="visitEveryCheckPoint")



class SourceEnemyDbRef(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    use_db: bool = Field(alias="useDb")
    id: str
    level: int
    overwritten_data: dict[str, Any] | None = Field(default=None, alias="overwrittenData")



class SourceWaveAction(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    action_type: str = Field(alias="actionType")
    managed_by_scheduler: bool = Field(alias="managedByScheduler")
    key: str
    count: int
    pre_delay: float = Field(alias="preDelay")
    interval: float
    route_index: int = Field(alias="routeIndex")
    block_fragment: bool = Field(alias="blockFragment")
    auto_preview_route: bool = Field(alias="autoPreviewRoute")
    auto_display_enemy_info: bool = Field(alias="autoDisplayEnemyInfo")
    is_unharmful_and_always_count_as_killed: bool = Field(
        alias="isUnharmfulAndAlwaysCountAsKilled"
    )
    hidden_group: str | None = Field(default=None, alias="hiddenGroup")
    random_spawn_group_key: str | None = Field(default=None, alias="randomSpawnGroupKey")
    random_spawn_group_pack_key: str | None = Field(
        default=None, alias="randomSpawnGroupPackKey"
    )
    random_type: str = Field(alias="randomType")
    refresh_type: str = Field(alias="refreshType")
    weight: int
    dont_block_wave: bool = Field(alias="dontBlockWave")
    force_block_wave_in_branch: bool = Field(alias="forceBlockWaveInBranch")



class SourceWaveFragment(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    pre_delay: float = Field(alias="preDelay")
    actions: list[SourceWaveAction]



class SourceLevelWave(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    pre_delay: float = Field(alias="preDelay")
    post_delay: float = Field(alias="postDelay")
    max_time_waiting_for_next_wave: float = Field(alias="maxTimeWaitingForNextWave")
    fragments: list[SourceWaveFragment]
    advanced_wave_tag: str | None = Field(default=None, alias="advancedWaveTag")



class SourceLevelPredefines(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    character_insts: list[Any] = Field(alias="characterInsts")
    token_insts: list[Any] = Field(alias="tokenInsts")
    character_cards: list[Any] = Field(alias="characterCards")
    token_cards: list[Any] = Field(alias="tokenCards")


class SourceLevel(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    options: SourceLevelOptions
    level_id: str | None = Field(default=None, alias="levelId")
    map_id: str | None = Field(default=None, alias="mapId")
    bgm_event: str | None = Field(default=None, alias="bgmEvent")
    environment_se: str | None = Field(default=None, alias="environmentSe")
    map_data: SourceMapData = Field(alias="mapData")
    tiles_disallow_to_locate: list[Any] | None = Field(default=None, alias="tilesDisallowToLocate")
    runes: list[SourceLevelRune] | None = None
    optional_runes: list[SourceLevelRune] | None = Field(default=None, alias="optionalRunes")
    global_buffs: list[Any] | dict[str, Any] | None = Field(default=None, alias="globalBuffs")
    routes: list[SourceLevelRoute] | None = None
    extra_routes: list[SourceLevelRoute] | None = Field(default=None, alias="extraRoutes")
    enemies: list[SourceEnemy] | None = None
    enemy_db_refs: list[SourceEnemyDbRef] | None = Field(default=None, alias="enemyDbRefs")
    waves: list[SourceLevelWave] | None = None
    branches: Any = None
    predefines: SourceLevelPredefines | None = None
    hard_predefines: SourceLevelPredefines | None = Field(default=None, alias="hardPredefines")
    exclude_char_id_list: list[str] | None = Field(default=None, alias="excludeCharIdList")
    random_seed: int = 0
    opera_config: Any = Field(default=None, alias="operaConfig")
    camera_plugin: Any = Field(default=None, alias="cameraPlugin")
