import re
from typing import Any
from urllib.parse import quote

from pydantic import ValidationError

from arknights_stage_compiler.models.normalized.enemy import (
    DefinedValue,
    EnemyBlackboardEntry,
    EnemyDefinition,
    EnemyProfile,
    EnemySkill,
    UnresolvedEnemyReference,
)
from arknights_stage_compiler.models.normalized.level import (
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
from arknights_stage_compiler.models.normalized.operator import (
    MasteryRank,
    Operator,
    OperatorAssets,
    OperatorPhase,
    OperatorSkill,
    SkillRank,
    SkillUnlock,
)
from arknights_stage_compiler.models.normalized.stage_metadata import (
    ExtraCondition,
    ExtraStageInfo,
    StageMetadata,
    UnlockCondition,
)
from arknights_stage_compiler.models.source.source_enemy import (
    SourceDefinedValue,
    SourceEnemyDatabase,
    SourceEnemyDatabaseRecord,
)
from arknights_stage_compiler.models.source.source_level import SourceLevel
from arknights_stage_compiler.models.source.source_operator import (
    SourceCharacter,
    SourceSkill,
)
from arknights_stage_compiler.models.source.source_stage_metadata import (
    SourceStageMetadata,
)

ENEMY_ATTRIBUTE_KEYS = (
    "maxHp",
    "atk",
    "def",
    "magicResistance",
    "cost",
    "blockCnt",
    "moveSpeed",
    "attackSpeed",
    "baseAttackTime",
    "respawnTime",
    "hpRecoveryPerSec",
    "spRecoveryPerSec",
    "maxDeployCount",
    "massLevel",
    "baseForceLevel",
    "tauntLevel",
    "epDamageResistance",
    "epResistance",
    "damageHitratePhysical",
    "damageHitrateMagical",
    "epBreakRecoverSpeed",
    "blockVolume",
    "stunImmune",
    "silenceImmune",
    "sleepImmune",
    "frozenImmune",
    "levitateImmune",
    "disarmedCombatImmune",
    "fearedImmune",
    "palsyImmune",
    "attractImmune",
    "teleportImmune",
    "groundBoundImmune",
)

ENEMY_PROFILE_FIELDS = {
    "prefabKey": "prefab_key",
    "name": "name",
    "description": "description",
    "applyWay": "apply_way",
    "motion": "motion",
    "enemyTags": "enemy_tags",
    "lifePointReduce": "life_point_reduce",
    "levelType": "level_type",
    "rangeRadius": "range_radius",
    "numOfExtraDrops": "num_of_extra_drops",
    "viewRadius": "view_radius",
    "notCountInTotal": "not_count_in_total",
    "talentBlackboard": "talent_blackboard",
    "skills": "skills",
    "spData": "sp_data",
}

ENEMY_REFERENCE_ACTION_TYPES = {"SPAWN", "DISPLAY_ENEMY_INFO", 0, 1, 5}
RANDOMIZED_ENEMY_ACTION_TYPES = {"SPAWN", 0}


def _snake_case(value: str) -> str:
    return re.sub(r"(?<!^)(?=[A-Z])", "_", value).lower()


def _normalize_blackboard_entry(raw: dict[str, Any]) -> EnemyBlackboardEntry:
    known = {"key", "value", "valueStr"}
    return EnemyBlackboardEntry(
        key=str(raw.get("key", "")),
        value=raw.get("value"),
        value_str=raw.get("valueStr"),
        additional_data={key: value for key, value in raw.items() if key not in known},
    )


def _normalize_skill(raw: dict[str, Any]) -> EnemySkill:
    known = {
        "prefabKey",
        "priority",
        "cooldown",
        "initCooldown",
        "spCost",
        "blackboard",
    }
    blackboard = raw.get("blackboard")
    return EnemySkill(
        prefab_key=raw.get("prefabKey"),
        priority=raw.get("priority"),
        cooldown=raw.get("cooldown"),
        initial_cooldown=raw.get("initCooldown"),
        sp_cost=raw.get("spCost"),
        blackboard=(
            [_normalize_blackboard_entry(entry) for entry in blackboard]
            if isinstance(blackboard, list)
            else None
        ),
        additional_data={key: value for key, value in raw.items() if key not in known},
    )


def _source_value(
    source: dict[str, Any],
    source_key: str,
) -> DefinedValue:
    if source_key not in source:
        return DefinedValue(
            source_present=False,
            defined=None,
            source_key=source_key,
        )

    raw = source[source_key]
    if isinstance(raw, dict) and "m_defined" in raw:
        is_defined = raw.get("m_defined")
        if isinstance(is_defined, bool):
            wrapper = SourceDefinedValue.model_validate(
                {"m_defined": is_defined, "m_value": raw.get("m_value")}
            )
            return DefinedValue(
                source_present=True,
                defined=wrapper.m_defined,
                value=wrapper.m_value if wrapper.m_defined else None,
                source_key=source_key,
            )
    return DefinedValue(
        source_present=True,
        defined=None if raw is None else True,
        value=raw,
        source_key=source_key,
    )


def _profile_value(source: dict[str, Any], source_key: str) -> DefinedValue:
    result = _source_value(source, source_key)
    if not result.source_present or result.defined is False:
        return result
    value = result.value
    if source_key in {"skills", "talentBlackboard"} and isinstance(value, list):
        if source_key == "skills":
            value = [_normalize_skill(item) for item in value if isinstance(item, dict)]
        else:
            value = [
                _normalize_blackboard_entry(item)
                for item in value
                if isinstance(item, dict)
            ]
        result.value = value
    return result


def _enemy_profile(source: dict[str, Any]) -> EnemyProfile:
    raw_attributes = source.get("attributes")
    attributes_present = "attributes" in source
    attribute_source = raw_attributes if isinstance(raw_attributes, dict) else {}
    attribute_keys = dict.fromkeys(ENEMY_ATTRIBUTE_KEYS)
    attribute_keys.update(attribute_source)
    attributes = {
        _snake_case(key): _source_value(attribute_source, key) for key in attribute_keys
    }
    profile_fields = {
        model_name: _profile_value(source, source_name)
        for source_name, model_name in ENEMY_PROFILE_FIELDS.items()
    }
    known_fields = {"attributes", *ENEMY_PROFILE_FIELDS}
    additional_data = {
        _snake_case(key): _profile_value(source, key)
        for key in source
        if key not in known_fields
    }
    return EnemyProfile(
        attributes_present=attributes_present,
        attributes=attributes,
        additional_data=additional_data,
        **profile_fields,
    )


def _apply_profile_overrides(
    base: EnemyProfile,
    overrides: EnemyProfile,
    source_path: str | None = None,
) -> tuple[EnemyProfile, list[str]]:
    effective = base.model_copy(deep=True)
    effective.attributes_present = (
        base.attributes_present or overrides.attributes_present
    )
    applied: list[str] = []
    for field_name in ENEMY_PROFILE_FIELDS.values():
        override = getattr(overrides, field_name)
        if override.source_present and override.defined is True:
            setattr(effective, field_name, override.model_copy(deep=True))
            applied.append(f"{source_path}.{field_name}" if source_path else field_name)

    for key, override in overrides.attributes.items():
        if override.source_present and override.defined is True:
            effective.attributes[key] = override.model_copy(deep=True)
            path = f"attributes.{key}"
            applied.append(f"{source_path}.{path}" if source_path else path)

    for key, override in overrides.additional_data.items():
        if override.source_present and override.defined is True:
            effective.additional_data[key] = override.model_copy(deep=True)
            applied.append(f"{source_path}.{key}" if source_path else key)
    return effective, applied


class EnemyDatabaseIndex:
    def __init__(
        self,
        records: dict[str, dict[int, SourceEnemyDatabaseRecord]],
    ) -> None:
        self.records = records


def build_enemy_database_index(
    raw_database: dict[str, Any],
) -> EnemyDatabaseIndex:
    database = SourceEnemyDatabase.model_validate(raw_database)
    records = {
        entry.key: {record.level: record for record in entry.value}
        for entry in database.enemies
    }
    return EnemyDatabaseIndex(records)


def _database_enemy(
    enemy_id: str,
    level: int,
    database: EnemyDatabaseIndex,
    raw_overrides: dict[str, Any] | None = None,
    raw_inline_profile: Any = None,
) -> tuple[EnemyDefinition | None, str | None]:
    records = database.records.get(enemy_id)
    if records is None:
        return None, f"Enemy database has no entry for {enemy_id!r}"
    record = records.get(level)
    if record is None:
        available = ", ".join(str(item) for item in sorted(records))
        return (
            None,
            f"Enemy {enemy_id!r} has no level {level}; available levels: {available}",
        )
    base_profile = _enemy_profile(record.enemy_data)
    stage_overrides = (
        _enemy_profile(raw_overrides) if raw_overrides is not None else None
    )
    stage_inline_profile = (
        _inline_enemy_profile(raw_inline_profile)
        if raw_inline_profile is not None
        else None
    )
    effective_profile = base_profile.model_copy(deep=True)
    applied_overrides: list[str] = []
    if stage_overrides is not None:
        effective_profile, applied_overrides = _apply_profile_overrides(
            base_profile,
            stage_overrides,
        )
    if stage_inline_profile is not None:
        effective_profile, inline_overrides = _apply_profile_overrides(
            effective_profile,
            stage_inline_profile,
            "enemies",
        )
        applied_overrides.extend(inline_overrides)
    return (
        EnemyDefinition(
            key=enemy_id,
            origin="enemy_database",
            source_path="enemy_database",
            database_level=record.level,
            base_profile=base_profile,
            effective_profile=effective_profile,
            stage_overrides=stage_overrides,
            stage_inline_profile=stage_inline_profile,
            applied_overrides=applied_overrides,
        ),
        None,
    )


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
    return GridPosition(
        row=value.row,
        col=value.col,
        additional_data=value.model_extra or {},
    )


def _vector(value: Any) -> Vector2 | None:
    if value is None:
        return None
    return Vector2(x=value.x, y=value.y, additional_data=value.model_extra or {})


def _route(source: Any) -> LevelRoute | None:
    if source is None:
        return None
    checkpoints = (
        [
            RouteCheckpoint(
                type=item.type,
                time=item.time,
                position=_grid_position(item.position),
                reach_offset=_vector(item.reach_offset),
                randomize_reach_offset=item.randomize_reach_offset,
                reach_distance=item.reach_distance,
                additional_data=item.model_extra or {},
            )
            for item in source.checkpoints
        ]
        if source.checkpoints is not None
        else None
    )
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
        additional_data=source.model_extra or {},
    )


def _inline_enemy(source: Any) -> EnemyDefinition:
    profile = _inline_enemy_profile(source)
    return EnemyDefinition(
        key=source.key,
        origin="stage_inline",
        source_path="enemies",
        base_profile=profile,
        effective_profile=profile.model_copy(deep=True),
    )


def _inline_enemy_profile(source: Any) -> EnemyProfile:
    return _enemy_profile(
        source.model_dump(by_alias=True, exclude_unset=True, exclude={"key"})
    )


def _inline_reference_enemy(
    enemy_id: str,
    raw_profile: dict[str, Any],
    inline_profile: Any = None,
) -> EnemyDefinition:
    profile = _enemy_profile(raw_profile)
    stage_inline_profile = (
        _inline_enemy_profile(inline_profile) if inline_profile is not None else None
    )
    effective_profile = profile.model_copy(deep=True)
    applied_overrides: list[str] = []
    if stage_inline_profile is not None:
        effective_profile, applied_overrides = _apply_profile_overrides(
            effective_profile,
            stage_inline_profile,
            "enemies",
        )
    return EnemyDefinition(
        key=enemy_id,
        origin="stage_inline",
        source_path="enemyDbRefs.overwrittenData",
        base_profile=profile,
        effective_profile=effective_profile,
        stage_inline_profile=stage_inline_profile,
        applied_overrides=applied_overrides,
    )


def normalize_level(
    source: SourceLevel,
    enemy_database: dict[str, Any] | EnemyDatabaseIndex | None = None,
    stage_id: str | None = None,
) -> tuple[Level, list[str]]:
    diagnostics: list[str] = []
    database_index = (
        enemy_database
        if isinstance(enemy_database, EnemyDatabaseIndex)
        else build_enemy_database_index(enemy_database)
        if enemy_database is not None
        else EnemyDatabaseIndex({})
    )

    tiles = (
        [
            MapTile(
                tile_key=tile.tile_key,
                height_type=tile.height_type,
                buildable_type=tile.buildable_type,
                passable_mask=tile.passable_mask,
                player_side_mask=tile.player_side_mask,
                blackboard=tile.blackboard,
                effects=tile.effects,
                additional_data=tile.model_extra or {},
            )
            for tile in source.map_data.tiles or []
        ]
        if source.map_data.tiles is not None
        else None
    )

    enemies: list[EnemyDefinition] = []
    unresolved_enemies: list[UnresolvedEnemyReference] = []
    inline_enemies = {enemy.key: enemy for enemy in source.enemies or []}
    for ref in source.enemy_db_refs or []:
        if not ref.use_db:
            inline = inline_enemies.get(ref.id)
            if ref.overwritten_data is not None:
                if inline is not None:
                    diagnostics.append(
                        f"Stage {stage_id or '<unknown>'}: enemy {ref.id!r} has both "
                        "enemyDbRefs.overwrittenData and enemies definitions; both "
                        "are preserved, with enemies applied last because source "
                        "precedence is not verified"
                    )
                enemies.append(
                    _inline_reference_enemy(
                        ref.id,
                        ref.overwritten_data,
                        inline,
                    )
                )
            elif inline is None:
                reason = "Stage-inline enemy reference has no matching level enemy"
                unresolved_enemies.append(
                    UnresolvedEnemyReference(
                        key=ref.id,
                        requested_level=ref.level,
                        origin="stage_inline",
                        reason=reason,
                    )
                )
                diagnostics.append(
                    f"Stage {stage_id or '<unknown>'}: {reason}: {ref.id}"
                )
            else:
                enemies.append(_inline_enemy(inline))
            continue

        enemy, error = _database_enemy(
            ref.id,
            ref.level,
            database_index,
            ref.overwritten_data,
            inline_enemies.get(ref.id),
        )
        if enemy is None:
            reason = error or "Unknown enemy database resolution failure"
            unresolved_enemies.append(
                UnresolvedEnemyReference(
                    key=ref.id,
                    requested_level=ref.level,
                    origin="enemy_database",
                    reason=reason,
                )
            )
            diagnostics.append(f"Stage {stage_id or '<unknown>'}: {reason}")
            continue
        if ref.overwritten_data is not None and ref.id in inline_enemies:
            diagnostics.append(
                f"Stage {stage_id or '<unknown>'}: enemy {ref.id!r} has both "
                "enemyDbRefs.overwrittenData and enemies definitions; both are "
                "preserved, with enemies applied last because source precedence "
                "is not verified"
            )
        enemies.append(enemy)

    for inline in source.enemies or []:
        if not any(
            enemy.key == inline.key
            and (
                enemy.stage_inline_profile is not None or enemy.source_path == "enemies"
            )
            for enemy in enemies
        ):
            enemies.append(_inline_enemy(inline))

    enemies.sort(key=lambda enemy: (enemy.key, enemy.database_level or -1))

    tile_count = len(source.map_data.tiles or [])
    for row_index, row in enumerate(source.map_data.map or []):
        for col_index, tile_index in enumerate(row):
            if tile_index < 0 or tile_index >= tile_count:
                diagnostics.append(
                    f"Map grid [{row_index}][{col_index}] references missing tile index {tile_index}"
                )

    routes = (
        [_route(route) for route in source.routes]
        if source.routes is not None
        else None
    )
    extra_routes = (
        [_route(route) for route in source.extra_routes]
        if source.extra_routes is not None
        else None
    )
    route_slot_count = len(source.routes) if source.routes is not None else 0
    extra_route_slot_count = (
        len(source.extra_routes) if source.extra_routes is not None else 0
    )
    exported_enemy_keys = {enemy.key for enemy in enemies}
    for wave_index, wave in enumerate(source.waves or []):
        for fragment_index, fragment in enumerate(wave.fragments):
            for action_index, action in enumerate(fragment.actions):
                if action.route_index < 0 or action.route_index >= route_slot_count:
                    diagnostics.append(
                        f"Stage {stage_id or '<unknown>'}: wave {wave_index}, "
                        f"fragment {fragment_index}, action {action_index} "
                        f"references route index {action.route_index}; "
                        f"routes has {route_slot_count} slots and "
                        f"extraRoutes has {extra_route_slot_count} slots"
                        ". routeIndex is validated against routes only"
                    )
                # Null entries are real positional slots in the upstream data.
                if action.action_type not in ENEMY_REFERENCE_ACTION_TYPES:
                    continue
                if (
                    not action.key
                    and action.action_type in RANDOMIZED_ENEMY_ACTION_TYPES
                    and action.random_spawn_group_key
                ):
                    continue
                if action.key not in exported_enemy_keys:
                    diagnostics.append(
                        f"Stage {stage_id or '<unknown>'}: wave {wave_index}, "
                        f"fragment {fragment_index}, action {action_index} "
                        f"({action.action_type!r}) references enemy "
                        f"{action.key!r}, which is not exported for this stage"
                    )

    raw_runes = (
        [rune.model_dump(by_alias=True) for rune in source.runes]
        if source.runes is not None
        else None
    )
    if source.optional_runes is None:
        raw_optional_runes = None
    elif isinstance(source.optional_runes, dict):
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
        additional_source_data={
            **(source.model_extra or {}),
            **{
                alias: getattr(source, field_name)
                for field_name, alias in (
                    ("bgm_event", "bgmEvent"),
                    ("environment_se", "environmentSe"),
                    ("random_seed", "randomSeed"),
                )
                if field_name in source.model_fields_set
            },
        },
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
                            additional_data=action.model_extra or {},
                        )
                        for action in fragment.actions
                    ],
                    additional_data=fragment.model_extra or {},
                )
                for fragment in wave.fragments
            ],
            advanced_wave_tag=wave.advanced_wave_tag,
            additional_data=wave.model_extra or {},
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
            additional_data=source.options.model_dump(
                by_alias=True,
                exclude_unset=True,
                exclude={
                    "character_limit",
                    "max_life_point",
                    "initial_cost",
                    "max_cost",
                    "cost_increase_time",
                    "move_multiplier",
                    "steering_enabled",
                    "reachable_check_ignore_start_tile",
                    "is_training_level",
                    "is_hard_training_level",
                    "is_predefined_cards_selectable",
                    "max_play_time",
                    "function_disable_mask",
                },
            ),
        ),
        map=MapData(
            grid=source.map_data.map,
            tiles=tiles,
            block_edges=source.map_data.block_edges,
            tags=source.map_data.tags,
            effects=source.map_data.effects,
            layer_rects=source.map_data.layer_rects,
            additional_data=source.map_data.model_extra or {},
        ),
        routes=routes,
        extra_routes=extra_routes,
        waves=waves if source.waves is not None else None,
        enemies=enemies,
        unresolved_enemies=unresolved_enemies,
        restrictions=source.tiles_disallow_to_locate,
        excluded_character_ids=source.exclude_char_id_list,
        unsupported_mechanics=unsupported,
    )
    return level, diagnostics


PLAYABLE_PROFESSIONS = {
    "WARRIOR",
    "SNIPER",
    "TANK",
    "MEDIC",
    "SUPPORT",
    "CASTER",
    "SPECIAL",
    "PIONEER",
}
DEPLOYABLE_POSITIONS = {"MELEE", "RANGED", "ALL"}


def is_playable_operator(character: SourceCharacter) -> bool:
    return (
        character.profession in PLAYABLE_PROFESSIONS
        and character.position in DEPLOYABLE_POSITIONS
        and bool(character.phases)
    )


def normalize_operators(
    raw_characters: dict[str, Any],
    raw_skills: dict[str, Any],
    avatar_names: set[str] | None = None,
    skill_names: set[str] | None = None,
    asset_commit: str | None = None,
    avatar_listing_status: str | None = None,
    skill_listing_status: str | None = None,
) -> tuple[list[Operator], list[str], list[str], list[str]]:
    avatar_listing_status = avatar_listing_status or (
        "complete" if avatar_names is not None else "unresolved"
    )
    skill_listing_status = skill_listing_status or (
        "complete" if skill_names is not None else "unresolved"
    )
    full_commit = asset_commit is not None and re.fullmatch(
        r"[0-9a-fA-F]{40}", asset_commit
    )
    character_entries: list[tuple[str, SourceCharacter]] = []
    diagnostics: list[str] = []
    operator_ids: list[str] = []
    skipped_ids: list[str] = []

    for operator_id, raw_character in raw_characters.items():
        if not isinstance(raw_character, dict):
            diagnostics.append(
                f"Operator {operator_id}: character record is not a JSON object"
            )
            continue
        try:
            character = SourceCharacter.model_validate(raw_character)
        except ValidationError as exc:
            diagnostics.append(
                f"Operator {operator_id}: invalid character record: {exc}"
            )
            continue
        if not is_playable_operator(character):
            skipped_ids.append(str(operator_id))
            diagnostics.append(
                f"Operator {operator_id}: skipped non-operator record "
                f"(profession={character.profession!r}, "
                f"position={character.position!r}, "
                f"phases={len(character.phases)})"
            )
            continue
        character_entries.append((str(operator_id), character))

    operators: list[Operator] = []
    for operator_id, character in character_entries:
        rarity_match = re.fullmatch(r"TIER_(\d+)", character.rarity)
        if rarity_match:
            rarity = int(rarity_match.group(1))
        else:
            rarity = -1
            diagnostics.append(
                f"Operator {operator_id}: unmapped rarity {character.rarity!r}"
            )

        skills: list[OperatorSkill] = []
        for skill_index, source_skill_ref in enumerate(character.skills or [], start=1):
            skill_id = source_skill_ref.skill_id
            raw_skill = raw_skills.get(skill_id)
            source_skill: SourceSkill | None = None
            if isinstance(raw_skill, dict):
                try:
                    source_skill = SourceSkill.model_validate(raw_skill)
                except ValidationError as exc:
                    diagnostics.append(
                        f"Operator {operator_id}, skill {skill_id}: "
                        f"invalid skill record: {exc}"
                    )

            levels = source_skill.levels if source_skill is not None else None
            mastery_count = len(source_skill_ref.level_up_cost_cond or [])
            normal_count = (
                max(len(levels or []) - mastery_count, 0) if levels is not None else 0
            )
            normal_ranks: list[SkillRank] = []
            mastery_ranks: list[MasteryRank] = []
            for rank_index in range(normal_count):
                level = levels[rank_index] if levels is not None else None
                normal_ranks.append(
                    SkillRank(
                        rank_index=rank_index + 1,
                        name=level.name if level is not None else None,
                        description=level.description if level is not None else None,
                    )
                )
            for mastery_index in range(mastery_count):
                level_index = normal_count + mastery_index
                level = (
                    levels[level_index]
                    if levels and level_index < len(levels)
                    else None
                )
                cost = (source_skill_ref.level_up_cost_cond or [])[mastery_index]
                unlock = (
                    SkillUnlock(
                        phase=cost.unlock_cond.phase, level=cost.unlock_cond.level
                    )
                    if cost.unlock_cond is not None
                    else None
                )
                mastery_ranks.append(
                    MasteryRank(
                        mastery_index=mastery_index + 1,
                        name=level.name if level is not None else None,
                        description=level.description if level is not None else None,
                        unlock=unlock,
                    )
                )

            if source_skill is None:
                diagnostics.append(
                    f"Operator {operator_id}, skill {skill_id}: "
                    "skill ID is unresolved or invalid in skill_table.json"
                )
            first_level = (levels or [None])[0]
            name = first_level.name if first_level is not None else None
            description = first_level.description if first_level is not None else None

            icon_url: str | None = None
            if (
                skill_names is not None
                and skill_listing_status == "complete"
                and full_commit
            ):
                candidate = f"skill_icon_{skill_id}.png"
                if candidate in skill_names:
                    icon_url = (
                        "https://raw.githubusercontent.com/HellaOrg/HellaAssets/"
                        f"{asset_commit.lower()}/operator/skills/"
                        f"{quote(candidate, safe='')}"
                    )

            unlock = source_skill_ref.unlock_cond
            skills.append(
                OperatorSkill(
                    skill_index=skill_index,
                    skill_id=skill_id,
                    name=name,
                    description=description,
                    unlock=SkillUnlock(
                        phase=unlock.phase,
                        level=unlock.level,
                    ),
                    normal_ranks=normal_ranks,
                    mastery_ranks=mastery_ranks,
                    icon_url=icon_url,
                )
            )

        avatar_url: str | None = None
        if (
            avatar_names is not None
            and avatar_listing_status == "complete"
            and full_commit
        ):
            avatar_name = f"{operator_id}.png"
            if avatar_name in avatar_names:
                avatar_url = (
                    "https://raw.githubusercontent.com/HellaOrg/HellaAssets/"
                    f"{asset_commit.lower()}/operator/avatars/"
                    f"{quote(avatar_name, safe='')}"
                )

        operators.append(
            Operator(
                schema_version=1,
                operator_id=operator_id,
                name=character.name,
                appellation=character.appellation,
                rarity=rarity,
                profession=character.profession,
                sub_profession_id=character.sub_profession_id,
                position=character.position,
                tags=character.tag_list or [],
                phases=[
                    OperatorPhase(
                        phase_index=phase_index,
                        max_level=phase.max_level,
                    )
                    for phase_index, phase in enumerate(character.phases)
                ],
                skills=skills,
                assets=OperatorAssets(avatar_url=avatar_url),
            )
        )
        operator_ids.append(operator_id)

    return operators, operator_ids, skipped_ids, diagnostics
