# Additional CLI Commands

The [Pipeline Guide](pipeline.md) covers starting and resuming dataset collection. This page collects examples for immutable runs, verification, Neo4j, and Docker.

## Running Offline Fixtures

Fixtures in `samples/excerpts/` are licensed excerpts for extraction/NLP diagnostics; they do not represent current news or collected corpora.

```powershell
uv sync --locked --extra dev
$completed = uv run weconomy run --manifest samples/excerpts/manifest.json --allow-excerpts | ConvertFrom-Json
$run = $completed.run
uv run --no-sync weconomy validate $run
uv run --no-sync weconomy analytics $run --output reports/analytics-offline.json
```

Output-writing commands refuse to overwrite existing files; rename the output path if needed. `analytics` computes run statistics and does not measure NER/RE precision.

## Crawling and Reviewing Output

Discovery uses Katana. Run the crawl command in the [collection guide](collection.md), pick a run from `targets[].run_ids` in the JSON output, then validate and export tables:

```powershell
uv run --no-sync weconomy crawl --config config/collection.yaml
$run = "data/runs/RUN_ID"
uv run --no-sync weconomy validate $run
uv run --no-sync weconomy export $run --table articles --output "$run/articles-review.jsonl"
uv run --no-sync weconomy export $run --table entities --output "$run/entities-review.jsonl"
uv run --no-sync weconomy export $run --table relations --output "$run/relations-review.jsonl"
```

Relations are unreviewed candidates; inspect evidence alongside document/source provenance before use.

## Re-running NLP Without Re-fetching Articles

`run --from-run` reads saved HTML from bronze and creates a new run without modifying the source run.

```powershell
uv run --no-sync weconomy run --from-run $run --ner models
```

For multi-batch catalogs, `collect-dataset --from-run` replays full-text articles offline in batches, checks current host policies, and saves into a new/resumable catalog. Repeat `--from-run` in priority order; see [crawl/replay guide](collection.md). Example:

```powershell
uv run --no-sync weconomy collect-dataset `
    --from-run $run --articles 200 --max-candidates 396 --batch-size 20
```

`collect-dataset` accepts saved runs via `--from-run` for offline replay into a catalog; it no longer performs standalone discover/fetch. `merge-runs` merges existing immutable runs without discovery.

## Running a Graph Cycle

On the first pass, `graph-cycle` reuses the catalog and committed results from the source dataset without re-analyzing old articles. When normalized targets are unmet, each round discovers new URLs, fetches, and analyzes in a single pass. See [Domain Verification](DOMAIN_VERIFICATION.md) for criteria, audits, and storage layers.

```powershell
uv run --no-sync weconomy graph-cycle `
  --dataset data/datasets/international-business-verified-v15 `
  --source-dataset data/datasets/international-business-gliner-v2 `
  --allow-processing-upgrade `
  --nodes 2000 --relations 5000 --relation-types 11 `
  --max-candidates 1000 --max-rounds 3 --batch-size 20
```

The default legacy source is `data/datasets/international-business-gliner-v2`. Analysis exports go to `data/analysis/exports`, verified networks to `data/normalized`, and dataset `layers.json` links layers and versions. If targets remain unmet, it exits with code `2`. It does not import into Neo4j by default; publishing is a separate step after quality review. Re-running the same command continues within a new budget without re-running NLP on existing URLs/articles.

## Annotation and Evaluation

Generate full-sentence tasks for annotators before evaluation. Do not mark complete without reviewing both sentences and relations.

```powershell
uv run --no-sync weconomy label-tasks $run --limit 200 --output reports/labels-to-review.json
# After completing labels per docs/ANNOTATION.md:
uv run --no-sync weconomy evaluate $run --labels reports/labels-to-review.json --output reports/evaluation.json
```

Evaluation requires complete labels. Precision/recall/F1 are only meaningful on an independent, properly split label set; the count of labeled sentences alone does not prove precision thresholds.

## Filtering Exports to Domain Nodes

`filter-domain` reads a full JSONL export: `GOV` is accepted by entity type; `ORG` with curated aliases or subtype cues is accepted immediately, while generic `ORG` names require capitalization, exclusion from common/place aliases, and presence in at least two distinct articles; `PERSON` requires subtype cues. Version v14 normalizes claim IDs by document/sentence and deduplicates claims before domain filtering. This remains heuristic and does not independently verify relation predicates. The command writes to a new directory without altering the source export; inspect `domain_types` and `domain_evidence` before importing into the graph.

```powershell
$source = 'data/exports/international-business-gliner-v2-full-20261107T042155-6b3c94'
$domain = 'data/exports/international-business-gliner-v2-domain-v8-recheck'
uv run --no-sync weconomy filter-domain $source --output $domain
```

## Local Neo4j

Requires Docker. If `.env` does not exist, copy `.env.example` to `.env`, set a password, and keep it out of Git. Start local Neo4j, override URI/database to local (in case `.env` points to Aura), and import an export:

```powershell
if (-not (Test-Path .env)) { Copy-Item .env.example .env }
$dataset = 'data/datasets/international-business-gliner-v1'
$export = "data/exports/international-business-gliner-$(Get-Date -Format yyyyMMdd-HHmmss)"
uv run --no-sync weconomy export-dataset $dataset --output $export
docker compose up -d
$env:NEO4J_PASSWORD = ((Get-Content .env | Where-Object { $_ -like 'NEO4J_PASSWORD=*' }) -split '=', 2)[1].Trim().Trim('"').Trim("'")
$env:NEO4J_URI = 'bolt://localhost:7687'
$env:NEO4J_USERNAME = 'neo4j'
$env:NEO4J_DATABASE = 'neo4j'
uv run --no-sync weconomy import-neo4j $export
```

Neo4j Browser binds to localhost at `http://localhost:7474`; Bolt runs on `7687`. Docker volumes persist data. `docker compose down` stops services; adding `-v` removes graph volumes.

Neo4j receives only `Entity` nodes and relationship edges. Each normalized triple has one edge per collection; symmetric predicates order endpoints canonically. Edges store `relation_id`, `collection_id`, event/document ID lists, triggers, rule IDs, status, and `event_details_json` (without full evidence sentences or article bodies). Imports do not delete existing data.

To import the same export into AuraDB, load settings from `.env` into PowerShell and run the importer (without printing secrets):

```powershell
$neo4jSettings = @{}
Get-Content .env | ForEach-Object {
  if ($_ -match '^\s*([^#=]+)=(.*)$') {
    $neo4jSettings[$Matches[1].Trim()] = $Matches[2].Trim().Trim('"').Trim("'")
  }
}
$env:NEO4J_URI = $neo4jSettings['NEO4J_URI']
$env:NEO4J_USERNAME = $neo4jSettings['NEO4J_USERNAME']
$env:NEO4J_PASSWORD = $neo4jSettings['NEO4J_PASSWORD']
$env:NEO4J_DATABASE = $neo4jSettings['NEO4J_DATABASE']
uv run --no-sync weconomy import-neo4j $export
Remove-Item Env:NEO4J_URI,Env:NEO4J_USERNAME,Env:NEO4J_PASSWORD,Env:NEO4J_DATABASE
```

`NEO4J_DATABASE` defaults to `neo4j`; `NEO4J_USERNAME` accepts the legacy `NEO4J_USER` alias. Imports are idempotent by `entity_id` and `event_id`; `collection_ids` on entities/edges track imported exports without deleting older graphs.

Query edges and locate source documents in Hugging Face:

```cypher
MATCH (a:Entity)-[r]->(b:Entity)
RETURN a.name, type(r), b.name, r.relation_id, r.event_count, r.claim_count,
       r.triggers, r.rule_ids, r.review_status, r.event_ids, r.document_ids
LIMIT 25;
```

Edges in Neo4j represent machine-extracted candidates; `reported` does not mean fact-checked. Use `r.document_ids` to locate source records in Hugging Face. See [SCHEMA.md](SCHEMA.md) for details.

## Offline Docker

The core image bundles the gazetteer backend without GLiNER/model weights. To run offline fixtures while mounting `data/` to persist runs on the host:

```powershell
docker build -t weconomy:corpus-v3 .
$dataPath = (Resolve-Path .\data).Path
docker run --rm --network none --mount "type=bind,source=$dataPath,target=/app/data" `
  weconomy run --manifest samples/excerpts/manifest.json --allow-excerpts
```

`--network none` is suitable for local fixtures. For internet sources, run the CLI outside the container and follow active source policies. Private Hugging Face commands are documented in [HUGGINGFACE.md](HUGGINGFACE.md).
