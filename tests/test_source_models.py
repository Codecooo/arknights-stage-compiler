from arknights_stage_compiler.models.source.source_enemy import SourceEnemy
from arknights_stage_compiler.models.source.source_level import SourceLevel
from arknights_stage_compiler.models.source.source_stage_metadata import (
    SourceStageMetadata,
)


def test_optional_runes_accept_observed_dictionary_shape() -> None:
    level = SourceLevel.model_validate(
        {
            "options": {
                "characterLimit": 8,
                "maxLifePoint": 10,
                "initialCost": 10,
                "maxCost": 99,
                "costIncreaseTime": 1.0,
            },
            "mapData": {"map": [[0]], "tiles": [{"tileKey": "tile_floor"}]},
            "optionalRunes": {
                "rune_level1_1": [
                    {
                        "difficultyMask": "NORMAL",
                        "key": "env_gbuff_new",
                        "professionMask": "ALL",
                        "buildableMask": "ALL",
                        "blackboard": [],
                    }
                ]
            },
        }
    )

    assert isinstance(level.optional_runes, dict)


def test_inline_enemy_accepts_real_fields() -> None:
    enemy = SourceEnemy.model_validate(
        {
            "key": "enemy_1",
            "name": "Test enemy",
            "description": "Description",
            "attributes": {"maxHp": {"m_defined": True, "m_value": 100}},
            "enemyTags": ["infection"],
            "levelType": "NORMAL",
            "skills": [],
            "futureEnemyField": {"preserved": True},
        }
    )

    assert enemy.key == "enemy_1"
    assert enemy.enemy_tags == ["infection"]
    assert enemy.model_extra["futureEnemyField"] == {"preserved": True}


def test_source_stage_metadata_preserves_extra_fields() -> None:
    metadata = SourceStageMetadata.model_validate(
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
            "description": None,
            "hardStagedId": None,
            "sixStarStageId": None,
            "dangerLevel": None,
            "dangerPoint": -1.0,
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
            "unknownFutureField": {"preserved": True},
        }
    )

    assert metadata.model_extra["unknownFutureField"] == {"preserved": True}
