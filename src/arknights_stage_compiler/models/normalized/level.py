from typing import Any

from pydantic import BaseModel, ConfigDict

from arknights_stage_compiler.models.normalized.enemy import (
    EnemyDefinition,
    UnresolvedEnemyReference,
)


class LevelRules(BaseModel):
    character_limit: int
    max_life_point: int
    initial_deployment_points: int
    max_deployment_points: int
    deployment_point_regeneration_time: float
    move_multiplier: float
    steering_enabled: bool
    reachable_check_ignore_start_tile: bool
    max_play_time: float
    function_disable_mask: int | str
    training_level: bool
    hard_training_level: bool
    predefined_cards_selectable: bool
    additional_data: dict[str, Any] = {}


class MapTile(BaseModel):
    tile_key: str
    height_type: int | str
    buildable_type: int | str
    passable_mask: int | str
    player_side_mask: int | str
    blackboard: list[Any] | dict[str, Any] | None = None
    effects: list[Any] | dict[str, Any] | None = None
    additional_data: dict[str, Any] = {}


class MapData(BaseModel):
    grid: list[list[int]] | None
    tiles: list[MapTile] | None
    block_edges: list[Any] | dict[str, Any] | None = None
    tags: list[Any] | dict[str, Any] | None = None
    effects: list[Any] | dict[str, Any] | None = None
    layer_rects: list[Any] | dict[str, Any] | None = None
    additional_data: dict[str, Any] = {}


class GridPosition(BaseModel):
    row: int
    col: int
    additional_data: dict[str, Any] = {}


class Vector2(BaseModel):
    x: float
    y: float
    additional_data: dict[str, Any] = {}


class RouteCheckpoint(BaseModel):
    type: int | str
    time: float
    position: GridPosition | None = None
    reach_offset: Vector2 | None = None
    randomize_reach_offset: bool
    reach_distance: float
    additional_data: dict[str, Any] = {}


class LevelRoute(BaseModel):
    motion_mode: int | str
    start_position: GridPosition | None = None
    end_position: GridPosition | None = None
    spawn_random_range: Vector2 | None = None
    spawn_offset: Vector2 | None = None
    checkpoints: list[RouteCheckpoint] | None = None
    allow_diagonal_move: bool
    visit_every_tile_center: bool
    visit_every_node_center: bool
    visit_every_check_point: bool
    additional_data: dict[str, Any] = {}


class WaveAction(BaseModel):
    action_type: str | int | None
    managed_by_scheduler: bool | None
    key: str
    count: int
    pre_delay: float
    interval: float
    route_index: int
    block_fragment: bool
    auto_preview_route: bool | None
    auto_display_enemy_info: bool | None
    is_unharmful_and_always_count_as_killed: bool
    hidden_group: str | None = None
    random_spawn_group_key: str | None = None
    random_spawn_group_pack_key: str | None = None
    random_type: str | int | None
    refresh_type: str | None
    weight: int | None
    dont_block_wave: bool | None
    force_block_wave_in_branch: bool | None
    additional_data: dict[str, Any] = {}


class WaveFragment(BaseModel):
    pre_delay: float
    actions: list[WaveAction]
    additional_data: dict[str, Any] = {}


class LevelWave(BaseModel):
    pre_delay: float
    post_delay: float
    max_time_waiting_for_next_wave: float
    fragments: list[WaveFragment]
    advanced_wave_tag: str | None = None
    additional_data: dict[str, Any] = {}


class UnsupportedMechanics(BaseModel):
    runes: list[dict[str, Any]] | None = None
    optional_runes: list[dict[str, Any]] | dict[str, list[dict[str, Any]]] | None = None
    global_buffs: list[Any] | dict[str, Any] | None = None
    branches: Any = None
    predefines: dict[str, Any] | None = None
    hard_predefines: dict[str, Any] | None = None
    opera_config: Any = None
    camera_plugin: Any = None
    additional_source_data: dict[str, Any] = {}


class Level(BaseModel):
    model_config = ConfigDict(extra="forbid")

    level_id: str | None
    map_id: str | None
    rules: LevelRules
    map: MapData
    routes: list[LevelRoute | None] | None = None
    extra_routes: list[LevelRoute | None] | None = None
    waves: list[LevelWave] | None = None
    enemies: list[EnemyDefinition] = []
    unresolved_enemies: list[UnresolvedEnemyReference] = []
    restrictions: list[Any] | None = None
    excluded_character_ids: list[str] | None = None
    unsupported_mechanics: UnsupportedMechanics
