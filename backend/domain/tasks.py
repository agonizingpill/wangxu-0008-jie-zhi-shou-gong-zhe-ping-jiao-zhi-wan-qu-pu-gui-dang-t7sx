from core.errors import DomainError
from domain import studies


def run(conn, kind, payload):
    if kind != studies.JOB:
        raise DomainError(404, f"Unrecognized screen study kind: {kind}")
    return studies.reconstruct(conn, payload)
