from fastapi import APIRouter, Depends
from pydantic import BaseModel, Field
from typing import Literal

from core.access import allow
from core.db import transaction
from core.errors import DomainError
from domain.schemas import Code, Force

router = APIRouter(tags=["弯曲设备参考谱"])


class ReferenceProfile(BaseModel):
    code: Code
    construction: Literal["washi", "mulberry"]
    resistance: list[Force] = Field(min_length=8, max_length=8)


@router.post("/reference-bend-profiles", status_code=201)
def register(body: ReferenceProfile, _=Depends(allow("admin"))):
    if max(body.resistance) - min(body.resistance) < 0.05:
        raise DomainError(409, "A flat reference is not a bend measurement")
    with transaction() as conn:
        return conn.execute(
            "INSERT INTO reference_bend_profiles VALUES (%s,%s,%s) RETURNING *",
            (body.code, body.construction, body.resistance),
        ).fetchone()


@router.get("/reference-bend-profiles")
def summary(_=Depends(allow())):
    with transaction() as conn:
        rows = conn.execute(
            "SELECT construction, count(*) AS profiles FROM reference_bend_profiles GROUP BY construction ORDER BY construction"
        ).fetchall()
    return {"reference_cohorts": rows}
