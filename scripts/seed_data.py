"""写入基础演示数据（v1）：python scripts/seed_data.py"""
import os
import sys
from datetime import datetime, timedelta

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import get_db, init_db, now_str  # noqa: E402
from app.security import hash_password  # noqa: E402
from app.services import match_service  # noqa: E402
from config import Config  # noqa: E402


def days_ago(days, hour=10, minute=0):
    moment = datetime.now() - timedelta(days=days)
    return moment.replace(hour=hour, minute=minute, second=0, microsecond=0)


def main():
    init_db(Config.DB_PATH, reset=True)
    db = get_db()
    admin_id = db.execute(
        "INSERT INTO users (username, password_hash, real_name, role, created_at) VALUES (?,?,?,?,?)",
        ("admin", hash_password("admin123"), "系统管理员", "admin", now_str()),
    )
    demo_id = db.execute(
        "INSERT INTO users (username, password_hash, real_name, role, created_at) VALUES (?,?,?,?,?)",
        ("demo", hash_password("123456"), "张同学", "user", now_str()),
    )
    lisi_id = db.execute(
        "INSERT INTO users (username, password_hash, real_name, role, created_at) VALUES (?,?,?,?,?)",
        ("lisi", hash_password("123456"), "李同学", "user", now_str()),
    )

    items = [
        (demo_id, "lost", "黑色折叠雨伞", "生活用品", "黑色", "图书馆一楼大厅", days_ago(2, 15, 0), "折叠雨伞 黑色 自动伞，伞柄上挂着一个棕色小熊挂件", "", "", 2),
        (lisi_id, "found", "黑色折叠雨伞", "生活用品", "黑色", "图书馆二楼自习室", days_ago(2, 16, 30), "在图书馆二楼自习室捡到一把黑色折叠雨伞，伞柄有小熊挂件", "雨伞挂件是什么？", "棕色小熊挂件", 2),
        (demo_id, "lost", "白色蓝牙耳机", "电子数码", "白色", "田径场看台", days_ago(1, 18, 20), "白色无线蓝牙耳机，带充电盒，盒盖上有贴纸痕迹", "", "", 1),
        (lisi_id, "found", "白色蓝牙耳机", "电子数码", "白色", "田径场", days_ago(1, 19, 5), "操场看台捡到白色蓝牙耳机充电盒，里面有耳机", "耳机品牌是什么？", "小米蓝牙耳机", 1),
    ]
    for row in items:
        created = row[10]
        event_time = row[6].strftime("%Y-%m-%d %H:%M")
        created_at = row[6].strftime("%Y-%m-%d %H:%M:%S")
        db.execute(
            """INSERT INTO items (user_id, type, title, category, color, location, event_time, description,
               verify_question, verify_answer, status, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
            (row[0], row[1], row[2], row[3], row[4], row[5], event_time, row[7], row[8], row[9], "open", created_at, created_at),
        )

    for item in db.query("SELECT id FROM items WHERE status='open'"):
        match_service.run_matching_for_item(item["id"])

    print("演示数据写入完成：用户 %d 位，信息 %d 条，匹配 %d 条" % (
        db.scalar("SELECT COUNT(*) FROM users"),
        db.scalar("SELECT COUNT(*) FROM items"),
        db.scalar("SELECT COUNT(*) FROM matches"),
    ))
    print("管理员账号：admin / admin123；普通用户：demo / 123456")


if __name__ == "__main__":
    main()
