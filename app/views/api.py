"""开放数据接口：物品列表与统计指标的 JSON 版本，便于课程演示与二次开发。"""
from flask import Blueprint, jsonify, request
from app import constants
from app.db import get_db
from app.services import stats as stats_service

bp = Blueprint("api", __name__)
API_PAGE_SIZE = 20


@bp.get("/api/items")
def api_items():
    """按类型、类别与关键词筛选物品，返回分页 JSON。"""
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
    pages = max(1, (total + API_PAGE_SIZE - 1) // API_PAGE_SIZE)
    page = min(page, pages)
    rows = db.query(
        "SELECT * FROM items" + where + " ORDER BY id DESC LIMIT ? OFFSET ?",
        tuple(params) + (API_PAGE_SIZE, (page - 1) * API_PAGE_SIZE),
    )
    items = [
        {
            "id": row["id"],
            "type": row["type"],
            "title": row["title"],
            "category": row["category"],
            "color": row["color"],
            "location": row["location"],
            "event_time": row["event_time"],
            "status": row["status"],
            "created_at": row["created_at"],
        }
        for row in rows
    ]
    return jsonify({"total": total, "page": page, "pages": pages, "items": items})


@bp.get("/api/stats")
def api_stats():
    """返回平台核心统计指标（物品、用户、匹配、认领与完结率）。"""
    return jsonify(dict(stats_service.overall_stats()))
