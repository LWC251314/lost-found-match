"""智能匹配视图：匹配中心与一键重新计算。"""
from flask import Blueprint, flash, g, redirect, render_template, request
from app.security import login_required
from app.services import match_service
from app.services.matcher import DEFAULT_THRESHOLD


bp = Blueprint("matches", __name__)


@bp.get("/matches")
@login_required
def match_center():
    try:
        min_score = float(request.args.get("min_score", "0") or "0")
    except ValueError:
        min_score = 0.0
    min_score = min(1.0, max(0.0, min_score))
    matches = match_service.get_matches_for_user(g.user["id"], min_score=min_score)
    return render_template(
        "matches/index.html", page_title="智能匹配",
        matches=matches, min_score=min_score, threshold=DEFAULT_THRESHOLD,
    )


@bp.post("/matches/refresh")
@login_required
def match_refresh():
    count, hits = match_service.run_matching_for_user(g.user["id"])
    if count == 0:
        flash("您当前没有进行中的信息需要重新匹配", "info")
    else:
        flash(
            "已为 %d 条进行中的信息重新计算匹配，共命中 %d 条线索" % (count, hits),
            "success" if hits else "info",
        )
    return redirect("/matches")
