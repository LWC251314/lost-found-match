"""首页视图（v2）：展示最新发布的寻物启事与招领信息。"""

from flask import Blueprint, render_template
from app.db import get_db


bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    db = get_db()
    recent_lost = db.query("SELECT * FROM items WHERE type='lost' ORDER BY id DESC LIMIT 4")
    recent_found = db.query("SELECT * FROM items WHERE type='found' ORDER BY id DESC LIMIT 4")
    return render_template(
        "index.html", page_title="首页",
        recent_lost=recent_lost, recent_found=recent_found,
    )
