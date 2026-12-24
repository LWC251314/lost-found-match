"""匹配算法演示脚本 v2：展示多特征加权评分、分项得分与匹配理由。"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.services.matcher import (  # noqa: E402
    DEFAULT_THRESHOLD,
    WEIGHTS,
    build_idf,
    item_text,
    match_items,
)
from app.services.tokenizer import tokenize  # noqa: E402


def make_item(title, description, category, color, location, event_time):
    return {
        "title": title,
        "description": description,
        "category": category,
        "color": color,
        "location": location,
        "event_time": event_time,
    }


CASES = [
    (
        "高匹配：黑色折叠雨伞",
        make_item("黑色折叠雨伞", "折叠伞 黑色 自动伞，伞柄上挂着一个棕色小熊挂件", "生活用品", "黑色", "图书馆一楼大厅", "2026-12-20 15:00"),
        make_item("黑色折叠雨伞", "在图书馆二楼自习室捡到一把黑色折叠雨伞，伞柄有小熊挂件", "生活用品", "黑色", "图书馆二楼自习室", "2026-12-20 16:30"),
    ),
    (
        "较高匹配：校园卡",
        make_item("校园卡", "蓝色卡套校园卡，学号 20230101，在食堂刷卡后遗失", "证件卡类", "蓝色", "第一食堂二楼", "2026-12-19 12:10"),
        make_item("校园卡", "在第一食堂餐桌上捡到一张校园卡，蓝色卡套，已暂存值班室", "证件卡类", "蓝色", "第一食堂", "2026-12-19 12:40"),
    ),
    (
        "边缘匹配：手机与耳机（同区域、不同物品）",
        make_item("黑色苹果手机", "iPhone 15 黑色手机，透明手机壳", "电子数码", "黑色", "第二教学楼203教室", "2026-12-18 10:00"),
        make_item("白色蓝牙耳机", "白色无线蓝牙耳机，带充电盒", "电子数码", "白色", "第二教学楼", "2026-12-18 11:00"),
    ),
    (
        "不匹配：校园卡与足球",
        make_item("校园卡", "蓝色卡套校园卡，学号 20230101", "证件卡类", "蓝色", "第一食堂二楼", "2026-12-19 12:10"),
        make_item("足球", "操场捡到一个白色足球", "运动器材", "白色", "操场", "2026-12-19 17:00"),
    ),
]


def main():
    print("=" * 72)
    print("多特征加权匹配算法演示（阈值 %.2f）" % DEFAULT_THRESHOLD)
    print("权重：文本 %.2f / 类别 %.2f / 颜色 %.2f / 地点 %.2f / 时间 %.2f" % (
        WEIGHTS["text"], WEIGHTS["category"], WEIGHTS["color"], WEIGHTS["location"], WEIGHTS["time"]))
    for name, lost_item, found_item in CASES:
        corpus = [tokenize(item_text(lost_item)), tokenize(item_text(found_item))]
        idf = build_idf(corpus)
        result = match_items(lost_item, found_item, idf)
        print("=" * 72)
        print("场景：%s" % name)
        print("  综合匹配度: %.2f%%  (%.4f)  -> %s" % (
            result["score"] * 100, result["score"],
            "命中，收录为匹配线索" if result["score"] >= DEFAULT_THRESHOLD else "低于阈值，不收录"))
        print("  分项得分: 文本 %.4f | 类别 %.4f | 颜色 %.4f | 地点 %.4f | 时间 %.4f%s" % (
            result["text_score"], result["category_score"], result["color_score"],
            result["location_score"], result["time_score"],
            "  [触发文本门控抑制 x0.6]" if result.get("gated") else ""))
        print("  匹配理由:")
        for reason in result["reasons"]:
            print("    - %s" % reason)


if __name__ == "__main__":
    main()
