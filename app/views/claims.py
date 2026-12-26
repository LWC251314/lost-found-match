"""认领视图（v1）：提交认领申请与查看我的申请。"""
from flask import Blueprint, flash, g, redirect, render_template, request
from app.db import get_db
from app.security import login_required
from app.services import claim_service
from app.validators import validate_claim


bp = Blueprint("claims", __name__)


@bp.post("/items/<int:id>/claims")
@login_required
def claim_create(id):
    db = get_db()
    item = db.query_one("SELECT * FROM items WHERE id=?", (id,))
    data, errors = validate_claim(request.form)
    if errors:
        flash(list(errors.values())[0], "error")
        return redirect("/items/%d" % id)
    ok, message = claim_service.create_claim(g.user, item, data["verify_input"], data["message"])
    flash(message, "success" if ok else "error")
    return redirect("/items/%d" % id)


@bp.get("/claims/my")
@login_required
def my_claims():
    rows = get_db().query(
        """SELECT c.*, i.title AS item_title, i.location AS item_location,
                  i.category AS item_category, i.status AS item_status,
                  u.username AS owner_username, u.real_name AS owner_name, u.phone AS owner_phone
           FROM claims c
           JOIN items i ON i.id = c.item_id
           JOIN users u ON u.id = i.user_id
           WHERE c.applicant_id=? ORDER BY c.id DESC""",
        (g.user["id"],),
    )
    return render_template(
        "claims/my_claims.html", page_title="我的认领",
        claims=rows, active_tab="my",
    )
