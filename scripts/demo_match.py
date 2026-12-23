"""匹配算法演示脚本 v1：观察分词、TF-IDF 向量与文本相似度输出。"""
import os
import sys

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, BASE_DIR)

from app.services.matcher import build_idf, match_items, text_similarity  # noqa: E402
from app.services.tokenizer import keyword_tokens, tokenize  # noqa: E402

SAMPLE_LOST = {
    "title": "黑色折叠雨伞",
    "description": "折叠伞 黑色 自动伞，伞柄上挂着一个棕色小熊挂件",
}
SAMPLE_FOUND = {
    "title": "黑色折叠雨伞",
    "description": "在图书馆二楼自习室捡到一把黑色折叠雨伞，伞柄有小熊挂件",
}
SAMPLE_OTHER = {
    "title": "白色蓝牙耳机",
    "description": "白色无线蓝牙耳机，带充电盒，盒盖上有贴纸痕迹",
}


def main():
    print("=" * 60)
    print("文本分词演示")
    for name, item in [("寻物", SAMPLE_LOST), ("招领", SAMPLE_FOUND), ("无关物品", SAMPLE_OTHER)]:
        text = item["title"] + " " + item["description"]
        print("[%s] %s" % (name, text))
        print("  分词结果: %s" % tokenize(text))
        print("  关键词集: %s" % keyword_tokens(text))

    corpus = [tokenize(item["title"] + " " + item["description"]) for item in (SAMPLE_LOST, SAMPLE_FOUND, SAMPLE_OTHER)]
    idf = build_idf(corpus)
    print("-" * 60)
    print("IDF 词项数量: %d" % len(idf))

    lost_text = SAMPLE_LOST["title"] + " " + SAMPLE_LOST["description"]
    found_text = SAMPLE_FOUND["title"] + " " + SAMPLE_FOUND["description"]
    other_text = SAMPLE_OTHER["title"] + " " + SAMPLE_OTHER["description"]
    print("寻物 vs 招领 文本相似度: %.4f" % text_similarity(lost_text, found_text, idf))
    print("寻物 vs 耳机 文本相似度: %.4f" % text_similarity(lost_text, other_text, idf))
    print("-" * 60)
    print("简化匹配得分（v1：文本 0.7 + 类别 0.3）:")
    print("  寻物 vs 招领: %.4f" % match_items(SAMPLE_LOST, SAMPLE_FOUND, idf)["score"])


if __name__ == "__main__":
    main()
