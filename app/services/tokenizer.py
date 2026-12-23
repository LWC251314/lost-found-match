"""中文分词与文本特征提取（纯标准库实现，不依赖第三方分词库）。

策略：英文/数字串整体切分；中文连续段先基于领域词典做正向最大匹配，
再补充相邻二元字组（bigram）弥补词典未覆盖的词，最后过滤停用词与噪声。
"""
import re

DOMAIN_WORDS = sorted(
    {
        # 常见物品及配件
        "充电宝", "充电器", "充电头", "数据线", "耳机盒", "充电盒", "耳机仓",
        "蓝牙耳机", "无线耳机", "耳机", "手机", "平板", "笔记本电脑", "电脑",
        "鼠标", "键盘", "U盘", "移动硬盘", "相机", "手表", "智能手环", "手环",
        "校园卡", "学生卡", "学生证", "身份证", "银行卡", "饭卡", "水卡",
        "借书证", "图书证", "门禁卡", "钥匙扣", "钥匙串", "钥匙", "雨伞",
        "折叠伞", "保温杯", "水杯", "杯子", "钱包", "卡包", "书包", "双肩包",
        "单肩包", "手提包", "帆布包", "行李箱", "拉杆箱", "眼镜盒", "眼镜",
        "帽子", "围巾", "手套", "外套", "卫衣", "衬衫", "运动鞋", "篮球",
        "足球", "羽毛球拍", "羽毛球", "乒乓球拍", "跳绳", "教材", "课本",
        "笔记本", "作业本", "钢笔", "中性笔", "雨衣", "自行车", "挂件",
        "小熊", "卡通", "伞柄", "卡套",
        # 颜色词
        "黑色", "白色", "灰色", "银色", "红色", "蓝色", "绿色", "黄色",
        "棕色", "粉色", "紫色", "金色", "透明", "彩色",
        # 品牌词
        "苹果", "华为", "小米", "联想", "戴尔", "荣耀", "三星",
        # 校园地点词
        "图书馆", "第一教学楼", "第二教学楼", "第一食堂", "第二食堂",
        "体育馆", "田径场", "操场", "实验楼", "宿舍楼", "菜鸟驿站",
        "快递站", "校门口", "中心广场", "自习室", "教室", "看台",
    },
    key=lambda word: (-len(word), word),
)

DOMAIN_SET = set(DOMAIN_WORDS)

# 常见停用词与双字噪声
STOPWORDS = {
    "的", "了", "在", "是", "我", "有", "和", "就", "不", "人", "都", "一",
    "一个", "上", "也", "很", "到", "说", "要", "去", "你", "会", "着",
    "没有", "看", "好", "自己", "这", "那", "里", "与", "及", "或", "把",
    "被", "让", "给", "于", "为", "中", "内", "外", "后", "前", "左", "右",
    "边", "旁", "附近", "大约", "左右", "可能", "好像", "应该", "东西",
    "物品", "一下", "一个", "这个", "那个", "什么", "怎么", "以及", "或者",
    "因为", "所以", "但是", "然后", "已经", "正在", "非常", "比较", "如果",
    "我们", "你们", "他们", "这里", "那里", "时候", "时间", "地点", "请",
    "帮忙", "联系", "谢谢", "感谢", "失主", "捡到", "拾到", "丢失", "遗失",
    "发现", "看到", "寻找", "归还", "领取", "联系我", "本人", "同学",
}

_STOP_CHARS = set("的了在是我有和就不人都一上也很到说要去你会着这那与及或把被让给于为中内外后前左右边旁")
_WORD_RE = re.compile(r"[a-z0-9]+")
_CHINESE_RUN_RE = re.compile(r"[\u4e00-\u9fff]+")


def normalize(text):
    return (text or "").strip().lower()


def tokenize(text):
    """把文本切分为去重后的特征词列表（保留首次出现顺序）。"""
    text = normalize(text)
    tokens = []
    for match in _WORD_RE.finditer(text):
        tokens.append(match.group())
    for run in _CHINESE_RUN_RE.findall(text):
        index = 0
        length = len(run)
        while index < length:
            matched = None
            for word in DOMAIN_WORDS:
                if len(word) > 1 and run.startswith(word, index):
                    matched = word
                    break
            if matched:
                tokens.append(matched)
                index += len(matched)
            else:
                index += 1
        for pos in range(length - 1):
            bigram = run[pos:pos + 2]
            if bigram[0] in _STOP_CHARS and bigram[1] in _STOP_CHARS:
                continue
            tokens.append(bigram)
    result = []
    for token in tokens:
        if token in STOPWORDS:
            continue
        if len(token) == 1 and not token.isalnum():
            continue
        if len(token) == 1 and "\u4e00" <= token <= "\u9fff":
            continue
        if token not in result:
            result.append(token)
    return result


def keyword_tokens(text):
    """仅提取领域关键词（物品、颜色、品牌等），用于关键词集合相似度。"""
    text = normalize(text)
    found = []
    for word in DOMAIN_WORDS:
        if len(word) > 1 and word in text and word not in found:
            found.append(word)
    return found
