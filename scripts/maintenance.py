"""运维脚本：归档超期未处理物品，并可重算开放信息的匹配结果。

用法：
    python scripts/maintenance.py --days 30              # 仅归档超期物品
    python scripts/maintenance.py --days 30 --rematch    # 归档后重算开放信息的匹配
"""
import argparse
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
if BASE_DIR not in sys.path:
    sys.path.insert(0, BASE_DIR)

from app import create_app  # noqa: E402
from app.db import get_db  # noqa: E402
from app.services import claim_service, match_service  # noqa: E402
from config import Config  # noqa: E402


def main():
    parser = argparse.ArgumentParser(description="失物招领平台数据维护脚本")
    parser.add_argument("--days", type=int, default=30, help="事件时间超过多少天的未完结物品自动归档")
    parser.add_argument("--rematch", action="store_true", help="归档后为仍开放的信息重新计算匹配")
    parser.add_argument("--db", default=Config.DB_PATH, help="SQLite 数据库文件路径")
    args = parser.parse_args()
    create_app(db_path=args.db)
    archived = claim_service.close_stale_items(args.days)
    print("已归档超期物品 %d 条（阈值 %d 天）" % (archived, args.days))
    if args.rematch:
        rows = get_db().query("SELECT id FROM items WHERE status='open' ORDER BY id")
        for row in rows:
            match_service.run_matching_for_item(row["id"])
        print("已为 %d 条开放中的信息重新计算匹配" % len(rows))


if __name__ == "__main__":
    main()
