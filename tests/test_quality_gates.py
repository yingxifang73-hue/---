import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from short_story_agent.lib.llm import LLMUsage
from short_story_agent.lib.quality import (
    apply_chapter_quality_gates,
    build_story_stats,
    review_platform_low_quality,
    review_local_culture_fit,
    suggest_fanqie_tags,
)
from short_story_agent.lib.pipeline import ShortStoryPipeline


class QualityGateTests(unittest.TestCase):
    def test_short_chapter_caps_optimistic_review_score(self):
        review = {"total_score": 10.0, "verdict": "publishable", "scores": {}}
        chapter_plan = {
            "chapter": 5,
            "local_conflict": "女友逼主角卖房救初恋",
            "local_payoff": "主角曝光假病历并收回婚房",
            "next_conflict_preview": "警方带出新账本",
        }
        text = "林曼跪在地上求他。\n\n" * 80

        gated = apply_chapter_quality_gates(review, text, chapter_plan, chapter_count=5)

        self.assertLessEqual(gated["total_score"], 7.5)
        self.assertEqual(gated["verdict"], "needs_revision")
        self.assertLess(gated["chapter_char_count"], 900)
        self.assertTrue(gated["fatal_issues"])

    def test_non_final_chapter_without_next_hook_needs_revision(self):
        review = {"total_score": 9.5, "verdict": "publishable", "scores": {}}
        chapter_plan = {
            "chapter": 2,
            "local_conflict": "假病人继续装死骗钱",
            "local_payoff": "主角拿出病历打脸",
            "next_conflict_preview": "转账记录牵出岳父",
        }
        text = (
            "银行卡砸在周越脸上。\n\n"
            "“你不卖房就是见死不救。”\n\n"
            "周越把假病历摊开，护士长当场变了脸色。\n\n"
            "林曼不敢说话，江晨被按在病床上。\n\n"
        ) * 35 + "事情到这里终于结束，走廊安静下来。"

        gated = apply_chapter_quality_gates(review, text, chapter_plan, chapter_count=8)

        self.assertEqual(gated["verdict"], "needs_revision")
        self.assertTrue(any("下一章" in item["issue"] for item in gated["revision_priorities"]))

    def test_story_stats_enforces_preferred_minimum_by_default(self):
        chapter_texts = ["字" * 2500, "字" * 2500, "字" * 2500]

        stats = build_story_stats(chapter_texts, min_total_chars=6000, preferred_min_chars=10000)

        self.assertTrue(stats["meets_minimum"])
        self.assertFalse(stats["meets_preferred_minimum"])
        self.assertIn("低于推荐最低字数", stats["quality_warnings"][0])

    def test_platform_low_quality_flags_format_disorder_and_hollow_water(self):
        text = (
            "## 本章报告\n"
            "- 本章主要讲述女主的命运齿轮开始转动。\n"
            "- 接下来她将迎来人生的重要转折。\n"
            "众人震惊，空气安静，命运齿轮开始转动。\n"
            "众人震惊，空气安静，命运齿轮开始转动。\n"
        ) * 8

        result = review_platform_low_quality(text)

        self.assertEqual(result["risk_level"], "high")
        self.assertIn("format_disorder", result["categories"])
        self.assertIn("hollow_water", result["categories"])
        self.assertIn("ai_crude_fabrication", result["categories"])

    def test_quality_gate_caps_platform_low_quality_content(self):
        review = {"total_score": 9.6, "verdict": "publishable", "scores": {}}
        chapter_plan = {
            "chapter": 1,
            "local_conflict": "继母当众逼主角交出遗嘱",
            "local_payoff": "主角公开录音和遗嘱打脸",
            "next_conflict_preview": "律师带来新的房产证",
        }
        text = (
            "本章主要讲述她终于明白一切都变了。\n"
            "命运齿轮开始转动，众人震惊，空气安静。\n"
            "本章主要讲述她终于明白一切都变了。\n"
        ) * 20

        gated = apply_chapter_quality_gates(review, text, chapter_plan, chapter_count=6)

        self.assertLessEqual(gated["total_score"], 8.0)
        self.assertEqual(gated["verdict"], "needs_revision")
        self.assertEqual(gated["platform_low_quality_review"]["risk_level"], "high")

    def test_story_stats_warns_about_platform_low_quality(self):
        chapter_texts = [
            ("## 剧情报告\n本章主要讲述命运齿轮开始转动。\n众人震惊，空气安静。\n" * 30),
            ("## 剧情报告\n本章主要讲述命运齿轮开始转动。\n众人震惊，空气安静。\n" * 30),
        ]

        stats = build_story_stats(chapter_texts, min_total_chars=1000, preferred_min_chars=1000)

        self.assertEqual(stats["platform_low_quality_review"]["risk_level"], "high")
        self.assertTrue(any("平台低质" in item for item in stats["quality_warnings"]))

    def test_columbus_werewolf_tag_suggestion_matches_upload_choices(self):
        bible = {"title": "未婚妻把项圈当狗链拖着我", "track": "columbus_western", "logline": "狼人血脉觉醒后打脸"}

        tags = suggest_fanqie_tags(bible, {"track": "columbus_western"})

        self.assertEqual(tags[:3], ["其他", "打脸逆袭", "狼人"])
        self.assertIn("西幻魔法", tags)

    def test_normalize_input_lifts_short_targets_to_preferred_range(self):
        pipeline = ShortStoryPipeline.__new__(ShortStoryPipeline)

        normalized = pipeline._normalize_input({"target_length": 6000})

        self.assertEqual(normalized["target_length"], 12000)
        self.assertEqual(normalized["preferred_min_chars"], 10000)
        self.assertTrue(normalized["strict_preferred_min"])
        self.assertEqual(normalized["chapter_count"], 8)

    def test_chapter_plan_rejects_abstract_payoff(self):
        pipeline = ShortStoryPipeline.__new__(ShortStoryPipeline)
        plan = {
            "chapters": [
                {
                    "chapter": 1,
                    "word_target": 1300,
                    "opening_bomb": "女友逼他卖房",
                    "local_conflict": "女友逼他卖房救初恋",
                    "local_payoff": "情绪升级",
                    "end_hook": "电话响起",
                    "mandatory_beats": ["羞辱", "逼卖房", "查病历", "亮证据", "电话响"],
                }
            ]
        }

        valid, reason = pipeline._validate_chapter_plan(plan, 1)

        self.assertFalse(valid)
        self.assertIn("too generic", reason)

    def test_local_culture_review_skips_western_tracks(self):
        result = review_local_culture_fit(
            "凯尔咬碎项圈，狼人血脉在血月下觉醒。",
            bible={"track": "columbus_western", "title": "狼人血脉"},
            input_data={"track": "columbus_western"},
        )

        self.assertFalse(result["applies"])
        self.assertEqual(result["score"], 10.0)

    def test_local_culture_review_flags_weak_domestic_anchor(self):
        result = review_local_culture_fit(
            "她站在大厅中央，命运的齿轮开始转动。所有人都震惊地看着她。",
            bible={"track": "daily_shuangwen", "title": "老公承认出轨后，我选择继承全部财产"},
            input_data={"track": "daily_shuangwen"},
        )

        self.assertTrue(result["applies"])
        self.assertLess(result["score"], 8.0)
        self.assertTrue(result["warnings"])

    def test_local_culture_review_rewards_domestic_evidence_chain(self):
        result = review_local_culture_fit(
            "老公把离婚协议推到我面前，婆婆让我净身出户。律师电话响起，遗嘱、房产证和转账记录全在我包里。",
            bible={"track": "daily_shuangwen", "title": "老公承认出轨后，我选择继承全部财产"},
            input_data={"track": "daily_shuangwen"},
        )

        self.assertTrue(result["applies"])
        self.assertGreaterEqual(result["score"], 8.0)
        self.assertIn("老公", result["anchors_found"])

    def test_local_culture_review_rewards_business_evidence_chain(self):
        result = review_local_culture_fit(
            "会议室里，老板当着股东和投资人的面扣下我的合同。"
            "我打开投影，把项目方案、邮件、监控、源文件时间戳和融资协议一页页放出来。",
            bible={"track": "daily_shuangwen", "title": "合伙人偷我方案后，我让他当场出局"},
            input_data={"track": "daily_shuangwen"},
        )

        self.assertTrue(result["applies"])
        self.assertGreaterEqual(result["score"], 8.0)
        self.assertIn("会议室", result["anchors_found"])

    def test_review_uses_compact_payload_and_local_fallback_when_json_breaks(self):
        class BrokenReviewLLM:
            def __init__(self):
                self.calls = []

            def call(self, system, user, *, max_tokens=4000, temperature=0.75):
                self.calls.append({"user": user, "max_tokens": max_tokens, "temperature": temperature})
                return "", LLMUsage(input_tokens=10, output_tokens=max_tokens, total_tokens=max_tokens + 10)

        chapter_text = (
            "会议室里，老板把合同摔在我脸上。“你偷方案。”\n"
            "我打开投影，股东、投资人和律师都在。监控、邮件、转账记录、源文件时间戳一页页亮出来。\n"
            "“现在轮到你解释。”我说。门外忽然传来新投资人的声音：“下一轮审计，从你办公室开始。”\n"
        ) * 12
        chapter_plan = {
            "chapter": 1,
            "local_conflict": "老板当着股东污蔑主角偷方案",
            "local_payoff": "主角公开源文件时间戳和合同证据打脸",
            "next_conflict_preview": "新投资人要求审计老板办公室",
        }
        bible = {
            "title": "合伙人偷我方案后，我让他当场出局",
            "track": "daily_shuangwen",
            "logline": "被合伙人夺方案的主角用合同和时间戳反杀。",
            "protagonist": {"name": "苏锦", "active_goal": "夺回项目"},
            "main_antagonist": {"name": "陈屿", "downfall": "被审计"},
            "core_object": {"name": "源文件时间戳"},
        }
        huge_benchmark = {"shared_pattern": {"title_formula": "x" * 2000}, "benchmark_reports": [{"raw": "y" * 2000}]}
        huge_safety = {"risk_level": "low", "copy_risks": ["z" * 2000], "must_change": ["w" * 2000]}
        fake_llm = BrokenReviewLLM()

        with TemporaryDirectory() as tmp:
            pipeline = ShortStoryPipeline(fake_llm, Path(tmp))
            result = pipeline.review_chapter(
                bible,
                chapter_plan,
                chapter_text,
                huge_benchmark,
                huge_safety,
                chapter_count=8,
                input_data={"track": "daily_shuangwen"},
            )

        self.assertEqual(len(fake_llm.calls), 1)
        self.assertEqual(fake_llm.calls[0]["max_tokens"], 1600)
        self.assertNotIn("benchmark_reports", fake_llm.calls[0]["user"])
        self.assertNotIn("copy_risks", fake_llm.calls[0]["user"])
        self.assertEqual(result["review_source"], "local_fallback")

    def test_can_salvage_complete_concepts_from_truncated_model_json(self):
        raw = '''
        {
          "concepts": [
            {
              "working_title": "公司年会上被当众辞退，我播放了那段录音",
              "track": "daily_shuangwen",
              "audience": "female",
              "one_sentence_hook": "被羞辱后当场放录音反杀。",
              "core_abuse": "功劳被抢",
              "core_object": "录音笔",
              "hidden_truth": "账本造假",
              "reversal_engine": "年会外放",
              "final_payoff": "高管被带走",
              "why_it_can_work": "公开打脸",
              "similarity_safety": "物件不同"
            },
            {
              "working_title": "直播被百万黑粉骂哭后，我亮出了质检报告",
              "track": "daily_shuangwen",
              "audience": "female",
              "one_sentence_hook": "直播间当场自证。",
              "core_abuse": "被网暴",
              "core_object": "质检报告",
              "hidden_truth": "对手造谣",
              "reversal_engine": "法院回执",
              "final_payoff": "对手破产",
              "why_it_can_work": "强现实",
              "similarity_safety": "场景不同"
            },
            {
              "working_title": "从不说话的保洁阿姨"
        '''
        pipeline = ShortStoryPipeline.__new__(ShortStoryPipeline)

        result = pipeline._salvage_concepts_from_raw(raw)

        self.assertEqual(len(result["concepts"]), 2)
        self.assertEqual(result["recommended_concept_index"], 0)
        self.assertIn("截断", result["recommendation_reason"])


if __name__ == "__main__":
    unittest.main()
