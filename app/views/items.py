"""失物/招领信息视图（v4）：详情页汇聚匹配线索、认领状态与认领申请入口。"""
import os
import uuid
from datetime import datetime

from flask import Blueprint, abort, current_app, flash, g, redirect, render_template, request
from app import constants
from app.db import get_db, now_str
from app.security import login_required
from app.services import match_service
from app.validators import validate_item

PER_PAGE = 8
ALLOWED_IMAGE_EXTENSIONS = {"png", "jpg", "jpeg", "gif", "webp"}

def save_uploaded_image():
    """校验并保存上传图片，返回 (存储文件名, 错误信息)。"""
    upload = request.files.get("image")
    if upload is None or not upload.filename:
        return "", None
    filename = upload.filename.lower()
    ext = filename.rsplit(".", 1)[-1] if "." in filename else ""
    if ext not in ALLOWED_IMAGE_EXTENSIONS:
        return "", "仅支持 png、jpg、jpeg、gif、webp 格式的图片"
    data = upload.read()
    if len(data) == 0:
        return "", None
    if len(data) > current_app.config["MAX_UPLOAD_SIZE"]:
        return "", "图片大小不能超过 2MB"
    stored = "%s.%s" % (uuid.uuid4().hex, ext)
    os.makedirs(current_app.config["UPLOAD_DIR"], exist_ok=True)
    with open(os.path.join(current_app.config["UPLOAD_DIR"], stored), "wb") as handle:
        handle.write(data)
    return stored, None


bp = Blueprint("items", __name__)


@bp.get("/items")
def item_list():
    item_type = request.args.get("type", "")
    category = request.args.get("category", "")
    keyword = request.args.get("q", "").strip()
    try:
        page = max(1, int(request.args.get("page", "1") or "1"))
    except ValueError:
        page = 1
    where = " WHERE 1=1"
    params = []
    if item_type in ("lost", "found"):
        where += " AND type=?"
        params.append(item_type)
    if category in constants.CATEGORIES:
        where += " AND category=?"
        params.append(category)
    if keyword:
        where += " AND (title LIKE ? OR description LIKE ? OR location LIKE ?)"
        like = "%" + keyword + "%"
        params.extend([like, like, like])
    db = get_db()
    total = db.scalar("SELECT COUNT(*) FROM items" + where, tuple(params))
    pages = max(1, (total + PER_PAGE - 1) // PER_PAGE)
    page = min(page, pages)
    items = db.query(
        "SELECT * FROM items" + where + " ORDER BY id DESC LIMIT ? OFFSET ?",
        tuple(params) + (PER_PAGE, (page - 1) * PER_PAGE),
    )
    return render_template(
        "items/list.html", page_title="信息大厅",
        items=items, item_type=item_type, category=category, keyword=keyword,
        page=page, pages=pages, total=total, categories=constants.CATEGORIES,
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
    image_name, image_error = save_uploaded_image()
    if image_error:
        errors["image"] = image_error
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
           description, image, verify_question, verify_answer, status, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            g.user["id"], item_type, data["title"], data["category"], data["color"],
            data["location"], data["event_time"], data["description"], image_name,
            data["verify_question"], data["verify_answer"], "open", now, now,
        ),
    )
    hits = match_service.run_matching_for_item(item_id)
    if hits:
        flash(
            "信息发布成功！智能匹配引擎为您找到 %d 条高相关线索，可在下方匹配推荐中查看" % len(hits),
            "success",
        )
    else:
        flash("信息发布成功！系统将持续为您进行智能匹配", "success")
    return redirect("/items/%d" % item_id)


@bp.get("/items/<int:id>")
def item_detail(id):
    db = get_db()
    item = db.query_one(
        """SELECT i.*, u.username, u.real_name
           FROM items i JOIN users u ON u.id = i.user_id WHERE i.id=?""",
        (id,),
    )
    if item is None:
        abort(404)
    matches = match_service.get_matches_for_item(id, 6)
    can_claim = False
    my_claim = None
    item_claims = []
    if g.user:
        is_other = g.user["id"] != item["user_id"]
        if is_other and item["type"] == "found" and item["status"] in ("open", "claiming"):
            can_claim = True
        my_claim = db.query_one(
            "SELECT * FROM claims WHERE item_id=? AND applicant_id=? AND status IN ('pending','approved')",
            (id, g.user["id"]),
        )
        if g.user["role"] == "admin" or g.user["id"] == item["user_id"]:
            item_claims = db.query(
                """SELECT c.*, u.username, u.real_name, u.student_id, u.phone
                   FROM claims c JOIN users u ON u.id = c.applicant_id
                   WHERE c.item_id=?
                   ORDER BY CASE c.status WHEN 'pending' THEN 0 ELSE 1 END, c.id DESC""",
                (id,),
            )
    return render_template(
        "items/detail.html", page_title=item["title"],
        item=item, matches=matches, can_claim=can_claim,
        my_claim=my_claim, item_claims=item_claims,
    )
