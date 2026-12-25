"""首页视图（v3）：增加平台运行数据与最新匹配线索。"""

from flask import Blueprint, render_template
from app.db import DotDict, get_db


bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    db = get_db()
    recent_lost = db.query("SELECT * FROM items WHERE type='lost' ORDER BY id DESC LIMIT 4")
    recent_found = db.query("SELECT * FROM items WHERE type='found' ORDER BY id DESC LIMIT 4")
    top_matches = db.query(
        """SELECT m.score, m.reasons, l.title AS lost_title, l.location AS lost_location,
                  f.title AS found_title, f.location AS found_location
           FROM matches m
           JOIN items l ON l.id = m.lost_item_id
           JOIN items f ON f.id = m.found_item_id
           WHERE l.status<>'closed' OR f.status<>'closed'
           ORDER BY m.score DESC, m.id DESC LIMIT 4"""
    )
    summary = DotDict(
        total_lost=db.scalar("SELECT COUNT(*) FROM items WHERE type='lost'"),
        total_found=db.scalar("SELECT COUNT(*) FROM items WHERE type='found'"),
        total_matches=db.scalar("SELECT COUNT(*) FROM matches"),
        total_items=db.scalar("SELECT COUNT(*) FROM items"),
    )
    return render_template(
        "index.html", page_title="首页",
        recent_lost=recent_lost, recent_found=recent_found,
        top_matches=top_matches, stats=summary,
    )
