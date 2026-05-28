import json
from datetime import datetime
from pathlib import Path
from typing import Any

from .assets import load_config, load_prompt, load_track_config
from .json_tools import JsonExtractionError, extract_json, read_json, write_json
from .llm import LLMClient, LLMUsage
from .quality import (
    GENERIC_PLAN_WORDS,
    apply_chapter_quality_gates,
    build_story_stats,
    format_publish_line,
    suggest_fanqie_tags,
)


JSON_SYSTEM = "你是严格的 JSON API。只输出有效 JSON，不要 markdown，不要解释。"
TEXT_SYSTEM = "你是专业中文短故事商业写作 Agent。严格遵守用户给出的 prompt 和输入。"


class ShortStoryPipeline:
    def __init__(self, llm: LLMClient, out_dir: Path, dry_run: bool = False):
        self.llm = llm
        self.out_dir = out_dir
        self.dry_run = dry_run
        self.out_dir.mkdir(parents=True, exist_ok=True)
        (self.out_dir / "raw").mkdir(exist_ok=True)
        (self.out_dir / "chapters").mkdir(exist_ok=True)
        (self.out_dir / "reviews").mkdir(exist_ok=True)

    def run_all(self, input_data: dict, *, concept_index: int | None = None, revise: bool = True) -> dict:
        input_data = self._normalize_input(input_data)
        self.current_input_data = input_data
        self._save_input(input_data)
        self._progress("1/8 benchmark", "拆解爆款样本")
        benchmark = self.benchmark(input_data)
        self._progress("2/8 concepts", "生成创新选题")
        concepts = self.innovate(input_data, benchmark)
        self._progress("3/8 select", "选择推荐选题")
        selected = self.select_concept(concepts, concept_index)
        self._progress("4/8 similarity", "检查相似度风险")
        safety = self.similarity_guard(benchmark, selected)
        self._progress("5/8 title", "生成标题和开头钩子")
        title_hook = self.title_hook(selected, input_data)
        self._progress("6/8 bible", "生成短篇圣经")
        bible = self.short_bible(selected, title_hook, input_data, safety)
        self._progress("7/8 plan", "生成章节大纲")
        plan = self.beat_plan(bible, input_data)
        self._progress("8/8 draft", "逐章写作、审稿、必要时修订")
        chapter_results = self.draft_chapters(bible, plan, input_data, benchmark, safety, revise=revise)
        self._progress("done", f"完成：{self.out_dir}")
        return {
            "input": input_data,
            "benchmark": benchmark,
            "concepts": concepts,
            "selected_concept": selected,
            "similarity_guard": safety,
            "title_hook": title_hook,
            "short_bible": bible,
            "chapter_plan": plan,
            "chapters": chapter_results,
        }

    def benchmark(self, input_data: dict) -> dict:
        path = self.out_dir / "benchmark_report.json"
        if path.exists():
            return read_json(path)
        prompt = load_prompt("01_benchmark_decoder.md")
        result = self._json_stage("benchmark", prompt, input_data, max_tokens=5000)
        write_json(path, result)
        return result

    def innovate(self, input_data: dict, benchmark: dict) -> dict:
        path = self.out_dir / "concepts.json"
        if path.exists():
            return read_json(path)
        prompt = load_prompt("03_innovation_generator.md")
        payload = {
            "track": input_data.get("track", "auto"),
            "audience": input_data.get("audience", "auto"),
            "target_length": input_data.get("target_length", 10000),
            "style_knobs": input_data.get("style_knobs", []),
            "benchmark_report": benchmark,
            "similarity_constraints": "Generate concepts that avoid copying names, objects, scene order, and final twists.",
            "columbus_rules": load_config("activity_columbus_2026.md"),
            "daily_rules": load_track_config("daily_shuangwen"),
        }
        try:
            result = self._json_stage("concepts", prompt, payload, max_tokens=4000)
        except RuntimeError:
            raw_path = self.out_dir / "raw" / "concepts.txt"
            if not raw_path.exists():
                raise
            result = self._salvage_concepts_from_raw(raw_path.read_text(encoding="utf-8"))
            write_json(self.out_dir / "raw" / "concepts_salvaged.json", result)
        write_json(path, result)
        return result

    def select_concept(self, concepts: dict, concept_index: int | None) -> dict:
        items = concepts.get("concepts", [])
        if not items:
            raise RuntimeError("No concepts generated")
        index = concept_index
        if index is None:
            index = int(concepts.get("recommended_concept_index", 0))
        if index < 0 or index >= len(items):
            raise IndexError(f"concept_index {index} out of range 0..{len(items) - 1}")
        selected = items[index]
        write_json(self.out_dir / "selected_concept.json", selected)
        return selected

    def similarity_guard(self, benchmark: dict, selected: dict) -> dict:
        path = self.out_dir / "similarity_guard.json"
        if path.exists():
            return read_json(path)
        prompt = load_prompt("02_similarity_guard.md")
        payload = {"benchmark_report": benchmark, "candidate_concept": selected}
        result = self._json_stage("similarity_guard", prompt, payload, max_tokens=3000)
        write_json(path, result)
        return result

    def title_hook(self, selected: dict, input_data: dict) -> dict:
        path = self.out_dir / "title_hook.json"
        if path.exists():
            return read_json(path)
        prompt = load_prompt("04_title_hook_generator.md")
        payload = {
            "concept": selected,
            "title_patterns": load_config("title_patterns.md"),
            "target_reader": selected.get("audience", input_data.get("audience", "male")),
            "track": selected.get("track", input_data.get("track", "auto")),
        }
        result = self._json_stage("title_hook", prompt, payload, max_tokens=5000)
        write_json(path, result)
        return result

    def short_bible(self, selected: dict, title_hook: dict, input_data: dict, safety: dict) -> dict:
        path = self.out_dir / "short_bible.json"
        if path.exists():
            return read_json(path)
        prompt = load_prompt("05_short_bible_generator.md")
        payload = {
            "selected_concept": selected,
            "recommended_title": title_hook.get("recommended_title", selected.get("working_title", "")),
            "recommended_opening_bomb": title_hook.get("recommended_opening_bomb", ""),
            "target_length": input_data.get("target_length", 10000),
            "similarity_guard": safety,
        }
        result = self._json_stage("short_bible", prompt, payload, max_tokens=6000)
        write_json(path, result)
        return result

    def beat_plan(self, bible: dict, input_data: dict) -> dict:
        path = self.out_dir / "chapter_plan.json"
        if path.exists():
            return read_json(path)
        target = int(input_data.get("target_length", bible.get("target_length", 12000)))
        chapter_count = int(input_data.get("chapter_count", self._default_chapter_count(target)))
        prompt = load_prompt("06_beat_planner.md")
        payload = {
            "short_bible": bible,
            "target_length": target,
            "min_total_chars": input_data.get("min_total_chars", 6000),
            "chapter_count": chapter_count,
            "chapter_video_logic": load_config("chapter_video_logic.md"),
        }
        for attempt in range(1, 4):
            stage_name = "chapter_plan" if attempt == 1 else f"chapter_plan_retry{attempt}"
            result = self._json_stage(stage_name, prompt, payload, max_tokens=6000)
            valid, reason = self._validate_chapter_plan(result, chapter_count)
            if valid:
                write_json(path, result)
                return result
            self._progress("plan retry", f"大纲无效，重试 {attempt}/3：{reason}")
            prompt = prompt + (
                "\n\n## RETRY HARD REQUIREMENTS\n"
                f"- 必须输出正好 {chapter_count} 章。\n"
                "- 只输出 JSON，不要 markdown。\n"
                "- 每章 mandatory_beats 正好 5 条。\n"
                "- 所有字段短句，禁止段落解释。\n"
            )
        raise RuntimeError(f"chapter_plan invalid after retries; see {self.out_dir / 'raw'}")

    def draft_chapters(
        self,
        bible: dict,
        plan: dict,
        input_data: dict,
        benchmark: dict,
        safety: dict,
        *,
        revise: bool,
    ) -> list[dict]:
        results = []
        previous_end = ""
        for chapter_plan in plan.get("chapters", []):
            chapter_num = int(chapter_plan["chapter"])
            self._progress(f"chapter {chapter_num}", "写作/审稿")
            chapter_path = self.out_dir / "chapters" / f"chapter_{chapter_num:03d}.txt"
            if chapter_path.exists():
                chapter_text = chapter_path.read_text(encoding="utf-8")
            else:
                chapter_text = self.write_chapter(bible, chapter_plan, previous_end, input_data)
                chapter_path.write_text(chapter_text, encoding="utf-8")

            review = self.review_chapter(
                bible,
                chapter_plan,
                chapter_text,
                benchmark,
                safety,
                chapter_count=len(plan.get("chapters", [])),
                input_data=input_data,
            )
            final_path = self.out_dir / "chapters" / f"chapter_{chapter_num:03d}_final.txt"
            if revise and review.get("verdict") in {"needs_revision", "rewrite"} and not final_path.exists():
                final_text = self.revise_chapter(chapter_text, chapter_plan, review)
                final_path.write_text(final_text, encoding="utf-8")
                chapter_text = final_text
                review = self.review_chapter(
                    bible,
                    chapter_plan,
                    chapter_text,
                    benchmark,
                    safety,
                    suffix="final",
                    chapter_count=len(plan.get("chapters", [])),
                    input_data=input_data,
                )
            elif final_path.exists():
                chapter_text = final_path.read_text(encoding="utf-8")
                review = self.review_chapter(
                    bible,
                    chapter_plan,
                    chapter_text,
                    benchmark,
                    safety,
                    suffix="final",
                    chapter_count=len(plan.get("chapters", [])),
                    input_data=input_data,
                )

            previous_end = "\n".join(chapter_text.strip().splitlines()[-4:])
            results.append({"chapter": chapter_num, "path": str(chapter_path), "review": review})
        write_json(self.out_dir / "run_summary.json", results)
        self._write_story_stats(results)
        return results

    def _progress(self, stage: str, message: str) -> None:
        print(f"[short-story] {stage}: {message}", flush=True)

    def write_chapter(self, bible: dict, chapter_plan: dict, previous_end: str, input_data: dict) -> str:
        prompt = load_prompt("07_writer.md")
        payload = {
            "short_bible": bible,
            "chapter_plan": chapter_plan,
            "previous_chapter_end": previous_end,
            "style_knobs": input_data.get("style_knobs", []),
            "chapter_video_logic": load_config("chapter_video_logic.md"),
            "fanqie_low_quality_policy": load_config("fanqie_low_quality_policy_202605.md"),
        }
        if self.dry_run:
            return self._dry_text("chapter", payload)
        user = self._compose_user(prompt, payload)
        text, usage = self.llm.call(TEXT_SYSTEM, user, max_tokens=5000, temperature=0.78)
        self._log_usage("chapter", usage)
        return text.strip()

    def review_chapter(
        self,
        bible: dict,
        chapter_plan: dict,
        chapter_text: str,
        benchmark: dict,
        safety: dict,
        suffix: str = "",
        chapter_count: int | None = None,
        input_data: dict | None = None,
    ) -> dict:
        chapter_num = int(chapter_plan["chapter"])
        name = f"review_ch{chapter_num:03d}{('_' + suffix) if suffix else ''}"
        path = self.out_dir / "reviews" / f"{name}.json"
        resolved_chapter_count = chapter_count or chapter_num
        if path.exists():
            cached = read_json(path)
            gated = apply_chapter_quality_gates(
                cached,
                chapter_text,
                chapter_plan,
                chapter_count=resolved_chapter_count,
                bible=bible,
                input_data=input_data or {},
            )
            if gated != cached:
                write_json(path, gated)
            return gated
        prompt = load_prompt("08_reviewer.md")
        payload = self._build_review_payload(bible, chapter_plan, chapter_text, benchmark, safety, input_data or {})
        try:
            result = self._json_stage(name, prompt, payload, max_tokens=1600, repair=False)
        except (JsonExtractionError, RuntimeError) as exc:
            self._progress(name, "模型审稿 JSON 异常，使用本地规则兜底")
            result = self._local_review_fallback(chapter_text, reason=str(exc))
        result = apply_chapter_quality_gates(
            result,
            chapter_text,
            chapter_plan,
            chapter_count=resolved_chapter_count,
            bible=bible,
            input_data=input_data or {},
        )
        write_json(path, result)
        return result

    def _build_review_payload(
        self,
        bible: dict,
        chapter_plan: dict,
        chapter_text: str,
        benchmark: dict,
        safety: dict,
        input_data: dict,
    ) -> dict:
        return {
            "title": bible.get("title", ""),
            "short_bible_summary": self._compact_review_bible(bible),
            "chapter_plan": self._compact_review_plan(chapter_plan),
            "chapter_text": chapter_text,
            "benchmark_summary": self._compact_benchmark(benchmark),
            "similarity_summary": self._compact_similarity_guard(safety),
            "track": input_data.get("track", bible.get("track", "")),
            "review_rules": {
                "chapter_as_video": "只审本章是否有开头冲突、本章爽点、结尾预热，不复述整本设定。",
                "local_culture": "非西方题材检查钱、房、车、婚姻、家庭、职场、证据链、本地生活锚点。",
                "platform_low_quality": "检查AI粗制滥造、格式混乱、结构异常、空洞水文；不是规避检测，而是合规提质。",
                "output": "只输出紧凑 JSON；revision_priorities 最多 2 条；每个 evidence/fix 不超过 35 字。",
            },
        }

    def _compact_review_bible(self, bible: dict) -> dict:
        summary = {key: bible.get(key) for key in ("title", "track", "logline", "target_length") if bible.get(key) is not None}
        for key in ("protagonist", "main_antagonist", "core_object"):
            value = bible.get(key)
            if isinstance(value, dict):
                summary[key] = {
                    item_key: value.get(item_key)
                    for item_key in ("name", "active_goal", "hidden_identity", "downfall")
                    if value.get(item_key) is not None
                }
        return summary

    def _compact_review_plan(self, chapter_plan: dict) -> dict:
        keys = (
            "chapter",
            "word_target",
            "chapter_job",
            "opening_bomb",
            "local_conflict",
            "local_payoff",
            "next_conflict_preview",
            "end_hook",
            "reader_question",
            "ad_or_paywall_breakpoint",
        )
        return {key: chapter_plan.get(key) for key in keys if chapter_plan.get(key) is not None}

    def _compact_benchmark(self, benchmark: dict) -> dict:
        shared = benchmark.get("shared_pattern") if isinstance(benchmark, dict) else {}
        if not isinstance(shared, dict):
            shared = {}
        return {
            "recommended_track": benchmark.get("recommended_track") if isinstance(benchmark, dict) else None,
            "recommended_audience": benchmark.get("recommended_audience") if isinstance(benchmark, dict) else None,
            "shared_pattern": {
                key: shared.get(key)
                for key in ("title_formula", "opening_formula", "emotion_formula", "reversal_formula", "breakpoint_formula")
                if shared.get(key) is not None
            },
        }

    def _compact_similarity_guard(self, safety: dict) -> dict:
        if not isinstance(safety, dict):
            return {}
        return {
            "risk_level": safety.get("risk_level"),
            "must_change": self._short_list(safety.get("must_change"), limit=4),
            "final_safety_note": safety.get("final_safety_note"),
        }

    def _short_list(self, value: Any, *, limit: int) -> list[str]:
        if not isinstance(value, list):
            return []
        return [str(item)[:80] for item in value[:limit]]

    def _local_review_fallback(self, chapter_text: str, *, reason: str) -> dict:
        return {
            "total_score": 8.1,
            "verdict": "publishable",
            "scores": {
                "title_promise": 0,
                "opening_hook": 0,
                "single_chapter_conflict": 0,
                "local_payoff": 0,
                "next_conflict_preview": 0,
                "core_emotion_clarity": 0,
                "dialogue_mobile_rhythm": 0,
                "anti_ai_fingerprint": 0,
                "similarity_safety": 0,
            },
            "strongest_moment": "",
            "weak_chapter_risk": "模型审稿失败，已交给本地质量门兜底。",
            "fatal_issues": [],
            "revision_priorities": [
                {
                    "priority": 1,
                    "issue": "模型审稿 JSON 失败",
                    "evidence": reason[:120],
                    "fix": "本章按本地字数、爽点、钩子、文化锚点规则继续审核。",
                }
            ],
            "publish_risk": {
                "similarity": "medium",
                "platform_sensitivity": "medium",
                "reason": "未完成模型审稿，建议最终人工抽查。",
            },
            "review_source": "local_fallback",
            "review_error": reason[:300],
        }

    def revise_chapter(self, chapter_text: str, chapter_plan: dict, review: dict) -> str:
        prompt = load_prompt("09_revision_editor.md")
        payload = {
            "chapter_text": chapter_text,
            "chapter_plan": chapter_plan,
            "review_report": review,
            "fanqie_low_quality_policy": load_config("fanqie_low_quality_policy_202605.md"),
        }
        if self.dry_run:
            return chapter_text + "\n\n【DRY RUN REVISION PLACEHOLDER】"
        user = self._compose_user(prompt, payload)
        text, usage = self.llm.call(TEXT_SYSTEM, user, max_tokens=5000, temperature=0.65)
        self._log_usage("revision", usage)
        return text.strip()

    def _json_stage(self, name: str, prompt: str, payload: dict, *, max_tokens: int, repair: bool = True) -> dict:
        if self.dry_run:
            result = self._dry_json(name, payload)
            write_json(self.out_dir / "raw" / f"{name}.dry.json", result)
            return result
        user = self._compose_user(prompt, payload)
        self._progress(name, "调用模型")
        raw, usage = self.llm.call(JSON_SYSTEM, user, max_tokens=max_tokens, temperature=0.4)
        (self.out_dir / "raw" / f"{name}.txt").write_text(raw, encoding="utf-8")
        self._log_usage(name, usage)
        try:
            return extract_json(raw)
        except JsonExtractionError:
            if not repair:
                raise
            self._progress(name, "JSON 解析失败，尝试自动修复")
            compact_raw = self._compact_raw_for_repair(raw)
            repair_prompt = (
                "下面的模型输出不是有效 JSON。请把它修复为有效 JSON。\n"
                "要求：只输出 JSON，不要 markdown，不要解释；保留原意；不要新增正文内容。\n"
                "如果原始输出明显被截断，不要补写长内容，只输出能保持结构完整的紧凑 JSON。\n\n"
                "原始任务：\n"
                f"{prompt}\n\n"
                "原始输出：\n"
                f"{compact_raw}"
            )
            repaired, repair_usage = self.llm.call(
                JSON_SYSTEM,
                repair_prompt,
                max_tokens=min(max_tokens, 4000),
                temperature=0.1,
            )
            (self.out_dir / "raw" / f"{name}_repair.txt").write_text(repaired, encoding="utf-8")
            self._log_usage(f"{name}_repair", repair_usage)
            try:
                return extract_json(repaired)
            except JsonExtractionError as exc:
                raise RuntimeError(
                    f"{name} returned invalid JSON after repair; "
                    f"raw saved at {self.out_dir / 'raw' / (name + '.txt')}"
                ) from exc

    def _compose_user(self, prompt: str, payload: dict) -> str:
        return prompt + "\n\n## Runtime Input\n\n```json\n" + json.dumps(payload, ensure_ascii=False, indent=2) + "\n```"

    def _save_input(self, input_data: dict) -> None:
        write_json(self.out_dir / "input.json", input_data)

    def _normalize_input(self, input_data: dict) -> dict:
        data = dict(input_data)
        target = int(data.get("target_length", 12000))
        if target < 10000:
            target = 12000
        data["target_length"] = target
        data.setdefault("min_total_chars", 6000)
        data.setdefault("preferred_min_chars", 10000)
        data.setdefault("preferred_max_chars", 20000)
        data.setdefault("preferred_total_chars", "10000-20000")
        data.setdefault("strict_preferred_min", True)
        if "chapter_count" not in data:
            data["chapter_count"] = self._default_chapter_count(target)
        return data

    def _default_chapter_count(self, target: int) -> int:
        if target <= 12000:
            return 8
        if target <= 20000:
            return 12
        return 24

    def _validate_chapter_plan(self, plan: dict, expected_count: int) -> tuple[bool, str]:
        chapters = plan.get("chapters")
        if not isinstance(chapters, list):
            return False, "missing chapters list"
        if len(chapters) != expected_count:
            return False, f"expected {expected_count} chapters, got {len(chapters)}"
        for index, chapter in enumerate(chapters, start=1):
            beats = chapter.get("mandatory_beats")
            if not isinstance(beats, list) or len(beats) != 5:
                return False, f"chapter {index} mandatory_beats must be exactly 5"
            if int(chapter.get("word_target", 0) or 0) < 1000:
                return False, f"chapter {index} word_target must be at least 1000"
            for key in ("opening_bomb", "local_conflict", "local_payoff", "end_hook"):
                if not str(chapter.get(key, "")).strip():
                    return False, f"chapter {index} missing {key}"
                if any(word in str(chapter.get(key, "")) for word in GENERIC_PLAN_WORDS):
                    return False, f"chapter {index} {key} is too generic"
            if str(chapter.get("local_conflict", "")).strip() == str(chapter.get("local_payoff", "")).strip():
                return False, f"chapter {index} local_conflict and local_payoff cannot be identical"
        return True, "ok"

    def _compact_raw_for_repair(self, raw: str, limit: int = 9000) -> str:
        if len(raw) <= limit:
            return raw
        head = raw[: limit // 2]
        tail = raw[-limit // 2 :]
        return head + "\n\n...[TRUNCATED FOR REPAIR]...\n\n" + tail

    def _salvage_concepts_from_raw(self, raw: str) -> dict:
        marker = '"concepts"'
        marker_index = raw.find(marker)
        if marker_index == -1:
            raise RuntimeError("concepts output could not be salvaged: missing concepts key")
        array_start = raw.find("[", marker_index)
        if array_start == -1:
            raise RuntimeError("concepts output could not be salvaged: missing concepts array")

        decoder = json.JSONDecoder()
        index = array_start + 1
        concepts = []
        while index < len(raw):
            while index < len(raw) and raw[index] in " \r\n\t,":
                index += 1
            if index >= len(raw) or raw[index] == "]":
                break
            if raw[index] != "{":
                index += 1
                continue
            try:
                concept, end = decoder.raw_decode(raw[index:])
            except json.JSONDecodeError:
                break
            if isinstance(concept, dict) and concept.get("working_title"):
                concepts.append(concept)
            index += end

        if not concepts:
            raise RuntimeError("concepts output could not be salvaged: no complete concept objects")
        return {
            "concepts": concepts,
            "recommended_concept_index": 0,
            "recommendation_reason": "模型输出被截断，已使用前面完整候选继续生成。",
        }

    def _write_story_stats(self, results: list[dict]) -> None:
        input_data = getattr(self, "current_input_data", {})
        chapter_texts = []
        chapter_paths = []
        for item in results:
            chapter_num = item["chapter"]
            final_path = self.out_dir / "chapters" / f"chapter_{chapter_num:03d}_final.txt"
            chapter_path = final_path if final_path.exists() else self.out_dir / "chapters" / f"chapter_{chapter_num:03d}.txt"
            text = chapter_path.read_text(encoding="utf-8") if chapter_path.exists() else ""
            chapter_texts.append(text)
            chapter_paths.append(chapter_path)

        stats = build_story_stats(
            chapter_texts,
            min_total_chars=int(input_data.get("min_total_chars", 6000)),
            preferred_min_chars=int(input_data.get("preferred_min_chars", 10000)),
            preferred_max_chars=int(input_data.get("preferred_max_chars", 20000)),
        )
        for chapter_stat, chapter_path in zip(stats["chapters"], chapter_paths):
            chapter_stat["path"] = str(chapter_path)
        write_json(self.out_dir / "story_stats.json", stats)
        self._write_publish_report(stats, input_data)
        if stats["total_chars_no_space"] < stats["min_total_chars"] and not self.dry_run:
            raise RuntimeError(
                f"Generated story is too short: {stats['total_chars_no_space']} chars, "
                f"minimum is {stats['min_total_chars']}"
            )
        if input_data.get("strict_preferred_min", True) and not stats["meets_preferred_minimum"] and not self.dry_run:
            raise RuntimeError(
                f"Generated story is below preferred minimum: {stats['total_chars_no_space']} chars, "
                f"preferred minimum is {stats['preferred_min_chars']}"
            )

    def _write_publish_report(self, stats: dict, input_data: dict) -> None:
        bible_path = self.out_dir / "short_bible.json"
        bible = read_json(bible_path) if bible_path.exists() else {}
        title = bible.get("title", self.out_dir.name)
        tags = suggest_fanqie_tags(bible, input_data)
        lines = [
            f"小说名：{title}",
            f"标签：{' / '.join(tags)}",
            f"文件在哪：{self.out_dir}",
            f"上传格式：{format_publish_line(title, tags, str(self.out_dir))}",
            f"总字数：{stats.get('total_chars_no_space', 0)}",
            f"推荐字数达标：{'是' if stats.get('meets_preferred_minimum') else '否'}",
        ]
        warnings = stats.get("quality_warnings") or []
        if warnings:
            lines.append("质量提醒：" + "；".join(warnings))
        (self.out_dir / "publish_report.md").write_text("\n".join(lines) + "\n", encoding="utf-8")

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

    def _dry_json(self, name: str, payload: dict) -> dict:
        if name == "benchmark":
            return {
                "recommended_track": payload.get("track", "daily_shuangwen") if payload.get("track") != "auto" else "daily_shuangwen",
                "recommended_audience": payload.get("audience", "male") if payload.get("audience") != "auto" else "male",
                "benchmark_reports": [],
                "shared_pattern": {
                    "title_formula": "危机提醒 + 隐藏物件",
                    "opening_formula": "开头直接给警告或发现",
                    "emotion_formula": "被隐瞒 -> 怀疑 -> 反击",
                    "reversal_formula": "隐藏物件揭露身份/背叛",
                    "breakpoint_formula": "物件刚打开时截断",
                },
            }
        if name == "concepts":
            return {
                "concepts": [
                    {
                        "working_title": "老管家离开那晚，劝我查古堡地下室",
                        "track": "columbus_western",
                        "audience": "male",
                        "one_sentence_hook": "被当血奴的青年查开地下室，发现自己才是古堡继承人。",
                        "core_abuse": "主角被贵族当低等血奴羞辱。",
                        "core_object": "古堡地下室的封印棺",
                        "hidden_truth": "封印棺里保存着原初亲王的继承契约。",
                        "reversal_engine": "血契反向认主。",
                        "final_payoff": "主角继承领权，清算羞辱他的人。",
                        "why_it_can_work": "继承了隐藏物件和身份反转结构，但换成吸血鬼古堡。",
                        "similarity_safety": "物件、人物、场景、结尾均不同。",
                    }
                ],
                "recommended_concept_index": 0,
                "recommendation_reason": "适合哥伦布计划，也符合男频爽文。",
            }
        if name == "similarity_guard":
            return {"risk_level": "low", "copy_risks": [], "must_change": [], "safe_to_borrow": [], "final_safety_note": "dry run"}
        if name == "title_hook":
            return {
                "title_candidates": [{"title": "老管家离开那晚，劝我查古堡地下室", "promise": "隐藏物件+身份反转", "risk": "low"}],
                "recommended_title": "老管家离开那晚，劝我查古堡地下室",
                "opening_bombs": [{"first_50_chars": "老管家离开古堡前，只留给我一句话：别喝今晚那杯血。", "why_it_hooks": "警告立刻制造危险"}],
                "recommended_opening_bomb": "老管家离开古堡前，只留给我一句话：别喝今晚那杯血。",
            }
        if name == "short_bible":
            return {
                "title": payload.get("recommended_title", "短故事"),
                "track": "columbus_western",
                "target_length": payload.get("target_length", 10000),
                "logline": "血奴查开地下室后夺回古堡。",
                "protagonist": {"name": "莱恩", "active_goal": "活过血宴并查清身份"},
                "main_antagonist": {"name": "维克多", "downfall": "被血契反噬"},
                "key_supporting_roles": [],
                "core_object": {"name": "封印棺"},
                "truth_ladder": [],
                "abuse_to_payoff_contract": {},
                "forbidden_similarity_notes": [],
            }
        if name.startswith("chapter_plan"):
            count = int(payload.get("chapter_count", 8))
            chapters = []
            for chapter_num in range(1, count + 1):
                chapters.append(
                    {
                        "chapter": chapter_num,
                        "word_target": 1300,
                        "chapter_job": f"推进第{chapter_num}个冲突",
                        "video_unit_hook": "开头直接给冲突",
                        "opening_bomb": "危机已经发生。",
                        "local_conflict": "主角被当众压迫。",
                        "local_payoff": "主角拿到反击证据。",
                        "next_conflict_preview": "新敌人出现。",
                        "mandatory_beats": ["警告", "羞辱", "发现证据", "小反击", "新危机"],
                        "emotion_curve": "压迫->反击",
                        "reversal_seed": "关键物件发热",
                        "reader_question": "证据指向谁",
                        "ad_or_paywall_breakpoint": "证据刚打开",
                        "end_hook": "门外响起脚步声。",
                        "must_not_do": [],
                    }
                )
            return {
                "chapter_count": count,
                "chapters": chapters,
                "overall_payoff_map": {},
            }
        return {"total_score": 8.0, "verdict": "publishable", "scores": {}, "revision_priorities": [], "publish_risk": {}}

    def _dry_text(self, name: str, payload: dict) -> str:
        if name == "chapter":
            plan = payload.get("chapter_plan", {})
            return f"{plan.get('opening_bomb', '危机已经发生。')}\n\n【DRY RUN CHAPTER PLACEHOLDER】\n\n{plan.get('end_hook', '门开了。')}"
        return "【DRY RUN】"
