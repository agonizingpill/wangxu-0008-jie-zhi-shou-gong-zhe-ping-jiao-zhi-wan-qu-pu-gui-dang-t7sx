import hashlib
import json

from psycopg.types.json import Jsonb

from core.errors import DomainError
from core.jobs import enqueue
from domain import bend_model, coupon_book, screen_registry, study_repository

JOB = "screen-hinge-nmf"
RESIDUAL_LIMIT = 0.65


def digest(reference):
    return hashlib.sha256(json.dumps(reference, separators=(",", ":")).encode()).hexdigest()


def enqueue_study(conn, edition_id, body, actor):
    edition = screen_registry.draft(conn, edition_id)
    pair = coupon_book.joined_pair(conn, edition_id, body.left_coupon, body.right_coupon)
    refs = study_repository.cohort(conn, edition["construction"])
    if len(refs) < 10:
        raise DomainError(409, "The edition's paper family has no validated reference cohort")
    # Pin the reference spectra and both readings into the job so a resumed job replays the
    # submission-time data even if the tables change while the worker is down.
    reference = [row["resistance"] for row in refs]
    payload = {
        "edition_id": edition_id, "left": pair[0]["code"], "right": pair[1]["code"],
        "references": [row["code"] for row in refs],
        "reference": reference, "reference_sha256": digest(reference),
        "readings": {"left": pair[0]["resistance"], "right": pair[1]["resistance"]},
    }
    job = enqueue(conn, JOB, payload)
    study = conn.execute(
        """INSERT INTO bend_studies(edition_id,job_id,left_coupon,right_coupon,requested_by)
           VALUES (%s,%s,%s,%s,%s) RETURNING id""",
        (edition_id, job["id"], pair[0]["code"], pair[1]["code"], actor),
    ).fetchone()
    conn.execute("UPDATE jobs SET payload = payload || %s WHERE id=%s",
                 (Jsonb({"study_id": study["id"]}), job["id"]))
    return {"id": study["id"], "job": job}


def reconstruct(conn, payload):
    edition_id = payload["edition_id"]
    screen_registry.find_edition(conn, edition_id, lock=True)
    pair = coupon_book.joined_pair(conn, edition_id, payload["left"], payload["right"])
    study_id = payload.get("study_id")
    if study_id is None:
        study_id = conn.execute("SELECT id FROM bend_studies WHERE left_coupon=%s AND right_coupon=%s",
                                (payload["left"], payload["right"])).fetchone()["id"]
    # Replay exactly what was submitted. A job queued before spectra were pinned falls
    # back to the referenced cohort and the stored coupons.
    if "reference" in payload:
        reference = [[float(v) for v in row] for row in payload["reference"]]
        reference_sha256 = payload["reference_sha256"]
        readings = {side: [float(v) for v in values] for side, values in payload["readings"].items()}
    else:
        codes = payload.get("reference_codes", payload.get("references"))
        reference = study_repository.pinned_cohort(conn, codes)
        reference_sha256 = digest(reference)
        readings = {"left": pair[0]["resistance"], "right": pair[1]["resistance"]}
    result = bend_model.reconstruct(reference, readings["left"], readings["right"])
    coupons = {"left": payload["left"], "right": payload["right"]}
    study_repository.write_reconstruction(conn, study_id, coupons, result)
    statuses = {
        orientation: ("archive-eligible" if all(v <= RESIDUAL_LIMIT for v in side.values())
                      else "supplementary-test")
        for orientation, side in result["orientation_rmse"].items()
    }
    eligible = [o for o, status in statuses.items() if status == "archive-eligible"]
    return {"basis_profiles": result["profiles"], "reference_size": result["reference_size"],
            "reference_sha256": reference_sha256,
            "orientation_rmse": result["orientation_rmse"],
            "orientation_status": statuses,
            "rmse_limit": RESIDUAL_LIMIT,
            "recommendation": ("archive-eligible" if len(eligible) == 1
                               else "start-verification-required" if eligible
                               else "supplementary-test")}
