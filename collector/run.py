"""Command-line entry point and importable collection facade."""

from __future__ import annotations

import argparse
import json
import logging
import socket
from collections import Counter
from datetime import datetime, timedelta, timezone
from pathlib import Path
from typing import Any

import yaml

from .github_releases import collect_github_releases
from .hackernews import collect_hackernews
from .arxiv import collect_arxiv
from .rss import collect_rss
from .validation import validate_item

LOGGER = logging.getLogger(__name__)
PROJECT_ROOT = Path(__file__).resolve().parents[1]
UTC = timezone.utc
socket.setdefaulttimeout(20)


def load_sources(path: Path | None = None) -> dict[str, Any]:
    """Load source definitions from the project configuration file."""
    source_file = path or PROJECT_ROOT / "config" / "sources.yaml"
    return yaml.safe_load(source_file.read_text(encoding="utf-8")) or {}


def collect_all(since: datetime | None = None, source: str = "all") -> list[dict[str, Any]]:
    """Collect all currently implemented source types for other teammates to import."""
    config = load_sources()
    items: list[dict[str, Any]] = []
    if source in ("all", "github_releases"):
        items.extend(collect_github_releases(config.get("github_releases", {}).get("repositories", []), since=since))
    if source in ("all", "rss"):
        items.extend(collect_rss(config.get("rss", {}).get("feeds", []), since=since))
    if source in ("all", "hackernews"):
        items.extend(collect_hackernews(config.get("hackernews", {}).get("search_terms", []), since=since))
    if source in ("all", "arxiv"):
        items.extend(collect_arxiv(config.get("arxiv", {}).get("search_terms", []), since=since))
    return items


def write_jsonl(items: list[dict[str, Any]], output_directory: Path, source_type: str) -> Path:
    """Validate and save raw items as UTF-8 JSON Lines."""
    output_directory.mkdir(parents=True, exist_ok=True)
    timestamp = datetime.now(UTC).strftime("%Y-%m-%d_%H%M%S")
    output_file = output_directory / f"{timestamp}_{source_type}.jsonl"
    with output_file.open("w", encoding="utf-8") as handle:
        for item in items:
            validate_item(item)
            handle.write(json.dumps(item, ensure_ascii=False) + "\n")
    return output_file


def _parse_since(value: str | None) -> datetime:
    if value is None:
        return datetime.now(UTC) - timedelta(days=7)
    return datetime.strptime(value, "%Y-%m-%d").replace(tzinfo=UTC)


def main() -> int:
    """Run the collection command."""
    parser = argparse.ArgumentParser(description="Collect raw Data Contracts monitoring sources.")
    parser.add_argument("--source", default="all", choices=("all", "github_releases", "rss", "hackernews", "arxiv"))
    parser.add_argument("--since", help="UTC start date in YYYY-MM-DD format (default: last 7 days).")
    parser.add_argument("--out", default="data/raw", help="Directory for JSONL files.")
    args = parser.parse_args()

    logging.basicConfig(level=logging.INFO, format="%(levelname)s %(name)s: %(message)s")
    since = _parse_since(args.since)
    items = collect_all(since, source=args.source)
    files = []
    empty_source_types = {
        "all": {"github_release", "rss", "hackernews", "arxiv"},
        "github_releases": {"github_release"},
        "rss": {"rss"},
        "hackernews": {"hackernews"},
        "arxiv": {"arxiv"},
    }
    for source_type in {item["source_type"] for item in items} or empty_source_types[args.source]:
        source_items = [item for item in items if item["source_type"] == source_type]
        files.append(write_jsonl(source_items, Path(args.out), source_type))
    counts = Counter(item["source_type"] for item in items)
    print(f"Saved {len(items)} items to {', '.join(str(file_path) for file_path in files)}. Per source: {dict(counts)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
