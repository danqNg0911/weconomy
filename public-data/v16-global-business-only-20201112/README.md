# Weconomy v16 public graph

This release contains 2,606 entities, 5,001 direct relationships, 5,314 claims and 867 source article records. It was exported from the local v16 dataset. The v15 directory is the earlier AuraDB snapshot.

The 72 supplemental relationships use 47 previously collected articles. Each article was traced to its checksummed Bronze raw payload and matching Silver article text. The supplemental claims retain `unreviewed` status for independent review.

The public files contain graph properties, claim IDs and source URLs. The private Hugging Face bucket holds the normalized evidence and raw provenance under `normalized/international-business-v16-vietnam-parent-filter-supplemented`.

To import this release into a fresh local Neo4j database:

```powershell
uv run --no-sync weconomy import-neo4j public-data/v16-global-business-only-20201112
```
