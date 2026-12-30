"""智能匹配算法 v2 测试：基础相似度、综合评分、门控抑制与排序过滤。"""
import unittest

from app import constants
from app.services import matcher


def make_item(**overrides):
    data = {
        "title": "黑色折叠雨伞",
        "description": "黑色折叠雨伞 自动伞，伞柄上挂着一个棕色小熊挂件",
        "category": "生活用品",
        "color": "黑色",
        "location": "图书馆一楼大厅",
        "event_time": "2026-12-20 15:00",
    }
    data.update(overrides)
    return data


class BaseSimilarityTest(unittest.TestCase):
    def test_category_similarity(self):
        self.assertEqual(constants.category_similarity("生活用品", "生活用品"), 1.0)
        self.assertEqual(constants.category_similarity("电子数码", "生活用品"), 0.45)
        self.assertEqual(constants.category_similarity("证件卡类", "运动器材"), 0.1)
        self.assertEqual(constants.category_similarity("", "生活用品"), 0.3)

    def test_color_similarity(self):
        self.assertEqual(constants.color_similarity("黑色", "黑色"), 1.0)
        self.assertEqual(constants.color_similarity("黑色", "灰色"), 0.55)
        self.assertEqual(constants.color_similarity("黑色", "白色"), 0.0)
        self.assertEqual(constants.color_similarity("其他", "黑色"), 0.4)

    def test_location_similarity(self):
        self.assertEqual(constants.location_similarity("图书馆一楼", "图书馆一楼"), 1.0)
        self.assertEqual(constants.location_similarity("图书馆", "图书馆二楼"), 0.8)
        self.assertEqual(constants.location_similarity("图书馆一楼", "图书馆二楼"), 0.65)
        self.assertEqual(constants.location_similarity("图书馆", "操场"), 0.0)
        self.assertEqual(constants.location_similarity("", "操场"), 0.4)

    def test_location_area_normalization(self):
        self.assertEqual(constants.location_area("图书馆二楼自习室"), "图书馆")
        self.assertEqual(constants.location_area("3号宿舍楼门口"), "宿舍区")
        self.assertEqual(constants.location_area("完全未知的地点XYZ"), "")

    def test_time_similarity(self):
        self.assertEqual(matcher.time_similarity("2026-12-20 15:00", "2026-12-20 15:00")[0], 1.0)
        score_24h, hours = matcher.time_similarity("2026-12-20 15:00", "2026-12-21 15:00")
        self.assertAlmostEqual(hours, 24.0)
        self.assertAlmostEqual(score_24h, 0.7165, places=3)
        score_72h, _ = matcher.time_similarity("2026-12-20 15:00", "2026-12-23 15:00")
        self.assertAlmostEqual(score_72h, 0.3679, places=3)
        self.assertLess(matcher.time_similarity("2026-12-20 15:00", "2026-12-27 15:00")[0], 0.11)
        self.assertEqual(matcher.time_similarity("", "2026-12-20 15:00")[0], 0.5)

    def test_weights_sum_to_one(self):
        self.assertAlmostEqual(sum(matcher.WEIGHTS.values()), 1.0, places=6)


class MatcherV2Test(unittest.TestCase):
    def test_identical_items_full_score(self):
        result = matcher.match_items(make_item(), make_item())
        self.assertEqual(result["score"], 1.0)
        self.assertEqual(result["text_score"], 1.0)
        self.assertEqual(result["version"], "2.0")
        joined = "；".join(result["reasons"])
        for keyword in ("类别一致", "颜色一致", "地点一致", "文本高度相似"):
            self.assertIn(keyword, joined)

    def test_similar_lost_found_pair_high_score(self):
        lost = make_item()
        found = make_item(
            title="黑色折叠雨伞",
            description="在图书馆二楼自习室捡到一把黑色折叠雨伞，伞柄有小熊挂件",
            location="图书馆二楼自习室",
            event_time="2026-12-20 16:30",
        )
        result = matcher.match_items(lost, found)
        self.assertGreaterEqual(result["score"], 0.70)
        self.assertLess(result["score"], 1.0)
        self.assertGreater(result["location_score"], 0.6)
        self.assertGreater(result["time_score"], 0.9)
        joined = "；".join(result["reasons"])
        for keyword in ("类别一致", "颜色一致", "地点相近", "时间接近"):
            self.assertIn(keyword, joined)

    def test_symmetry(self):
        a = make_item()
        b = make_item(title="雨伞", color="灰色", location="图书馆二楼", event_time="2026-12-21 10:00")
        self.assertEqual(matcher.match_items(a, b)["score"], matcher.match_items(b, a)["score"])

    def test_unrelated_pair_below_threshold(self):
        card = make_item(title="校园卡", description="蓝色卡套校园卡 学号20230101", category="证件卡类",
                         color="蓝色", location="第一食堂二楼", event_time="2026-12-19 12:10")
        ball = make_item(title="足球", description="操场捡到一个足球", category="运动器材",
                         color="白色", location="操场", event_time="2026-12-19 17:00")
        result = matcher.match_items(card, ball)
        self.assertLess(result["score"], matcher.DEFAULT_THRESHOLD)
        self.assertTrue(result["gated"])

    def test_text_gate_reduces_weak_text_score(self):
        power_bank = make_item(title="充电宝", description="蓝色充电宝 自带数据线", category="电子数码")
        cup = make_item(title="保温杯", description="银色保温杯 杯身有贴纸", category="生活用品")
        result = matcher.match_items(power_bank, cup)
        self.assertTrue(result["gated"])
        self.assertLess(result["text_score"], 0.15)
        self.assertLess(result["score"], matcher.DEFAULT_THRESHOLD)
        raw = sum(matcher.WEIGHTS[key] * result[key + "_score"] for key in ("text", "category", "color", "location", "time"))
        self.assertAlmostEqual(result["score"], round(raw * matcher.TEXT_GATE_FACTOR, 4), places=3)

    def test_breakdown_fields_present(self):
        result = matcher.match_items(make_item(), make_item(color="白色"))
        for key in ("score", "text_score", "category_score", "color_score", "location_score", "time_score", "reasons"):
            self.assertIn(key, result)
        self.assertEqual(result["color_score"], 0.0)
        self.assertTrue(len(result["reasons"]) >= 1)

    def test_rank_matches_filters_and_sorts(self):
        item = make_item()
        good = make_item(location="图书馆二楼", event_time="2026-12-20 16:00")
        mild = make_item(description="图书馆捡到折叠雨伞", color="灰色", location="第一教学楼", event_time="2026-12-18 09:00")
        bad = make_item(title="足球", description="操场捡到一个足球", category="运动器材", color="白色",
                        location="操场", event_time="2026-12-10 08:00")
        ranked = matcher.rank_matches(item, [bad, mild, good], threshold=0.45)
        scores = [result["score"] for _, result in ranked]
        self.assertTrue(all(score >= 0.45 for score in scores))
        self.assertEqual(scores, sorted(scores, reverse=True))
        candidates = [candidate["title"] for candidate, _ in ranked]
        self.assertIn("黑色折叠雨伞", candidates)
        self.assertNotIn("足球", candidates)
        top_one = matcher.rank_matches(item, [bad, mild, good], threshold=0.45, top_n=1)
        self.assertEqual(len(top_one), 1)


if __name__ == "__main__":
    unittest.main()
