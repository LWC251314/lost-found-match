"""失物/招领信息视图（v1）：列表筛选、发布与详情。"""
from datetime import datetime

from flask import Blueprint, abort, flash, g, redirect, render_template, request
from app import constants
from app.db import get_db, now_str
from app.security import login_required
from app.validators import validate_item


bp = Blueprint("items", __name__)


@bp.get("/items")
def item_list():
    item_type = request.args.get("type", "")
    category = request.args.get("category", "")
    sql = "SELECT * FROM items WHERE 1=1"
    params = []
    if item_type in ("lost", "found"):
        sql += " AND type=?"
        params.append(item_type)
    if category in constants.CATEGORIES:
        sql += " AND category=?"
        params.append(category)
    sql += " ORDER BY id DESC"
    items = get_db().query(sql, tuple(params))
    return render_template(
        "items/list.html", page_title="信息大厅",
        items=items, item_type=item_type, category=category,
        categories=constants.CATEGORIES,
    )


@bp.get("/items/new")
@login_required
def item_new():
    item_type = request.args.get("type", "lost")
    if item_type not in ("lost", "found"):
        item_type = "lost"
    form = {
        "type": item_type,
        "event_time": datetime.now().strftime("%Y-%m-%dT%H:%M"),
    }
    return render_template(
        "items/create.html", page_title="发布信息",
        item_type=item_type, errors={}, form=form,
        categories=constants.CATEGORIES, colors=constants.COLORS,
        location_options=constants.LOCATION_OPTIONS,
    )


@bp.post("/items/new")
@login_required
def item_create():
    item_type = request.form.get("type", "lost")
    data, errors = validate_item(request.form, item_type)
    if errors:
        return render_template(
            "items/create.html", page_title="发布信息",
            item_type=item_type, errors=errors, form=request.form,
            categories=constants.CATEGORIES, colors=constants.COLORS,
            location_options=constants.LOCATION_OPTIONS,
        )
    db = get_db()
    now = now_str()
    item_id = db.execute(
        """INSERT INTO items (user_id, type, title, category, color, location, event_time,
           description, verify_question, verify_answer, status, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            g.user["id"], item_type, data["title"], data["category"], data["color"],
            data["location"], data["event_time"], data["description"],
            data["verify_question"], data["verify_answer"], "open", now, now,
        ),
    )
    flash("信息发布成功", "success")
    return redirect("/items/%d" % item_id)


@bp.get("/items/<int:id>")
def item_detail(id):
    item = get_db().query_one(
        """SELECT i.*, u.username, u.real_name
           FROM items i JOIN users u ON u.id = i.user_id WHERE i.id=?""",
        (id,),
    )
    if item is None:
        abort(404)
    return render_template("items/detail.html", page_title=item["title"], item=item)
