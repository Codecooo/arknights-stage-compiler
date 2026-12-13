from pydantic import BaseModel

from arknights_stage_compiler.models.normalized.level import Level
from arknights_stage_compiler.models.normalized.stage_metadata import StageMetadata

SCHEMA_VERSION = "3"


class Stage(BaseModel):
    schema_version: str = SCHEMA_VERSION
    metadata: StageMetadata
    level: Level
