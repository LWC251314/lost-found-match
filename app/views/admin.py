"""管理后台视图：统计看板与用户、物品、认领管理。"""
from flask import Blueprint, flash, g, redirect, render_template, request
from app.db import get_db
from app.security import admin_required
from app.services import claim_service, stats


bp = Blueprint("admin", __name__)


@bp.get("/admin")
@admin_required
def dashboard():
    db = get_db()
    pending_claims = db.query(
        """SELECT c.*, i.title AS item_title, u.username, u.real_name
           FROM claims c
           JOIN items i ON i.id = c.item_id
           JOIN users u ON u.id = c.applicant_id
           WHERE c.status='pending' ORDER BY c.id DESC LIMIT 5"""
    )
    return render_template(
        "admin/dashboard.html", page_title="管理后台",
        stats=stats.overall_stats(),
        categories=stats.category_distribution(),
        trend=stats.trend_last_days(7),
        recent_items=stats.recent_items(6),
        pending_claims=pending_claims,
    )


@bp.get("/admin/users")
@admin_required
def users():
    rows = get_db().query(
        """SELECT u.*,
                  (SELECT COUNT(*) FROM items i WHERE i.user_id=u.id) AS item_count,
                  (SELECT COUNT(*) FROM claims c WHERE c.applicant_id=u.id) AS claim_count
           FROM users u ORDER BY u.id DESC"""
    )
    return render_template("admin/users.html", page_title="用户管理", users=rows)


@bp.post("/admin/users/<int:id>/role")
@admin_required
def user_role(id):
    if id == g.user["id"]:
        flash("不能修改自己的角色", "error")
        return redirect("/admin/users")
    db = get_db()
    user = db.query_one("SELECT * FROM users WHERE id=?", (id,))
    if user is None:
        flash("用户不存在", "error")
        return redirect("/admin/users")
    new_role = "user" if user["role"] == "admin" else "admin"
    db.execute("UPDATE users SET role=? WHERE id=?", (new_role, id))
    flash(
        "已将用户 %s 的角色调整为%s" % (user["username"], "管理员" if new_role == "admin" else "普通用户"),
        "success",
    )
    return redirect("/admin/users")


@bp.get("/admin/items")
@admin_required
def items():
    status = request.args.get("status", "")
    item_type = request.args.get("type", "")
    sql = "SELECT i.*, u.username, u.real_name FROM items i JOIN users u ON u.id=i.user_id WHERE 1=1"
    params = []
    if status in ("open", "claiming", "closed"):
        sql += " AND i.status=?"
        params.append(status)
    if item_type in ("lost", "found"):
        sql += " AND i.type=?"
        params.append(item_type)
    sql += " ORDER BY i.id DESC"
    return render_template(
        "admin/items.html", page_title="物品管理",
        items=get_db().query(sql, tuple(params)), status=status, item_type=item_type,
    )


@bp.post("/admin/items/<int:id>/close")
@admin_required
def item_close(id):
    item = get_db().query_one("SELECT * FROM items WHERE id=?", (id,))
    ok, message = claim_service.close_item(g.user, item)
    flash(message, "success" if ok else "error")
    return redirect("/admin/items")


@bp.post("/admin/items/<int:id>/reopen")
@admin_required
def item_reopen(id):
    item = get_db().query_one("SELECT * FROM items WHERE id=?", (id,))
    ok, message = claim_service.reopen_item(g.user, item)
    flash(message, "success" if ok else "error")
    return redirect("/admin/items")


@bp.get("/admin/claims")
@admin_required
def claims():
    status = request.args.get("status", "")
    sql = """SELECT c.*, i.title AS item_title, i.verify_answer, u.username, u.real_name
             FROM claims c
             JOIN items i ON i.id = c.item_id
             JOIN users u ON u.id = c.applicant_id WHERE 1=1"""
    params = []
    if status in ("pending", "approved", "rejected"):
        sql += " AND c.status=?"
        params.append(status)
    sql += " ORDER BY CASE c.status WHEN 'pending' THEN 0 WHEN 'approved' THEN 1 ELSE 2 END, c.id DESC"
    return render_template(
        "admin/claims.html", page_title="认领审核",
        claims=get_db().query(sql, tuple(params)), status=status,
    )


import csv
import io

from flask import Response
from app import helpers


def _csv_response(filename, header, rows):
    """把二维数据编码为带 BOM 的 UTF-8 CSV 响应，方便 Excel 直接打开不乱码。"""
    buffer = io.StringIO()
    writer = csv.writer(buffer)
    writer.writerow(header)
    for row in rows:
        writer.writerow(row)
    payload = "\ufeff" + buffer.getvalue()
    return Response(
        payload,
        mimetype="text/csv",
        headers={"Content-Disposition": "attachment; filename=%s" % filename},
    )


@bp.get("/admin/export/items.csv")
@admin_required
def export_items_csv():
    """导出全部物品信息，字段与后台物品列表保持一致。"""
    rows = get_db().query(
        """SELECT i.id, i.type, i.title, i.category, i.color, i.location, i.event_time,
                  i.status, i.created_at, u.username, u.real_name
           FROM items i JOIN users u ON u.id = i.user_id ORDER BY i.id"""
    )
    data = [
        (
            row["id"], helpers.type_label(row["type"]), row["title"], row["category"],
            row["color"], row["location"], helpers.fmt_dt(row["event_time"]),
            helpers.item_status_label(row), row["username"],
            row["real_name"] or "", helpers.fmt_dt(row["created_at"]),
        )
        for row in rows
    ]
    return _csv_response(
        "items.csv",
        ["ID", "类型", "标题", "类别", "颜色", "地点", "事件时间", "状态", "发布账号", "发布人", "创建时间"],
        data,
    )


@bp.get("/admin/export/claims.csv")
@admin_required
def export_claims_csv():
    """导出全部认领申请，含申请人的回答与审核备注，便于线下核对。"""
    rows = get_db().query(
        """SELECT c.id, c.status, c.verify_input, c.message, c.review_note, c.created_at,
                  i.title AS item_title, u.username, u.real_name
           FROM claims c JOIN items i ON i.id = c.item_id JOIN users u ON u.id = c.applicant_id
           ORDER BY c.id"""
    )
    data = [
        (
            row["id"], row["item_title"], row["username"], row["real_name"] or "",
            row["verify_input"], row["message"] or "", helpers.claim_status_label(row["status"]),
            row["review_note"] or "", helpers.fmt_dt(row["created_at"]),
        )
        for row in rows
    ]
    return _csv_response(
        "claims.csv",
        ["编号", "招领物品", "申请账号", "申请人", "申请人回答", "补充说明", "状态", "审核备注", "提交时间"],
        data,
    )
