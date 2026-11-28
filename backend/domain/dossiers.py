from psycopg.types.json import Jsonb

from core.errors import DomainError
from domain import screen_registry, study_repository
from domain.bend_model import ORIENTATIONS, SIDES
from domain.studies import RESIDUAL_LIMIT


def _passes(traces, orientation):
    side_values = traces.get(orientation, {})
    return set(side_values) == set(SIDES) and all(v <= RESIDUAL_LIMIT for v in side_values.values())


def issue(conn, edition_id, body, reviewer):
    # Lock the edition and then the study. A start-point registration takes the same locks
    # in the same order, so a signature sees every verification that committed first and
    # a late registration is refused once the dossier exists.
    screen_registry.draft(conn, edition_id)
    conn.execute("SELECT id FROM bend_studies WHERE id=%s FOR UPDATE", (body.study_id,))
    packet = study_repository.describe(conn, body.study_id)
    study = packet["study"]
    rmse = packet["orientation_rmse"]
    if study["edition_id"] != edition_id or study["status"] != "succeeded":
        raise DomainError(409, "The dossier requires a completed left/right study for this edition")
    if study["requested_by"] == reviewer:
        raise DomainError(409, "A second staff member must review the mounting dossier")
    if set(rmse) != set(ORIENTATIONS) or any(set(v) != set(SIDES) for v in rmse.values()):
        raise DomainError(409, "Both reading orders must be reconstructed before signing")

    # A start point registered by the time this dossier is signed governs the signature.
    verification = study_repository.latest_verification(conn, body.study_id)
    if verification is not None:
        orientation = verification["orientation"]
        if not _passes(rmse, orientation):
            raise DomainError(409, "The verified start point's reading order exceeds the archive limit on one side")
        basis = "start-verification"
    else:
        passing = [o for o in ORIENTATIONS if _passes(rmse, o)]
        if not passing:
            raise DomainError(409, "Reconstruction residual exceeds the archive limit; register a supplementary cycle")
        if len(passing) > 1:
            raise DomainError(409, "Both reading orders meet the archive limit; register a verified start point")
        orientation = passing[0]
        basis = "single-passing-order"

    conn.execute(
        """INSERT INTO mounting_dossiers
             (edition_id,study_id,catalog_ref,opened_by,reviewed_by,
              accepted_orientation,acceptance_basis,orientation_rmse,start_verification_id)
           VALUES (%s,%s,%s,%s,%s,%s,%s,%s,%s)""",
        (edition_id, body.study_id, body.catalog_ref, study["requested_by"], reviewer,
         orientation, basis, Jsonb(rmse), verification["id"] if verification else None),
    )
    return detail(conn, edition_id)


def detail(conn, edition_id):
    row = conn.execute("SELECT * FROM mounting_dossiers WHERE edition_id=%s", (edition_id,)).fetchone()
    if not row:
        raise DomainError(404, "The edition has no issued mounting dossier")
    data = study_repository.describe(conn, row["study_id"])
    verification = None
    if row["start_verification_id"] is not None:
        verification = study_repository.find_verification(conn, row["start_verification_id"])
    return {"dossier": row, "edition": screen_registry.find_edition(conn, edition_id),
            "reconstructions": data["reconstructions"],
            "orientation_rmse": row["orientation_rmse"],
            "rmse_limit": RESIDUAL_LIMIT,
            "start_verification": verification}
