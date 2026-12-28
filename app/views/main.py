"""首页视图（v4）：基于统计服务展示平台数据、最新信息与高匹配线索。"""

from flask import Blueprint, render_template
from app.services import stats as stats_service


bp = Blueprint("main", __name__)


@bp.get("/")
def home():
    return render_template(
        "index.html", page_title="首页",
        stats=stats_service.overall_stats(),
        recent_lost=stats_service.recent_items(4, "lost"),
        recent_found=stats_service.recent_items(4, "found"),
        top_matches=stats_service.recent_top_matches(4),
    )
