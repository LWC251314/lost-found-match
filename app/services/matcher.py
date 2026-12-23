"""智能匹配算法 v1：文本相似度（TF-IDF 余弦 + 关键词 Jaccard）与类别相似度。

发布物品时先计算文本特征，再与候选集合逐一比对并输出得分与理由。
后续 v2 将在此基础上融合颜色、地点与时间衰减特征。
"""
import math
from collections import Counter

from app import constants
from app.services.tokenizer import keyword_tokens, tokenize

VERSION = "1.0"
WEIGHT_TEXT = 0.7
WEIGHT_CATEGORY = 0.3
DEFAULT_THRESHOLD = 0.30
TOP_N = 10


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
    tokens_a = tokenize(text_a)
    tokens_b = tokenize(text_b)
    vector_a = tfidf_vector(tokens_a, idf)
    vector_b = tfidf_vector(tokens_b, idf)
    cos = cosine(vector_a, vector_b)
    kw_a = set(keyword_tokens(text_a))
    kw_b = set(keyword_tokens(text_b))
    jac = jaccard(kw_a, kw_b)
    return round(0.6 * cos + 0.4 * jac, 4)


def match_items(item_a, item_b, idf=None):
    """计算两条信息的匹配得分（v1 简化模型）。"""
    text_score = text_similarity(item_text(item_a), item_text(item_b), idf)
    category_score = constants.category_similarity(item_a["category"], item_b["category"])
    score = round(WEIGHT_TEXT * text_score + WEIGHT_CATEGORY * category_score, 4)
    reasons = []
    if text_score >= 0.5:
        reasons.append("描述文本相似度较高（%.2f）" % text_score)
    elif text_score >= 0.25:
        reasons.append("描述文本部分相似（%.2f）" % text_score)
    if category_score >= 0.99:
        reasons.append("类别一致：%s" % item_a["category"])
    elif category_score >= 0.4:
        reasons.append("类别相近：%s / %s" % (item_a["category"], item_b["category"]))
    if not reasons:
        reasons.append("综合特征匹配度 %.0f%%" % (score * 100))
    return {
        "score": score,
        "text_score": text_score,
        "category_score": category_score,
        "color_score": 0.0,
        "location_score": 0.0,
        "time_score": 0.0,
        "reasons": reasons,
        "version": VERSION,
    }


def rank_matches(item, candidates, idf=None, threshold=DEFAULT_THRESHOLD, top_n=TOP_N):
    """对候选集合打分、按阈值过滤并返回 Top-N。"""
    results = []
    for candidate in candidates:
        result = match_items(item, candidate, idf)
        if result["score"] >= threshold:
            results.append((candidate, result))
    results.sort(key=lambda pair: pair[1]["score"], reverse=True)
    return results[:top_n]
