import json
import unittest
from pathlib import Path
from tempfile import TemporaryDirectory

from short_story_agent.lib.llm import LLMUsage
from short_story_agent.run import build_parser


class FakeLLM:
    def __init__(self, chapter_count=3):
        self.calls = []
        self.chapter_count = chapter_count

    def call(self, system, user, *, max_tokens=4000, temperature=0.75):
        self.calls.append({"system": system, "user": user, "max_tokens": max_tokens, "temperature": temperature})
        if "fast_story_pack" in user:
            return json.dumps(self._story_pack(), ensure_ascii=False), LLMUsage(100, 100, 200)
        chapter_number = len([call for call in self.calls if "fast_chapter_writer" in call["user"]])
        text = (
            f"第{chapter_number}章开头，当众羞辱已经砸到女主脸上。\n"
            "“你现在就滚。”对方把合同摔在桌上。\n"
            "女主打开录音，监控、转账记录和源文件时间戳同时投到大屏。\n"
            "现场安静了三秒，新的电话忽然响起：审计组已经到楼下。\n"
        ) * 8
        return text, LLMUsage(100, 500, 600)

    def _story_pack(self):
        return {
            "title": "公司年会上被当众辞退，我播放了那段录音",
            "track": "daily_shuangwen",
            "audience": "female",
            "logline": "被夺功羞辱的女主用录音和审计证据反杀。",
            "tags": ["其他", "打脸逆袭", "女性成长", "都市日常", "爽文"],
            "writing_contract": {
                "core_abuse": "功劳被抢并被当众辞退",
                "core_object": "录音笔",
                "final_payoff": "恶人被带走，女主夺回职位",
            },
            "chapters": [
                {
                    "chapter": index,
                    "word_target": 1200,
                    "opening_bomb": "年会上，她被当众辞退。",
                    "local_conflict": "领导污蔑她偷方案。",
                    "local_payoff": "她播放录音打脸。",
                    "next_conflict_preview": "审计组到楼下。",
                    "end_hook": "电话响了。",
                }
                for index in range(1, self.chapter_count + 1)
            ],
        }


class TruncatedThenValidPackLLM(FakeLLM):
    def call(self, system, user, *, max_tokens=4000, temperature=0.75):
        self.calls.append({"system": system, "user": user, "max_tokens": max_tokens, "temperature": temperature})
        if len(self.calls) == 1:
            return '{"title":"bad","chapters":[{"chapter":1}', LLMUsage(100, 100, 200)
        if "fast_story_pack" in user:
            return json.dumps(self._story_pack(), ensure_ascii=False), LLMUsage(100, 100, 200)
        chapter_number = len([call for call in self.calls if "fast_chapter_writer" in call["user"]])
        return f"chapter {chapter_number}\n" * 200, LLMUsage(100, 500, 600)


class FastPipelineTests(unittest.TestCase):
    def test_fast_subcommand_is_available(self):
        parser = build_parser()

        args = parser.parse_args(["fast", "--input", "input.json", "--out", "out"])

        self.assertEqual(args.command, "fast")
        self.assertEqual(args.input, "input.json")

    def test_run_is_shenmo_story_flow_and_fast_is_explicit(self):
        parser = build_parser()

        run_args = parser.parse_args(["run", "--input", "input.json", "--out", "out", "--concept-index", "1", "--no-revise"])
        fast_args = parser.parse_args(["fast", "--input", "input.json", "--out", "out"])

        self.assertEqual(run_args.command, "run")
        self.assertEqual(run_args.concept_index, 1)
        self.assertTrue(run_args.no_revise)
        self.assertEqual(fast_args.command, "fast")
        self.assertFalse(hasattr(fast_args, "concept_index"))
        with self.assertRaises(SystemExit):
            parser.parse_args(["legacy-run", "--input", "input.json"])

    def test_fast_pipeline_uses_one_pack_call_and_one_call_per_chapter(self):
        from short_story_agent.lib.fast_pipeline import FastShortPipeline

        with TemporaryDirectory() as tmp:
            llm = FakeLLM(chapter_count=3)
            pipeline = FastShortPipeline(llm=llm, out_dir=Path(tmp))

            result = pipeline.run_all(
                {
                    "track": "daily_shuangwen",
                    "audience": "female",
                    "target_length": 10000,
                    "chapter_count": 3,
                    "benchmarks": [{"title": "爆款样本", "opening_excerpt": "开头羞辱"}],
                }
            )

            self.assertEqual(result["story_pack"]["title"], "公司年会上被当众辞退，我播放了那段录音")
            self.assertEqual(len(result["chapters"]), 3)
            self.assertEqual(len(llm.calls), 4)
            self.assertEqual(llm.calls[0]["max_tokens"], 6500)
            self.assertTrue(all(call["max_tokens"] <= 2200 for call in llm.calls[1:]))
            self.assertTrue((Path(tmp) / "story_pack.json").exists())
            self.assertTrue((Path(tmp) / "chapters" / "chapter_003.txt").exists())
            self.assertTrue((Path(tmp) / "local_reviews" / "review_ch003.json").exists())
            self.assertTrue((Path(tmp) / "publish_report.md").exists())

    def test_fast_pipeline_dry_run_writes_complete_artifacts_without_llm(self):
        from short_story_agent.lib.fast_pipeline import FastShortPipeline

        with TemporaryDirectory() as tmp:
            pipeline = FastShortPipeline(llm=None, out_dir=Path(tmp), dry_run=True)

            result = pipeline.run_all({"track": "daily_shuangwen", "chapter_count": 2, "target_length": 10000})

            self.assertEqual(len(result["chapters"]), 2)
            self.assertTrue((Path(tmp) / "story_pack.json").exists())
            self.assertTrue((Path(tmp) / "story_stats.json").exists())

    def test_story_pack_retries_once_when_json_is_truncated(self):
        from short_story_agent.lib.fast_pipeline import FastShortPipeline

        with TemporaryDirectory() as tmp:
            llm = TruncatedThenValidPackLLM(chapter_count=1)
            pipeline = FastShortPipeline(llm=llm, out_dir=Path(tmp))

            result = pipeline.run_all({"track": "daily_shuangwen", "chapter_count": 1, "target_length": 10000})

            self.assertTrue(result["story_pack"]["title"])
            self.assertEqual(llm.calls[0]["max_tokens"], 6500)
            self.assertEqual(llm.calls[1]["max_tokens"], 9000)
            self.assertIn("上一次 JSON 被截断", llm.calls[1]["user"])


if __name__ == "__main__":
    unittest.main()
