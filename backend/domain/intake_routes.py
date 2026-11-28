from fastapi import APIRouter, Depends

from core.access import allow
from core.db import transaction
from domain import coupon_book, screen_registry
from domain.schemas import CouponInput, ScreenInput

router = APIRouter(tags=["折屏和试条"])


@router.get("/screens")
def screens(_=Depends(allow())):
    with transaction() as conn:
        rows = conn.execute("SELECT * FROM screen_editions ORDER BY accession,edition DESC LIMIT 100").fetchall()
        return {"editions": rows}


@router.post("/screens", status_code=201)
def register(body: ScreenInput, actor=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return screen_registry.register(conn, body, actor["id"])


@router.get("/screens/{edition_id}")
def detail(edition_id: int, _=Depends(allow())):
    with transaction() as conn:
        return {"edition": screen_registry.find_edition(conn, edition_id), "coupons": coupon_book.list_for(conn, edition_id)}


@router.post("/screens/{edition_id}/coupons", status_code=201)
def add_coupon(edition_id: int, body: CouponInput, _=Depends(allow("operator", "admin"))):
    with transaction() as conn:
        return coupon_book.register(conn, edition_id, body)
