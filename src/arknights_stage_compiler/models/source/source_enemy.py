from typing import Any

from pydantic import BaseModel, ConfigDict


class SourceEnemy(BaseModel):
    model_config = ConfigDict(populate_by_name=True)

    key : str
    value : Any