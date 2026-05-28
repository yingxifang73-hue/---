# Fast Short Pipeline Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a short-story-first fast pipeline that can generate a 10-12 chapter 番茄短故事 without the legacy long-novel-style planning/review loop.

**Architecture:** Add a separate `FastShortPipeline` and keep the existing `ShortStoryPipeline` as legacy. The fast pipeline uses one compact story-pack JSON call, one text call per chapter, deterministic local checks, and no default LLM review or auto-revision.

**Tech Stack:** Python stdlib, existing `LLMClient`, existing `quality.py` local gates, existing CLI in `short_story_agent/run.py`.

---

### Task 1: Fast Pipeline Tests

**Files:**
- Create: `tests/test_fast_pipeline.py`

- [ ] Write tests proving fast mode uses one planning call plus one call per chapter, writes story files, and exposes a CLI `fast` command.
- [ ] Run `python -m unittest tests.test_fast_pipeline` and confirm it fails before implementation.

### Task 2: Fast Pipeline Implementation

**Files:**
- Create: `short_story_agent/lib/fast_pipeline.py`
- Create: `short_story_agent/prompts/fast_story_pack.md`
- Create: `short_story_agent/prompts/fast_chapter_writer.md`

- [ ] Implement `FastShortPipeline.run_all(input_data)` with `story_pack -> chapters -> local reports`.
- [ ] Implement deterministic dry-run and JSON fallback so local tests do not call API.
- [ ] Keep model calls bounded: story pack `max_tokens<=3500`, chapter writing `max_tokens<=3200`.

### Task 3: CLI Wiring

**Files:**
- Modify: `short_story_agent/run.py`

- [ ] Add `fast` subcommand.
- [ ] Keep legacy `run` unchanged.
- [ ] Print the same output folder pattern as existing commands.

### Task 4: Verification

**Files:**
- Existing tests and Python modules.

- [ ] Run `python -m unittest discover -s tests`.
- [ ] Run `python -m py_compile short_story_agent\lib\fast_pipeline.py short_story_agent\run.py`.
- [ ] Run a dry-run: `python -m short_story_agent.run fast --input short_story_agent\examples\domestic_rewrite_20260522.json --out output_short\dry_fast_check --dry-run`.
