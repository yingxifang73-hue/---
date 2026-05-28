import argparse
import os
from pathlib import Path

from .lib.json_tools import read_json
from .lib.llm import LLMClient
from .lib.pipeline import ShortStoryPipeline
from .lib.fast_pipeline import FastShortPipeline


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(description="番茄短故事 API 自动跑批程序")
    sub = parser.add_subparsers(dest="command", required=True)

    run = sub.add_parser("run", help="Run story-first pipeline: benchmark -> concepts -> bible -> plan -> chapters")
    add_story_flow_args(run)

    concepts = sub.add_parser("concepts", help="Legacy only: benchmark and concept generation")
    concepts.add_argument("--input", required=True)
    concepts.add_argument("--out", help="Output directory")
    concepts.add_argument("--dry-run", action="store_true")

    draft = sub.add_parser("draft", help="Draft chapters from existing run directory")
    draft.add_argument("--input", required=True, help="Original input JSON file")
    draft.add_argument("--out", required=True, help="Existing output directory")
    draft.add_argument("--concept-index", type=int, default=None)
    draft.add_argument("--no-revise", action="store_true")
    draft.add_argument("--dry-run", action="store_true")

    fast = sub.add_parser("fast", help="Run fast short-story pipeline: story pack -> chapters -> local checks")
    fast.add_argument("--input", required=True, help="Input JSON file")
    fast.add_argument("--out", help="Output directory")
    fast.add_argument("--dry-run", action="store_true", help="Do not call API; create placeholder outputs")

    return parser


def add_story_flow_args(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--input", required=True, help="Input JSON file")
    parser.add_argument("--out", help="Output directory")
    parser.add_argument("--concept-index", type=int, default=None, help="Concept index to select")
    parser.add_argument("--no-revise", action="store_true", help="Do not auto-revise low-score chapters")
    parser.add_argument("--dry-run", action="store_true", help="Do not call API; create placeholder outputs")


def main() -> None:
    args = build_parser().parse_args()
    input_data = read_json(Path(args.input))
    out_dir = Path(args.out) if args.out else default_out_dir(input_data)
    llm = None if args.dry_run else LLMClient()
    if args.command == "fast":
        pipeline = FastShortPipeline(llm=llm, out_dir=out_dir, dry_run=args.dry_run)
        pipeline.run_all(input_data)
        print(f"Fast run complete: {out_dir}")
        return

    pipeline = ShortStoryPipeline(llm=llm, out_dir=out_dir, dry_run=args.dry_run)

    if args.command == "concepts":
        pipeline._save_input(input_data)
        benchmark = pipeline.benchmark(input_data)
        concepts = pipeline.innovate(input_data, benchmark)
        print(f"Concepts saved to {out_dir / 'concepts.json'}")
        print(f"Recommended index: {concepts.get('recommended_concept_index', 0)}")
        return

    if args.command in {"run", "draft"}:
        pipeline.run_all(input_data, concept_index=args.concept_index, revise=not args.no_revise)
        print(f"Run complete: {out_dir}")
        return


def default_out_dir(input_data: dict) -> Path:
    safe_track = input_data.get("track", "auto")
    stamp = os.environ.get("SHORT_STORY_RUN_ID")
    if not stamp:
        from datetime import datetime
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    return Path("output_short") / f"{stamp}_{safe_track}"


if __name__ == "__main__":
    main()
