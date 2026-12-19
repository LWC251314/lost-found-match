"""业务常量：物品类别、颜色色系、校园地点区域与相似度基础函数。"""

TYPE_LABELS = {"lost": "寻物启事", "found": "招领信息"}

CATEGORIES = [
    "证件卡类", "电子数码", "书籍资料", "钥匙饰品",
    "衣物包袋", "生活用品", "运动器材", "其他",
]

# 跨类别之间的相近程度（同类别为 1.0，未列出的不同类别为 0.1）
RELATED_CATEGORIES = {
    ("电子数码", "生活用品"): 0.45,
    ("衣物包袋", "运动器材"): 0.4,
    ("证件卡类", "其他"): 0.3,
    ("书籍资料", "生活用品"): 0.3,
    ("钥匙饰品", "衣物包袋"): 0.3,
}

COLORS = [
    "黑色", "白色", "灰色", "银色", "红色", "蓝色", "绿色",
    "黄色", "棕色", "粉色", "紫色", "金色", "透明", "彩色", "其他",
]

COLOR_FAMILIES = {
    "黑色": "深色", "灰色": "深色", "棕色": "深色",
    "白色": "浅色", "透明": "浅色",
    "银色": "冷色", "蓝色": "冷色", "绿色": "冷色",
    "红色": "暖色", "黄色": "暖色", "金色": "暖色",
    "粉色": "暖色", "紫色": "暖色", "彩色": "其他", "其他": "其他",
}

# 校园地点词典：区域 -> 该区域常见地点（用于地点归一化与同区域判定）
CAMPUS_AREAS = {
    "第一教学楼": ["第一教学楼", "一教", "教一"],
    "第二教学楼": ["第二教学楼", "二教", "教二"],
    "图书馆": ["图书馆", "图书馆一楼", "图书馆二楼", "图书馆三楼", "图书馆自习室"],
    "第一食堂": ["第一食堂", "一食堂", "第一食堂二楼"],
    "第二食堂": ["第二食堂", "二食堂", "第二食堂二楼"],
    "体育馆": ["体育馆", "体育馆门口", "体育馆看台"],
    "田径场": ["田径场", "操场", "操场看台"],
    "实验楼": ["实验楼", "实验楼一楼", "实验楼机房"],
    "宿舍区": ["1号宿舍楼", "2号宿舍楼", "3号宿舍楼", "4号宿舍楼", "宿舍区"],
    "校门与快递站": ["校门口", "东门", "西门", "菜鸟驿站", "快递站"],
    "公共区域": ["中心广场", "林荫道", "停车场", "卫生间", "其他区域"],
}

LOCATION_OPTIONS = [(area, places) for area, places in CAMPUS_AREAS.items()]

ITEM_STATUSES = ["open", "claiming", "closed"]
CLAIM_STATUSES = ["pending", "approved", "rejected"]


def category_similarity(a, b):
    """类别相似度：一致 1.0，相关类别按配置取值，否则 0.1。"""
    if not a or not b:
        return 0.3
    if a == b:
        return 1.0
    for (x, y), value in RELATED_CATEGORIES.items():
        if {a, b} == {x, y}:
            return value
    return 0.1


def color_similarity(a, b):
    """颜色相似度：一致 1.0，同色系 0.55，缺失/其他 0.4，不同色系 0.0。"""
    if not a or not b or a == "其他" or b == "其他":
        return 0.4
    if a == b:
        return 1.0
    family_a = COLOR_FAMILIES.get(a, "其他")
    family_b = COLOR_FAMILIES.get(b, "其他")
    if family_a != "其他" and family_a == family_b:
        return 0.55
    return 0.0


def location_area(location):
    """把自由文本地点归一化到校园区域，无法识别时返回空字符串。"""
    text = (location or "").strip()
    if not text:
        return ""
    for area, places in CAMPUS_AREAS.items():
        if area in text:
            return area
        for place in places:
            if place in text or (len(text) >= 2 and text in place):
                return area
    return ""


def location_similarity(a, b):
    """地点相似度：一致 1.0，包含 0.8，同区域 0.65，缺失 0.4，否则 0.0。"""
    a = (a or "").strip()
    b = (b or "").strip()
    if not a or not b:
        return 0.4
    if a == b:
        return 1.0
    if a in b or b in a:
        return 0.8
    area_a = location_area(a)
    area_b = location_area(b)
    if area_a and area_a == area_b:
        return 0.65
    return 0.0
