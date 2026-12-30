"""重置数据库并写入演示数据：python scripts/seed_data.py

演示账号：admin / admin123（管理员），demo / 123456（普通用户），
lisi、wangwu、zhaoliu、sunqi 密码均为 123456。
"""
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
    """返回 days 天前（保留指定时分）的时间对象，用于生成演示时间线。"""
    moment = datetime.now() - timedelta(days=days)
    return moment.replace(hour=hour, minute=minute, second=0, microsecond=0)


def insert_user(db, username, password, real_name, role="user", student_id="", phone=""):
    return db.execute(
        """INSERT INTO users (username, password_hash, real_name, student_id, phone, role, created_at)
           VALUES (?,?,?,?,?,?,?)""",
        (username, hash_password(password), real_name, student_id, phone, role, now_str()),
    )


def insert_item(db, spec):
    (user_id, itype, title, category, color, location, moment, description,
     question, answer, status, created_moment) = spec
    return db.execute(
        """INSERT INTO items (user_id, type, title, category, color, location, event_time, description,
           verify_question, verify_answer, status, created_at, updated_at)
           VALUES (?,?,?,?,?,?,?,?,?,?,?,?,?)""",
        (
            user_id, itype, title, category, color, location,
            moment.strftime("%Y-%m-%d %H:%M"), description, question, answer,
            status, created_moment.strftime("%Y-%m-%d %H:%M:%S"),
            created_moment.strftime("%Y-%m-%d %H:%M:%S"),
        ),
    )


def main():
    init_db(Config.DB_PATH, reset=True)
    db = get_db()

    admin_id = insert_user(db, "admin", "admin123", "系统管理员", "admin")
    demo_id = insert_user(db, "demo", "123456", "张同学", "user", "20230102", "13800000002")
    lisi_id = insert_user(db, "lisi", "123456", "李同学", "user", "20230103", "13800000003")
    wangwu_id = insert_user(db, "wangwu", "123456", "王同学", "user", "20230101", "13800000001")
    zhaoliu_id = insert_user(db, "zhaoliu", "123456", "赵同学", "user", "20230104", "13800000004")
    sunqi_id = insert_user(db, "sunqi", "123456", "孙同学", "user", "20230105", "13800000005")

    item_specs = [
        # 1. 黑色折叠雨伞（寻物）与 2. 招领 —— 高匹配示例
        (demo_id, "lost", "黑色折叠雨伞", "生活用品", "黑色", "图书馆一楼大厅", days_ago(2, 15, 0),
         "折叠雨伞 黑色 自动伞，伞柄上挂着一个棕色小熊挂件", "", "", "open", days_ago(3, 15, 10)),
        (lisi_id, "found", "黑色折叠雨伞", "生活用品", "黑色", "图书馆二楼自习室", days_ago(2, 16, 30),
         "在图书馆二楼自习室捡到一把黑色折叠雨伞，伞柄有小熊挂件，已交到二楼服务台",
         "雨伞上有什么挂件？", "棕色小熊挂件", "open", days_ago(3, 17, 0)),
        # 3. 校园卡（寻物）与 4. 招领
        (wangwu_id, "lost", "校园卡", "证件卡类", "蓝色", "第一食堂二楼", days_ago(3, 12, 10),
         "蓝色卡套校园卡，学号 20230101，在食堂刷卡后遗失", "", "", "open", days_ago(4, 12, 30)),
        (lisi_id, "found", "校园卡", "证件卡类", "蓝色", "第一食堂", days_ago(3, 12, 40),
         "在第一食堂二楼餐桌上捡到一张校园卡，蓝色卡套，已暂存食堂值班室",
         "卡套颜色和卡主姓名", "蓝色卡套，王同学", "open", days_ago(4, 13, 0)),
        # 5. 白色蓝牙耳机（寻物）与 6. 招领
        (demo_id, "lost", "白色蓝牙耳机", "电子数码", "白色", "田径场看台", days_ago(1, 18, 20),
         "白色无线蓝牙耳机，带充电盒，盒盖上有贴纸痕迹", "", "", "open", days_ago(2, 18, 40)),
        (zhaoliu_id, "found", "白色蓝牙耳机", "电子数码", "白色", "田径场", days_ago(1, 19, 5),
         "操场看台捡到白色蓝牙耳机充电盒，里面有耳机，已交到体育馆值班室",
         "耳机品牌是什么？", "小米蓝牙耳机", "open", days_ago(2, 19, 30)),
        # 7. 黑色苹果手机（寻物）与 8. 智能手机（招领）
        (wangwu_id, "lost", "黑色苹果手机", "电子数码", "黑色", "第二教学楼203教室", days_ago(4, 10, 0),
         "iPhone 15 黑色手机，透明手机壳，锁屏壁纸是海边日落", "", "", "open", days_ago(5, 10, 20)),
        (zhaoliu_id, "found", "智能手机", "电子数码", "黑色", "第二教学楼204教室", days_ago(4, 11, 30),
         "第二教学楼204教室捡到一部黑色智能手机，透明手机壳，已交到教务处",
         "手机壳样式", "透明手机壳", "open", days_ago(5, 12, 0)),
        # 9. 宿舍钥匙（寻物）与 10. 钥匙串（招领）
        (demo_id, "lost", "宿舍钥匙", "钥匙饰品", "银色", "3号宿舍楼", days_ago(5, 8, 30),
         "一串钥匙，含宿舍钥匙和自行车钥匙，挂着蓝色卡扣", "", "", "open", days_ago(5, 9, 0)),
        (sunqi_id, "found", "钥匙串", "钥匙饰品", "银色", "3号宿舍楼门口", days_ago(5, 9, 20),
         "3号宿舍楼门口捡到一串钥匙，有宿舍钥匙和自行车钥匙，蓝色卡扣",
         "钥匙扣颜色", "蓝色卡扣", "open", days_ago(5, 10, 0)),
        # 11~14. 暂无匹配的信息，用于展示未命中状态
        (wangwu_id, "lost", "高等数学教材", "书籍资料", "白色", "实验楼一楼自习室", days_ago(2, 19, 0),
         "《高等数学》上册教材，封面写有王同学名字，内页有笔记", "", "", "open", days_ago(2, 19, 30)),
        (lisi_id, "lost", "黑色双肩包", "衣物包袋", "黑色", "第一教学楼", days_ago(1, 17, 0),
         "黑色双肩书包，内有笔记本电脑和充电器", "", "", "open", days_ago(1, 17, 40)),
        (zhaoliu_id, "found", "银色保温杯", "生活用品", "银色", "体育馆", days_ago(0, 10, 0),
         "体育馆看台捡到银色保温杯，杯身有贴纸", "杯身有什么贴纸？", "卡通贴纸", "open", days_ago(0, 11, 0)),
        (sunqi_id, "found", "足球", "运动器材", "白色", "操场", days_ago(1, 16, 0),
         "操场捡到一个白色足球", "足球是什么品牌？", "阿迪达斯", "open", days_ago(1, 16, 30)),
        # 15~16. 已完结案例：保温杯已被认领
        (demo_id, "found", "黑色保温杯", "生活用品", "黑色", "第一食堂", days_ago(5, 12, 30),
         "第一食堂捡到黑色保温杯，杯底有卡通小熊贴纸", "杯底是什么图案的贴纸？", "卡通小熊贴纸",
         "closed", days_ago(5, 13, 0)),
        (sunqi_id, "lost", "黑色保温杯", "生活用品", "黑色", "第一食堂", days_ago(5, 12, 0),
         "黑色保温杯，杯底有卡通小熊贴纸", "", "", "closed", days_ago(5, 13, 30)),
        # 17~18. 蓝色充电宝：寻物与招领（含待审核认领申请）
        (wangwu_id, "lost", "蓝色充电宝", "电子数码", "蓝色", "图书馆二楼", days_ago(1, 14, 0),
         "蓝色充电宝，自带一根白色数据线", "", "", "open", days_ago(1, 14, 20)),
        (demo_id, "found", "蓝色充电宝", "电子数码", "蓝色", "图书馆三楼", days_ago(1, 15, 30),
         "图书馆三楼捡到蓝色充电宝，自带一条数据线，已交到前台",
         "充电宝自带什么线？", "自带一根白色数据线", "claiming", days_ago(1, 15, 40)),
    ]
    item_ids = [insert_item(db, spec) for spec in item_specs]

    # 展示用的历史认领记录（已通过）
    cup_item_id = item_ids[14]
    approved_time = days_ago(4, 18, 0).strftime("%Y-%m-%d %H:%M:%S")
    db.execute(
        """INSERT INTO claims (item_id, applicant_id, message, verify_input, status, review_note, created_at, reviewed_at)
           VALUES (?,?,?,?,?,?,?,?)""",
        (cup_item_id, sunqi_id, "杯底有卡通小熊贴纸，是我在食堂落下的", "卡通小熊贴纸",
         "approved", "核对贴纸无误，已归还", days_ago(5, 14, 0).strftime("%Y-%m-%d %H:%M:%S"), approved_time),
    )

    # 演示用的待审核认领申请：王同学申请认领张同学发布的「蓝色充电宝」
    power_item_id = item_ids[17]
    db.execute(
        """INSERT INTO claims (item_id, applicant_id, message, verify_input, status, created_at)
           VALUES (?,?,?,?,?,?)""",
        (power_item_id, wangwu_id, "是我在图书馆二楼丢的充电宝，可提供购买记录", "自带一根白色数据线",
         "pending", days_ago(1, 16, 10).strftime("%Y-%m-%d %H:%M:%S")),
    )

    # 对所有进行中的信息运行匹配算法，生成匹配记录
    for row in db.query("SELECT id FROM items WHERE status<>'closed' ORDER BY id"):
        match_service.run_matching_for_item(row["id"])

    print("演示数据写入完成！")
    print("  用户: %d 位 | 信息: %d 条 | 匹配记录: %d 条 | 认领申请: %d 条" % (
        db.scalar("SELECT COUNT(*) FROM users"),
        db.scalar("SELECT COUNT(*) FROM items"),
        db.scalar("SELECT COUNT(*) FROM matches"),
        db.scalar("SELECT COUNT(*) FROM claims"),
    ))
    print("  管理员: admin / admin123    普通用户: demo / 123456（lisi、wangwu、zhaoliu、sunqi 密码均为 123456）")
    print("  启动服务: python run.py  ->  http://127.0.0.1:5000")


if __name__ == "__main__":
    main()
