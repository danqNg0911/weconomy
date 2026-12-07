# Weconomy — Reporting Query Suite (AuraDB + Hugging Face)

This suite is designed for Weconomy project reporting and **does not represent verified statistics by itself**. Numbers are only valid after running against the final target dataset/run. All statistical Cypher queries are read-only and never create, modify, or delete nodes or relationships.

## What Is Each File For?

| File | Purpose |
|---|---|
| `auradb_queries.cypher` | ~60 Cypher queries (`Q01`-`Q60`), grouped into core/extended/heavy |
| `collect_auradb.py` | Runs read-only AuraDB queries and writes JSON/Markdown outputs |
| `analyze_networkx.py` | Computes PageRank, degree, density, connected components, communities, clustering, and approximate betweenness |
| `inspect_hf_parquet.py` | Downloads from a Hugging Face repo or reads a local directory; inspects Parquet/ZIP and prints stats |
| `hf_parquet_queries.sql` | Reference DuckDB SQL queries for per-table Parquet analysis |
| `sample_quality.py` | Stratified claim sampling by predicate and precision calculation from human labels |

## A. Setup on Windows PowerShell

Run in a dedicated Python environment from `tools/weconomy-reports`:

```powershell
python -m pip install neo4j networkx scipy huggingface_hub pyarrow duckdb
```

Create or update `.env` at the repository root. The example below uses placeholder credentials; replace them with your own:

```dotenv
NEO4J_URI="neo4j+s://example-instance.databases.neo4j.io"
NEO4J_USER="neo4j"
NEO4J_PASSWORD="example-password-change-me"
```

`collect_auradb.py` and `analyze_networkx.py` automatically search upward from the script directory for the nearest `.env`. Terminal environment variables take precedence over `.env`. `NEO4J_USERNAME` is accepted as an alias for `NEO4J_USER`.

Never commit or share real passwords in reports, GitHub, logs, or chat prompts. You can also install dependencies via `uv` if the project uses `uv`.

## B. Collecting AuraDB Statistics

Run **core** first and inspect outputs in `reports`:

```powershell
python collect_auradb.py --level core --output reports
```

After checking `Q05` and `Q06` to confirm actual property names, run extended:

```powershell
python collect_auradb.py --level extended --output extended-reports
```

Run a specific subset of queries:

```powershell
python collect_auradb.py --only Q14 Q15 Q27 Q30 Q32 Q37 --output selected-reports
```

Outputs:

- `reports/auradb_results.json`
- `reports/auradb_results.md`
- `reports/auradb_errors.json`

Running `extended` writes three files with the same names into `extended-reports/`. `--only` writes into `selected-reports/` (created on demand). Each run overwrites files in `--output`, so use separate output directories to preserve prior runs.

Queries that fail due to permissions or schema mismatches are skipped with the reason logged. `Q59` is for manual visualization in Neo4j Browser; `Q60` is an annotated shortest-path template. If Aura has resource limits, avoid running multiple heavy queries concurrently.

## C. NetworkX Metrics (No Aura GDS Required)

```powershell
python analyze_networkx.py --output pagerank-reports
python analyze_networkx.py --advanced --output pagerank-reports
```

`--advanced` adds average clustering coefficient, triangles, greedy-modularity communities, shortest paths in the largest connected component, and approximate betweenness. The graph is projected to simple directed and simple undirected graphs for analysis; edge counts in those projections can be lower than Aura's raw relationship count.

Outputs: `pagerank-reports/networkx_metrics.json` and `pagerank-reports/networkx_metrics.md`. Choose one of the two commands; running `--advanced` into the same directory overwrites the basic metrics and adds advanced ones.

Current output directories (relative to `tools/weconomy-reports/`):

| Directory | Contents |
|---|---|
| `reports/` | AuraDB core results: `auradb_results.json`, `auradb_results.md`, `auradb_errors.json` |
| `extended-reports/` | AuraDB extended results: same three files as core |
| `pagerank-reports/` | NetworkX analysis: `networkx_metrics.json`, `networkx_metrics.md` |

## D. Parquet Statistics from Hugging Face

If the repository is private, authenticate first:

```powershell
hf auth login
```

If the repo contains Parquet files and/or ZIP run bundles:

```powershell
python inspect_hf_parquet.py --repo "OWNER/REPO" --download-to hf_snapshot --output reports
```

If the run is already downloaded locally:

```powershell
python inspect_hf_parquet.py --local "F:\\Path\\To\\Weconomy\\FinalRun" --output reports
```

If multiple old runs exist, select only the final run directory via `--subdir` or `--local`. When reading a full HF repo, **do not sum article counts across overlapping runs**. The script reads Parquet metadata, row counts, column lists, field presence distributions, sources, languages, predicates, and short samples, skipping missing columns gracefully.

Outputs: `reports/hf_parquet_summary.json` and `.md`.

For ad-hoc DuckDB queries, use `hf_parquet_queries.sql`, update the file paths, and verify columns with `DESCRIBE`/`SELECT * LIMIT 3` before running column-level aggregations.

## E. Relation Precision Sampling

Given a final run directory containing `relations.parquet`:

```powershell
python sample_quality.py --local "F:\\Path\\To\\FinalRun" --per-predicate 15 --out reports/annotation_sample.csv
```

Open `annotation_sample.csv` and fill `is_correct` with `1` (subject, predicate, object, and evidence all accurate) or `0` (incorrect) for each reviewed row. Then evaluate:

```powershell
python sample_quality.py --evaluate reports/annotation_sample.csv
```

The script reports precision and a 95% Wilson confidence interval for each predicate. The `Reviewed sample (all predicates)` row reports the fraction correct among the labeled rows. Estimating precision for the full run requires weighting each predicate by its share of the claim population. Computing **recall/F1** requires a separate gold-standard set that includes relations missed by the model.

## F. What to Include for Reporting

Prioritize these files:

1. `reports/auradb_results.json`
2. `pagerank-reports/networkx_metrics.json`
3. `reports/hf_parquet_summary.json`
4. `reports/auradb_errors.json` (if any errors occurred, to align schema queries)

If extended queries were run, also include `extended-reports/auradb_results.json` and `extended-reports/auradb_errors.json`. `reports/hf_parquet_summary.json` is produced only after step D.

If manual annotation was completed, include the precision report from `sample_quality.py` (without credentials). Also include the **GitHub URL**, contributor list with actual tasks, and confirmation of which run/dataset produced the final numbers.

## G. Interpretation Guidelines

- Neo4j `COUNT(*)` over relationships counts **actual edges**, not predicates or Parquet claims.
- `relations.parquet` stores **evidenced claims**; JSONL exports may split `claims.jsonl` and `relations.jsonl`, which should not be treated as the same aggregation level.
- Configuration targets (2,000 nodes, 5,000 relations, 11 relation types) are **not measured results**; compare against actual counts. Having 19 typed predicates in the schema does not imply all 19 appear in the data.
- Claiming >90% precision requires independent labeling and reporting the sampling method, sample size, correct/incorrect counts, and formula.
- The collected corpus is Vietnamese/English news; **do not claim Wikipedia crawling** unless a module and collection evidence exist.
- NetworkX metrics on a simple undirected graph are a **projection**; do not attribute them directly to the directed multigraph in Neo4j.
