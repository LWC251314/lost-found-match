"""数据统计服务：为首页与管理后台提供聚合指标。"""
from datetime import datetime, timedelta

from app.db import DotDict, get_db


def _rate(part, total):
    return round(part * 100.0 / total, 1) if total else 0.0


def overall_stats():
    """汇总物品、用户、匹配与认领的全局指标。"""
    db = get_db()
    total_items = db.scalar("SELECT COUNT(*) FROM items")
    total_lost = db.scalar("SELECT COUNT(*) FROM items WHERE type='lost'")
    total_found = db.scalar("SELECT COUNT(*) FROM items WHERE type='found'")
    open_items = db.scalar("SELECT COUNT(*) FROM items WHERE status='open'")
    claiming_items = db.scalar("SELECT COUNT(*) FROM items WHERE status='claiming'")
    closed_items = db.scalar("SELECT COUNT(*) FROM items WHERE status='closed'")
    closed_found = db.scalar("SELECT COUNT(*) FROM items WHERE type='found' AND status='closed'")
    closed_lost = db.scalar("SELECT COUNT(*) FROM items WHERE type='lost' AND status='closed'")
    total_users = db.scalar("SELECT COUNT(*) FROM users")
    total_matches = db.scalar("SELECT COUNT(*) FROM matches")
    avg_score = db.scalar("SELECT AVG(score) FROM matches", default=0.0) or 0.0
    total_claims = db.scalar("SELECT COUNT(*) FROM claims")
    pending_claims = db.scalar("SELECT COUNT(*) FROM claims WHERE status='pending'")
    approved_claims = db.scalar("SELECT COUNT(*) FROM claims WHERE status='approved'")
    rejected_claims = db.scalar("SELECT COUNT(*) FROM claims WHERE status='rejected'")
    today = datetime.now().strftime("%Y-%m-%d")
    today_new = db.scalar("SELECT COUNT(*) FROM items WHERE substr(created_at,1,10)=?", (today,))
    return DotDict(
        total_items=total_items,
        total_lost=total_lost,
        total_found=total_found,
        open_items=open_items,
        claiming_items=claiming_items,
        closed_items=closed_items,
        closed_found=closed_found,
        closed_lost=closed_lost,
        total_users=total_users,
        total_matches=total_matches,
        avg_match_score=round(float(avg_score), 4),
        total_claims=total_claims,
        pending_claims=pending_claims,
        approved_claims=approved_claims,
        rejected_claims=rejected_claims,
        today_new=today_new,
        return_rate=_rate(closed_found, total_found),
        resolve_rate=_rate(closed_items, total_items),
        claim_approve_rate=_rate(approved_claims, approved_claims + rejected_claims),
    )


def category_distribution():
    """按类别统计物品数量与占比，用于条形图展示。"""
    db = get_db()
    rows = db.query(
        """SELECT category,
                  COUNT(*) AS total,
                  SUM(CASE WHEN type='lost' THEN 1 ELSE 0 END) AS lost,
                  SUM(CASE WHEN type='found' THEN 1 ELSE 0 END) AS found
           FROM items GROUP BY category ORDER BY total DESC, category"""
    )
    if not rows:
        return []
    peak = max(row["total"] for row in rows) or 1
    for row in rows:
        row["bar_width"] = round(row["total"] * 100.0 / peak, 1)
    return rows


def trend_last_days(days=7):
    """统计最近 N 天每日新增的寻物、招领与匹配数量。"""
    db = get_db()
    today = datetime.now().date()
    series = []
    for offset in range(days - 1, -1, -1):
        day = today - timedelta(days=offset)
        day_text = day.strftime("%Y-%m-%d")
        lost = db.scalar(
            "SELECT COUNT(*) FROM items WHERE type='lost' AND substr(created_at,1,10)=?",
            (day_text,),
        )
        found = db.scalar(
            "SELECT COUNT(*) FROM items WHERE type='found' AND substr(created_at,1,10)=?",
            (day_text,),
        )
        matches = db.scalar(
            "SELECT COUNT(*) FROM matches WHERE substr(created_at,1,10)=?", (day_text,)
        )
        series.append(
            DotDict(label=day.strftime("%m-%d"), date=day_text, lost=lost, found=found, matches=matches, total=lost + found)
        )
    peak = max([row["total"] for row in series] + [1])
    for row in series:
        row["height_pct"] = round(row["total"] * 100.0 / peak, 1)
        row["lost_height"] = round(row["lost"] * 100.0 / peak, 1)
        row["found_height"] = round(row["found"] * 100.0 / peak, 1)
    return series


def recent_items(limit=6, item_type=None):
    db = get_db()
    if item_type:
        return db.query(
            "SELECT * FROM items WHERE type=? ORDER BY id DESC LIMIT ?", (item_type, int(limit))
        )
    return db.query("SELECT * FROM items ORDER BY id DESC LIMIT ?", (int(limit),))


def recent_top_matches(limit=5):
    """首页展示的最新高匹配度记录。"""
    db = get_db()
    rows = db.query(
        """SELECT m.score, m.reasons, l.title AS lost_title, l.location AS lost_location,
                  f.title AS found_title, f.location AS found_location
           FROM matches m
           JOIN items l ON l.id = m.lost_item_id
           JOIN items f ON f.id = m.found_item_id
           WHERE l.status<>'closed' OR f.status<>'closed'
           ORDER BY m.score DESC, m.id DESC LIMIT ?""",
        (int(limit),),
    )
    return rows
