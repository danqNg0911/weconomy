# Usage and Development Documentation

Recommended reading order for newcomers:

1. [Current Status and Handover](STATUS.md): what has been run, evidence, limitations, and remaining work.
2. [Collection Pipeline](pipeline.md): setup, crawling, resuming datasets, and reading prior run results.
3. [Dataset Collection](collection.md): incremental catalog, resume, candidate budgets, and JSONL exports.
4. [Full Text](FULLTEXT.md): `body_checked`, article isolation, and HTML scope limits.
5. [Schema](SCHEMA.md): bronze/silver/gold layers, IDs, provenance, events, and graph structure.
6. [Annotation](ANNOTATION.md): labeling conventions, evaluation, and interpreting P/R/F1.
7. [Architecture](ARCHITECTURE.md): data flow, module boundaries, and extension points.
8. [Roadmap](ROADMAP.md): acceptance checklist and phased deliverables.
9. [Hugging Face](HUGGINGFACE.md): authentication, private organization sharing, and commit-tracked corpus upload/download.
10. [Additional CLI Commands](commands.md): immutable runs, offline fixtures, replay, annotation, Neo4j, and Docker.

[gds.cypher](gds.cypher) is an unverified template, not evidence of an executed GDS run.
Pilot report metrics are historical per-run snapshots; read `STATUS.md` and the corresponding corpus manifest before using new numbers. Local corpora in `data/` are not included when cloning Git.
