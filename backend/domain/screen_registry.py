from core.errors import DomainError


def find_edition(conn, edition_id, *, lock=False):
    sql = "SELECT * FROM screen_editions WHERE id=%s"
    if lock:
        sql += " FOR UPDATE"
    row = conn.execute(sql, (edition_id,)).fetchone()
    if not row:
        raise DomainError(404, "Screen edition not found")
    return row


def draft(conn, edition_id):
    edition = find_edition(conn, edition_id, lock=True)
    if conn.execute("SELECT 1 FROM mounting_dossiers WHERE edition_id=%s", (edition_id,)).fetchone():
        raise DomainError(409, "The mounting dossier is already issued; start a new edition")
    return edition


def register(conn, body, actor):
    conn.execute("SELECT pg_advisory_xact_lock(hashtextextended(%s,0))", (body.accession,))
    prev = conn.execute(
        "SELECT id,edition,construction FROM screen_editions WHERE accession=%s ORDER BY edition DESC LIMIT 1",
        (body.accession,),
    ).fetchone()
    if body.edition != (1 if not prev else prev["edition"] + 1):
        raise DomainError(409, "Screen editions must be numbered consecutively")
    if prev and not conn.execute("SELECT 1 FROM mounting_dossiers WHERE edition_id=%s", (prev["id"],)).fetchone():
        raise DomainError(409, "Only an issued mounting dossier can open a successor edition")
    return conn.execute(
        """INSERT INTO screen_editions(accession,edition,workshop,construction,opened_by)
           VALUES (%s,%s,%s,%s,%s) RETURNING *""",
        (body.accession, body.edition, body.workshop.strip(), body.construction, actor),
    ).fetchone()
