# Weconomy

Weconomy is a chatbot for exploring international business relationships extracted from Vietnamese and English news. When you ask about an investment, an acquisition, or a company executive, the chatbot locates relevant entities in Neo4j and traverses connecting edges to answer. Click any citation badge in the reply to read the excerpt, open the source article, and inspect the relationship supported by that evidence.

![Weconomy chatbot interface showing a question about C2i's Series A round and its investor graph](docs/assets/weconomy-chatbot.png)

_Example conversation built from three investment relationships in the graph export and cross-checked against [TechCrunch's article on C2i](https://techcrunch.com/2026/02/15/as-ai-data-centers-hit-power-limits-peak-xv-backs-indian-startup-c2i-to-fix-the-bottleneck/). Screenshot from a local run._

All data parquet: [weconomy235/weconomy](https://huggingface.co/buckets/weconomy235/weconomy)

## Running the Chatbot

Follow the [chatbot setup guide](apps/chatbot/README.md#1-setup-and-running) to start FastAPI and Next.js, then open [localhost:3000](http://localhost:3000). `mock` mode lets you preview the UI and store conversations on SQLite. To query real data, configure an LLM provider, connect Neo4j, and build the evidence index from the dataset matching your graph.

Try asking **"Which funds invested in C2i's Series A round?"**. Open the citations to compare lead and participating investors. You can switch the UI language between English and Vietnamese in Settings.

## Data Setup

Follow the [public-data guide](public-data/README.md) to import data into Neo4j, build the chatbot evidence index, and run analysis using the prepared data.

## Documentation by Function

| What do you want to do?                                                     | Guide                                                      |
| --------------------------------------------------------------------------- | ---------------------------------------------------------- |
| Run the chatbot, configure models, inspect the graph and citations          | [Chatbot README](apps/chatbot/README.md)                   |
| Crawl news with Katana, extract relations, resume datasets, or export JSONL | [Pipeline Guide](docs/pipeline.md)                         |
| Import the graph into Neo4j or run the pipeline with Docker                 | [CLI & Docker Commands](docs/commands.md)                  |
| Compute graph metrics with Cypher/NetworkX or sample relations for review   | [Reporting Tools README](tools/weconomy-reports/README.md) |
| Look up schemas, annotation conventions, and data pipeline architecture     | [Documentation Index](docs/README.md)                      |

Each edge represents a relationship extracted from news articles. The `unreviewed` status indicates the relationship is awaiting human review. For multi-hop answers, check the supporting evidence on every edge along the path.
