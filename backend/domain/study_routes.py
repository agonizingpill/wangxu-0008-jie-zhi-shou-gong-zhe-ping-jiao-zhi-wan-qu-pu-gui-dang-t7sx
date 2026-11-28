from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import studies, study_repository
from domain.schemas import StudyInput

router = APIRouter(tags=["弯曲力谱分解"])


@router.post("/screens/{edition_id}/studies", status_code=202)
def submit(edition_id: int, body: StudyInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return studies.enqueue_study(conn, edition_id, body, actor["id"])


@router.get("/bend-studies/{study_id}")
def study(study_id: int, _=Depends(allow())):
    with transaction() as conn:
        return study_repository.describe(conn, study_id)
