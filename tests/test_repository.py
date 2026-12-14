import json
from pathlib import Path

import pytest

from arknights_stage_compiler.source.repository import SourceRepository


def make_repository(tmp_path: Path) -> SourceRepository:
    gamedata = tmp_path / "zh_CN" / "gamedata"
    (gamedata / "excel").mkdir(parents=True)
    (gamedata / "levels").mkdir(parents=True)
    return SourceRepository(tmp_path)


def test_load_stage_table(tmp_path: Path) -> None:
    repository = make_repository(tmp_path)
    path = repository.excel_root / "stage_table.json"
    path.write_text(json.dumps({"stages": {"main_01": {"stageId": "main_01"}}}))

    assert repository.load_stage_table() == {
        "stages": {"main_01": {"stageId": "main_01"}}
    }


def test_load_character_and_skill_tables(tmp_path: Path) -> None:
    repository = make_repository(tmp_path)
    characters = {"char_test": {"name": "Test"}}
    skills = {"sk_test": {"levels": []}}
    (repository.excel_root / "character_table.json").write_text(json.dumps(characters))
    (repository.excel_root / "skill_table.json").write_text(json.dumps(skills))

    assert repository.load_character_table() == characters
    assert repository.load_skill_table() == skills


def test_missing_file_has_actionable_error(tmp_path: Path) -> None:
    repository = make_repository(tmp_path)

    with pytest.raises(FileNotFoundError, match="Source file not found"):
        repository.load_stage_table()


def test_level_id_resolves_case_insensitively(tmp_path: Path) -> None:
    repository = make_repository(tmp_path)
    level = repository.levels_root / "obt" / "main" / "level_main_01.json"
    level.parent.mkdir(parents=True)
    level.write_text("{}")

    resolved = repository.resolve_level_path("Obt/Main/level_main_01")

    assert resolved.resolve() == level.resolve()
    assert repository.load_level("Obt/Main/level_main_01") == {}


@pytest.mark.parametrize(
    "level_id", ["../level_main_01", "/tmp/level_main_01", "%2e%2e/level_main_01"]
)
def test_level_id_rejects_traversal(tmp_path: Path, level_id: str) -> None:
    repository = make_repository(tmp_path)

    with pytest.raises(ValueError, match="Invalid level ID"):
        repository.resolve_level_path(level_id)


def test_level_path_rejects_symlink_escape(tmp_path: Path) -> None:
    repository = make_repository(tmp_path)
    outside = tmp_path / "outside"
    outside.mkdir()
    (outside / "level_escape.json").write_text("{}")
    (repository.levels_root / "obt").mkdir()
    (repository.levels_root / "obt" / "escape").symlink_to(
        outside, target_is_directory=True
    )

    with pytest.raises(ValueError, match="Invalid level path"):
        repository.resolve_level_path("obt/escape/level_escape")
