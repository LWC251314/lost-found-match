"""匹配服务：为指定物品触发智能匹配并持久化匹配记录。"""
import json

from app.db import get_db, now_str
from app.helpers import parse_reasons
from app.services.matcher import (
    DEFAULT_THRESHOLD,
    TOP_N,
    build_idf,
    item_text,
    match_items,
)
from app.services.tokenizer import tokenize


def run_matching_for_item(item_id, threshold=None, top_n=None):
    """为单条物品计算与异类（寻物/招领）进行中物品的匹配，写入 matches 表。

    返回按得分降序排列的匹配结果列表（最多 top_n 条）。
    """
    threshold = DEFAULT_THRESHOLD if threshold is None else threshold
    top_n = TOP_N if top_n is None else top_n
    db = get_db()
    item = db.query_one("SELECT * FROM items WHERE id=?", (item_id,))
    if not item or item["status"] == "closed":
        return []
    opposite = "found" if item["type"] == "lost" else "lost"
    candidates = db.query(
        "SELECT * FROM items WHERE type=? AND status<>'closed' AND user_id<>? AND id<>?",
        (opposite, item["user_id"], item_id),
    )
    if not candidates:
        return []

    corpus = [tokenize(item_text(candidate)) for candidate in candidates]
    corpus.append(tokenize(item_text(item)))
    idf = build_idf(corpus)
    now = now_str()
    hit = []
    for candidate in candidates:
        result = match_items(item, candidate, idf)
        if result["score"] < threshold:
            continue
        if item["type"] == "lost":
            lost_id, found_id = item["id"], candidate["id"]
        else:
            lost_id, found_id = candidate["id"], item["id"]
        existing = db.query_one(
            "SELECT id, score FROM matches WHERE lost_item_id=? AND found_item_id=?",
            (lost_id, found_id),
        )
        payload = (
            result["score"], result["text_score"], result["category_score"],
            result["color_score"], result["location_score"], result["time_score"],
            json.dumps(result["reasons"], ensure_ascii=False),
        )
        if existing:
            if result["score"] > existing["score"]:
                db.execute(
                    """UPDATE matches SET score=?, text_score=?, category_score=?, color_score=?,
                       location_score=?, time_score=?, reasons=?, created_at=? WHERE id=?""",
                    payload + (now, existing["id"]),
                )
        else:
            db.execute(
                """INSERT INTO matches (lost_item_id, found_item_id, score, text_score,
                   category_score, color_score, location_score, time_score, reasons, created_at)
                   VALUES (?,?,?,?,?,?,?,?,?,?)""",
                (lost_id, found_id) + payload + (now,),
            )
        row = {"candidate": candidate, "lost_item_id": lost_id, "found_item_id": found_id}
        row.update(result)
        hit.append(row)
    hit.sort(key=lambda row: row["score"], reverse=True)
    return hit[:top_n]


def run_matching_for_user(user_id, threshold=None):
    """为用户所有进行中的信息重新计算匹配，返回 (处理条数, 命中匹配条数)。"""
    db = get_db()
    rows = db.query("SELECT id FROM items WHERE user_id=? AND status='open'", (user_id,))
    total_matches = 0
    for row in rows:
        total_matches += len(run_matching_for_item(row["id"], threshold=threshold))
    return len(rows), total_matches


def get_matches_for_item(item_id, limit=6):
    """查询某条物品的全部匹配记录（关联对方物品信息），按得分降序。"""
    db = get_db()
    rows = db.query(
        """SELECT m.*, i.id AS other_id, i.title AS other_title, i.type AS other_type,
                  i.category AS other_category, i.color AS other_color, i.location AS other_location,
                  i.event_time AS other_time, i.status AS other_status, i.image AS other_image
           FROM matches m
           JOIN items i ON i.id = CASE WHEN m.lost_item_id = ? THEN m.found_item_id ELSE m.lost_item_id END
           WHERE m.lost_item_id = ? OR m.found_item_id = ?
           ORDER BY m.score DESC, m.id DESC LIMIT ?""",
        (item_id, item_id, item_id, int(limit)),
    )
    for row in rows:
        row["reason_list"] = parse_reasons(row.get("reasons"))
    return rows


def get_matches_for_user(user_id, min_score=0.0):
    """查询与当前用户相关（我方是失主或拾得者）的全部匹配记录。"""
    db = get_db()
    rows = db.query(
        """SELECT m.*, l.title AS lost_title, l.category AS lost_category, l.color AS lost_color,
                  l.location AS lost_location, l.event_time AS lost_time, l.status AS lost_status,
                  l.user_id AS lost_user_id, f.title AS found_title, f.category AS found_category,
                  f.color AS found_color, f.location AS found_location, f.event_time AS found_time,
                  f.status AS found_status, f.user_id AS found_user_id
           FROM matches m
           JOIN items l ON l.id = m.lost_item_id
           JOIN items f ON f.id = m.found_item_id
           WHERE (l.user_id = ? OR f.user_id = ?) AND m.score >= ?
           ORDER BY m.score DESC, m.id DESC""",
        (user_id, user_id, float(min_score)),
    )
    for row in rows:
        row["reason_list"] = parse_reasons(row.get("reasons"))
        row["mine_is_lost"] = row["lost_user_id"] == user_id
        if row["mine_is_lost"]:
            row["my_item_id"] = row["lost_item_id"]
            row["my_title"] = row["lost_title"]
            row["other_item_id"] = row["found_item_id"]
            row["other_title"] = row["found_title"]
            row["other_location"] = row["found_location"]
            row["other_time"] = row["found_time"]
            row["other_status"] = row["found_status"]
            row["other_user_id"] = row["found_user_id"]
            row["other_type"] = "found"
        else:
            row["my_item_id"] = row["found_item_id"]
            row["my_title"] = row["found_title"]
            row["other_item_id"] = row["lost_item_id"]
            row["other_title"] = row["lost_title"]
            row["other_location"] = row["lost_location"]
            row["other_time"] = row["lost_time"]
            row["other_status"] = row["lost_status"]
            row["other_user_id"] = row["lost_user_id"]
            row["other_type"] = "lost"
    return rows
