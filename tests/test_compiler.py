import json
from pathlib import Path

from arknights_stage_compiler.compiler import Compiler, write_json_atomic
from arknights_stage_compiler.source.repository import SourceRepository


def stage_metadata(
    stage_id: str, level_id: str | None, story_only: bool = False
) -> dict:
    return {
        "stageType": "MAIN",
        "difficulty": "NORMAL",
        "performanceStageFlag": "NORMAL_STAGE",
        "diffGroup": "NONE",
        "unlockCondition": [],
        "stageId": stage_id,
        "levelId": level_id,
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
        "isStoryOnly": story_only,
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
        "mainStageId": stage_id,
        "extraCondition": None,
        "extraInfo": None,
        "sixStarBaseDesc": None,
        "sixStarDisplayRewardList": None,
        "advancedRuneIdList1": [],
        "advancedRuneIdList2": [],
        "useSpecialSizeMapPreview": False,
    }


def make_fixture(tmp_path: Path) -> tuple[SourceRepository, Path]:
    gamedata = tmp_path / "source" / "zh_CN" / "gamedata"
    (gamedata / "excel").mkdir(parents=True)
    (gamedata / "levels" / "enemydata").mkdir(parents=True)
    (gamedata / "excel" / "stage_table.json").write_text(
        json.dumps(
            {
                "stages": {
                    "story_01": stage_metadata(
                        "story_01",
                        None,
                        story_only=True,
                    ),
                    "missing_01": stage_metadata(
                        "missing_01",
                        "obt/main/level_missing",
                    ),
                }
            }
        )
    )
    (gamedata / "levels" / "enemydata" / "enemy_database.json").write_text(
        json.dumps({"enemies": []})
    )
    return SourceRepository(tmp_path / "source"), tmp_path / "output"


def make_success_fixture(tmp_path: Path) -> tuple[SourceRepository, Path]:
    gamedata = tmp_path / "source" / "zh_CN" / "gamedata"
    (gamedata / "excel").mkdir(parents=True)
    level_dir = gamedata / "levels" / "obt" / "main"
    level_dir.mkdir(parents=True)
    (gamedata / "levels" / "enemydata").mkdir(parents=True)
    (gamedata / "excel" / "stage_table.json").write_text(
        json.dumps(
            {
                "stages": {
                    "main_01": stage_metadata(
                        "main_01",
                        "obt/main/level_main_01",
                    )
                }
            }
        )
    )
    (gamedata / "levels" / "enemydata" / "enemy_database.json").write_text(
        json.dumps({"enemies": []})
    )
    (level_dir / "level_main_01.json").write_text(
        json.dumps(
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
                    "configBlackBoard": None,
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
            }
        )
    )
    return SourceRepository(tmp_path / "source"), tmp_path / "output"


def test_atomic_json_output_is_deterministic(tmp_path: Path) -> None:
    path = tmp_path / "nested" / "data.json"
    first = write_json_atomic(path, {"b": 2, "a": 1})
    first_content = path.read_text()
    second = write_json_atomic(path, {"a": 1, "b": 2})

    assert first == second
    assert path.read_text() == first_content
    assert path.read_text().endswith("\n")


def test_compile_skips_story_and_missing_levels(tmp_path: Path) -> None:
    source, output = make_fixture(tmp_path)
    manifest = Compiler(source.root, output).compile()

    assert [stage.status for stage in manifest.stages] == ["skipped", "skipped"]
    assert (output / "manifest.json").is_file()
    data = json.loads((output / "manifest.json").read_text())
    assert data["schema_version"] == "3"
    assert len(data["stages"]) == 2
    missing_stage = next(
        stage for stage in manifest.stages if stage.stage_id == "missing_01"
    )
    diagnostic = missing_stage.diagnostics[0]
    assert "levels/obt/main/level_missing.json" in diagnostic
    assert str(source.root) not in diagnostic


def test_compile_unknown_stage_reports_failed(tmp_path: Path) -> None:
    source, output = make_fixture(tmp_path)
    manifest = Compiler(source.root, output).compile("unknown")

    assert manifest.stages[0].status == "failed"
    assert "Stage ID not found" in manifest.stages[0].diagnostics[0]


def test_fixture_compile_writes_stage_and_manifest(tmp_path: Path) -> None:
    source, output = make_success_fixture(tmp_path)
    manifest = Compiler(source.root, output).compile()

    assert manifest.stages[0].stage_id == "main_01"
    assert manifest.stages[0].status == "complete"
    assert (output / "stages" / "main_01.json").is_file()

    stage = json.loads((output / "stages" / "main_01.json").read_text())
    assert stage["schema_version"] == "3"
    assert stage["metadata"]["id"] == "main_01"
    assert stage["level"]["map"]["grid"] == [[0]]

    first_manifest = (output / "manifest.json").read_text()
    Compiler(source.root, output).compile()
    assert (output / "manifest.json").read_text() == first_manifest
