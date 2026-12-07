
# Business News Collection Pipeline

The commands below run from the repository root. Top-of-page metrics and test results record the November 4-5, 2026 runs.

This open-source local research pipeline builds a **candidate knowledge graph** from Vietnamese and English business news about multinational corporations, billionaires, and international investment funds. The scope connects tech/finance executives, startups, venture funds, and governments via investments, M&A, antitrust lawsuits, partnerships, or supply-chain disruptions. Every relationship retains sentence, article, and source provenance for researcher verification.

**Update (2026-11-05):** discovery now uses Katana; RSS, `feedparser`, and the `news_collector` pilot have been removed. `--ner models` uses GLiNER-Relex behind a shared interface with separate EN/VI checkpoints. `collect` crawls and ingests into the default catalog; `collect-dataset` still accepts explicit URLs/runs. The test suite currently has **224 passing tests** and passes Ruff. Dataset v4 below is a historical snapshot from Nov 4; the Nov 5 crawl initially yielded 0 relations, while replaying 275 sentences with updated code produced 2 `REQUESTS` edges. These results are not an independent precision measurement.

| Metric | Target | Recorded in v4 |
|---|---:|---:|
| Accepted articles | Optional | 229 |
| Nodes with edges | 2,000 | 31 |
| Distinct edges | 5,000 | 16 |
| Observed relation types | 10 | 2 |
| Precision | > 90% | Not independently measured |

Graph volume targets are **not yet met**. Compared to the earlier run, the fix recovered one NER-errored article, removed three misattributed founder claims, and recovered two evidenced CEO claims, leaving 17 claims supporting 16 distinct edges. These are machine-extracted candidates without precision sign-off. Older data is preserved in a separate dataset. The corpus remains limited in Vietnamese entity typing and relation diversity; increasing the URL budget alone does not guarantee hitting thresholds.

The VnExpress International Katana test run (2026-11-05) fetched 100 URLs, processed 10 articles under the safety cap, and stopped at 100 entity rows (219 actual), yielding 0 relations (0 graph nodes/edges) and noisy NER labels. This is a historical result and does not reflect current crawl limits. See [Category Crawling with Katana](#category-crawling-with-katana).

![Example candidate edges in the actual v4 export](assets/relation-candidates.png)

_Preview of 8 out of 16 edges in the actual v4 export at `data/experiments/collection-20261104/v4-export` (229 accepted articles, 31 connected nodes, 2 relation types). All edges are `unreviewed` machine candidates; the image shows entity names and predicates without copying article sentences._

![Provenance trace from a candidate relation to its source article](assets/provenance-trace.png)

_A claim in the v4 export traced back to its source hostname, document ID, and evidence offset in the article body; article text is omitted._

![Replay of actual dataset-status CLI output](assets/dataset-status-replay.gif)

_Abbreviated replay GIF of `dataset-status` JSON output on dataset v4, matching the snapshot above. This is a CLI illustration, not a UI recording._

## Windows Setup

Requires Python 3.11-3.13, `uv`, and internet access on first run to install packages and download models. `--ner models` uses GLiNER-Relex via a shared API: `knowledgator/gliner-relex-base-v1.0` for English and `barb-2-ie-vi` for Vietnamese. Weights download automatically to the Hugging Face cache on first run (several GB total). Vietnamese business relations use custom zero-shot labels; the 62.14 F1 score on the Barb model card uses different labels and does not represent quality on this configuration. The `gazetteer` backend downloads no models.

```powershell
cd D:\Project\weconomy
uv sync --locked --extra nlp --extra dev
uv run --no-sync weconomy sources
```

`sources` lists sources under the current policy. `sources --check` checks policy and `robots.txt` on root hosts; it does not discover/download articles or verify content reuse rights.

## Category Crawling with Katana

The crawler reads categories from `config/collection.yaml`, runs Katana via Docker to discover endpoints, and keeps only article URLs linked inside article cards of the matching target. Menu and cross-category links are filtered out before fetching; host, `robots.txt`, and URL regex rules still apply. Pagination is detected from DOM signals such as `rel`, labels, classes, or `alt` ("next", "trang sau") rather than per-site URL patterns. For "Load more" / "Xem thêm" buttons, only static same-host URLs exposed in HTML are followed; non-URL buttons are logged and skipped. Discovered URLs still pass policy and `robots.txt`, advancing sequentially up to `crawl.max_pages_per_target`. Article bodies are extracted with per-source selectors. On Windows, Docker Desktop must be running with the Katana image available:

```powershell
uv run --no-sync weconomy crawl --config config/collection.yaml
uv run --no-sync weconomy crawl --config config/collection.yaml --target techcrunch_venture
```

Katana is the active discovery engine; RSS discovery has been removed. YAML defines targets, objectives, and crawl caps. Currently each target is capped at 500 article URLs and 500 category pages, with a 3,500 URL global cap per run. Pagination URLs must share the host, pass policy/robots, and be deduplicated. `nodes` counts entity endpoints with relations; `entities` counts entity rows. Crawling runs in batches and stops when objectives or caps are reached. Entity rows do not imply meaningful graph edges or high precision; Vietnamese NER still requires independent review.

## Resumable Dataset Collection

The standard command is `collect`: it runs Katana, ingests the resulting run into the default catalog `data/datasets/international-business-katana` (the legacy `data/datasets/international-business` catalog is preserved). Pass `--dataset PATH` only to store elsewhere.

```powershell
uv run --no-sync weconomy collect
```

During execution, the terminal pins progress on the bottom line with current URL/stage, batch percentage, and a 10s heartbeat on long steps. Errors print in red with reasons; logs go to `stderr` while summary JSON goes to `stdout`.

Default targets are 2,000 nodes, 5,000 edges, and 11 relation types (>10). Crawls are capped at 3,500 URLs total (500 article URLs and 500 category pages per target). `graph-cycle --max-candidates` bounds candidates allocated per run. Targets may remain unmet if discovery runs out of pages or extraction yields too few relations. Resume the same catalog with `--resume`:

```powershell
uv run --no-sync weconomy collect --resume
```

When a dataset already exists, `--resume` continues that catalog after verifying its fingerprint. `--force` creates a new catalog with a unique timestamp/ID suffix alongside the chosen path without deleting or overwriting the old dataset. If a batch fails, errors are logged and failed URLs are re-queued on the next `--resume`.

Inspect status and export committed tables as JSONL:

```powershell
uv run --no-sync weconomy dataset-status
uv run --no-sync weconomy export-dataset
```

Exports contain `articles.jsonl`, `entities.jsonl`, `relations.jsonl`, `claims.jsonl`, and a manifest. If the output directory exists, the CLI creates a uniquely named directory and preserves the old export. Exit code `0` means complete or all requested thresholds met; `2` means the run finished without meeting thresholds; `1` indicates an error. Check `counts`, `remaining`, `errors`, and `targets_met` before consuming results.

`dataset-status` and `export-dataset` also default to `data/datasets/international-business-katana` and export to `data/exports/international-business-katana` (override with `--output PATH`).

GNU Make is an optional convenience wrapper; `make collect` runs the same crawl-to-dataset flow:

```powershell
make collect
make collect RESUME=1
make dataset-status
make export-dataset
```

Override paths with `DATASET=...` and `OUTPUT=...`. See [all parameters and counting rules](collection.md).

## How Data Flows Through the Pipeline

| Layer | Contents | Role |
|---|---|---|
| Bronze | Raw HTML, URL, checksum, publisher, fetch metadata | Source audit trail; news content is never redistributed |
| Silver | Normalized article, sentences, mentions with offsets | Only content passing the full-text gate enters default NLP |
| Gold | Entities, claims, events, relations with predicates, evidence, provenance | Automated extraction output; relations still require human review |
| Catalog | SQLite tracking queue, acceptance decisions, immutable Parquet batches | Enables `--resume`, status inspection, and JSONL export |

Field schemas are in [SCHEMA.md](SCHEMA.md), full-text handling in [FULLTEXT.md](FULLTEXT.md), and architecture in [ARCHITECTURE.md](ARCHITECTURE.md). `import-neo4j` accepts immutable Parquet runs or dataset JSONL exports; `hf-push` accepts immutable Parquet runs only. Hugging Face Bucket syncing for `data/` is documented in [HUGGINGFACE.md](HUGGINGFACE.md).

To build a domain-filtered graph containing only entities with subtypes per `initial.md`, use `weconomy filter-domain` (see [docs/commands.md](commands.md)). The original export is untouched.

To replay prior runs, crawl more if the domain-filtered graph is still below targets, and import into Neo4j/AuraDB once targets are met, run:

```powershell
uv run --no-sync weconomy graph-cycle `
  --dataset data/datasets/international-business-gliner-coref-v3 `
  --nodes 2000 --relations 5000 --relation-types 11 `
  --max-candidates 10000 --batch-size 20
```

By default, the first round replays committed runs in `data/datasets/international-business-gliner-v1` (override via `--source-dataset`). Subsequent rounds resume the target dataset and only crawl more if the filtered graph is short of targets. URLs already present are skipped before NLP. Thresholds are checked on the domain export rather than raw counts; if unmet, the export is kept, exit code `2` is returned, and Neo4j import is skipped. Neo4j/AuraDB credentials are read from environment variables or `.env`.

## Reprocessing Saved HTML

`collect-dataset --from-run` re-extracts and runs NLP from a saved run's bronze layer in batches. Repeat the flag to combine runs; snapshots are checked against checksums and current source policy before processing, preserving run, document, and checksum provenance. Replace `RUN_ID` with your run path:

```powershell
uv run --no-sync weconomy collect-dataset `
  --from-run data/runs/RUN_ID --batch-size 20 --max-candidates 1000 --ner models
```

Additional runs can be appended to the same dataset with `--resume` if processing configs are compatible. When changing NER/rules, create a new dataset to preserve baselines for before/after comparisons. See [crawl/replay and budget guide](collection.md).

## Source Policy and Limits

Sources are configured in `config/sources.yaml`; policies may change. The collector respects allowlists, `robots.txt`, rate/size limits, and redirects, and never bypasses paywalls or anti-bot protections. Review policies and targets before running.

Page access does not grant full-text redistribution rights. News data stays local and commercial article snapshots are excluded from Git. `body_checked` only verifies content present in the fetched HTML; it does not guarantee capturing hidden, paginated, or paywalled text. Topic filters are heuristic, not precision metrics.

Fixtures in `samples/` are licensed excerpts for offline extraction/NLP testing; they do not represent current news or full corpora and must not be used in place of real collection results.

## Other Commands

```powershell
uv run --no-sync weconomy schema
uv run --no-sync weconomy sources --check
uv run --no-sync pytest -q tests
uv run --no-sync ruff check src/weconomy tests
```

Immutable run, reprocessing, annotation, Neo4j, and Docker examples are in [Additional CLI Commands](commands.md); implementation status and documentation index are in [docs/README.md](README.md). Hugging Face workflows are in [HUGGINGFACE.md](HUGGINGFACE.md).

## Related Documentation

- [Status, Evidence, and Unverified Items](STATUS.md)
- [Dataset Collection, Resume, and Budgets](collection.md)
- [Full Text and Content Isolation](FULLTEXT.md)
- [Schema, Predicates, and Provenance](SCHEMA.md)
- [Annotation and Evaluation](ANNOTATION.md)
- [Roadmap](ROADMAP.md)

PNG and GIF assets can be regenerated from JSONL exports and `dataset-status` JSON using `scripts/render_readme_media.py`. On Windows, save status and run the renderer as follows (Pillow is loaded in an ephemeral environment without modifying `pyproject.toml` or `uv.lock`):

```powershell
$dataset = "data/datasets/international-business"
uv run --no-sync weconomy dataset-status $dataset | Set-Content -Encoding utf8 "$dataset/status.json"
uv run --no-project --with pillow python scripts/render_readme_media.py `
  --export-dir data/exports/international-business `
  --status-json "$dataset/status.json" --output-dir docs/assets --max-edges 8
```

Microsoft Edge is used to render SVG; Pillow builds the GIF at 700 ms per frame, pausing 2.5 seconds on the final frame before looping. The graph image draws up to 8 real edges by default while the header keeps total catalog counts; the renderer cross-checks counts between the status JSON and export before writing images.
