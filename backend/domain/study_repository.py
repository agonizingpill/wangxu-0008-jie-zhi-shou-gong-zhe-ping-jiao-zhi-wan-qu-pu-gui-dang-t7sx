from core.errors import DomainError
from domain import screen_registry
from domain.bend_model import ORIENTATIONS, SIDES


def describe(conn, study_id):
    study = conn.execute(
        """SELECT bend_studies.*,jobs.status,jobs.error,jobs.result FROM bend_studies
           JOIN jobs ON jobs.id=bend_studies.job_id WHERE bend_studies.id=%s""", (study_id,),
    ).fetchone()
    if not study:
        raise DomainError(404, "Bend reconstruction study not found")
    traces = conn.execute(
        "SELECT * FROM bend_reconstruction WHERE study_id=%s ORDER BY coupon_code,orientation",
        (study_id,),
    ).fetchall()
    return {"study": study, "reconstructions": traces,
            "orientation_rmse": orientation_rmse(study, traces)}


def cohort(conn, construction):
    return conn.execute(
        "SELECT code,resistance FROM reference_bend_profiles WHERE construction=%s ORDER BY code", (construction,)
    ).fetchall()


def pinned_cohort(conn, codes):
    return [row["resistance"] for row in conn.execute(
        "SELECT resistance FROM reference_bend_profiles WHERE code=ANY(%s) ORDER BY code", (codes,)
    )]


def orientation_rmse(study, traces):
    """Group the stored per-coupon residuals into both reading orders, keyed by side."""
    sides = {study["left_coupon"]: "left", study["right_coupon"]: "right"}
    grouped = {}
    for trace in traces:
        side = sides.get(trace["coupon_code"])
        if side is None:
            continue
        grouped.setdefault(trace["orientation"], {})[side] = trace["rmse"]
    return grouped


def write_reconstruction(conn, study_id, coupons, result):
    sides = {"left": coupons["left"], "right": coupons["right"]}
    for orientation in ORIENTATIONS:
        for side in SIDES:
            trace = result["orientations"][orientation][side]
            conn.execute(
                """INSERT INTO bend_reconstruction(study_id,coupon_code,orientation,weights,recreated,rmse)
                   VALUES (%s,%s,%s,%s,%s,%s)
                   ON CONFLICT (study_id,coupon_code,orientation) DO UPDATE SET
                     weights=EXCLUDED.weights,recreated=EXCLUDED.recreated,rmse=EXCLUDED.rmse""",
                (study_id, sides[side], orientation, trace["weights"], trace["reconstructed"], trace["rmse"]),
            )


def register_verification(conn, study_id, body, verifier):
    study = conn.execute("SELECT edition_id FROM bend_studies WHERE id=%s", (study_id,)).fetchone()
    if not study:
        raise DomainError(404, "Bend reconstruction study not found")
    edition_id = study["edition_id"]
    # Take the edition lock, then the study lock, the same order the signer uses. The edition
    # lock serialises this against issuing, and draft() refuses once a dossier exists, so a
    # start point registers only when it commits before the signature.
    screen_registry.draft(conn, edition_id)
    if not conn.execute("SELECT id FROM bend_studies WHERE id=%s FOR UPDATE", (study_id,)).fetchone():
        raise DomainError(404, "Bend reconstruction study not found")
    return conn.execute(
        """INSERT INTO coupon_start_verifications(study_id,orientation,evidence,verified_by)
           VALUES (%s,%s,%s,%s) RETURNING *""",
        (study_id, body.orientation, body.evidence, verifier),
    ).fetchone()


def latest_verification(conn, study_id):
    return conn.execute(
        "SELECT * FROM coupon_start_verifications WHERE study_id=%s ORDER BY id DESC LIMIT 1",
        (study_id,),
    ).fetchone()


def find_verification(conn, verification_id):
    return conn.execute(
        "SELECT * FROM coupon_start_verifications WHERE id=%s", (verification_id,)
    ).fetchone()
