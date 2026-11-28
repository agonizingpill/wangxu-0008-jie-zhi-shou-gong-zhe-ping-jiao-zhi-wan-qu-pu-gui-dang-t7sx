from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import dossiers
from domain.schemas import DossierInput

router = APIRouter(tags=["装裱卷宗"])


@router.post("/screens/{edition_id}/mounting-dossier", status_code=201)
def issue(edition_id: int, body: DossierInput, actor=Depends(allow("admin"))):
    with transaction() as conn:
        return dossiers.issue(conn, edition_id, body, actor["id"])


@router.get("/screens/{edition_id}/mounting-dossier")
def dossier(edition_id: int, _=Depends(allow())):
    with transaction() as conn:
        return dossiers.detail(conn, edition_id)
