"""认领业务服务：认领申请、审核与物品状态流转。"""
from datetime import datetime, timedelta

from app.db import get_db, now_str


def create_claim(user, item, verify_input, message=""):
    """提交认领申请：校验资格与重复申请，成功后将物品状态置为认领审核中。"""
    if item is None:
        return False, "物品信息不存在"
    if item["type"] != "found":
        return False, "只能对招领信息发起认领申请"
    if item["user_id"] == user["id"]:
        return False, "不能认领自己发布的物品"
    if item["status"] not in ("open", "claiming"):
        return False, "该物品当前不可申请认领"
    if not (verify_input or "").strip():
        return False, "请填写验证问题的答案"
    db = get_db()
    existing = db.query_one(
        "SELECT id FROM claims WHERE item_id=? AND applicant_id=? AND status IN ('pending','approved')",
        (item["id"], user["id"]),
    )
    if existing:
        return False, "您已提交过该物品的认领申请，请耐心等待审核"
    now = now_str()
    claim_id = db.execute(
        """INSERT INTO claims (item_id, applicant_id, message, verify_input, status, created_at)
           VALUES (?,?,?,?,?,?)""",
        (item["id"], user["id"], (message or "").strip(), verify_input.strip(), "pending", now),
    )
    db.execute(
        "UPDATE items SET status='claiming', updated_at=? WHERE id=? AND status='open'",
        (now, item["id"]),
    )
    return True, "认领申请已提交，请等待物主审核（申请编号 #%d）" % claim_id


def review_claim(actor, claim_id, action, note=""):
    """审核认领申请（仅物品发布者或管理员可操作）。

    通过：物品置为已完结，其余待审核申请自动驳回，并联动关闭申请人匹配的寻物启事；
    驳回：若该物品已无其他待审核申请，则状态回退为招领中。
    """
    db = get_db()
    claim = db.query_one("SELECT * FROM claims WHERE id=?", (claim_id,))
    if not claim:
        return False, "认领申请不存在"
    item = db.query_one("SELECT * FROM items WHERE id=?", (claim["item_id"],))
    if item is None:
        return False, "关联物品不存在"
    if actor["role"] != "admin" and item["user_id"] != actor["id"]:
        return False, "无权审核该认领申请"
    if claim["status"] != "pending":
        return False, "该申请已处理，不能重复审核"
    if action not in ("approve", "reject"):
        return False, "无效的审核操作"
    now = now_str()
    if action == "approve":
        if item["status"] == "closed":
            return False, "该物品已完成认领"
        db.execute(
            "UPDATE claims SET status='approved', review_note=?, reviewed_at=? WHERE id=?",
            (note or "审核通过", now, claim_id),
        )
        db.execute(
            "UPDATE claims SET status='rejected', review_note=?, reviewed_at=? WHERE item_id=? AND id<>? AND status='pending'",
            ("物品已被他人认领", now, item["id"], claim_id),
        )
        db.execute("UPDATE items SET status='closed', updated_at=? WHERE id=?", (now, item["id"]))
        linked_lost = db.query(
            """SELECT m.lost_item_id FROM matches m
               JOIN items l ON l.id = m.lost_item_id
               WHERE m.found_item_id=? AND l.user_id=? AND l.status<>'closed'""",
            (item["id"], claim["applicant_id"]),
        )
        for row in linked_lost:
            db.execute("UPDATE items SET status='closed', updated_at=? WHERE id=?", (now, row["lost_item_id"]))
        return True, "已通过认领申请，物品标记为已认领"
    final_note = note or "审核未通过"
    db.execute(
        "UPDATE claims SET status='rejected', review_note=?, reviewed_at=? WHERE id=?",
        (final_note, now, claim_id),
    )
    remaining = db.scalar(
        "SELECT COUNT(*) FROM claims WHERE item_id=? AND status='pending'", (item["id"],), default=0
    )
    if remaining == 0 and item["status"] == "claiming":
        db.execute("UPDATE items SET status='open', updated_at=? WHERE id=?", (now, item["id"]))
    return True, "已驳回该认领申请"


def close_item(actor, item):
    """发布者或管理员手动完结物品信息；存在待审核申请时禁止直接完结。"""
    if item is None:
        return False, "物品不存在"
    if actor["role"] != "admin" and item["user_id"] != actor["id"]:
        return False, "无权操作该物品"
    if item["status"] == "closed":
        return False, "该物品已完结"
    db = get_db()
    pending = db.scalar(
        "SELECT COUNT(*) FROM claims WHERE item_id=? AND status='pending'", (item["id"],), default=0
    )
    if pending > 0:
        return False, "仍有待审核的认领申请，请先完成审核"
    db.execute(
        "UPDATE items SET status='closed', updated_at=? WHERE id=?", (now_str(), item["id"])
    )
    return True, "已标记为完结"


def reopen_item(actor, item):
    """重新开启已完结的物品信息。"""
    if item is None:
        return False, "物品不存在"
    if actor["role"] != "admin" and item["user_id"] != actor["id"]:
        return False, "无权操作该物品"
    if item["status"] != "closed":
        return False, "只有已完结的信息可以重新开启"
    db = get_db()
    db.execute("UPDATE items SET status='open', updated_at=? WHERE id=?", (now_str(), item["id"]))
    return True, "已重新开启该信息"



def close_stale_items(days=30):
    """把事件时间早于阈值且仍未完结的物品自动归档，并驳回其待审核认领。

    返回本次归档的物品数量。
    """
    days = max(1, int(days))
    threshold = (datetime.now() - timedelta(days=days)).strftime("%Y-%m-%d %H:%M:%S")
    db = get_db()
    rows = db.query(
        "SELECT id FROM items WHERE status IN ('open','claiming') AND event_time < ?",
        (threshold,),
    )
    now = now_str()
    for row in rows:
        db.execute("UPDATE items SET status='closed', updated_at=? WHERE id=?", (now, row["id"]))
        db.execute(
            """UPDATE claims SET status='rejected', review_note=?, reviewed_at=?
               WHERE item_id=? AND status='pending'""",
            ("物品已超期自动归档", now, row["id"]),
        )
    return len(rows)
