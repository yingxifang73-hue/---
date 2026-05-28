# API Batch Runner Implementation Plan

> **For agentic workers:** REQUIRED SUB-SKILL: Use superpowers:subagent-driven-development (recommended) or superpowers:executing-plans to implement this plan task-by-task. Steps use checkbox (`- [ ]`) syntax for tracking.

**Goal:** Add an API-driven batch runner for the 番茄 short-story agent.

**Architecture:** Keep prompts as editable assets, and add a Python runner that loads prompt files, calls a DeepSeek/OpenAI-compatible chat completions API, saves each stage as JSON/TXT, and supports resume-by-existing-output.

**Tech Stack:** Python standard library, DeepSeek OpenAI-compatible HTTP API, local JSON/TXT files.

---

### Task 1: LLM Client

**Files:**
- Create: `short_story_agent/lib/__init__.py`
- Create: `short_story_agent/lib/llm.py`
- Create: `short_story_agent/lib/json_tools.py`

- [x] Implement environment-based API client.
- [x] Implement JSON extraction from model output.

### Task 2: Asset Loading

**Files:**
- Create: `short_story_agent/lib/assets.py`

- [x] Add prompt/config file loading helpers.

### Task 3: Pipeline

**Files:**
- Create: `short_story_agent/lib/pipeline.py`

- [x] Implement benchmark, innovation, title, bible, plan, chapter writing, review, and revision stages.
- [x] Save outputs to per-run directory.

### Task 4: CLI

**Files:**
- Create: `short_story_agent/run.py`

- [x] Add `run`, `concepts`, and `draft` commands.
- [x] Add dry-run mode.

### Task 5: Docs

**Files:**
- Modify: `short_story_agent/README.md`
- Create: `short_story_agent/examples/.env.example`

- [x] Document environment variables and commands.

