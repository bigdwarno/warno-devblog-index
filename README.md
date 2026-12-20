# WARNO Devblogs Index

Fetch WARNO Steam news and create `docs/articles.json` plus a searchable `docs/index.html`.
Division and DLC tags use exact and fuzzy text matching; tagging does not require Laya or a GPU.

## Install and run

```sh
uv venv
uv pip install -r requirements.txt
source .venv/bin/activate.fish  # Fish shell
python warno_devblogs.py
```

For Bash or Zsh, use `source .venv/bin/activate` instead.

RapidFuzz compares canonical division and DLC names with the article title and text. Exact matches always qualify. Fuzzy matches use a similarity cutoff of 88 out of 100 by default; change it with `--fuzzy-threshold`:

```sh
python warno_devblogs.py --fuzzy-threshold 90
```

Each match is logged to stderr with the matched text and similarity score. Known spelling and transliteration variants are included as aliases, and duplicate division spellings are mapped to one canonical tag. DLC tags associated with a matched division are added automatically. Article type is assigned from patch note and roadmap keywords.

For a quick one-article run, `--test-mode` reads the cached **Nemesis #4: Capital Defence in Action** article from `docs/articles.json`, re-runs matching, and writes `docs/index-test.html` plus `docs/articles-test.json` without fetching Steam:

```sh
python warno_devblogs.py --test-mode
```

The HTML index supports text search and selecting multiple tags.
