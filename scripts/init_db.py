"""初始化数据库表结构：python scripts/init_db.py"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.db import init_db  # noqa: E402
from config import Config  # noqa: E402


def main():
    init_db(Config.DB_PATH)
    print("数据库初始化完成：%s" % Config.DB_PATH)
    print("提示：可继续执行 python scripts/seed_data.py 写入演示数据")


if __name__ == "__main__":
    main()
