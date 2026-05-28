from pathlib import Path


ROOT = Path(__file__).resolve().parents[1]
PROMPTS = ROOT / "prompts"
CONFIG = ROOT / "config"


def load_prompt(name: str) -> str:
    return (PROMPTS / name).read_text(encoding="utf-8")


def load_config(name: str) -> str:
    return (CONFIG / name).read_text(encoding="utf-8")


def load_track_config(track_name: str) -> str:
    return (CONFIG / "genre_tracks" / f"{track_name}.md").read_text(encoding="utf-8")

