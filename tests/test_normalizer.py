import pytest
from pydantic import ValidationError

from arknights_stage_compiler.models.source.source_level import SourceLevel
from arknights_stage_compiler.models.source.source_stage_metadata import (
    SourceStageMetadata,
)
from arknights_stage_compiler.parser.normalizer import (
    normalize_level,
    normalize_metadata,
)


def source_metadata() -> SourceStageMetadata:
    return SourceStageMetadata.model_validate(
        {
            "stageType": "MAIN",
            "difficulty": "NORMAL",
            "performanceStageFlag": "NORMAL_STAGE",
            "diffGroup": "NONE",
            "unlockCondition": [],
            "stageId": "main_01",
            "levelId": "obt/main/level_main_01",
            "zoneId": "main_0",
            "code": "1-1",
            "name": "Stage",
            "description": "Description",
            "hardStagedId": None,
            "sixStarStageId": None,
            "dangerLevel": "LV.1",
            "dangerPoint": 10.0,
            "loadingPicId": None,
            "battleFinishLoadingPicId": None,
            "canPractice": True,
            "canBattleReplay": True,
            "apCost": 6,
            "apFailReturn": 3,
            "maxSlot": 12,
            "etItemId": None,
            "etCost": 0,
            "etFailReturn": 0,
            "etButtonStyle": None,
            "apProtectTimes": 0,
            "diamondOnceDrop": 0,
            "practiceTicketCost": 0,
            "dailyStageDifficulty": 0,
            "expGain": 100,
            "goldGain": 100,
            "loseExpGain": 0,
            "loseGoldGain": 0,
            "passFavor": 10,
            "completeFavor": 10,
            "slProgress": 0,
            "displayMainItem": None,
            "hilightMark": False,
            "bossMark": False,
            "isPredefined": False,
            "isHardPredefined": False,
            "isSkillSelectablePredefined": False,
            "isStoryOnly": False,
            "appearanceStyle": "NORMAL",
            "stageDropInfo": {},
            "levelMapId": None,
            "canUseCharm": True,
            "canUseTech": True,
            "canUseTrapTool": True,
            "canUseBattlePerformance": True,
            "canUseFirework": True,
            "canMultipleBattle": True,
            "startButtonOverrideId": None,
            "isStagePatch": False,
            "mainStageId": "main_01",
            "extraCondition": None,
            "extraInfo": None,
            "sixStarBaseDesc": None,
            "sixStarDisplayRewardList": None,
            "advancedRuneIdList1": [],
            "advancedRuneIdList2": [],
            "useSpecialSizeMapPreview": False,
        }
    )


def source_level() -> SourceLevel:
    return SourceLevel.model_validate(
        {
            "options": {
                "characterLimit": 8,
                "maxLifePoint": 20,
                "initialCost": 10,
                "maxCost": 99,
                "costIncreaseTime": 1.0,
                "moveMultiplier": 0.5,
                "steeringEnabled": True,
                "reachableCheckIgnoreStartTile": False,
                "isTrainingLevel": False,
                "isHardTrainingLevel": False,
                "isPredefinedCardsSelectable": False,
                "displayRestTime": False,
                "maxPlayTime": -1.0,
                "functionDisableMask": "NONE",
            },
            "levelId": None,
            "mapId": None,
            "mapData": {
                "map": [[0]],
                "tiles": [
                    {
                        "tileKey": "tile_floor",
                        "heightType": "LOWLAND",
                        "buildableType": "MELEE",
                        "passableMask": "ALL",
                        "playerSideMask": "ALL",
                    }
                ],
            },
            "runes": [
                {
                    "difficultyMask": "NORMAL",
                    "key": "env_gbuff_new",
                    "professionMask": "ALL",
                    "buildableMask": "ALL",
                    "blackboard": [],
                }
            ],
            "routes": [
                {
                    "motionMode": 0,
                    "startPosition": {"row": 0, "col": 0},
                    "endPosition": {"row": 0, "col": 0},
                    "checkpoints": [],
                    "allowDiagonalMove": False,
                    "visitEveryTileCenter": False,
                    "visitEveryNodeCenter": False,
                    "visitEveryCheckPoint": False,
                }
            ],
            "enemyDbRefs": [
                {
                    "useDb": True,
                    "id": "enemy_10001",
                    "level": 0,
                    "overwrittenData": None,
                }
            ],
            "waves": [
                {
                    "preDelay": 0,
                    "postDelay": 0,
                    "maxTimeWaitingForNextWave": 0,
                    "fragments": [
                        {
                            "preDelay": 0,
                            "actions": [
                                {
                                    "actionType": "SPAWN",
                                    "managedByScheduler": False,
                                    "key": "enemy_10001",
                                    "count": 1,
                                    "preDelay": 0,
                                    "interval": 1,
                                    "routeIndex": 0,
                                    "blockFragment": False,
                                    "autoPreviewRoute": False,
                                    "autoDisplayEnemyInfo": True,
                                    "isUnharmfulAndAlwaysCountAsKilled": False,
                                    "randomType": "NORMAL",
                                    "refreshType": "ALWAYS",
                                    "weight": 1,
                                    "dontBlockWave": False,
                                    "forceBlockWaveInBranch": False,
                                }
                            ],
                        }
                    ],
                }
            ],
        }
    )


def enemy_database() -> dict:
    return {
        "enemies": [
            {
                "Key": "enemy_10001",
                "Value": [
                    {
                        "level": 0,
                        "enemyData": {
                            "name": {"m_defined": True, "m_value": "Enemy"},
                            "description": {
                                "m_defined": True,
                                "m_value": "Description",
                            },
                            "enemyTags": {"m_defined": True, "m_value": ["infection"]},
                            "levelType": {"m_defined": True, "m_value": "NORMAL"},
                            "attributes": {
                                "maxHp": {"m_defined": True, "m_value": 1000}
                            },
                            "skills": [],
                        },
                    }
                ],
            }
        ]
    }


def test_normalize_metadata() -> None:
    normalized = normalize_metadata(source_metadata())

    assert normalized.id == "main_01"
    assert normalized.level_reference == "obt/main/level_main_01"
    assert normalized.extra_conditions == []
    assert normalized.danger_point == 10.0


def test_normalize_level_resolves_enemy_database_reference() -> None:
    level, diagnostics = normalize_level(source_level(), enemy_database())

    assert level.rules.character_limit == 8
    assert level.map.grid == [[0]]
    assert level.map.tiles[0].tile_key == "tile_floor"
    assert level.routes[0].checkpoints == []
    assert level.waves[0].fragments[0].actions[0].route_index == 0
    enemy = level.enemies[0]
    assert enemy.key == "enemy_10001"
    assert enemy.origin == "enemy_database"
    assert enemy.database_level == 0
    assert enemy.effective_profile.name.value == "Enemy"
    assert enemy.effective_profile.enemy_tags.value == ["infection"]
    assert enemy.effective_profile.attributes["max_hp"].value == 1000
    assert any("raw data" in diagnostic for diagnostic in diagnostics)


def test_normalize_level_reports_unresolved_enemy_and_bad_route() -> None:
    level_source = source_level()
    level_source.enemy_db_refs[0].id = "missing_enemy"
    level_source.waves[0].fragments[0].actions[0].route_index = 9
    level_source.waves[0].fragments[0].actions.append(
        level_source.waves[0]
        .fragments[0]
        .actions[0]
        .model_copy(update={"route_index": -1})
    )

    level, diagnostics = normalize_level(level_source, enemy_database())

    assert any("Enemy database has no entry" in item for item in diagnostics)
    assert any("route index 9" in item for item in diagnostics)
    assert any("route index -1" in item for item in diagnostics)
    assert level.unresolved_enemies[0].requested_level == 0


def test_route_index_to_null_slot_preserves_slot_without_false_error() -> None:
    raw = source_level().model_dump(by_alias=True)
    raw["routes"] = [None]
    raw["waves"][0]["fragments"][0]["actions"][0]["routeIndex"] = 0

    level, diagnostics = normalize_level(
        SourceLevel.model_validate(raw), enemy_database()
    )

    assert level.routes == [None]
    assert not any("route index 0" in item for item in diagnostics)


@pytest.mark.parametrize(
    "action_type",
    ["SPAWN", "DISPLAY_ENEMY_INFO", 0, 1, 5],
)
def test_missing_enemy_key_is_reported_with_wave_coordinates(
    action_type: str | int,
) -> None:
    raw = source_level().model_dump(by_alias=True)
    action = raw["waves"][0]["fragments"][0]["actions"][0]
    action["actionType"] = action_type
    action["key"] = "missing_enemy"

    _, diagnostics = normalize_level(
        SourceLevel.model_validate(raw),
        enemy_database(),
        stage_id="main_01",
    )

    assert any(
        "Stage main_01: wave 0, fragment 0, action 0" in item
        and "references enemy 'missing_enemy'" in item
        and repr(action_type) in item
        for item in diagnostics
    )


def test_non_enemy_action_does_not_require_enemy_definition() -> None:
    raw = source_level().model_dump(by_alias=True)
    action = raw["waves"][0]["fragments"][0]["actions"][0]
    action["actionType"] = "PLAY_BGM"
    action["key"] = "stage_theme"

    _, diagnostics = normalize_level(SourceLevel.model_validate(raw), enemy_database())

    assert not any("references enemy" in item for item in diagnostics)


def test_missing_required_map_field_is_rejected() -> None:
    raw = source_level().model_dump(by_alias=True)
    del raw["mapData"]["map"]

    with pytest.raises(ValidationError, match="map"):
        SourceLevel.model_validate(raw)


def test_unknown_map_tile_level_and_option_properties_are_preserved() -> None:
    raw = source_level().model_dump(by_alias=True)
    raw["unrecognizedLevelFlag"] = {"enabled": True}
    raw["options"]["unrecognizedOption"] = "retained"
    raw["options"]["configBlackBoard"] = {"battle_rule": 1}
    raw["options"]["displayRestTime"] = False
    raw["mapData"]["unrecognizedMapProperty"] = {"kind": "future"}
    raw["mapData"]["tiles"][0]["unrecognizedTileProperty"] = [1, 2]
    raw["routes"][0]["startPosition"]["unrecognizedCoordinateProperty"] = "kept"
    raw["routes"][0]["spawnOffset"] = {
        "x": 1.0,
        "y": 2.0,
        "unrecognizedVectorProperty": "kept",
    }
    raw["bgmEvent"] = "stage_bgm"
    raw["environmentSe"] = "stage_ambience"
    raw["randomSeed"] = 42

    level, _ = normalize_level(SourceLevel.model_validate(raw), enemy_database())

    assert level.map.additional_data["unrecognizedMapProperty"] == {"kind": "future"}
    assert level.map.tiles[0].additional_data["unrecognizedTileProperty"] == [1, 2]
    assert (
        level.routes[0].start_position.additional_data["unrecognizedCoordinateProperty"]
        == "kept"
    )
    assert (
        level.routes[0].spawn_offset.additional_data["unrecognizedVectorProperty"]
        == "kept"
    )
    assert level.rules.additional_data["unrecognizedOption"] == "retained"
    assert "characterLimit" not in level.rules.additional_data
    assert level.rules.additional_data["configBlackBoard"] == {"battle_rule": 1}
    assert level.rules.additional_data["displayRestTime"] is False
    assert level.unsupported_mechanics.additional_source_data[
        "unrecognizedLevelFlag"
    ] == {"enabled": True}
    assert level.unsupported_mechanics.additional_source_data["bgmEvent"] == "stage_bgm"
    assert level.unsupported_mechanics.additional_source_data["environmentSe"] == (
        "stage_ambience"
    )
    assert level.unsupported_mechanics.additional_source_data["randomSeed"] == 42


def test_nullable_and_empty_map_wave_and_mechanic_collections_are_distinct() -> None:
    raw = source_level().model_dump(by_alias=True)
    raw["mapData"]["map"] = None
    raw["mapData"]["tiles"] = None
    raw["routes"] = None
    raw["extraRoutes"] = []
    raw["waves"] = None
    raw["tilesDisallowToLocate"] = None
    raw["excludeCharIdList"] = []
    raw["runes"] = None
    raw["optionalRunes"] = []

    null_level, _ = normalize_level(SourceLevel.model_validate(raw), enemy_database())

    assert null_level.map.grid is None
    assert null_level.map.tiles is None
    assert null_level.routes is None
    assert null_level.extra_routes == []
    assert null_level.waves is None
    assert null_level.restrictions is None
    assert null_level.excluded_character_ids == []
    assert null_level.unsupported_mechanics.runes is None
    assert null_level.unsupported_mechanics.optional_runes == []

    raw["mapData"]["map"] = []
    raw["mapData"]["tiles"] = []
    raw["routes"] = []
    raw["waves"] = []
    raw["tilesDisallowToLocate"] = []
    raw["runes"] = []
    empty_level, _ = normalize_level(SourceLevel.model_validate(raw), enemy_database())

    assert empty_level.map.grid == []
    assert empty_level.map.tiles == []
    assert empty_level.routes == []
    assert empty_level.waves == []
    assert empty_level.restrictions == []
    assert empty_level.unsupported_mechanics.runes == []


def wrapped(value: object, defined: bool = True) -> dict:
    return {"m_defined": defined, "m_value": value}


def database_profile(
    level: int,
    *,
    name: str,
    attributes: dict,
    skills: list | None,
    enemy_tags: dict | None = None,
) -> dict:
    return {
        "level": level,
        "enemyData": {
            "name": wrapped(name),
            "description": wrapped(f"{name} description"),
            "prefabKey": wrapped(f"prefab_{level}"),
            "attributes": attributes,
            "applyWay": wrapped("MELEE"),
            "motion": wrapped("WALK"),
            "enemyTags": enemy_tags or wrapped(["infection"]),
            "lifePointReduce": wrapped(1),
            "levelType": wrapped("NORMAL"),
            "rangeRadius": wrapped(0.0),
            "numOfExtraDrops": wrapped(0),
            "viewRadius": wrapped(1.0),
            "notCountInTotal": wrapped(False),
            "talentBlackboard": [
                {"key": "talent_key", "value": 0.0, "valueStr": "talent text"}
            ],
            "skills": skills,
            "spData": {
                "spType": "INCREASE_WHEN_ATTACK",
                "maxSp": 3,
                "initSp": 0,
                "increment": 1.0,
            },
        },
    }


def make_database(records: list[dict]) -> dict:
    return {"enemies": [{"Key": "enemy_profile", "Value": records}]}


def test_enemy_attribute_definedness_preserves_false_zero_and_missing() -> None:
    source = source_level()
    source.enemy_db_refs[0].id = "enemy_profile"
    attributes = {
        "maxHp": wrapped(0),
        "atk": wrapped(0),
        "blockCnt": wrapped(0),
        "stunImmune": wrapped(True),
        "silenceImmune": wrapped(False),
        "sleepImmune": wrapped(False, defined=False),
    }
    db = make_database(
        [
            database_profile(
                0,
                name="Definedness",
                attributes=attributes,
                skills=[],
            )
        ]
    )

    level, _ = normalize_level(source, db)
    output = level.enemies[0].effective_profile

    assert output.attributes["stun_immune"].defined is True
    assert output.attributes["stun_immune"].value is True
    assert output.attributes["silence_immune"].defined is True
    assert output.attributes["silence_immune"].value is False
    assert output.attributes["sleep_immune"].defined is False
    assert output.attributes["sleep_immune"].value is None
    assert output.attributes["max_hp"].defined is True
    assert output.attributes["max_hp"].value == 0
    assert output.attributes["atk"].value == 0
    assert output.attributes["block_cnt"].defined is True
    assert output.attributes["block_cnt"].value == 0
    assert output.attributes["max_deploy_count"].source_present is False
    assert output.attributes["max_deploy_count"].defined is None

    attributes["blockCnt"] = wrapped(0, defined=False)
    level, _ = normalize_level(
        source,
        make_database(
            [
                database_profile(
                    0, name="Undefined block", attributes=attributes, skills=[]
                )
            ]
        ),
    )
    undefined_block = level.enemies[0].effective_profile.attributes["block_cnt"]
    assert undefined_block.source_present is True
    assert undefined_block.defined is False
    assert undefined_block.value is None


def test_enemy_profiles_preserve_behavior_skills_and_blackboards() -> None:
    source = source_level()
    source.enemy_db_refs[0].id = "enemy_profile"
    skills = [
        {
            "prefabKey": "skill_prefab",
            "priority": 2,
            "cooldown": 5.0,
            "initCooldown": 1.0,
            "spCost": 3,
            "blackboard": [{"key": "scale", "value": 0.0, "valueStr": "string value"}],
        }
    ]
    db = make_database(
        [
            database_profile(
                0,
                name="Level zero",
                attributes={"maxHp": wrapped(10)},
                skills=None,
                enemy_tags=wrapped(None, defined=False),
            ),
            database_profile(
                1,
                name="Level one",
                attributes={"maxHp": wrapped(0)},
                skills=skills,
            ),
        ]
    )
    source.enemy_db_refs[0].level = 1

    level, _ = normalize_level(source, db)
    profile = level.enemies[0].effective_profile

    assert level.enemies[0].database_level == 1
    assert profile.name.value == "Level one"
    assert profile.description.value == "Level one description"
    assert profile.prefab_key.value == "prefab_1"
    assert profile.apply_way.value == "MELEE"
    assert profile.motion.value == "WALK"
    assert profile.life_point_reduce.value == 1
    assert profile.enemy_tags.value == ["infection"]
    assert profile.range_radius.value == 0.0
    assert profile.view_radius.value == 1.0
    assert profile.not_count_in_total.value is False
    assert profile.talent_blackboard.value[0].value_str == "talent text"
    assert profile.skills.value[0].prefab_key == "skill_prefab"
    assert profile.skills.value[0].initial_cooldown == 1.0
    assert profile.skills.value[0].blackboard[0].value == 0.0
    assert profile.skills.value[0].blackboard[0].value_str == "string value"
    assert profile.sp_data.value["maxSp"] == 3


def test_invalid_enemy_level_does_not_fall_back() -> None:
    source = source_level()
    source.enemy_db_refs[0].id = "enemy_profile"
    source.enemy_db_refs[0].level = 3
    db = make_database(
        [
            database_profile(
                0,
                name="Only level zero",
                attributes={},
                skills=None,
            )
        ]
    )

    level, diagnostics = normalize_level(source, db, stage_id="example")

    assert level.enemies == []
    assert level.unresolved_enemies[0].requested_level == 3
    assert "available levels: 0" in level.unresolved_enemies[0].reason
    assert any("Stage example" in item for item in diagnostics)


def test_stage_overrides_apply_only_defined_values_and_keep_base() -> None:
    source = source_level()
    source.enemy_db_refs[0].id = "enemy_profile"
    source.enemy_db_refs[0].overwritten_data = {
        "name": wrapped("ignored", defined=False),
        "attributes": {
            "maxHp": wrapped(0),
            "atk": wrapped(999, defined=False),
        },
    }
    db = make_database(
        [
            database_profile(
                0,
                name="Base name",
                attributes={"maxHp": wrapped(150), "atk": wrapped(20)},
                skills=None,
            )
        ]
    )

    level, _ = normalize_level(source, db)
    enemy = level.enemies[0]

    assert enemy.base_profile.name.value == "Base name"
    assert enemy.effective_profile.name.value == "Base name"
    assert enemy.base_profile.attributes["max_hp"].value == 150
    assert enemy.effective_profile.attributes["max_hp"].value == 0
    assert enemy.effective_profile.attributes["atk"].value == 20
    assert enemy.stage_overrides is not None
    assert enemy.stage_overrides.attributes["max_hp"].defined is True
    assert enemy.stage_overrides.attributes["atk"].defined is False
    assert "attributes.max_hp" in enemy.applied_overrides


def test_level_enemy_definition_overrides_matching_database_reference() -> None:
    raw = source_level().model_dump(by_alias=True)
    raw["enemyDbRefs"][0]["id"] = "enemy_profile"
    raw["enemyDbRefs"][0]["overwrittenData"] = {"attributes": {"atk": wrapped(50)}}
    raw["enemies"] = [
        {
            "key": "enemy_profile",
            "name": None,
            "attributes": {"maxHp": 2000, "atk": 0, "stunImmune": False},
            "applyWay": "MELEE",
            "enemyTags": None,
            "skills": [],
        }
    ]
    source = SourceLevel.model_validate(raw)
    db = make_database(
        [
            database_profile(
                0,
                name="Database name",
                attributes={
                    "maxHp": wrapped(1000),
                    "atk": wrapped(100),
                    "stunImmune": wrapped(True),
                },
                skills=[{"prefabKey": "database_skill"}],
            )
        ]
    )

    level, diagnostics = normalize_level(source, db)

    assert len(level.enemies) == 1
    enemy = level.enemies[0]
    assert enemy.origin == "enemy_database"
    assert enemy.stage_inline_profile is not None
    assert enemy.base_profile.attributes["max_hp"].value == 1000
    assert enemy.effective_profile.attributes["max_hp"].value == 2000
    assert enemy.effective_profile.attributes["atk"].value == 0
    assert enemy.effective_profile.attributes["stun_immune"].value is False
    assert enemy.effective_profile.name.value == "Database name"
    assert enemy.effective_profile.enemy_tags.value == ["infection"]
    assert enemy.effective_profile.skills.value == []
    assert "enemies.attributes.atk" in enemy.applied_overrides
    assert "enemies.apply_way" in enemy.applied_overrides
    assert any("source precedence is not verified" in item for item in diagnostics)


def test_use_db_false_overwritten_data_resolves_without_inline_enemy_or_database() -> (
    None
):
    raw = source_level().model_dump(by_alias=True)
    raw["enemyDbRefs"] = [
        {
            "useDb": False,
            "id": "inline_only",
            "level": 0,
            "overwrittenData": {
                "name": "Inline reference",
                "attributes": {"blockCnt": 1, "atk": 0},
            },
        }
    ]
    raw["enemies"] = []

    source = SourceLevel.model_validate(raw)
    level, diagnostics = normalize_level(source)

    assert diagnostics
    assert len(level.enemies) == 1
    assert level.enemies[0].source_path == "enemyDbRefs.overwrittenData"
    assert level.enemies[0].effective_profile.name.value == "Inline reference"
    assert level.enemies[0].effective_profile.attributes["block_cnt"].value == 1
    assert level.enemies[0].effective_profile.attributes["atk"].value == 0
    assert level.unresolved_enemies == []


def test_stage_inline_enemy_and_null_empty_collections_are_preserved() -> None:
    raw = source_level().model_dump(by_alias=True)
    raw["enemyDbRefs"] = [
        {"useDb": False, "id": "inline_1", "level": 0, "overwrittenData": None}
    ]
    raw["enemies"] = [
        {
            "key": "inline_1",
            "name": "Inline",
            "attributes": {"atk": 0},
            "enemyTags": None,
            "skills": None,
            "applyWay": "MELEE",
        }
    ]
    raw["routes"] = [
        {
            **raw["routes"][0],
            "checkpoints": None,
        },
        {
            **raw["routes"][0],
            "checkpoints": [],
        },
    ]
    source = SourceLevel.model_validate(raw)

    level, diagnostics = normalize_level(source, enemy_database())

    assert diagnostics
    assert level.enemies[0].origin == "stage_inline"
    assert level.enemies[0].effective_profile.name.value == "Inline"
    assert level.enemies[0].effective_profile.attributes["atk"].value == 0
    assert level.enemies[0].effective_profile.enemy_tags.source_present
    assert level.enemies[0].effective_profile.enemy_tags.value is None
    assert level.enemies[0].effective_profile.skills.value is None
    assert level.routes[0].checkpoints is None
    assert level.routes[1].checkpoints == []


def test_database_skills_null_is_distinct_from_empty_list() -> None:
    source = source_level()
    source.enemy_db_refs[0].id = "enemy_profile"
    db = make_database(
        [
            database_profile(
                0,
                name="Null skills",
                attributes={},
                skills=None,
            )
        ]
    )
    level, _ = normalize_level(source, db)
    skills = level.enemies[0].effective_profile.skills
    assert skills.source_present is True
    assert skills.defined is None
    assert skills.value is None

    db["enemies"][0]["Value"][0]["enemyData"]["skills"] = []
    level, _ = normalize_level(source, db)
    skills = level.enemies[0].effective_profile.skills
    assert skills.source_present is True
    assert skills.defined is True
    assert skills.value == []


def test_route_slots_are_not_compacted_or_combined_with_extra_routes() -> None:
    raw = source_level().model_dump(by_alias=True)
    route = raw["routes"][0]
    raw["routes"] = [route] * 7 + [None, None, None] + [route] * 6 + [None, None]
    raw["extraRoutes"] = [route]
    actions = raw["waves"][0]["fragments"][0]["actions"]
    raw["waves"][0]["fragments"][0]["actions"] = [
        {**actions[0], "routeIndex": index, "actionId": f"action_{index}"}
        for index in range(18)
    ]
    source = SourceLevel.model_validate(raw)

    level, diagnostics = normalize_level(
        source, enemy_database(), stage_id="act10mini_02"
    )

    assert len(level.routes) == 18
    assert [index for index, item in enumerate(level.routes) if item is None] == [
        7,
        8,
        9,
        16,
        17,
    ]
    assert len(level.extra_routes) == 1
    assert not any("route index" in item for item in diagnostics)
    assert level.waves[0].fragments[0].actions[17].route_index == 17
    assert (
        level.waves[0].fragments[0].actions[17].additional_data["actionId"]
        == "action_17"
    )

    raw["waves"][0]["fragments"][0]["actions"].append({**actions[0], "routeIndex": 18})
    source = SourceLevel.model_validate(raw)
    _, diagnostics = normalize_level(source, enemy_database(), stage_id="act10mini_02")
    assert any(
        "Stage act10mini_02: wave 0, fragment 0, action 18" in item
        and "routes has 18 slots and extraRoutes has 1 slots" in item
        for item in diagnostics
    )


def test_nullable_and_empty_route_collections_remain_distinct() -> None:
    raw = source_level().model_dump(by_alias=True)
    raw["routes"] = None
    raw["extraRoutes"] = []
    source = SourceLevel.model_validate(raw)
    level, _ = normalize_level(source, enemy_database())

    assert level.routes is None
    assert level.extra_routes == []
