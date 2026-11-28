from typing import Annotated, Literal

from pydantic import BaseModel, Field, field_validator

Code = Annotated[str, Field(pattern=r"^[A-Z][A-Z0-9-]{2,38}$")]
Force = Annotated[float, Field(ge=0, le=40, allow_inf_nan=False)]


class ScreenInput(BaseModel):
    accession: Code
    edition: int = Field(ge=1)
    workshop: str = Field(min_length=2, max_length=90)
    construction: Literal["washi", "mulberry"]


class CouponInput(BaseModel):
    code: Code
    side: Literal["left", "right"]
    cycle: int = Field(ge=1, le=50)
    resistance: list[Force] = Field(min_length=8, max_length=8)


class StudyInput(BaseModel):
    left_coupon: Code
    right_coupon: Code


class StartVerificationInput(BaseModel):
    orientation: Literal["original", "reversed"]
    evidence: str = Field(min_length=2, max_length=500)

    @field_validator("evidence")
    @classmethod
    def not_blank(cls, value: str) -> str:
        value = value.strip()
        if len(value) < 2:
            raise ValueError("evidence must describe where the fixture's start point was checked")
        return value


class DossierInput(BaseModel):
    study_id: int = Field(gt=0)
    catalog_ref: Code
