# Short Story Agent Design

## Goal

Build a lightweight short-story production agent for 番茄短故事. It supports two tracks:

1. Columbus western track: Chinese short stories for the 2026 番茄「哥伦布计划」western-theme activity.
2. Daily benchmark track: one new commercial爽文 story per day, driven by 1-3 user-provided爆款 samples from any suitable genre.

The user should not need to preselect a topic. For each new story, they provide benchmark samples, and the agent extracts the commercial structure, avoids copying, and generates an innovative new story.

## Scope

Version 1 is a prompt-based agent scaffold, not a full automated app. It provides:

- Benchmark decoding prompts.
- Similarity guard prompts.
- Innovation and title generation prompts.
- Short bible and chapter plan schemas.
- Chinese mobile-reading writer prompt.
- Reviewer and revision prompts.
- A README workflow the user can follow daily.

No API runner is required in v1. The existing DeepSeek setup can be wired later.

## Inputs

Each run accepts:

- 1-3 benchmark stories or fragments: title, link, screenshots, opening, ad/paywall breakpoint, ending if available.
- Track preference: `columbus_western`, `daily_shuangwen`, or `auto`.
- Audience direction: male, female, or auto.
- Intensity knobs: more虐, more爽, more反转, more疯批.
- Target length: default 10000 Chinese characters for超短, optional 30000 for中短.

If the user gives no track, the agent chooses by samples. If samples are western supernatural, western gang, sci-fi, or western fantasy, it can choose Columbus. Otherwise it uses daily爽文.

## Output Flow

1. Benchmark report: title promise, opening hook, core emotion, commercial trope, reversal chain, ad/paywall breakpoint, ending payoff.
2. Reusable pattern card: abstract structure without protected expression.
3. Similarity guard: what cannot be copied, including names, specific setup, signature objects, scene order, and final twist.
4. Innovation options: 3-5 new story concepts with titles.
5. Final concept card: selected title, one-line hook, target reader, core wound, humiliation event, reversal engine, final payoff.
6. Short bible: protagonist, antagonist, relationship web, hidden truth ladder, world rules.
7. Chapter plan: 8-12 chapters for 10000 characters, or 24-30 chapters for 30000 characters.
8. Chapter draft.
9. Review report.
10. Revision instructions.

## Track Rules

### Columbus Western Track

Activity constraints from 番茄「哥伦布计划」:

- Chinese submissions only.
- Western-theme base: werewolf/vampire, future sci-fi, western fantasy, western groups, European/American society.
- Preferred length: about 10000 characters for ultra-short, about 30000 characters for medium-short.
- Use relevant western-theme category labels when publishing.

Writing strategy:

- Chinese爽文 framing with western skin.
- Use high-recognition western objects: wolf bond, blood contract, old castle, gang ring, cyber implant, magic trial, noble inheritance.
- Avoid heavy lore. Every world rule must produce a humiliation, reversal, power reveal, or emotional trap.

### Daily Shuangwen Track

This track is not restricted to western settings. It can imitate the commercial mechanics of modern marriage revenge, family conflict, workplace reversal, urban mystery, ancient divorce, or any benchmark samples the user provides.

Writing strategy:

- Title first, emotion first, conflict first.
- Every story needs a concrete hook object like a hidden compartment, divorce letter, inheritance seal, blood test report, old driver warning, sealed file, damaged ring, or forbidden ledger.
- Abuse can be heavy, but must move toward decisive revenge or reversal. The reader must feel payoff, not only suffering.

## Quality Bar

Reviewer scores 10 points:

- Title promise: 1.0
- Opening hook within 50 Chinese characters: 1.5
- Core emotion clarity: 1.0
- Conflict pressure: 1.0
- Reversal chain: 1.5
- Paywall/ad breakpoint: 1.5
- Dialogue and mobile rhythm: 1.0
- Anti-AI fingerprint: 1.0
- Similarity safety: 0.5

Below 8.0 requires revision. Below 7.0 requires a new concept or rewrite.

## File Design

Create a small repo-native package:

```text
short_story_agent/
  README.md
  config/
  prompts/
  schemas/
  examples/
```

No generated story output is committed in v1.

