import json
from pathlib import Path

import pytest

from arknights_stage_compiler.compiler import Compiler

GAME_DATA_ROOT = (
    Path(__file__).resolve().parents[1]
    / "src"
    / "arknights_stage_compiler"
    / "source"
    / "ArknightsGameData"
)
HAS_GAME_DATA = (
    GAME_DATA_ROOT
    / "zh_CN"
    / "gamedata"
    / "levels"
    / "enemydata"
    / "enemy_database.json"
).is_file()


def _compile_stage(stage_id: str, output_root: Path) -> tuple[dict, list[str]]:
    manifest = Compiler(
        GAME_DATA_ROOT,
        output_root,
        skip_remote_assets=True,
    ).compile(stage_id)
    result = manifest.stages[0]
    assert result.output is not None
    stage = json.loads((output_root / result.output).read_text(encoding="utf-8"))
    return stage, result.diagnostics or []


@pytest.mark.skipif(
    not HAS_GAME_DATA, reason="External Kengxxiao checkout is unavailable"
)
def test_a003_02_preserves_enemy_profiles_and_wave_references(tmp_path: Path) -> None:
    level_path = (
        GAME_DATA_ROOT
        / "zh_CN"
        / "gamedata"
        / "levels"
        / "activities"
        / "act3d0"
        / "level_act3d0_02.json"
    )
    enemy_database_path = (
        GAME_DATA_ROOT
        / "zh_CN"
        / "gamedata"
        / "levels"
        / "enemydata"
        / "enemy_database.json"
    )
    raw_level = json.loads(level_path.read_text(encoding="utf-8"))
    enemy_database = json.loads(enemy_database_path.read_text(encoding="utf-8"))
    output_root = tmp_path / "a003_02"

    stage, diagnostics = _compile_stage("a003_02", output_root)
    normalized_level = stage["level"]
    database_records = {
        entry["Key"]: {record["level"]: record for record in entry["Value"]}
        for entry in enemy_database["enemies"]
    }

    assert stage["schema_version"] == "3"
    assert len(raw_level["routes"]) == len(normalized_level["routes"]) == 35
    assert len(raw_level["enemyDbRefs"]) == len(normalized_level["enemies"]) == 3
    assert not any("route index" in item for item in diagnostics)
    assert len(raw_level["waves"]) == len(normalized_level["waves"])
    assert [len(wave["fragments"]) for wave in raw_level["waves"]] == [
        len(wave["fragments"]) for wave in normalized_level["waves"]
    ]
    output_by_key = {enemy["key"]: enemy for enemy in normalized_level["enemies"]}
    assert set(output_by_key) == {ref["id"] for ref in raw_level["enemyDbRefs"]}

    for source_wave, normalized_wave in zip(
        raw_level["waves"], normalized_level["waves"], strict=True
    ):
        for source_fragment, normalized_fragment in zip(
            source_wave["fragments"],
            normalized_wave["fragments"],
            strict=True,
        ):
            assert len(source_fragment["actions"]) == len(
                normalized_fragment["actions"]
            )
            for source_action, normalized_action in zip(
                source_fragment["actions"],
                normalized_fragment["actions"],
                strict=True,
            ):
                assert normalized_action["key"] == source_action["key"]
                if source_action["actionType"] in {"SPAWN", "DISPLAY_ENEMY_INFO"}:
                    assert normalized_action["key"] in output_by_key
                assert normalized_action["route_index"] == source_action["routeIndex"]
                assert normalized_action["count"] == source_action["count"]
                assert normalized_action["action_type"] == source_action["actionType"]

    for ref in raw_level["enemyDbRefs"]:
        enemy = output_by_key[ref["id"]]
        assert enemy["origin"] == "enemy_database"
        assert enemy["database_level"] == ref["level"]
        record = database_records[ref["id"]][ref["level"]]["enemyData"]
        base_profile = enemy["base_profile"]
        effective_profile = enemy["effective_profile"]
        for source_key, output_key in (
            ("name", "name"),
            ("description", "description"),
            ("prefabKey", "prefab_key"),
            ("applyWay", "apply_way"),
            ("motion", "motion"),
            ("lifePointReduce", "life_point_reduce"),
            ("levelType", "level_type"),
            ("rangeRadius", "range_radius"),
            ("numOfExtraDrops", "num_of_extra_drops"),
            ("viewRadius", "view_radius"),
            ("notCountInTotal", "not_count_in_total"),
            ("enemyTags", "enemy_tags"),
            ("skills", "skills"),
            ("talentBlackboard", "talent_blackboard"),
            ("spData", "sp_data"),
        ):
            raw_value = record[source_key]
            actual = base_profile[output_key]
            if isinstance(raw_value, dict) and "m_defined" in raw_value:
                assert actual["defined"] is raw_value["m_defined"]
                expected_value = (
                    raw_value["m_value"] if raw_value["m_defined"] else None
                )
                if (
                    source_key in ("skills", "talentBlackboard")
                    and raw_value["m_defined"]
                ):
                    assert actual["value"] is None or isinstance(actual["value"], list)
                else:
                    assert actual["value"] == expected_value
            elif raw_value is None:
                assert actual["source_present"] is True
                assert actual["value"] is None

        source_attributes = record["attributes"]
        output_attributes = base_profile["attributes"]
        for source_key, raw_value in source_attributes.items():
            target = next(
                value
                for value in output_attributes.values()
                if value["source_key"] == source_key
            )
            assert target["source_present"] is True
            assert target["defined"] is raw_value["m_defined"]
            assert target["value"] == (
                raw_value["m_value"] if raw_value["m_defined"] else None
            )
        assert effective_profile["attributes"]["block_cnt"]["defined"] is False
        assert effective_profile["attributes"]["block_cnt"]["value"] is None


@pytest.mark.skipif(
    not HAS_GAME_DATA, reason="External Kengxxiao checkout is unavailable"
)
def test_act10mini_02_route_slots_prevent_false_out_of_range_diagnostics(
    tmp_path: Path,
) -> None:
    source_path = (
        GAME_DATA_ROOT
        / "zh_CN"
        / "gamedata"
        / "levels"
        / "activities"
        / "act10mini"
        / "level_act10mini_02.json"
    )
    raw_level = json.loads(source_path.read_text(encoding="utf-8"))
    output_root = tmp_path / "act10mini_02"

    stage, diagnostics = _compile_stage("act10mini_02", output_root)
    normalized_routes = stage["level"]["routes"]

    assert len(raw_level["routes"]) == len(normalized_routes) == 18
    assert [
        index for index, route in enumerate(normalized_routes) if route is None
    ] == [
        7,
        8,
        9,
        16,
        17,
    ]
    assert not any("route index" in item for item in diagnostics)
    assert (
        max(
            action["route_index"]
            for wave in stage["level"]["waves"]
            for fragment in wave["fragments"]
            for action in fragment["actions"]
        )
        == 17
    )
