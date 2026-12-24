"""Command-line entry point for building the WARNO devblog index."""

import argparse
import datetime as dt
import json
import sys
from pathlib import Path
from urllib.error import HTTPError, URLError

from dotenv import load_dotenv

from .rendering import render
from .steam_content import APP_ID, STEAM_HUB, fetch_all
from .tagging import TAG_THRESHOLD, tag_with_jev

TEST_ARTICLE_TITLE = "Nemesis #4: Capital Defence in Action"


def main() -> int:
    load_dotenv(Path(__file__).resolve().parent.parent / ".env", override=False)
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--output-dir", type=Path, default=Path("docs"))
    parser.add_argument("--count", type=int, default=100, help="posts requested per API page (1-100)")
    parser.add_argument("--test-mode", action="store_true",
                        help="tag the cached Capital Defence article and write test index/JSON")
    parser.add_argument("--tag-threshold", type=float, default=TAG_THRESHOLD,
                        help="minimum Jev yes probability for a division or DLC tag (default: 0.7)")
    args = parser.parse_args()
    if not 1 <= args.count <= 100:
        parser.error("--count must be between 1 and 100")
    if not 0.0 <= args.tag_threshold <= 1.0:
        parser.error("--tag-threshold must be between 0 and 1")
    if args.test_mode:
        archive_path = args.output_dir / "articles.json"
        try:
            archive = json.loads(archive_path.read_text(encoding="utf-8"))
            items = [
                article for article in archive["articles"]
                if article.get("title", "").casefold() == TEST_ARTICLE_TITLE.casefold()
            ][:1]
            if not items:
                raise ValueError(f"article {TEST_ARTICLE_TITLE!r} was not found")
        except (OSError, ValueError, KeyError, TypeError) as error:
            print(f"Cannot build test index from {archive_path}: {error}", file=sys.stderr)
            return 1
    else:
        try:
            items = fetch_all(args.count)
        except (HTTPError, URLError, TimeoutError, ValueError) as error:
            print(f"Steam news fetch failed: {error}", file=sys.stderr)
            return 1
    try:
        posts = tag_with_jev(items, args.tag_threshold)
    except Exception as error:
        print(f"Jev tagging failed: {error}", file=sys.stderr)
        return 1
    args.output_dir.mkdir(parents=True, exist_ok=True)
    index_name = "index-test.html" if args.test_mode else "index.html"
    articles_name = "articles-test.json" if args.test_mode else "articles.json"
    (args.output_dir / index_name).write_text(render(posts), encoding="utf-8")
    data = {"appid": APP_ID, "source": STEAM_HUB,
            "generated_at": dt.datetime.now(dt.timezone.utc).isoformat(), "articles": posts}
    (args.output_dir / articles_name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(f"Wrote {len(posts)} articles to {args.output_dir}/{index_name} and {articles_name}")
    return 0
