from core.errors import DomainError
from domain import screen_registry, study_repository
from domain.studies import RESIDUAL_LIMIT


def issue(conn, edition_id, body, reviewer):
    screen_registry.draft(conn, edition_id)
    packet = study_repository.describe(conn, body.study_id)
    study = packet["study"]
    rows = packet["reconstructions"]
    if study["edition_id"] != edition_id or study["status"] != "succeeded" or len(rows) != 2:
        raise DomainError(409, "The dossier requires a completed left/right study for this edition")
    if study["requested_by"] == reviewer:
        raise DomainError(409, "A second staff member must review the mounting dossier")
    if any(r["rmse"] > RESIDUAL_LIMIT for r in rows):
        raise DomainError(409, "Reconstruction residual exceeds the archive limit; register a supplementary cycle")
    conn.execute(
        """INSERT INTO mounting_dossiers(edition_id,study_id,catalog_ref,opened_by,reviewed_by)
           VALUES (%s,%s,%s,%s,%s)""",
        (edition_id, body.study_id, body.catalog_ref, study["requested_by"], reviewer),
    )
    return detail(conn, edition_id)


def detail(conn, edition_id):
    row = conn.execute("SELECT * FROM mounting_dossiers WHERE edition_id=%s", (edition_id,)).fetchone()
    if not row:
        raise DomainError(404, "The edition has no issued mounting dossier")
    data = study_repository.describe(conn, row["study_id"])
    return {"dossier": row, "edition": screen_registry.find_edition(conn, edition_id),
            "reconstructions": data["reconstructions"]}
