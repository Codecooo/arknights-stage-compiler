import hashlib
import json
import subprocess
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Any

from pydantic import ValidationError

from arknights_stage_compiler.models.normalized.stage import Stage
from arknights_stage_compiler.models.source.source_level import SourceLevel
from arknights_stage_compiler.models.source.source_stage_metadata import (
    SourceStageMetadata,
)
from arknights_stage_compiler.parser.normalizer import (
    build_enemy_database_index,
    normalize_level,
    normalize_metadata,
)
from arknights_stage_compiler.source.repository import SourceRepository

COMPILER_VERSION = "0.1.0"
SCHEMA_VERSION = "3"


@dataclass
class StageResult:
    stage_id: str
    status: str
    output: str | None = None
    sha256: str | None = None
    diagnostics: list[str] | None = None


@dataclass
class Manifest:
    schema_version: str
    compiler_version: str
    source_revision: str | None
    stages: list[StageResult]


def source_revision(repository_root: Path) -> str | None:
    try:
        top_level = subprocess.run(
            [
                "git",
                "-C",
                str(repository_root.resolve()),
                "rev-parse",
                "--show-toplevel",
            ],
            check=True,
            capture_output=True,
            text=True,
        )
        if Path(top_level.stdout.strip()).resolve() != repository_root.resolve():
            return None
        result = subprocess.run(
            ["git", "-C", str(repository_root.resolve()), "rev-parse", "HEAD"],
            check=True,
            capture_output=True,
            text=True,
        )
    except OSError, subprocess.CalledProcessError:
        return None
    revision = result.stdout.strip()
    return revision or None


def safe_stage_filename(stage_id: str) -> str:
    if not stage_id or "/" in stage_id or "\\" in stage_id or stage_id in {".", ".."}:
        raise ValueError(f"Invalid stage ID for output path: {stage_id}")
    return f"{stage_id}.json"


def write_json_atomic(path: Path, value: Any) -> str:
    path.parent.mkdir(parents=True, exist_ok=True)
    content = (
        json.dumps(
            value,
            ensure_ascii=False,
            sort_keys=True,
            indent=2,
        )
        + "\n"
    )
    temporary = path.with_name(f".{path.name}.tmp")
    temporary.write_text(content, encoding="utf-8")
    temporary.replace(path)
    return hashlib.sha256(content.encode("utf-8")).hexdigest()


class Compiler:
    def __init__(self, source_root: Path, output_root: Path) -> None:
        self.repository = SourceRepository(source_root)
        self.output_root = output_root

    def compile(self, stage_id: str | None = None) -> Manifest:
        stage_table = self.repository.load_stage_table()
        stages_data = stage_table.get("stages")
        if not isinstance(stages_data, dict):
            raise TypeError(
                f"Invalid stage table in {self.repository.excel_root / 'stage_table.json'}: "
                "expected 'stages' to be an object"
            )

        enemy_database = self.repository.load_enemy_database()
        enemy_database_index = build_enemy_database_index(enemy_database)

        if stage_id is not None:
            if stage_id not in stages_data:
                return Manifest(
                    schema_version=SCHEMA_VERSION,
                    compiler_version=COMPILER_VERSION,
                    source_revision=source_revision(self.repository.root),
                    stages=[
                        StageResult(
                            stage_id=stage_id,
                            status="failed",
                            diagnostics=[
                                f"Stage ID not found in stage table: {stage_id}"
                            ],
                        )
                    ],
                )
            selected = {stage_id: stages_data[stage_id]}
        else:
            selected = stages_data

        results: list[StageResult] = []
        stages_output = self.output_root / "stages"

        for table_key, raw_metadata in sorted(selected.items()):
            if not isinstance(raw_metadata, dict):
                results.append(
                    StageResult(
                        stage_id=str(table_key),
                        status="failed",
                        diagnostics=["Stage table entry is not a JSON object"],
                    )
                )
                continue

            try:
                metadata = SourceStageMetadata.model_validate(raw_metadata)
            except ValidationError as exc:
                results.append(
                    StageResult(
                        stage_id=str(table_key),
                        status="failed",
                        diagnostics=[f"Invalid stage metadata: {exc}"],
                    )
                )
                continue

            actual_id = metadata.stage_id
            if table_key != actual_id:
                results.append(
                    StageResult(
                        stage_id=str(table_key),
                        status="failed",
                        diagnostics=[
                            (
                                f"Stage table key {table_key!r} disagrees with "
                                f"embedded stageId {actual_id!r}"
                            )
                        ],
                    )
                )
                continue

            if metadata.is_story_only or not metadata.level_id:
                results.append(
                    StageResult(
                        stage_id=actual_id,
                        status="skipped",
                        diagnostics=[
                            "Story-only or metadata-only stage has no battle level"
                        ],
                    )
                )
                continue

            level_path: Path | None = None
            try:
                level_path = self.repository.resolve_level_path(metadata.level_id)
                if not level_path.is_file():
                    results.append(
                        StageResult(
                            stage_id=actual_id,
                            status="skipped",
                            diagnostics=[
                                (
                                    f"Battle level file not found: "
                                    f"{self.repository.display_path(level_path)}"
                                )
                            ],
                        )
                    )
                    continue
                raw_level = self.repository.load_level(metadata.level_id)
                source_level = SourceLevel.model_validate(raw_level)
            except (FileNotFoundError, TypeError, ValueError, ValidationError) as exc:
                source_path = (
                    self.repository.display_path(level_path)
                    if level_path is not None
                    else metadata.level_id
                )
                results.append(
                    StageResult(
                        stage_id=actual_id,
                        status="failed",
                        diagnostics=[f"Cannot parse battle level {source_path}: {exc}"],
                    )
                )
                continue

            normalized_metadata = normalize_metadata(metadata)
            normalized_level, diagnostics = normalize_level(
                source_level,
                enemy_database_index,
                stage_id=metadata.stage_id,
            )
            stage = Stage(
                metadata=normalized_metadata,
                level=normalized_level,
            )

            status = "partial" if diagnostics else "complete"
            filename = safe_stage_filename(actual_id)
            output_path = stages_output / filename
            sha256 = write_json_atomic(
                output_path,
                stage.model_dump(mode="json", by_alias=True),
            )
            relative_output = output_path.relative_to(self.output_root).as_posix()
            results.append(
                StageResult(
                    stage_id=actual_id,
                    status=status,
                    output=relative_output,
                    sha256=sha256,
                    diagnostics=diagnostics,
                )
            )

        manifest = Manifest(
            schema_version=SCHEMA_VERSION,
            compiler_version=COMPILER_VERSION,
            source_revision=source_revision(self.repository.root),
            stages=results,
        )
        manifest_value = {key: value for key, value in asdict(manifest).items()}
        write_json_atomic(
            self.output_root / "manifest.json",
            manifest_value,
        )
        return manifest


def summary(manifest: Manifest) -> dict[str, int]:
    counts = {
        "considered": len(manifest.stages),
        "compiled": 0,
        "partial": 0,
        "skipped": 0,
        "failed": 0,
        "unsupported": 0,
    }
    for stage in manifest.stages:
        if stage.status == "complete":
            counts["compiled"] += 1
        elif stage.status in counts:
            counts[stage.status] += 1
    return counts
