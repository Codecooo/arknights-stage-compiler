from typing import Any

from pydantic import BaseModel, ConfigDict, Field


class LevelOptions(BaseModel):
    """
    Options for a level.
    """

    model_config = ConfigDict(populate_by_name=True)

    character_limit: int = Field(default=0, alias="characterLimit")
    max_life_point: int = Field(default=0, alias="maxLifePoint")
    initial_cost: int = Field(default=0, alias="initialCost")
    max_cost: int = Field(default=0, alias="maxCost")
    cost_increase_time: float = Field(default=0.0, alias="costIncreaseTime")
    move_multiplier: float = Field(default=1.0, alias="moveMultiplier")
    steering_enabled: bool = Field(default=False, alias="steeringEnabled")
    reachable_check_ignore_start_tile: bool = Field(
        default=False, alias="reachableCheckIgnoreStartTile"
    )


class SourceMapTile(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    tile_key: str = Field(alias="tileKey")
    height_type: int | str = Field(default=0, alias="heightType")
    buildable_type: int | str = Field(default=0, alias="buildableType")
    passable_mask: int | str = Field(default=0, alias="passableMask")
    player_side_mask: int | str = Field(default=0, alias="playerSideMask")
    blackboard: list[Any] | dict[str, Any] | None = None
    effects: list[Any] | dict[str, Any] | None = None


class MapData(BaseModel):
    """
    Map data for a level.
    """

    model_config = ConfigDict(populate_by_name=True)

    map: list[list[int]]
    tiles: list[SourceMapTile]
    block_edges: list[Any] | dict[str, Any] | None = Field(
        default=None, alias="blockEdges"
    )
    tags: list[Any] | dict[str, Any] | None = None
    effects: list[Any] | dict[str, Any] | None = None
    layer_rects: list[Any] | dict[str, Any] | None = Field(
        default=None, alias="layerRects"
    )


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
