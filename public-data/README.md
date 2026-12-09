# Use the prepared v17 data

Use the existing v17 files to import the graph, run analysis, and show chatbot citations. The graph has
2,603 entities and 5,000 relationships. Its matching evidence contains 5,314 claims and 867 articles.

| Data | Location |
| --- | --- |
| Graph import and analysis | [v17 public graph](v17-global-business-only-20201112/manifest.json) |
| Chatbot quotes and article context | Hugging Face bucket under `normalized/international-business-v17-document-acronyms/` |
| Bronze, Silver, Gold and raw HTML | Hugging Face bucket under `datasets/<dataset>/batches/<batch>/<run>/` and `raw/` |
| Full offline mirror | `public-data/weconomy-full-data-v17.zip`. It preserves the Hugging Face bucket's original directory structure, including older collections and exports. |

[Browse the Hugging Face bucket](https://huggingface.co/buckets/weconomy235/weconomy).
The ZIP includes `bucket-manifest.json`, which records each mirrored file's path and SHA-256.
The ZIP is tracked through Git LFS. After cloning, run `git lfs pull` if Git checked out a
pointer file in place of the ZIP.

## 1. Import the graph into Neo4j

Run the commands from the repository root after installing project dependencies and configuring
the target Neo4j connection. For local Compose, configure the password and start the service with
`docker compose up -d neo4j`.

```powershell
uv run --no-sync weconomy import-neo4j public-data/v17-global-business-only-20201112
uv run --no-sync python metrics/analyze_social_network.py
```

In Neo4j Browser, open `http://localhost:7474` and check the counts in a fresh database.

```cypher
MATCH (n:Entity) RETURN count(n) AS nodes;
MATCH (:Entity)-[r]->(:Entity) RETURN count(r) AS relationships;
MATCH path = (:Entity)-[]->(:Entity) RETURN path LIMIT 50;
```

## 2. Build the chatbot evidence index

Install the Hugging Face CLI extra with `uv sync --locked --extra hub`, then download the v17
evidence from the bucket.

```powershell
$evidence = Join-Path (Get-Location) 'apps/chatbot/be/.data/v17-evidence'
$remote = 'hf://buckets/weconomy235/weconomy/normalized/international-business-v17-document-acronyms'
uv run --no-sync hf sync $remote $evidence
```

If you have the local ZIP, you can use its evidence offline. Extract it from the repository root and
set `$evidence` to the extracted normalized directory.

```powershell
$bundle = (Resolve-Path './public-data/weconomy-full-data-v17.zip').Path
$submission = Join-Path (Get-Location) 'outputs/hugging-face-data'
Expand-Archive -LiteralPath $bundle -DestinationPath $submission
$evidence = Join-Path $submission 'normalized/international-business-v17-document-acronyms'
```

Build the index from the selected evidence directory.

```powershell
Push-Location apps/chatbot/be
try {
    uv run --project ../../.. --no-sync python -m app.evidence --source $evidence
} finally {
    Pop-Location
}
```

The index is saved to `apps/chatbot/be/.data/evidence.sqlite3`. Follow the
[chatbot setup guide](../apps/chatbot/README.md) to start the application.

## 3. Inspect or replay the source runs

The source bundle includes articles later excluded from the graph. Each run includes its archived
Bronze, Silver and Gold tables and configuration snapshots. Use the manifest to locate and verify
files. See the [pipeline guide](../docs/pipeline.md) for replaying an existing Bronze run.
