# 番茄短故事 Agent

这是一个面向番茄短故事的 API 自动跑批程序。当前默认使用“沈默版”故事优先流程：先拆爆款、生成选题、做相似度避险、打磨标题和短篇 bible，再出章节大纲和正文。

## 默认流程

日常写新短篇使用：

```powershell
python -m short_story_agent.run run --input short_story_agent/examples/daily_run_input.json --out output_short/story_001
```

默认 `run` 流程：

```text
benchmark 拆爆款
concepts 生成多个创新选题
similarity_guard 检查相似度风险
title_hook 打磨标题和开头钩子
short_bible 固定人物、秘密、反转、清算
chapter_plan 规划章节冲突和钩子
writer 逐章写正文
review/revision 审稿和修订
```

这套流程更慢，但故事感更强，适合做沈默那类“长期压迫 + 身份/真相反转 + 终局清算”的短篇。

## API 配置

推荐在项目根目录创建 `.env`：

```text
DEEPSEEK_API_KEY=你的 key
DEEPSEEK_BASE_URL=https://api.deepseek.com
DEEPSEEK_MODEL=deepseek-chat
```

`.env` 不要提交给 git。

## 常用命令

只生成选题：

```powershell
python -m short_story_agent.run concepts --input short_story_agent/examples/daily_run_input.json --out output_short/test_concepts
```

指定第 2 个选题写正文：

```powershell
python -m short_story_agent.run run --input short_story_agent/examples/daily_run_input.json --out output_short/story_001 --concept-index 1
```

不自动修稿：

```powershell
python -m short_story_agent.run run --input short_story_agent/examples/daily_run_input.json --out output_short/story_001 --no-revise
```

测试流程不调 API：

```powershell
python -m short_story_agent.run run --input short_story_agent/examples/daily_run_input.json --out output_short/dry_run --dry-run
```

## 快链路备用

如果只是想快速出一版，可显式使用：

```powershell
python -m short_story_agent.run fast --input short_story_agent/examples/domestic_rewrite_20260522.json --out output_short/fast_test
```

`fast` 会一次生成 story_pack，然后逐章写正文，速度更快，但故事味通常弱于默认流程。

## 输出文件

默认 `run` 会生成：

```text
output_short/story_001/
  input.json
  benchmark_report.json
  concepts.json
  selected_concept.json
  similarity_guard.json
  title_hook.json
  short_bible.json
  chapter_plan.json
  chapters/
    chapter_001.txt
    chapter_001_final.txt
  reviews/
    review_ch001.json
    review_ch001_final.json
  story_stats.json
  costs.jsonl
  run_summary.json
```

## 当前写作取向

- 保留沈默那篇的优点：人物受辱、长期压迫、秘密物件、身份或真相反转、终局清算。
- 避免沈默那篇的问题：不要照搬“司机/管家临终提醒 + 暗格/铁盒 + 后备箱式证据容器”的结构。
- 标题、开头 300 字、章节钩子优先于文采。
- 每章都要有本章冲突、本章小爽点和下一章预热。
- 中文本土题材要符合国内用户阅读习惯；西方活动题材另开输入配置。
