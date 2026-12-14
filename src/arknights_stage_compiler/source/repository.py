import json
from pathlib import Path
from typing import Any
from urllib.parse import unquote


class SourceRepository:
    def __init__(self, repository_root: Path):
        self.root = repository_root.resolve()
        game_data_root = self.root / "zh_CN" / "gamedata"
        if not game_data_root.is_dir() and (self.root / "gamedata").is_dir():
            game_data_root = self.root / "gamedata"
        self.game_data_root = game_data_root

        self.excel_root = self.game_data_root / "excel"
        self.levels_root = self.game_data_root / "levels"

    def _load_json(self, path: Path) -> dict[str, Any]:
        display_path = self.display_path(path)
        if not path.is_file():
            raise FileNotFoundError(f"Source file not found: {display_path}")

        try:
            with path.open("r", encoding="utf-8") as file:
                value = json.load(file)
        except json.JSONDecodeError as exc:
            raise ValueError(
                f"Malformed JSON in source file {display_path}: {exc}"
            ) from exc
        if not isinstance(value, dict):
            raise TypeError(f"Expected a JSON object in source file {display_path}")
        return value

    def display_path(self, path: Path) -> str:
        try:
            return path.resolve().relative_to(self.root).as_posix()
        except ValueError:
            return path.name

    def load_stage_table(self) -> dict[str, Any]:
        path = self.excel_root / "stage_table.json"
        return self._load_json(path)

    def load_enemy_database(self) -> dict[str, Any]:
        path = self.levels_root / "enemydata" / "enemy_database.json"
        return self._load_json(path)

    def load_character_table(self) -> dict[str, Any]:
        path = self.excel_root / "character_table.json"
        return self._load_json(path)

    def load_skill_table(self) -> dict[str, Any]:
        path = self.excel_root / "skill_table.json"
        return self._load_json(path)

    def resolve_level_path(self, level_id: str) -> Path:
        if not level_id or "\x00" in level_id:
            raise ValueError(f"Invalid level ID: {level_id}")
        level_id = unquote(level_id)
        relative_path = Path(level_id)

        if (
            relative_path.is_absolute()
            or ".." in relative_path.parts
            or "." in relative_path.parts
        ):
            raise ValueError(f"Invalid level ID: {level_id}")

        parts = relative_path.with_suffix(".json").parts
        candidate = self.levels_root
        for index, part in enumerate(parts):
            if not candidate.is_dir():
                return candidate.joinpath(*parts[index:])
            exact = candidate / part
            if exact.exists():
                candidate = exact
                continue
            matches = [
                child
                for child in candidate.iterdir()
                if child.name.casefold() == part.casefold()
            ]
            if len(matches) != 1:
                return candidate.joinpath(*parts[index:])
            candidate = matches[0]

        path = candidate
        resolved_levels_root = self.levels_root.resolve()
        resolved_path = path.resolve()
        if not resolved_path.is_relative_to(resolved_levels_root):
            raise ValueError(f"Invalid level path: {level_id}")

        return path

    def load_level(self, level_id: str) -> dict[str, Any]:
        path = self.resolve_level_path(level_id)
        return self._load_json(path)
