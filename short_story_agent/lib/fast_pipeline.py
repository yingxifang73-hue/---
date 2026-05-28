from __future__ import annotations

import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .assets import load_prompt
from .json_tools import JsonExtractionError, extract_json, read_json, write_json
from .llm import LLMClient, LLMUsage
from .quality import apply_chapter_quality_gates, build_story_stats, format_publish_line, suggest_fanqie_tags


JSON_SYSTEM = "你是严格的 JSON API。只输出有效 JSON，不要 markdown，不要解释。"
TEXT_SYSTEM = "你是专业中文短故事商业写作 Agent。按番茄短故事爽文节奏写作。"


class FastShortPipeline:
    """Short-story-first pipeline: one story pack call, one text call per chapter."""

    def __init__(self, llm: LLMClient | None, out_dir: Path, dry_run: bool = False):
        self.llm = llm
        self.out_dir = out_dir
        self.dry_run = dry_run
        self.out_dir.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "raw").mkdir(exist_ok=True)
        (self.out_dir / "chapters").mkdir(exist_ok=True)
        (self.out_dir / "local_reviews").mkdir(exist_ok=True)

    def run_all(self, input_data: dict[str, Any]) -> dict[str, Any]:
        input_data = self._normalize_input(input_data)
        write_json(self.out_dir / "input.json", input_data)
        self._progress("1/3 story_pack", "一次性生成标题、核心反转和章节大纲")
        story_pack = self.story_pack(input_data)
        self._progress("2/3 chapters", "逐章写正文，本地审核")
        chapters = self.draft_chapters(story_pack, input_data)
        self._progress("3/3 report", "生成统计和投稿信息")
        stats = self._write_story_stats(story_pack, chapters, input_data)
        result = {"input": input_data, "story_pack": story_pack, "chapters": chapters, "story_stats": stats}
        write_json(self.out_dir / "run_summary.json", result)
        self._progress("done", f"完成：{self.out_dir}")
        return result

    def story_pack(self, input_data: dict[str, Any]) -> dict[str, Any]:
        path = self.out_dir / "story_pack.json"
        if path.exists():
            return read_json(path)
        if self.dry_run:
            result = self._dry_story_pack(input_data)
            write_json(path, result)
            return result
        payload = {
            "track": input_data.get("track", "daily_shuangwen"),
            "audience": input_data.get("audience", "female"),
            "target_length": input_data["target_length"],
            "chapter_count": input_data["chapter_count"],
            "benchmarks": input_data.get("benchmarks", []),
            "style_knobs": input_data.get("style_knobs", []),
            "extra_requirements": input_data.get("extra_requirements", []),
            "failed_submission_notes": input_data.get("failed_submission_notes", []),
        }
        result = self._json_call("story_pack", load_prompt("fast_story_pack.md"), payload, max_tokens=6500)
        result = self._normalize_story_pack(result, input_data)
        write_json(path, result)
        return result

    def draft_chapters(self, story_pack: dict[str, Any], input_data: dict[str, Any]) -> list[dict[str, Any]]:
        results = []
        previous_end = ""
        chapters = story_pack.get("chapters", [])
        for chapter_plan in chapters:
            chapter_num = int(chapter_plan["chapter"])
            chapter_path = self.out_dir / "chapters" / f"chapter_{chapter_num:03d}.txt"
            if chapter_path.exists():
                text = chapter_path.read_text(encoding="utf-8")
            else:
                text = self.write_chapter(story_pack, chapter_plan, previous_end, input_data)
                chapter_path.write_text(text, encoding="utf-8")
            review = self.local_review(story_pack, chapter_plan, text, len(chapters), input_data)
            write_json(self.out_dir / "local_reviews" / f"review_ch{chapter_num:03d}.json", review)
            previous_end = "\n".join(text.strip().splitlines()[-4:])
            results.append({"chapter": chapter_num, "path": str(chapter_path), "review": review})
        self._write_full_manuscript(results)
        return results

    def write_chapter(
        self,
        story_pack: dict[str, Any],
        chapter_plan: dict[str, Any],
        previous_end: str,
        input_data: dict[str, Any],
    ) -> str:
        if self.dry_run:
            return self._dry_chapter(chapter_plan)
        payload = {
            "story_summary": {
                "title": story_pack.get("title", ""),
                "logline": story_pack.get("logline", ""),
                "writing_contract": story_pack.get("writing_contract", {}),
            },
            "chapter_plan": chapter_plan,
            "previous_chapter_end": previous_end,
            "target_reader": input_data.get("audience", "female"),
        }
        user = self._compose_user(load_prompt("fast_chapter_writer.md"), payload)
        self._progress(f"chapter {chapter_plan['chapter']}", "调用模型写正文")
        text, usage = self.llm.call(TEXT_SYSTEM, user, max_tokens=self._chapter_max_tokens(chapter_plan), temperature=0.78)
        self._log_usage(f"chapter_{int(chapter_plan['chapter']):03d}", usage)
        return text.strip()

    def local_review(
        self,
        story_pack: dict[str, Any],
        chapter_plan: dict[str, Any],
        chapter_text: str,
        chapter_count: int,
        input_data: dict[str, Any],
    ) -> dict[str, Any]:
        base_review = {
            "total_score": 8.5,
            "verdict": "publishable",
            "scores": {},
            "fatal_issues": [],
            "revision_priorities": [],
            "publish_risk": {},
            "review_source": "local_rules",
        }
        return apply_chapter_quality_gates(
            base_review,
            chapter_text,
            chapter_plan,
            chapter_count=chapter_count,
            bible=story_pack,
            input_data=input_data,
        )

    def _json_call(self, name: str, prompt: str, payload: dict[str, Any], *, max_tokens: int) -> dict[str, Any]:
        if self.llm is None:
            raise RuntimeError("FastShortPipeline requires an LLM unless dry_run=True")
        user = self._compose_user(prompt, payload)
        self._progress(name, "调用模型")
        raw, usage = self.llm.call(JSON_SYSTEM, user, max_tokens=max_tokens, temperature=0.45)
        (self.out_dir / "raw" / f"{name}.txt").write_text(raw, encoding="utf-8")
        self._log_usage(name, usage)
        try:
            return extract_json(raw)
        except JsonExtractionError as exc:
            retry_user = (
                user
                + "\n\n上一次 JSON 被截断或格式错误。请重新输出完整 JSON 对象，"
                + "字段内容更短，不要解释，不要 markdown，必须闭合所有数组和对象。"
            )
            self._progress(name, "JSON 截断，重试一次")
            retry_raw, retry_usage = self.llm.call(
                JSON_SYSTEM,
                retry_user,
                max_tokens=max_tokens + 2500,
                temperature=0.35,
            )
            (self.out_dir / "raw" / f"{name}_retry.txt").write_text(retry_raw, encoding="utf-8")
            self._log_usage(f"{name}_retry", retry_usage)
            try:
                return extract_json(retry_raw)
            except JsonExtractionError:
                raise RuntimeError(
                    f"{name} returned invalid JSON; raw saved at {self.out_dir / 'raw' / (name + '.txt')}"
                ) from exc

    def _normalize_story_pack(self, story_pack: dict[str, Any], input_data: dict[str, Any]) -> dict[str, Any]:
        chapters = story_pack.get("chapters")
        expected = int(input_data["chapter_count"])
        if not isinstance(chapters, list) or len(chapters) != expected:
            raise RuntimeError(f"story_pack chapters must be exactly {expected}")
        story_pack.setdefault("track", input_data.get("track", "daily_shuangwen"))
        story_pack.setdefault("audience", input_data.get("audience", "female"))
        story_pack.setdefault("tags", input_data.get("tags", ["其他", "打脸逆袭", "爽文"]))
        for index, chapter in enumerate(chapters, start=1):
            chapter["chapter"] = index
            chapter["word_target"] = min(1300, max(900, int(chapter.get("word_target", 1200))))
            for key in ("opening_bomb", "local_conflict", "local_payoff", "next_conflict_preview", "end_hook"):
                chapter.setdefault(key, "")
        return story_pack

    def _normalize_input(self, input_data: dict[str, Any]) -> dict[str, Any]:
        data = dict(input_data)
        target = int(data.get("target_length", 12000))
        if target < 10000:
            target = 10000
        data["target_length"] = target
        data.setdefault("preferred_min_chars", 10000)
        data.setdefault("preferred_max_chars", 20000)
        data.setdefault("min_total_chars", 6000)
        data.setdefault("track", "daily_shuangwen")
        data.setdefault("audience", "female")
        if "chapter_count" not in data:
            data["chapter_count"] = 10 if target <= 14000 else 12
        return data

    def _chapter_max_tokens(self, chapter_plan: dict[str, Any]) -> int:
        word_target = int(chapter_plan.get("word_target", 1200))
        return min(2200, max(1400, int(word_target * 1.35)))

    def _dry_story_pack(self, input_data: dict[str, Any]) -> dict[str, Any]:
        chapter_count = int(input_data.get("chapter_count", 10))
        return {
            "title": "公司年会上被当众辞退，我播放了那段录音",
            "track": input_data.get("track", "daily_shuangwen"),
            "audience": input_data.get("audience", "female"),
            "logline": "被夺功羞辱的女主用录音和审计证据反杀。",
            "tags": input_data.get("tags", ["其他", "打脸逆袭", "女性成长", "都市日常", "爽文"]),
            "writing_contract": {
                "core_abuse": "功劳被抢并被当众辞退",
                "core_object": "录音笔",
                "hidden_truth": "账本造假",
                "final_payoff": "恶人被带走，女主夺回职位",
                "must_not_write": ["西方世界观", "长篇铺垫"],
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
                for index in range(1, chapter_count + 1)
            ],
        }

    def _dry_chapter(self, chapter_plan: dict[str, Any]) -> str:
        return (
            f"{chapter_plan.get('opening_bomb', '冲突当场爆发。')}\n\n"
            "“你现在就滚。”对方把合同摔在桌上。\n\n"
            f"{chapter_plan.get('local_conflict', '所有人都等着看她笑话。')}\n\n"
            "她没有解释，只把录音、监控、转账记录和源文件时间戳投到大屏。\n\n"
            f"{chapter_plan.get('local_payoff', '现场瞬间安静。')}\n\n"
            f"{chapter_plan.get('next_conflict_preview', '新的电话忽然响起。')}\n"
            f"{chapter_plan.get('end_hook', '门外传来脚步声。')}\n"
        ) * 10

    def _write_full_manuscript(self, results: list[dict[str, Any]]) -> None:
        texts = []
        for item in results:
            path = Path(item["path"])
            texts.append(path.read_text(encoding="utf-8").strip())
        (self.out_dir / "full_manuscript.txt").write_text("\n\n".join(texts) + "\n", encoding="utf-8")

    def _write_story_stats(
        self,
        story_pack: dict[str, Any],
        results: list[dict[str, Any]],
        input_data: dict[str, Any],
    ) -> dict[str, Any]:
        chapter_texts = [Path(item["path"]).read_text(encoding="utf-8") for item in results]
        stats = build_story_stats(
            chapter_texts,
            min_total_chars=int(input_data.get("min_total_chars", 6000)),
            preferred_min_chars=int(input_data.get("preferred_min_chars", 10000)),
            preferred_max_chars=int(input_data.get("preferred_max_chars", 20000)),
        )
        write_json(self.out_dir / "story_stats.json", stats)
        self._write_publish_report(story_pack, stats, input_data)
        return stats

    def _write_publish_report(self, story_pack: dict[str, Any], stats: dict[str, Any], input_data: dict[str, Any]) -> None:
        title = str(story_pack.get("title", self.out_dir.name))
        tags = story_pack.get("tags") or suggest_fanqie_tags(story_pack, input_data)
        lines = [
            f"小说名：{title}",
            f"标签：{' / '.join(tags)}",
            f"文件在哪：{self.out_dir}",
            f"正文文件：{self.out_dir / 'full_manuscript.txt'}",
            f"上传格式：{format_publish_line(title, tags, str(self.out_dir))}",
            f"总字数：{stats.get('total_chars_no_space', 0)}",
        ]
        warnings = stats.get("quality_warnings") or []
        if warnings:
            lines.append("质量提醒：" + "；".join(warnings))
        (self.out_dir / "publish_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

    def _compose_user(self, prompt: str, payload: dict[str, Any]) -> str:
        return prompt + "\n\n## Runtime Input\n\n```json\n" + json.dumps(payload, ensure_ascii=False, indent=2) + "\n```"

    def _progress(self, stage: str, message: str) -> None:
        print(f"[fast-short] {stage}: {message}", flush=True)

    def _log_usage(self, stage: str, usage: LLMUsage) -> None:
        record = {
            "stage": stage,
            "input_tokens": usage.input_tokens,
            "output_tokens": usage.output_tokens,
            "total_tokens": usage.total_tokens,
            "timestamp": datetime.now().isoformat(),
        }
        with (self.out_dir / "costs.jsonl").open("a", encoding="utf-8") as f:
            f.write(json.dumps(record, ensure_ascii=False) + "\n")
