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
    assert level.enemies[0].key == "enemy_10001"
    assert level.enemies[0].name == "Enemy"
    assert level.enemies[0].tags == ["infection"]
    assert any("raw data" in diagnostic for diagnostic in diagnostics)


def test_normalize_level_reports_unresolved_enemy_and_bad_route() -> None:
    level_source = source_level()
    level_source.enemy_db_refs[0].id = "missing_enemy"
    level_source.waves[0].fragments[0].actions[0].route_index = 9

    _, diagnostics = normalize_level(level_source, enemy_database())

    assert any("Enemy reference unresolved" in item for item in diagnostics)
    assert any("route_index 9" in item for item in diagnostics)
