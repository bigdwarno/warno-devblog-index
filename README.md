# WARNO Devblogs Index

Fetch WARNO Steam news and create `site/articles.json` plus a searchable `site/index.html`.

## Run with Laya

```sh
uv venv --python 3.12
uv pip install --torch-backend=auto -r requirements-laya.txt
.venv/bin/python warno_devblogs.py
```

For CPU-only PyTorch, use `uv pip install --torch-backend=cpu -r requirements-laya.txt` instead.

The first run downloads Laya's local model checkpoint. For each article, it predicts the article type and scores the hardcoded division and DLC tags. Tags meeting the probability cutoff are attached to the article; division-to-DLC mappings add the owning DLC tag automatically. The raw per-tag scores are included in `site/articles.json` for review.

```sh
python3 warno_devblogs.py --tag-threshold 0.65
python3 warno_devblogs.py --tagger heuristic
```

`--tagger heuristic` runs the older rule-based fallback without installing Laya. The HTML index supports text search and selecting multiple tags.
