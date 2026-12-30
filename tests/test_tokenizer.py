"""分词模块测试：领域词典、二元字组、停用词与关键词提取。"""
import unittest

from app.services.tokenizer import keyword_tokens, tokenize


class TokenizerTest(unittest.TestCase):
    def test_mixed_chinese_and_english(self):
        tokens = tokenize("iPhone 15 黑色手机 带透明手机壳")
        self.assertIn("iphone", tokens)
        self.assertIn("15", tokens)
        self.assertIn("黑色", tokens)
        self.assertIn("手机", tokens)

    def test_domain_words_are_kept_whole(self):
        tokens = tokenize("折叠雨伞 带棕色小熊挂件")
        self.assertIn("雨伞", tokens)
        self.assertIn("小熊", tokens)
        self.assertIn("挂件", tokens)

    def test_stopwords_and_single_chinese_chars_removed(self):
        tokens = tokenize("我在图书馆附近捡到一把雨伞")
        for noise in ("我", "在", "的", "附近"):
            self.assertNotIn(noise, tokens)
        self.assertIn("图书馆", tokens)
        self.assertIn("雨伞", tokens)

    def test_bigram_fallback_for_unknown_words(self):
        tokens = tokenize("磨砂质感保护套")
        self.assertIn("磨砂", tokens)
        self.assertIn("保护", tokens)

    def test_keyword_tokens_only_domain_words(self):
        words = keyword_tokens("在操场看台捡到白色蓝牙耳机")
        self.assertIn("白色", words)
        self.assertIn("蓝牙耳机", words)
        self.assertIn("操场", words)

    def test_empty_and_duplicates(self):
        self.assertEqual(tokenize(""), [])
        tokens = tokenize("黑色雨伞 黑色")
        self.assertEqual(tokens.count("黑色"), 1)


if __name__ == "__main__":
    unittest.main()
