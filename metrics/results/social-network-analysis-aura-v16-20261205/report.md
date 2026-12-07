# Social network analysis — Neo4j AuraDB

Generated: 2026-12-05  
Source: live, read-only AuraDB graph snapshot.

## AuraDB versus public v16

- AuraDB has 2,606 Entity nodes and 5,001 relationships. The public graph projection has 2,606 entities; the source normalized export had 2,606 entity rows.
- Aura node IDs equal the public projection and its 2,606 relation endpoint IDs. The projection omits 0 source-export isolates to match AuraDB.
- Relation triples match: **True** (5,001 unique triples); full entity property mismatches: 0.
- Full Aura graph property fingerprint matches the public manifest: **True**.

## Network analysis on AuraDB

- Graph: 2,606 nodes, 4,837 unique undirected pairs, 435 components, 0 isolates.
- Largest component: 1,317 nodes (50.5%); connected-pair coverage: 25.6%.
- Mean shortest path across all reachable node pairs in the full graph: **4.943**; the average over all node pairs is undefined because the graph is disconnected.
- Average shortest path in largest component: **4.954**; clustering: 0.306; transitivity: 0.327.
- Degree-preserving null baseline: mean Cᵣ=0.024 (range 0.022–0.026); mean Lᵣ=3.817 (range 3.805–3.830); 5 connected randomizations with the exact same degree sequence, 34,770 swap attempts each, seeds 20261125–20261129.
- Small-world ratios: C/Cᵣ=12.68, L/Lᵣ=1.298; sigma=9.771. Successful swaps per randomization: 26566, 26373, 26365, 26342, 26348.
- Louvain: 31 communities; modularity Q = 0.710.
- Maximum k-core: k=16, 17 nodes.

- Louvain across all 2,606 nodes: 463 communities with modularity Q = 0.810.

## PageRank top 30

| Rank | Entity | Type | PageRank |
|---:|---|---|---:|
| 1 | Generalist | ORG | 0.00521642 |
| 2 | Lightspeed Venture Partners | ORG | 0.00425364 |
| 3 | Anthropic | ORG | 0.00372848 |
| 4 | Nvidia | ORG | 0.00326062 |
| 5 | ElevenLabs | ORG | 0.00315012 |
| 6 | Andreessen Horowitz | ORG | 0.0031312 |
| 7 | MIT | ORG | 0.00305579 |
| 8 | Xcimer | ORG | 0.00303432 |
| 9 | Pronto | ORG | 0.00300019 |
| 10 | OpenAI | ORG | 0.0029961 |
| 11 | Legora | ORG | 0.0029239 |
| 12 | RTX | ORG | 0.00289634 |
| 13 | Sumitomo Mitsui Banking Corporation | ORG | 0.00289186 |
| 14 | D-ID | ORG | 0.00283701 |
| 15 | Harvey | ORG | 0.00278724 |
| 16 | Mariana Minerals | ORG | 0.00274182 |
| 17 | General Catalyst | ORG | 0.00272188 |
| 18 | Xflow | ORG | 0.00271644 |
| 19 | CFS | ORG | 0.00268298 |
| 20 | Apptronik | ORG | 0.0023694 |
| 21 | Aeternum Consulting | ORG | 0.00232934 |
| 22 | Accel | ORG | 0.00223815 |
| 23 | SpaceX | ORG | 0.00220979 |
| 24 | Oura | ORG | 0.0021826 |
| 25 | Counsel Health | ORG | 0.00217915 |
| 26 | Rivian | ORG | 0.00217786 |
| 27 | Volkswagen Group | ORG | 0.00211691 |
| 28 | Perplexity | ORG | 0.00208885 |
| 29 | India Deep Tech Alliance | ORG | 0.00204729 |
| 30 | Anduril | ORG | 0.00201041 |

## Maximum core — top 20 by PageRank

| Entity | Type | k | PageRank |
|---|---|---:|---:|
| Sumitomo Mitsui Banking Corporation | ORG | 16 | 0.00289186 |
| Commerzbank | ORG | 16 | 0.00119487 |
| Mashreq Bank | ORG | 16 | 0.00119487 |
| Standard Chartered | ORG | 16 | 0.00119487 |
| Australia and New Zealand Banking Group | ORG | 16 | 0.00119487 |
| CTBC Bank | ORG | 16 | 0.00119487 |
| Cathay United Bank | ORG | 16 | 0.00119487 |
| HSBC | ORG | 16 | 0.00106546 |
| Maybank Securities | ORG | 16 | 0.00106231 |
| Taipei Fubon Commercial Bank | ORG | 16 | 0.00106231 |
| The Bank of East Asia | ORG | 16 | 0.00106231 |
| Doha Bank | ORG | 16 | 0.00106231 |
| National Bank of Kuwait | ORG | 16 | 0.00106231 |
| Oversea-Chinese Banking Corporation Limited | ORG | 16 | 0.00106231 |
| Arab Bank for Investment and Foreign Trade | ORG | 16 | 0.00106231 |
| First Abu Dhabi Bank | ORG | 16 | 0.00106231 |
| Landesbank Baden-Württemberg | ORG | 16 | 0.00106231 |

## Largest 10 communities

| Community | Nodes | PageRank leaders (up to 5) |
|---:|---:|---|
| 1 | 131 | Anthropic, Legora, General Catalyst, Accel, Perplexity |
| 2 | 94 | Nvidia, ElevenLabs, D-ID, T. Rowe Price, BlackRock |
| 3 | 94 | Index Ventures, Altara, Insight Partners, Inertia Enterprises, celld |
| 4 | 86 | Glow, Microsoft, Thrive Capital, Lux Capital, DoorDash |
| 5 | 80 | Andreessen Horowitz, Oura, Counsel Health, Altimeter Capital, DST Global |
| 6 | 79 | OpenAI, Founders Fund, Harbinger, Tiger Global, FedEx |
| 7 | 73 | SpaceX, xAI, Amazon, Astrix Security, Cursor |
| 8 | 72 | MIT, Xcimer, RTX, CFS, Google |
| 9 | 72 | Lightspeed Venture Partners, Mistral AI, Bpifrance, B Capital, Basis |
| 10 | 71 | Khosla Ventures, Kleiner Perkins, Felicis, First Round Capital, Gates Frontier |

## Interpretation

- The degree-preserving sigma (9.771) supports the small-world criterion on the largest component; five connected null graphs were used, so their ranges should be reported and the comparison is not a significance test.
- AuraDB is the analysis source. Its complete graph fingerprint matches the public v16 release.
- PageRank, communities, and core are structural measures, not a validation of relation precision.

## Snapshot verification

The JSON includes a SHA-256 fingerprint of all Aura Entity and relationship properties for snapshot tracking.
