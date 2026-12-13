from enum import StrEnum
from typing import Literal

from pydantic import BaseModel, Field


class TaskNames(StrEnum):
    csv_data_ingestor = "csv_data_ingestor"
    missing_value_validator = "missing_value_validator"
    data_type_validator = "data_type_validator"


class Task(BaseModel):
    enabled: bool = True
    task_name: TaskNames
    params: dict[str, object] = Field(default_factory=dict)


class Stage(BaseModel):
    enabled: bool = Field(default=True)
    stage_name: Literal[
        "data_ingestion",
        "data_validation",
        "data_cleaning",
        "feature_engineering",
        "model_training",
    ]
    tasks: list[Task] = Field(default_factory=list)


class DefaultConfig(BaseModel):
    stages: list[Stage]
