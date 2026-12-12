import json
from pathlib import Path
from typing import Any


class SourceRepository:
    def __init__(self, repository_root: Path):
        self.root = repository_root

        self.game_data_root = (
            self.root / "zh_CN" / "gamedata"
        )

        self.excel_root = self.game_data_root / "excel"
        self.levels_root = self.game_data_root / "levels"

    def _load_json(self, path: Path) -> dict[str, Any]:
        if not path.is_file():
            raise FileNotFoundError(
                f"Source file not found: {path}"
            )

        with path.open("r", encoding="utf-8") as file:
            return json.load(file)

    def load_stage_table(self) -> dict[str, Any]:
        path = self.excel_root / "stage_table.json"
        return self._load_json(path)

    def load_enemy_database(self) -> dict[str, Any]:
        path = self.levels_root / "enemydata" / "enemy_database.json"
        return self._load_json(path)

    def resolve_level_path(self, level_id: str) -> Path:
        relative_path = Path(level_id)

        if relative_path.is_absolute() or ".." in relative_path.parts:
            raise ValueError(f"Invalid level ID: {level_id}")

        path = self.levels_root / relative_path.with_suffix(".json")

        if not path.resolve().is_relative_to(self.levels_root.resolve()):
            raise ValueError(f"Invalid level path: {level_id}")

        return path

    def load_level(self, level_id: str) -> dict[str, Any]:
        path = self.resolve_level_path(level_id)
        return self._load_json(path)