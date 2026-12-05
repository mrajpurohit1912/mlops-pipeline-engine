from dynamic_mlops.domain.stages.base import StageBase


class DataIngestionStage(StageBase):
    """
    A pipeline stage for ingesting data.
    """

    name = "data_ingestion_stage"
    depends_on = None


class DataValidationStage(StageBase):
    """
    A pipeline stage for validating data.
    """

    name = "data_validation_stage"
    depends_on = ("data_ingestion_stage",)
