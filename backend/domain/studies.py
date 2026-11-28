import hashlib
import json

from core.errors import DomainError
from core.jobs import enqueue
from domain import bend_model, coupon_book, screen_registry, study_repository

JOB = "screen-hinge-nmf"
RESIDUAL_LIMIT = 0.65


def enqueue_study(conn, edition_id, body, actor):
    edition = screen_registry.draft(conn, edition_id)
    coupon_book.joined_pair(conn, edition_id, body.left_coupon, body.right_coupon)
    refs = study_repository.cohort(conn, edition["construction"])
    if len(refs) < 10:
        raise DomainError(409, "The edition's paper family has no validated reference cohort")
    job = enqueue(conn, JOB, {
        "edition_id": edition_id, "left": body.left_coupon, "right": body.right_coupon,
        "references": [row["code"] for row in refs],
    })
    study = conn.execute(
        """INSERT INTO bend_studies(edition_id,job_id,left_coupon,right_coupon,requested_by)
           VALUES (%s,%s,%s,%s,%s) RETURNING id""",
        (edition_id, job["id"], body.left_coupon, body.right_coupon, actor),
    ).fetchone()
    return {"id": study["id"], "job": job}


def reconstruct(conn, payload):
    edition_id = payload["edition_id"]
    screen_registry.find_edition(conn, edition_id, lock=True)
    pair = coupon_book.joined_pair(conn, edition_id, payload["left"], payload["right"])
    study = conn.execute("SELECT id FROM bend_studies WHERE left_coupon=%s AND right_coupon=%s",
                         (payload["left"], payload["right"])).fetchone()
    reference = study_repository.pinned_cohort(conn, payload["references"])
    reference_sha256 = hashlib.sha256(json.dumps(reference, separators=(",", ":")).encode()).hexdigest()
    result = bend_model.reconstruct(reference, [r["resistance"] for r in pair])
    study_repository.write_reconstruction(conn, study["id"], pair, result)
    return {"basis_profiles": result["profiles"], "reference_size": result["reference_size"],
            "reference_sha256": reference_sha256,
            "max_rmse": round(max(result["rmse"]), 6), "rmse_limit": RESIDUAL_LIMIT,
            "recommendation": "supplementary-test" if max(result["rmse"]) > RESIDUAL_LIMIT else "archive-eligible"}
