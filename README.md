# WARNO Devblogs Index

Fetch WARNO Steam news and create `docs/articles.json` plus a searchable `docs/index.html`.
Jev tags divisions, DLCs, and article type. One article is sent per Jev request; its division and
DLC questions are bundled together in that request.

## Install and configure

```sh
uv venv
uv pip install -r requirements.txt
```

Create `.env` from the template if needed, then put your TypeSafe API key in it:

```dotenv
TYPESAFE_API_KEY=your-key-here
```

`.env` is ignored by Git. The script also accepts `TYPESAFE_API_KEY` from the process environment.

Activate the virtual environment and run the indexer:

```sh
source .venv/bin/activate.fish  # Fish
python warno_devblogs.py
```

For Bash or Zsh, use `source .venv/bin/activate` instead.

Jev checks each canonical division and DLC tag against the article text. A division's mapped DLC
tag is also added when that division is detected. The default minimum yes probability is 0.7; adjust
it with `--tag-threshold`:

```sh
python warno_devblogs.py --tag-threshold 0.75
```

Each accepted tag is logged to stderr with Jev's yes probability. Dates are read from Steam, and
the HTML index supports text search and selecting multiple tags. Jev responses are cached in the
Git-ignored `.cache/jev-responses.json`, keyed by article text and the full question definitions.
Repeated runs reuse cached responses; changing any question definition discards the old cache.
Cached results can be rendered without an API key. A cache miss requires `TYPESAFE_API_KEY`.

## One article

`--test-mode` reads the cached **Nemesis #4: Capital Defence in Action** article from
`docs/articles.json`, sends only that article to Jev, and writes `docs/index-test.html` plus
`docs/articles-test.json` without fetching Steam:

```sh
python warno_devblogs.py --test-mode
```

The article title and text are sent to TypeSafe's Jev API for tagging.

## Code layout

- `warno_devblogs.py` is the command-line entry point.
- `warno_index/catalog.py` contains division and DLC tags, aliases, and country mappings.
- `warno_index/steam_content.py` fetches Steam announcements and handles their content.
- `warno_index/tagging.py` builds Jev questions, tags articles, and caches responses.
- `warno_index/rendering.py` builds the HTML index.
- `warno_index/cli.py` coordinates the command-line run.

## License

This project is distributed under the MIT License. See [LICENSE](LICENSE).
