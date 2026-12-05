from typing import Literal
from pydantic import BaseModel, Field

class Project(BaseModel):
    title: str = Field(min_length=1, max_length=200)
    question: str = Field(min_length=1, max_length=2000)


class Column(BaseModel):
    name: str
    unit: str
    role: str = "feature"
    minimum: float | None = None
    maximum: float | None = None


class ProfileRequest(BaseModel):
    csv_text: str = Field(min_length=1, max_length=1000000)
    observation_id: str
    variables: list[Column] = Field(min_length=2, max_length=30)
    source_kind: str = Field(pattern="^(synthetic|user_supplied)$")


class AnalysisRequest(ProfileRequest):
    validation_csv: str = Field(min_length=1, max_length=1000000)
    method: str = Field(pattern="^(regression|multivariate|hypotheses)$")
    features: list[str] = Field(min_length=1, max_length=29)
    threshold: float = Field(default=0.3, gt=0, lt=1)


class DatasetRequest(ProfileRequest):
    name: str = Field(min_length=1, max_length=200)


class DatasetPair(BaseModel):
    training_id: str
    validation_id: str


class StoredAnalysis(DatasetPair):
    method: str = Field(pattern="^(regression|multivariate|hypotheses)$")
    features: list[str] = Field(min_length=1, max_length=29)
    threshold: float = Field(default=0.3, gt=0, lt=1)


class SuggestionReview(BaseModel):
    reviewer: str = Field(min_length=1,max_length=200)
    rationale: str = Field(min_length=1,max_length=2000)
    decision: Literal["accepted","rejected"]
    validation_id: str | None = None


class QueueRecovery(BaseModel):
    confirmed_abandoned: bool
