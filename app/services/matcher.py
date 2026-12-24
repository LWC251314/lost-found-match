"""智能匹配算法 v2：多特征加权评分模型与可解释匹配理由。

评分公式：
    score = 0.35 * 文本相似度 + 0.20 * 类别相似度 + 0.12 * 颜色相似度
          + 0.18 * 地点相似度 + 0.15 * 时间接近度

其中时间接近度采用指数衰减 exp(-Δt / 72h)；当文本证据不足（<0.15）且类别不完全
一致时，对总分乘以 0.6 的抑制系数以降低误匹配。总分达到阈值（默认 0.45）才认定为匹配。
"""
import math
from collections import Counter
from datetime import datetime

from app import constants
from app.services.tokenizer import keyword_tokens, tokenize

VERSION = "2.0"
WEIGHTS = {
    "text": 0.35,
    "category": 0.20,
    "color": 0.12,
    "location": 0.18,
    "time": 0.15,
}
TEXT_WEIGHT_TFIDF = 0.6
TEXT_WEIGHT_KEYWORD = 0.4
TIME_DECAY_HOURS = 72.0
TEXT_GATE_THRESHOLD = 0.15
TEXT_GATE_FACTOR = 0.6
DEFAULT_THRESHOLD = 0.45
TOP_N = 10

_TIME_FORMATS = ("%Y-%m-%d %H:%M:%S", "%Y-%m-%d %H:%M", "%Y-%m-%d")


def item_text(item):
    """把标题与描述拼接为待匹配文本。"""
    return "%s %s" % (item["title"], item["description"])


def build_idf(corpus_tokens):
    """基于候选语料计算平滑 IDF：idf(t) = ln((N+1)/(df(t)+1)) + 1。"""
    total = len(corpus_tokens) or 1
    df = Counter()
    for tokens in corpus_tokens:
        for token in set(tokens):
            df[token] += 1
    return {token: math.log((total + 1.0) / (count + 1.0)) + 1.0 for token, count in df.items()}


def tfidf_vector(tokens, idf):
    """计算归一化词频（0.5 + 0.5 * tf/max_tf）加权的 TF-IDF 向量。"""
    counts = Counter(tokens)
    if not counts:
        return {}
    max_tf = max(counts.values())
    return {
        token: (0.5 + 0.5 * count / max_tf) * idf.get(token, 1.0)
        for token, count in counts.items()
    }


def cosine(vector_a, vector_b):
    if not vector_a or not vector_b:
        return 0.0
    if len(vector_a) > len(vector_b):
        vector_a, vector_b = vector_b, vector_a
    dot = sum(value * vector_b.get(token, 0.0) for token, value in vector_a.items())
    norm_a = math.sqrt(sum(value * value for value in vector_a.values()))
    norm_b = math.sqrt(sum(value * value for value in vector_b.values()))
    if norm_a == 0 or norm_b == 0:
        return 0.0
    return dot / (norm_a * norm_b)


def jaccard(set_a, set_b):
    if not set_a or not set_b:
        return 0.0
    return len(set_a & set_b) / float(len(set_a | set_b))


def text_similarity(text_a, text_b, idf=None):
    """文本相似度 = 0.6 * TF-IDF 余弦 + 0.4 * 关键词 Jaccard。"""
    idf = idf or {}
    vector_a = tfidf_vector(tokenize(text_a), idf)
    vector_b = tfidf_vector(tokenize(text_b), idf)
    cos = cosine(vector_a, vector_b)
    jac = jaccard(set(keyword_tokens(text_a)), set(keyword_tokens(text_b)))
    return round(TEXT_WEIGHT_TFIDF * cos + TEXT_WEIGHT_KEYWORD * jac, 4)


def parse_datetime(value):
    """解析数据库中的时间字符串，失败时返回 None。"""
    text = str(value or "").strip()
    for fmt in _TIME_FORMATS:
        try:
            return datetime.strptime(text, fmt)
        except ValueError:
            continue
    return None


def time_similarity(time_a, time_b):
    """时间接近度：exp(-|Δt| / 72h)，缺失时间按 0.5 处理。"""
    moment_a = parse_datetime(time_a)
    moment_b = parse_datetime(time_b)
    if moment_a is None or moment_b is None:
        return 0.5, None
    hours = abs((moment_a - moment_b).total_seconds()) / 3600.0
    return round(math.exp(-hours / TIME_DECAY_HOURS), 4), hours


def _build_reasons(category_score, text_score, color_score, location_score, time_score, hours, item_a, item_b):
    reasons = []
    if category_score >= 0.99:
        reasons.append("类别一致：%s" % item_a["category"])
    elif category_score >= 0.35:
        reasons.append("类别相近：%s / %s" % (item_a["category"], item_b["category"]))
    if text_score >= 0.55:
        reasons.append("描述文本高度相似（%.2f）" % text_score)
    elif text_score >= 0.3:
        reasons.append("描述文本部分相似（%.2f）" % text_score)
    if color_score >= 0.99:
        reasons.append("颜色一致：%s" % item_a["color"])
    elif color_score >= 0.55:
        reasons.append("色系相近：%s / %s" % (item_a["color"], item_b["color"]))
    if location_score >= 0.99:
        reasons.append("地点一致：%s" % item_a["location"])
    elif location_score >= 0.6:
        area = constants.location_area(item_a["location"]) or constants.location_area(item_b["location"])
        reasons.append("地点相近：同属%s" % (area or "同一区域"))
    if hours is not None and time_score >= 0.7:
        reasons.append("时间接近（相差约 %.1f 小时）" % hours)
    elif time_score >= 0.4:
        reasons.append("时间相隔较近")
    return reasons


def match_items(item_a, item_b, idf=None):
    """计算两条信息的综合匹配度（0~1），返回总分、分项得分与匹配理由。"""
    text_score = text_similarity(item_text(item_a), item_text(item_b), idf)
    category_score = round(constants.category_similarity(item_a["category"], item_b["category"]), 4)
    color_score = round(constants.color_similarity(item_a.get("color"), item_b.get("color")), 4)
    location_score = round(constants.location_similarity(item_a.get("location"), item_b.get("location")), 4)
    time_score, hours = time_similarity(item_a.get("event_time"), item_b.get("event_time"))

    score = (
        WEIGHTS["text"] * text_score
        + WEIGHTS["category"] * category_score
        + WEIGHTS["color"] * color_score
        + WEIGHTS["location"] * location_score
        + WEIGHTS["time"] * time_score
    )
    gated = False
    if text_score < TEXT_GATE_THRESHOLD and category_score < 0.99:
        score *= TEXT_GATE_FACTOR
        gated = True
    score = round(min(1.0, max(0.0, score)), 4)

    reasons = _build_reasons(category_score, text_score, color_score, location_score, time_score, hours, item_a, item_b)
    if not reasons:
        reasons.append("综合特征匹配度 %.0f%%" % (score * 100))
    return {
        "score": score,
        "text_score": text_score,
        "category_score": category_score,
        "color_score": color_score,
        "location_score": location_score,
        "time_score": time_score,
        "gated": gated,
        "reasons": reasons,
        "version": VERSION,
    }


def rank_matches(item, candidates, idf=None, threshold=DEFAULT_THRESHOLD, top_n=TOP_N):
    """对候选集合打分、按阈值过滤并按得分降序返回 Top-N。"""
    results = []
    for candidate in candidates:
        result = match_items(item, candidate, idf)
        if result["score"] >= threshold:
            results.append((candidate, result))
    results.sort(key=lambda pair: pair[1]["score"], reverse=True)
    return results[:top_n]
