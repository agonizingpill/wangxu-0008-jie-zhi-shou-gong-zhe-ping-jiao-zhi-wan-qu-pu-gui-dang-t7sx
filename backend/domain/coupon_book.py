from core.errors import DomainError
from domain.screen_registry import draft


def register(conn, edition_id, coupon):
    draft(conn, edition_id)
    if max(coupon.resistance) - min(coupon.resistance) < 0.05:
        raise DomainError(409, "A flat bend trace cannot document a hinge cycle")
    return conn.execute(
        """INSERT INTO bend_coupons(code,edition_id,side,cycle,resistance)
           VALUES (%s,%s,%s,%s,%s) RETURNING *""",
        (coupon.code, edition_id, coupon.side, coupon.cycle, coupon.resistance),
    ).fetchone()


def list_for(conn, edition_id):
    return conn.execute(
        "SELECT * FROM bend_coupons WHERE edition_id=%s ORDER BY cycle,side LIMIT 100", (edition_id,)
    ).fetchall()


def joined_pair(conn, edition_id, left, right):
    chosen = conn.execute("SELECT * FROM bend_coupons WHERE code=ANY(%s)", ([left, right],)).fetchall()
    by_code = {row["code"]: row for row in chosen}
    if set(by_code) != {left, right} or left == right:
        raise DomainError(409, "Both distinct coupon codes must exist")
    pair = [by_code[left], by_code[right]]
    if [p["side"] for p in pair] != ["left", "right"] or any(p["edition_id"] != edition_id for p in pair):
        raise DomainError(409, "Left and right coupons must belong to the same edition and match their orientation")
    if pair[0]["cycle"] != pair[1]["cycle"]:
        raise DomainError(409, "Paired coupons must be measured on the same bend cycle")
    return pair
