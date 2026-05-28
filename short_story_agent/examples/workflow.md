# Daily Workflow

## Step 1: 用户给样本

每天给 1-3 篇爆款。可以是链接、截图、OCR、开头、广告卡点、结尾。

必需：

- 标题
- 开头片段
- 你觉得爽在哪里

最好还有：

- 广告/付费卡点
- 结尾
- 评论区高赞反馈

## Step 2: 拆样本

使用 `prompts/01_benchmark_decoder.md`。

目标：得到标题承诺、开头钩子、核心情绪、具体物件、反转引擎、卡点公式。

## Step 3: 防撞

使用 `prompts/02_similarity_guard.md`。

目标：明确哪些不能复制，尤其是核心物件、人物关系、场景顺序、结尾反转。

## Step 4: 创新选题

使用 `prompts/03_innovation_generator.md`。

生成 5 个新选题，用户选 1 个。

## Step 5: 标题和开头

使用 `prompts/04_title_hook_generator.md`。

先确认标题和前 50 字，再继续。

## Step 6: 短篇圣经与大纲

使用：

- `prompts/05_short_bible_generator.md`
- `prompts/06_beat_planner.md`

默认 1 万字写 8-12 章。

## Step 7: 写正文

使用 `prompts/07_writer.md` 逐章写。

每章写完立刻用 `prompts/08_reviewer.md` 审稿。

## Step 8: 修订

总分低于 8.0，用 `prompts/09_revision_editor.md` 修。

低于 7.0，重写章节或重选选题。

