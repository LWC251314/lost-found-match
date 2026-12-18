"""首页视图（v1）：静态展示。"""

from flask import Blueprint, render_template


bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    return render_template("index.html", page_title="首页", flashes=[])
