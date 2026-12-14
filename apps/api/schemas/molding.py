"""Versioned aspheric glass molding inputs. All dimensions use explicit units."""
from typing import Annotated, Literal
from pydantic import BaseModel, ConfigDict, Field, StringConstraints, model_validator

Name = Annotated[str, StringConstraints(strip_whitespace=True, min_length=1, max_length=120)]
Positive = Annotated[float, Field(gt=0, le=1e9)]


class Input(BaseModel):
    model_config = ConfigDict(extra="forbid", allow_inf_nan=False)


class Cycle(Input):
    cycle: Name
    product: Name
    revision: Name
    thickness_mm: Positive
    tolerance_mm: Positive
    s1_limit_um: Positive
    s2_limit_um: Positive
    glass: Name
    lot: Name
    mold: Name
    machine: Name
    recipe: Name
    parameters: dict[Name, Name] = Field(min_length=1, max_length=500)
    trace: str = Field(default="", max_length=5_000_000)
    status: Literal["completed", "interrupted"]

    @model_validator(mode="after")
    def valid_limits(self):
        if self.tolerance_mm >= self.thickness_mm:
            raise ValueError("Invalid thickness tolerance")
        return self


class Sample(Input):
    cycle: Name
    cavity: Name
    sample: Name


class Reading(Input):
    sample: Name
    device: Name
    method: Name
    metric: Literal["thickness_mm", "s1_pv_um", "s2_pv_um"]
    value: float = Field(ge=0, le=1e9)
