from typing import Any

from pydantic import BaseModel

from arknights_stage_compiler.models.normalized.level import (
    EnemyDefinition,
    GridPosition,
    Level,
    LevelRoute,
    LevelRules,
    LevelWave,
    MapData,
    MapTile,
    RouteCheckpoint,
    UnsupportedMechanics,
    Vector2,
    WaveAction,
    WaveFragment,
)
from arknights_stage_compiler.models.normalized.stage_metadata import (
    ExtraCondition,
    ExtraStageInfo,
    StageMetadata,
    UnlockCondition,
)
from arknights_stage_compiler.models.source.source_level import SourceLevel
from arknights_stage_compiler.models.source.source_stage_metadata import (
    SourceStageMetadata,
)


def _dump(model: BaseModel | None) -> dict[str, Any] | None:
    return model.model_dump(by_alias=True) if model is not None else None


def normalize_metadata(source: SourceStageMetadata) -> StageMetadata:
    extra_conditions = [
        ExtraCondition(
            index=item.index,
            template=item.template,
            unlock_parameters=item.unlock_param,
        )
        for item in source.extra_condition or []
    ]
    extra_info = [
        ExtraStageInfo(
            stage_id=item.stage_id,
            image_id=item.image_id,
            key_item_id=item.key_item_id,
            unlock_description=item.unlock_desc,
        )
        for item in source.extra_info or []
    ]
    return StageMetadata(
        id=source.stage_id,
        name=source.name,
        code=source.code,
        type=source.stage_type,
        difficulty=source.difficulty,
        zone_id=source.zone_id,
        description=source.description,
        level_reference=source.level_id,
        hard_stage_id=source.hard_staged_id,
        main_stage_id=source.main_stage_id,
        six_star_stage_id=source.six_star_stage_id,
        is_story_only=source.is_story_only,
        unlock_conditions=[
            UnlockCondition(
                stage_id=item.stage_id,
                complete_state=item.complete_state,
            )
            for item in source.unlock_condition
        ],
        extra_conditions=extra_conditions,
        extra_info=extra_info,
        danger_level=source.danger_level,
        danger_point=source.danger_point,
    )


def _grid_position(value: Any) -> GridPosition | None:
    if value is None:
        return None
    return GridPosition(row=value.row, col=value.col)


def _vector(value: Any) -> Vector2 | None:
    if value is None:
        return None
    return Vector2(x=value.x, y=value.y)


def _route(source: Any) -> LevelRoute:
    checkpoints = [
        RouteCheckpoint(
            type=item.type,
            time=item.time,
            position=_grid_position(item.position),
            reach_offset=_vector(item.reach_offset),
            randomize_reach_offset=item.randomize_reach_offset,
            reach_distance=item.reach_distance,
        )
        for item in source.checkpoints or []
    ]
    return LevelRoute(
        motion_mode=source.motion_mode,
        start_position=_grid_position(source.start_position),
        end_position=_grid_position(source.end_position),
        spawn_random_range=_vector(source.spawn_random_range),
        spawn_offset=_vector(source.spawn_offset),
        checkpoints=checkpoints,
        allow_diagonal_move=source.allow_diagonal_move,
        visit_every_tile_center=source.visit_every_tile_center,
        visit_every_node_center=source.visit_every_node_center,
        visit_every_check_point=source.visit_every_check_point,
    )


def _defined_value(value: Any) -> Any:
    if isinstance(value, dict) and "m_defined" in value and "m_value" in value:
        return value["m_value"] if value["m_defined"] else None
    return value


def _enemy_database_index(
    enemy_database: dict[str, Any],
) -> dict[str, list[dict[str, Any]]]:
    records: dict[str, list[dict[str, Any]]] = {}
    enemies = enemy_database.get("enemies")
    if not isinstance(enemies, list):
        return records
    for record in enemies:
        if not isinstance(record, dict):
            continue
        key = record.get("Key")
        values = record.get("Value")
        if isinstance(key, str) and isinstance(values, list):
            records[key] = [value for value in values if isinstance(value, dict)]
    return records


def _enemy_from_database(
    enemy_id: str,
    level: int,
    enemy_database_index: dict[str, list[dict[str, Any]]],
) -> EnemyDefinition | None:
    values = enemy_database_index.get(enemy_id)
    if not values:
        return None
    selected = next(
        (value for value in values if value.get("level") == level),
        values[0] if len(values) == 1 else None,
    )
    if selected is None:
        return None
    enemy_data = selected.get("enemyData")
    if not isinstance(enemy_data, dict):
        return None
    attributes = enemy_data.get("attributes")
    normalized_attributes = (
        {key: _defined_value(value) for key, value in attributes.items()}
        if isinstance(attributes, dict)
        else None
    )
    tags = enemy_data.get("enemyTags")
    normalized_tags = (
        [str(tag) for tag in _defined_value(tags)]
        if isinstance(_defined_value(tags), list)
        else []
    )
    skills = enemy_data.get("skills")
    return EnemyDefinition(
        key=enemy_id,
        level=level,
        name=_defined_value(enemy_data.get("name")),
        description=_defined_value(enemy_data.get("description")),
        tags=normalized_tags,
        level_type=_defined_value(enemy_data.get("levelType")),
        attributes=normalized_attributes,
        skills=[skill for skill in skills if isinstance(skill, dict)]
        if isinstance(skills, list)
        else [],
        source="enemy_database",
    )


def normalize_level(
    source: SourceLevel,
    enemy_database: dict[str, Any] | None = None,
) -> tuple[Level, list[str]]:
    diagnostics: list[str] = []
    database_index = _enemy_database_index(enemy_database or {})

    tiles = [
        MapTile(
            tile_key=tile.tile_key,
            height_type=tile.height_type,
            buildable_type=tile.buildable_type,
            passable_mask=tile.passable_mask,
            player_side_mask=tile.player_side_mask,
            blackboard=tile.blackboard,
            effects=tile.effects,
        )
        for tile in source.map_data.tiles or []
    ]

    enemies: list[EnemyDefinition] = []
    for ref in source.enemy_db_refs or []:
        if not ref.use_db:
            diagnostics.append(
                f"Enemy reference {ref.id} is stage-inline data; database resolution was skipped"
            )
            continue
        enemy = _enemy_from_database(ref.id, ref.level, database_index)
        if enemy is None:
            diagnostics.append(
                f"Enemy reference unresolved: id={ref.id}, level={ref.level}"
            )
            continue
        if ref.overwritten_data:
            enemy.stage_overrides = ref.overwritten_data
        enemies.append(enemy)

    for inline in source.enemies or []:
        enemies.append(
            EnemyDefinition(
                key=inline.key,
                level=0,
                name=inline.name,
                description=inline.description,
                tags=inline.enemy_tags or [],
                level_type=inline.level_type,
                attributes=inline.attributes,
                skills=inline.skills or [],
                source="inline",
            )
        )

    enemies.sort(key=lambda enemy: (enemy.key, enemy.level))

    tile_count = len(source.map_data.tiles)
    for row_index, row in enumerate(source.map_data.map or []):
        for col_index, tile_index in enumerate(row):
            if tile_index < 0 or tile_index >= tile_count:
                diagnostics.append(
                    f"Map grid [{row_index}][{col_index}] references missing tile index {tile_index}"
                )

    routes = [_route(route) for route in source.routes or [] if route is not None]
    extra_routes = [
        _route(route) for route in source.extra_routes or [] if route is not None
    ]
    for wave_index, wave in enumerate(source.waves or []):
        for fragment_index, fragment in enumerate(wave.fragments):
            for action_index, action in enumerate(fragment.actions):
                if action.route_index < 0 or action.route_index >= len(routes):
                    diagnostics.append(
                        "Wave "
                        f"{wave_index}/{fragment_index}/{action_index} route_index "
                        f"{action.route_index} is out of range"
                    )

    raw_runes = [rune.model_dump(by_alias=True) for rune in source.runes or []]
    if isinstance(source.optional_runes, dict):
        raw_optional_runes = {
            group: [rune.model_dump(by_alias=True) for rune in runes]
            for group, runes in source.optional_runes.items()
        }
    else:
        raw_optional_runes = [
            rune.model_dump(by_alias=True) for rune in source.optional_runes or []
        ]

    unsupported = UnsupportedMechanics(
        runes=raw_runes,
        optional_runes=raw_optional_runes,
        global_buffs=source.global_buffs,
        branches=source.branches,
        predefines=(
            source.predefines.model_dump(by_alias=True)
            if source.predefines is not None
            else None
        ),
        hard_predefines=(
            source.hard_predefines.model_dump(by_alias=True)
            if source.hard_predefines is not None
            else None
        ),
        opera_config=source.opera_config,
        camera_plugin=source.camera_plugin,
    )
    if any(
        [
            source.runes,
            source.optional_runes,
            source.global_buffs,
            source.branches,
            source.predefines,
            source.hard_predefines,
        ]
    ):
        diagnostics.append(
            "Unsupported mechanics preserved as raw data: runes, optional runes, "
            "global buffs, branches, or predefines"
        )

    waves = [
        LevelWave(
            pre_delay=wave.pre_delay,
            post_delay=wave.post_delay,
            max_time_waiting_for_next_wave=wave.max_time_waiting_for_next_wave,
            fragments=[
                WaveFragment(
                    pre_delay=fragment.pre_delay,
                    actions=[
                        WaveAction(
                            action_type=action.action_type,
                            managed_by_scheduler=action.managed_by_scheduler,
                            key=action.key,
                            count=action.count,
                            pre_delay=action.pre_delay,
                            interval=action.interval,
                            route_index=action.route_index,
                            block_fragment=action.block_fragment,
                            auto_preview_route=action.auto_preview_route,
                            auto_display_enemy_info=action.auto_display_enemy_info,
                            is_unharmful_and_always_count_as_killed=(
                                action.is_unharmful_and_always_count_as_killed
                            ),
                            hidden_group=action.hidden_group,
                            random_spawn_group_key=action.random_spawn_group_key,
                            random_spawn_group_pack_key=(
                                action.random_spawn_group_pack_key
                            ),
                            random_type=action.random_type,
                            refresh_type=action.refresh_type,
                            weight=action.weight,
                            dont_block_wave=action.dont_block_wave,
                            force_block_wave_in_branch=(
                                action.force_block_wave_in_branch
                            ),
                        )
                        for action in fragment.actions
                    ],
                )
                for fragment in wave.fragments
            ],
            advanced_wave_tag=wave.advanced_wave_tag,
        )
        for wave in source.waves or []
    ]

    level = Level(
        level_id=source.level_id,
        map_id=source.map_id,
        rules=LevelRules(
            character_limit=source.options.character_limit,
            max_life_point=source.options.max_life_point,
            initial_deployment_points=source.options.initial_cost,
            max_deployment_points=source.options.max_cost,
            deployment_point_regeneration_time=source.options.cost_increase_time,
            move_multiplier=source.options.move_multiplier,
            steering_enabled=source.options.steering_enabled,
            reachable_check_ignore_start_tile=(
                source.options.reachable_check_ignore_start_tile
            ),
            max_play_time=source.options.max_play_time,
            function_disable_mask=source.options.function_disable_mask,
            training_level=source.options.is_training_level,
            hard_training_level=source.options.is_hard_training_level,
            predefined_cards_selectable=(source.options.is_predefined_cards_selectable),
        ),
        map=MapData(
            grid=source.map_data.map or [],
            tiles=tiles,
            block_edges=source.map_data.block_edges,
            tags=source.map_data.tags,
            effects=source.map_data.effects,
            layer_rects=source.map_data.layer_rects,
        ),
        routes=routes,
        extra_routes=extra_routes,
        waves=waves,
        enemies=enemies,
        restrictions=source.tiles_disallow_to_locate or [],
        excluded_character_ids=source.exclude_char_id_list or [],
        unsupported_mechanics=unsupported,
    )
    return level, diagnostics
