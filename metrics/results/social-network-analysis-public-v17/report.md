# Social network analysis

Generated: 2026-12-07  
Data source — Local public-data export v17-global-business-only-20201112.

## Network analysis

- Graph: 2,603 nodes, 4,835 unique undirected pairs, 435 components, 0 isolates.
- Largest component: 1,315 nodes (50.5%); connected-pair coverage: 25.6%.
- Mean shortest path across all reachable node pairs in the full graph: **4.938**; the average over all node pairs is undefined because the graph is disconnected.
- Average shortest path in largest component: **4.949**; clustering: 0.306; transitivity: 0.327.
- Degree-preserving null baseline: mean Cᵣ=0.027 (range 0.024–0.029); mean Lᵣ=3.815 (range 3.801–3.842); 5 connected randomizations with the exact same degree sequence, 34,760 swap attempts each, seeds 20261125–20261129.
- Small-world ratios: C/Cᵣ=11.41, L/Lᵣ=1.297; sigma=8.791. Successful swaps per randomization: 26421, 26338, 26352, 26515, 26457.
- Louvain: 29 communities; modularity Q = 0.712.
- Maximum k-core: k=16, 17 nodes.

## PageRank top 30

| Rank | Entity | Type | PageRank |
|---:|---|---|---:|
| 1 | Generalist | ORG | 0.00522557 |
| 2 | Lightspeed Venture Partners | ORG | 0.00426117 |
| 3 | Anthropic | ORG | 0.0037323 |
| 4 | Commonwealth Fusion Systems | ORG | 0.00350251 |
| 5 | Nvidia | ORG | 0.00326717 |
| 6 | ElevenLabs | ORG | 0.0031562 |
| 7 | Andreessen Horowitz | ORG | 0.00313699 |
| 8 | Xcimer | ORG | 0.00303962 |
| 9 | Pronto | ORG | 0.00300544 |
| 10 | OpenAI | ORG | 0.00300146 |
| 11 | Legora | ORG | 0.00292897 |
| 12 | RTX | ORG | 0.00290139 |
| 13 | Sumitomo Mitsui Banking Corporation | ORG | 0.00289692 |
| 14 | D-ID | ORG | 0.00284243 |
| 15 | Harvey | ORG | 0.00279208 |
| 16 | Mariana Minerals | ORG | 0.0027466 |
| 17 | General Catalyst | ORG | 0.00272697 |
| 18 | Xflow | ORG | 0.00272127 |
| 19 | Apptronik | ORG | 0.00237354 |
| 20 | Aeternum Consulting | ORG | 0.00233341 |
| 21 | Accel | ORG | 0.00224183 |
| 22 | Oura | ORG | 0.00218641 |
| 23 | Counsel Health | ORG | 0.00218296 |
| 24 | Rivian | ORG | 0.00218166 |
| 25 | SpaceX | ORG | 0.00213311 |
| 26 | Volkswagen Group | ORG | 0.0021206 |
| 27 | Perplexity | ORG | 0.00209249 |
| 28 | India Deep Tech Alliance | ORG | 0.00205094 |
| 29 | Anduril | ORG | 0.00201394 |
| 30 | Airtel | ORG | 0.00195776 |

## Maximum core — top 20 by PageRank

| Entity | Type | k | PageRank |
|---|---|---:|---:|
| Sumitomo Mitsui Banking Corporation | ORG | 16 | 0.00289692 |
| Commerzbank | ORG | 16 | 0.00119696 |
| Mashreq Bank | ORG | 16 | 0.00119696 |
| Standard Chartered | ORG | 16 | 0.00119696 |
| Australia and New Zealand Banking Group | ORG | 16 | 0.00119696 |
| CTBC Bank | ORG | 16 | 0.00119696 |
| Cathay United Bank | ORG | 16 | 0.00119696 |
| HSBC | ORG | 16 | 0.00106732 |
| Maybank Securities | ORG | 16 | 0.00106417 |
| Taipei Fubon Commercial Bank | ORG | 16 | 0.00106417 |
| The Bank of East Asia | ORG | 16 | 0.00106417 |
| Doha Bank | ORG | 16 | 0.00106417 |
| National Bank of Kuwait | ORG | 16 | 0.00106417 |
| Oversea-Chinese Banking Corporation Limited | ORG | 16 | 0.00106417 |
| Arab Bank for Investment and Foreign Trade | ORG | 16 | 0.00106417 |
| First Abu Dhabi Bank | ORG | 16 | 0.00106417 |
| Landesbank Baden-Württemberg | ORG | 16 | 0.00106417 |

## Largest 10 communities

| Community | Nodes | PageRank leaders (up to 5) |
|---:|---:|---|
| 1 | 130 | Anthropic, Legora, Accel, Perplexity, Airtel |
| 2 | 116 | Andreessen Horowitz, Harvey, General Catalyst, Anduril, ASIO |
| 3 | 86 | Glow, DoorDash, Index Ventures, Kleiner Perkins, Slow Ventures |
| 4 | 71 | Altara, Insight Partners, celld, Shine Capital, Deno |
| 5 | 70 | Nvidia, ElevenLabs, D-ID, Salesforce Ventures, T. Rowe Price |
| 6 | 68 | SpaceX, xAI, Apple, Astrix Security, Cursor |
| 7 | 67 | Lightspeed Venture Partners, Mistral AI, Bpifrance, B Capital, Basis |
| 8 | 65 | Commonwealth Fusion Systems, Xcimer, RTX, MIT, Dominion Energy |
| 9 | 62 | Microsoft, Thrive Capital, Helion, Peak XV Partners, First Round Capital |
| 10 | 57 | OpenAI, D1 Capital Partners, Harbinger, Tiger Global, FedEx |

## Interpretation

- The degree-preserving sigma (8.791) supports the small-world criterion on the largest component; five connected null graphs were used, so their ranges should be reported and the comparison is not a significance test.
- PageRank, communities, and core are structural measures, not a validation of relation precision.

## Reproduction

```powershell
uv run --no-sync python metrics/analyze_social_network.py --data "D:\Project\weconomy\public-data\v17-global-business-only-20201112" --out "D:\Project\weconomy\metrics\results\social-network-analysis-public-v17"
```

The JSON includes a SHA-256 fingerprint of all entity and relationship properties for snapshot tracking.
