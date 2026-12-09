"""Analyze a public graph export, optionally comparing it with live AuraDB."""

from __future__ import annotations

import argparse
import hashlib
import json
import os
import ssl
from collections import Counter
from datetime import date
from pathlib import Path
from statistics import mean, stdev
from urllib.parse import urlparse

import networkx as nx
from neo4j import GraphDatabase, READ_ACCESS


ROOT = Path(__file__).resolve().parents[1]
DATA = ROOT / "public-data" / "v17-global-business-only-20201112"
OUT = ROOT / "metrics" / "results" / "social-network-analysis-public-v17"
SYMMETRIC = {"CO_INVESTED_WITH", "CO_FINANCED_WITH", "COMPETES_WITH", "MERGED_WITH", "PARTNERED_WITH"}
NULL_REPLICATES = 5
SWAP_ATTEMPTS_PER_EDGE = 10
SWAP_SEED = 20261125


def load_root_env() -> dict[str, str]:
    values = {}
    for line in (ROOT / ".env").read_text(encoding="utf-8-sig").splitlines():
        line = line.strip()
        if line and not line.startswith("#") and "=" in line:
            key, value = line.removeprefix("export ").split("=", 1)
            values[key.strip()] = value.strip().strip("\"'").strip()
    return values


def read_jsonl(path: Path):
    with path.open(encoding="utf-8") as stream:
        for line in stream:
            if line.strip():
                yield json.loads(line)


def canonical_triple(source: str, predicate: str, target: str) -> tuple[str, str, str]:
    if predicate in SYMMETRIC and target < source:
        source, target = target, source
    return source, predicate, target


def read_aura_graph():
    config = load_root_env()
    uri = config.get("NEO4J_URI", "")
    password = config.get("NEO4J_PASSWORD", "")
    if not uri or not password:
        raise RuntimeError("Root .env must define NEO4J_URI and NEO4J_PASSWORD")
    username = config.get("NEO4J_USERNAME") or config.get("NEO4J_USER") or "neo4j"
    database = config.get("NEO4J_DATABASE") or "neo4j"

    parsed = urlparse(uri)
    ca_path = os.getenv("NEO4J_CA_CERT")
    if ca_path:
        context = ssl.create_default_context()
        context.load_verify_locations(cafile=ca_path)
        driver_uri = f"neo4j://{parsed.hostname}:{parsed.port or 7687}"
        driver_options = {"ssl_context": context}
    else:
        driver_uri = uri
        driver_options = {}

    with GraphDatabase.driver(driver_uri, auth=(username, password), **driver_options) as driver:
        driver.verify_connectivity()
        with driver.session(database=database, default_access_mode=READ_ACCESS) as session:
            entity_rows = list(session.run(
                "MATCH (n:Entity) RETURN properties(n) AS properties "
                "ORDER BY n.entity_id"
            ))
            edge_rows = list(session.run(
                "MATCH (a:Entity)-[r]->(b:Entity) "
                "RETURN a.entity_id AS subject_id, type(r) AS predicate, "
                "b.entity_id AS object_id, properties(r) AS properties "
                "ORDER BY subject_id, predicate, object_id, properties.relation_id"
            ))

    entities = [dict(row["properties"]) for row in entity_rows]
    relations = [
        {"subject_id": row["subject_id"], "predicate": row["predicate"],
         "object_id": row["object_id"], **dict(row["properties"])}
        for row in edge_rows if row["subject_id"] and row["object_id"]
    ]
    return database, entities, relations


def graph_fingerprint(entities, relations) -> str:
    rows = [
        *sorted(entities, key=lambda row: row["entity_id"]),
        *sorted(relations, key=lambda row: (row["subject_id"], row["predicate"], row["object_id"], row["relation_id"])),
    ]
    payload = "\n".join(json.dumps(row, ensure_ascii=False, sort_keys=True) for row in rows)
    return hashlib.sha256(payload.encode("utf-8")).hexdigest()


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data", type=Path, default=DATA, help="Public graph export directory")
    parser.add_argument("--out", type=Path, default=OUT, help="Analysis output directory")
    parser.add_argument("--aura", action="store_true", help="Analyze live AuraDB and compare against --data")
    parser.add_argument("--null-replicates", type=int, default=NULL_REPLICATES, help="Number of connected null graphs")
    args = parser.parse_args()
    if args.null_replicates < 2:
        parser.error("--null-replicates must be at least 2")
    if args.aura and args.out == OUT:
        args.out = OUT.with_name("social-network-analysis-aura-v17")
    export_entities = {row["entity_id"]: row for row in read_jsonl(args.data / "entities.jsonl")}
    export_relations = list(read_jsonl(args.data / "relations.jsonl"))
    export_manifest = json.loads((args.data / "manifest.json").read_text(encoding="utf-8"))
    release = export_manifest["release"]
    source_label = "Neo4j AuraDB read-only snapshot" if args.aura else f"Local public-data export {release}"
    if args.aura:
        database, entity_rows, relations = read_aura_graph()
    else:
        database, entity_rows, relations = None, list(export_entities.values()), export_relations
    entities = {
        row["entity_id"]: {"name": row.get("name") or row["entity_id"],
                           "entity_type": row.get("entity_type") or ""}
        for row in entity_rows if row.get("entity_id")
    }
    graph = nx.Graph()
    directed = nx.DiGraph()
    graph.add_nodes_from(sorted(entities))
    directed.add_nodes_from(sorted(entities))
    predicate_counts = Counter()
    aura_triples = set()
    for row in relations:
        source, target, predicate = row["subject_id"], row["object_id"], row["predicate"]
        if source not in entities or target not in entities:
            continue
        predicate_counts[predicate] += 1
        aura_triples.add(canonical_triple(source, predicate, target))
        if source != target:
            graph.add_edge(source, target)
            directed.add_edge(source, target)
            if predicate in SYMMETRIC:
                directed.add_edge(target, source)

    components = sorted(nx.connected_components(graph), key=len, reverse=True)
    lcc = graph.subgraph(components[0]).copy()
    clustering = nx.average_clustering(lcc)
    average_path = nx.average_shortest_path_length(lcc)
    component_paths = [
        (component_graph.number_of_nodes() * (component_graph.number_of_nodes() - 1),
         nx.average_shortest_path_length(component_graph))
        for component in components if len(component) > 1
        for component_graph in [graph.subgraph(component)]
    ]
    reachable_pairs = sum(pair_count for pair_count, _ in component_paths)
    average_path_reachable = (
        sum(pair_count * path_length for pair_count, path_length in component_paths) / reachable_pairs
        if reachable_pairs else 0
    )
    swap_attempts = SWAP_ATTEMPTS_PER_EDGE * lcc.number_of_edges()
    null_runs = []
    original_degrees = dict(lcc.degree())
    for index in range(args.null_replicates):
        seed = SWAP_SEED + index
        null = lcc.copy()
        swaps = nx.connected_double_edge_swap(null, nswap=swap_attempts, seed=seed)
        if dict(null.degree()) != original_degrees or not nx.is_connected(null):
            raise RuntimeError("Degree-preserving null graph invariant failed")
        null_runs.append({
            "seed": seed,
            "successful_swaps": swaps,
            "clustering": nx.average_clustering(null),
            "average_shortest_path": nx.average_shortest_path_length(null),
        })
        if len(null_runs) % 10 == 0:
            print(f"Measured {len(null_runs)}/{args.null_replicates} null graphs", flush=True)
    successful_swaps = [run["successful_swaps"] for run in null_runs]
    null_clustering_values = [run["clustering"] for run in null_runs]
    null_path_values = [run["average_shortest_path"] for run in null_runs]
    null_clustering = mean(null_clustering_values)
    null_path = mean(null_path_values)
    null_clustering_sd = stdev(null_clustering_values)
    null_path_sd = stdev(null_path_values)
    clustering_ratio = clustering / null_clustering if null_clustering else float("inf")
    path_ratio = average_path / null_path if null_path else float("inf")
    sigma = clustering_ratio / path_ratio if path_ratio else float("inf")

    pagerank = nx.pagerank(directed, alpha=0.85, weight=None)
    core = nx.core_number(graph)
    maximum_core = max(core.values(), default=0)
    maximum_core_nodes = [node for node, value in core.items() if value == maximum_core]
    communities = nx.community.louvain_communities(lcc, seed=20261124)
    modularity = nx.community.modularity(lcc, communities)

    def node_summary(node: str) -> dict:
        return {"entity_id": node, "name": entities[node]["name"], "type": entities[node]["entity_type"]}

    ranked = sorted(pagerank.items(), key=lambda row: row[1], reverse=True)
    community_rows = []
    for index, community in enumerate(sorted(communities, key=len, reverse=True), 1):
        leaders = sorted(community, key=lambda node: pagerank[node], reverse=True)[:10]
        community_rows.append({
            "rank": index,
            "size": len(community),
            "top_pagerank_nodes": [node_summary(node) | {"pagerank": pagerank[node]} for node in leaders],
        })

    source_counts = export_manifest.get("source_counts", {})
    export_ids = set(export_entities)
    export_triples = {
        canonical_triple(row["subject_id"], row["predicate"], row["object_id"])
        for row in export_relations
    }
    export_endpoints = {
        endpoint for row in export_relations for endpoint in (row["subject_id"], row["object_id"])
    }
    aura_ids = set(entities)
    aura_entities_by_id = {row["entity_id"]: row for row in entity_rows}
    metadata_mismatches = sum(
        export_entities[node] != aura_entities_by_id[node] for node in aura_ids & export_ids
    )
    data_fingerprint = graph_fingerprint(entity_rows, relations)
    public_fingerprint = graph_fingerprint(export_entities.values(), export_relations) if args.aura else data_fingerprint
    connected_pair_fraction = (
        sum(size * (size - 1) for size in map(len, components)) / (len(graph) * (len(graph) - 1))
        if len(graph) > 1 else 0
    )

    result = {
        "generated_on": date.today().isoformat(),
        "source": source_label,
        "release": release,
        "graph_sha256": data_fingerprint,
        "source_database": database,
        **({"aura_graph_sha256": data_fingerprint} if args.aura else {}),
        "method": {
            "undirected_projection": "one unweighted edge per unique entity pair; all entity nodes retained",
            "directed_pagerank": "one unweighted edge per ordered pair; schema-symmetric predicates mirrored",
            "pagerank_alpha": 0.85,
            "communities": "Louvain on largest connected component; seed=20261124",
            "core": "k-core on all entity nodes",
            "small_world": "sigma ratio against connected degree-preserving double-edge-swap null graphs",
            "small_world_null_replicates": args.null_replicates,
            "small_world_swap_attempts_per_graph": swap_attempts,
            "small_world_successful_swaps": successful_swaps,
            "small_world_null_seeds": [run["seed"] for run in null_runs],
            "small_world_nulls_preserve_degree_sequence": True,
            "small_world_nulls_are_connected": True,
        },
        **({"comparison_to_public": {
            "public_projection_entity_rows": len(export_ids), "aura_entity_nodes": len(aura_ids),
            "source_normalized_export_entity_rows": source_counts.get("entity_rows", len(export_ids)),
            "source_isolated_entities_omitted": source_counts.get("isolated_entities_omitted", 0),
            "aura_entity_ids_equal_public_projection_ids": aura_ids == export_ids,
            "aura_entity_ids_equal_relation_endpoint_ids": aura_ids == export_endpoints,
            "entity_property_mismatches": metadata_mismatches,
            "export_relation_rows": len(export_relations), "aura_relation_rows": len(relations),
            "full_graph_fingerprint_matches_public_data": data_fingerprint == public_fingerprint,
            "unique_relation_triples_equal": export_triples == aura_triples,
            "missing_aura_relation_triples": len(export_triples - aura_triples),
            "extra_aura_relation_triples": len(aura_triples - export_triples),
        }} if args.aura else {}),
        "graph": {
            "entity_nodes": len(graph), "raw_relationships": len(relations),
            "unique_undirected_edges": graph.number_of_edges(),
            "unique_directed_edges_after_symmetry": directed.number_of_edges(),
            "predicate_counts_top_15": predicate_counts.most_common(15),
            "component_count": len(components), "isolates": nx.number_of_isolates(graph),
            "largest_component_nodes": lcc.number_of_nodes(), "largest_component_edges": lcc.number_of_edges(),
            "largest_component_fraction": lcc.number_of_nodes() / graph.number_of_nodes(),
            "connected_pair_fraction": connected_pair_fraction,
            "average_shortest_path_all_reachable_pairs": average_path_reachable,
            "average_shortest_path_largest_component": average_path,
            "average_clustering_largest_component": clustering,
            "transitivity_largest_component": nx.transitivity(lcc),
            "small_world_null_average_clustering": null_clustering,
            "small_world_null_clustering_sd": null_clustering_sd,
            "small_world_null_clustering_range": [min(null_clustering_values), max(null_clustering_values)],
            "small_world_clustering_ratio": clustering_ratio,
            "small_world_null_average_shortest_path": null_path,
            "small_world_null_path_sd": null_path_sd,
            "small_world_null_path_range": [min(null_path_values), max(null_path_values)],
            "small_world_path_ratio": path_ratio,
            "small_world_sigma": sigma, "small_world_sigma_gt_1": sigma > 1,
        },
        "small_world_null_runs": null_runs,
        "pagerank_top_30": [node_summary(node) | {"pagerank": score} for node, score in ranked[:30]],
        "communities": {"count": len(communities), "modularity": modularity, "largest_10": community_rows[:10]},
        "core": {
            "maximum_k": maximum_core, "maximum_core_size": len(maximum_core_nodes),
            "maximum_core_nodes": [
                node_summary(node) | {"core_number": core[node], "pagerank": pagerank[node]}
                for node in sorted(maximum_core_nodes, key=lambda n: pagerank[n], reverse=True)[:100]
            ],
            "core_size_by_k": dict(sorted(Counter(core.values()).items())),
        },
        "caveats": [
            "A finite all-pairs average is undefined for this disconnected graph; the reported whole-network average covers reachable pairs only, and the standard small-world comparison uses the largest component.",
            "Small-world sigma is a structural comparison with connected degree-preserving null graphs. The reported ranges and standard deviations describe the null graphs sampled in this run.",
            f"{predicate_counts.most_common(1)[0][0]} is the largest predicate group ({predicate_counts.most_common(1)[0][1]}/{len(relations)} relationships).",
            "PageRank and community/core results describe graph structure; they do not validate extraction precision.",
        ],
    }

    args.out.mkdir(parents=True, exist_ok=True)
    (args.out / "analysis.json").write_text(json.dumps(result, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    core_top = result["core"]["maximum_core_nodes"][:20]
    report = [
        "# Social network analysis",
        "",
        f"Generated: {result['generated_on']}  ",
        f"Data source — {source_label}.",
        "",
        *([
            f"## AuraDB versus {release}", "",
            f"- AuraDB graph has {len(aura_ids):,} nodes and {len(relations):,} relationships.",
            f"- Reference graph has {len(export_ids):,} nodes and {len(export_relations):,} relationships.",
            f"- Node IDs match: {aura_ids == export_ids}. Relation triples match: {export_triples == aura_triples}. Entity property mismatches: {metadata_mismatches}.",
            f"- Full graph property fingerprints match: **{data_fingerprint == public_fingerprint}**.",
            "",
        ] if args.aura else []),
        "## Network analysis",
        "",
        f"- Graph: {len(graph):,} nodes, {graph.number_of_edges():,} unique undirected pairs, {len(components):,} components, {nx.number_of_isolates(graph):,} isolates.",
        f"- Largest component: {lcc.number_of_nodes():,} nodes ({lcc.number_of_nodes()/len(graph):.1%}); connected-pair coverage: {connected_pair_fraction:.1%}.",
        f"- Mean shortest path across all reachable node pairs in the full graph: **{average_path_reachable:.3f}**; the average over all node pairs is undefined because the graph is disconnected.",
        f"- Average shortest path in largest component: **{average_path:.3f}**; clustering: {clustering:.3f}; transitivity: {nx.transitivity(lcc):.3f}.",
        f"- Degree-preserving null baseline: {args.null_replicates} connected graphs, {swap_attempts:,} swap attempts each, seeds {SWAP_SEED}–{null_runs[-1]['seed']}.",
        f"- Null clustering average {null_clustering:.5f}, SD {null_clustering_sd:.5f}, range {min(null_clustering_values):.5f}–{max(null_clustering_values):.5f}.",
        f"- Null shortest-path average {null_path:.5f}, SD {null_path_sd:.5f}, range {min(null_path_values):.5f}–{max(null_path_values):.5f}.",
        f"- Small-world ratios C/Cᵣ={clustering_ratio:.2f} and L/Lᵣ={path_ratio:.3f} give sigma={sigma:.3f}. Successful swaps per graph ranged from {min(successful_swaps):,} to {max(successful_swaps):,}.",
        f"- Louvain: {len(communities):,} communities; modularity Q = {modularity:.3f}.",
        f"- Maximum k-core: k={maximum_core}, {len(maximum_core_nodes):,} nodes.",
        "",
        "## PageRank top 30",
        "",
        "| Rank | Entity | Type | PageRank |",
        "|---:|---|---|---:|",
    ]
    report += [
        f"| {rank} | {node_summary(node)['name']} | {node_summary(node)['type']} | {score:.6g} |"
        for rank, (node, score) in enumerate(ranked[:30], 1)
    ]
    report += ["", "## Maximum core — top 20 by PageRank", "", "| Entity | Type | k | PageRank |", "|---|---|---:|---:|"]
    report += [f"| {row['name']} | {row['type']} | {row['core_number']} | {row['pagerank']:.6g} |" for row in core_top]
    report += ["", "## Largest 10 communities", "", "| Community | Nodes | PageRank leaders (up to 5) |", "|---:|---:|---|"]
    report += [
        f"| {row['rank']} | {row['size']:,} | {', '.join(node['name'] for node in row['top_pagerank_nodes'][:5])} |"
        for row in community_rows[:10]
    ]
    report += [
        "", "## Interpretation", "",
        f"- The degree-preserving sigma ({sigma:.3f}) {'supports' if sigma > 1 else 'does not support'} the small-world criterion on the largest component under the chosen null model.",
        "- PageRank, communities, and core are structural measures, not a validation of relation precision.",
        "", "## Reproduction", "", "```powershell",
        f'uv run --no-sync python metrics/analyze_social_network.py --data "{args.data}" --out "{args.out}" --null-replicates {args.null_replicates}'
        + (" --aura" if args.aura else ""),
        "```", "",
        "The JSON includes a SHA-256 fingerprint of all entity and relationship properties for snapshot tracking.", "",
    ]
    (args.out / "report.md").write_text("\n".join(report), encoding="utf-8")
    print(f"Wrote {args.out / 'report.md'} and {args.out / 'analysis.json'}")
    print(
        f"Nodes={len(graph)}; relationships={len(relations)}; LCC={len(lcc)} ({len(lcc)/len(graph):.1%}); "
        f"path={average_path:.3f}; sigma={sigma:.3f}; communities={len(communities)}; "
        f"max_core=k{maximum_core} ({len(maximum_core_nodes)} nodes)"
    )


if __name__ == "__main__":
    main()
