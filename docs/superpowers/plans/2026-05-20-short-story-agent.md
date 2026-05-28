# Short Story Agent Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Build a lightweight prompt-based short-story agent for 番茄双轨短故事 production.

**Architecture:** The scaffold is file-based. Config files define market/activity rules, prompt files define each agent stage, schemas define expected JSON output, and examples show the daily workflow.

**Tech Stack:** Markdown prompts, JSON schemas, local filesystem.

---

### Task 1: Create Agent Directory Structure

**Files:**
- Create: `short_story_agent/README.md`
- Create: `short_story_agent/config/activity_columbus_2026.md`
- Create: `short_story_agent/config/title_patterns.md`
- Create: `short_story_agent/config/genre_tracks/werewolf_male.md`
- Create: `short_story_agent/config/genre_tracks/vampire_male.md`
- Create: `short_story_agent/config/genre_tracks/western_gang_male.md`
- Create: `short_story_agent/config/genre_tracks/daily_shuangwen.md`

- [x] **Step 1: Create directories and baseline config files**

Create the scaffold directories and write concise rules for the two production tracks.

- [x] **Step 2: Verify files exist**

Run: `Get-ChildItem -Recurse short_story_agent`

Expected: README, config, prompts, schemas, and examples directories exist.

### Task 2: Create Prompt Chain

**Files:**
- Create: `short_story_agent/prompts/01_benchmark_decoder.md`
- Create: `short_story_agent/prompts/02_similarity_guard.md`
- Create: `short_story_agent/prompts/03_innovation_generator.md`
- Create: `short_story_agent/prompts/04_title_hook_generator.md`
- Create: `short_story_agent/prompts/05_short_bible_generator.md`
- Create: `short_story_agent/prompts/06_beat_planner.md`
- Create: `short_story_agent/prompts/07_writer.md`
- Create: `short_story_agent/prompts/08_reviewer.md`
- Create: `short_story_agent/prompts/09_revision_editor.md`

- [x] **Step 1: Write each prompt with exact input and output contract**

Each prompt must specify role, input, output format, and hard rules.

- [x] **Step 2: Include track selection logic**

Benchmark decoder and innovation generator must support `columbus_western`, `daily_shuangwen`, and `auto`.

### Task 3: Create JSON Schemas

**Files:**
- Create: `short_story_agent/schemas/benchmark_report.schema.json`
- Create: `short_story_agent/schemas/concept_card.schema.json`
- Create: `short_story_agent/schemas/short_bible.schema.json`
- Create: `short_story_agent/schemas/chapter_plan.schema.json`
- Create: `short_story_agent/schemas/review_report.schema.json`

- [x] **Step 1: Define minimal JSON schemas**

Schemas should be strict enough for LLM output checking, but small enough to edit manually.

### Task 4: Create Daily Workflow Example

**Files:**
- Create: `short_story_agent/examples/daily_run_input.json`
- Create: `short_story_agent/examples/columbus_run_input.json`
- Create: `short_story_agent/examples/workflow.md`

- [x] **Step 1: Add examples matching the user workflow**

Examples should show 1-3 benchmark inputs and knobs like `more_abuse`, `more_reversal`, and `target_length`.

### Task 5: Verify Layout

**Files:**
- Inspect all created files.

- [x] **Step 1: Run recursive file listing**

Run: `Get-ChildItem -Recurse short_story_agent | Select-Object FullName`

Expected: all planned files present.

- [x] **Step 2: Run git status**

Run: `git status --short`

Expected: new docs and `short_story_agent` files are untracked/modified.

