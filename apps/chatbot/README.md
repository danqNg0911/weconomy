# Weconomy Chatbot

A web chat application for **international economics and investment**, using GraphRAG to query Neo4j/AuraDB and reason across multiple hops. The frontend is built on customized assistant-ui ChatGPT components; FastAPI handles safety/domain guards, LLM streaming, graph queries, and conversation persistence.

## 1. Setup and Running

### Current Providers and Models

The backend shares a single model across guard checks, planning, and answer synthesis. Select the model via `.env`. `LLM_PROVIDER=openai` uses OpenAI-compatible endpoints and can connect to OpenRouter or 9router.

Direct Cloudflare Workers AI is also supported via `LLM_PROVIDER=cloudflare` with `CLOUDFLARE_ACCOUNT_ID`, `CLOUDFLARE_API_TOKEN`, and `CLOUDFLARE_MODEL`. This mode automatically configures the `/ai/v1` base URL, model, token, and Chat Completions protocol from Cloudflare settings, overriding the OpenAI-compatible provider fields. Restart the backend after changing configuration.

### Prerequisites

- Python 3.11 or newer.
- Node.js 22 or newer and npm.
- Neo4j/AuraDB populated with `Entity` nodes (`name`, `entity_type`) and relationships between entities.
- An OpenAI-compatible LLM API (e.g. OpenRouter or 9router) or Cloudflare Workers AI.
- Supabase PostgreSQL for conversation persistence; SQLite can be used for local development.

The PowerShell commands below run from the **repository root**, which contains `apps/chatbot/`.

### Backend Setup

```powershell
if (!(Test-Path .venv)) { python -m venv .venv }
.\.venv\Scripts\python.exe -m pip install -r apps/chatbot/be/requirements.txt
if (!(Test-Path apps/chatbot/be/.env)) {
    Copy-Item apps/chatbot/be/.env.example apps/chatbot/be/.env
}
```

Fill in `be/.env` using [be/.env.example](be/.env.example) as a reference:

```env
CHAT_MODE=llm
LLM_PROVIDER=openai
OPENAI_API_KEY=your-openrouter-key
OPENAI_BASE_URL=https://openrouter.ai/api/v1
OPENAI_MODEL=your-model
OPENAI_API_MODE=chat
LLM_HISTORY_MESSAGES=6
LLM_MAX_OUTPUT_TOKENS=1024

NEO4J_URI=neo4j+s://your-instance.databases.neo4j.io
NEO4J_USERNAME=neo4j
NEO4J_PASSWORD=your-password
NEO4J_DATABASE=neo4j

DATABASE_URL=
CREATE_TABLES=false
```

- `OPENAI_API_MODE=responses` uses `/responses`; set `chat` if your provider/model uses `/chat/completions`.
- `OPENAI_BASE_URL` is the API base URL, typically ending in `/v1`, without the endpoint suffix above.
- `OPENAI_REASONING_EFFORT` and `OPENAI_REASONING_SUMMARY` are model-dependent options; summary is only sent with the Responses API. `LLM_SYSTEM_PROMPT` lets you customize the answer instructions.
- Configuration precedence (lowest to highest): root `.env` -> `apps/chatbot/be/.env` -> process environment variables. If Neo4j is already configured in the root `.env`, you do not need to duplicate it. `NEO4J_USER` is accepted as a fallback when `NEO4J_USERNAME` is unset.
- The backend does not read `ui/.env.local`. Restart the backend after changing configuration.

If `DATABASE_URL` is left empty, the backend creates a local SQLite database at `apps/chatbot/be/.data/chat.db` (Git-ignored).

**Using Supabase:** set the PostgreSQL connection string in backend `.env`:

```env
DATABASE_URL=postgresql+psycopg://USER:PASSWORD@HOST:5432/postgres?sslmode=require
CREATE_TABLES=false
```

Get the host, port, user, and database from Supabase's Connect panel, using a direct connection or session pooler suitable for your network. URL-encode special characters in the password. Both `postgresql://` and `postgres://` prefixes are accepted. Existing SQLite data is not migrated automatically to PostgreSQL.

If a new database does not have the chat tables yet, set `CREATE_TABLES=true` before the first startup so SQLAlchemy creates tables from [be/app/models.py](be/app/models.py). Once created, set `CREATE_TABLES=false` and restart. This only creates missing tables and does not replace migrations for existing tables.

The backend connects directly to the database; the frontend does not need Supabase URL/keys for the current flow. This database only stores conversations, not the business knowledge graph. If you use Supabase Data API, configure access/RLS policies separately; `CREATE_TABLES` does not set them up.

Start the backend:

```powershell
.\.venv\Scripts\python.exe -m uvicorn app.main:app --app-dir apps/chatbot/be --host 127.0.0.1 --port 8000 --reload
```

- Health check: http://127.0.0.1:8000/health
- Swagger API: http://127.0.0.1:8000/docs

To test the UI and persistence without calling an LLM or Neo4j, set `CHAT_MODE=mock`. This returns mock-labeled sample data and bypasses the guard/GraphRAG pipeline.

### Evidence Source on Hugging Face

AuraDB stores `claim_ids`/`document_ids` on edge events rather than full excerpts and article bodies. The example below targets the v15 graph export. If you imported another version, replace the path with the matching export. The v15 bucket layout is documented in [HUGGINGFACE.md](../../docs/HUGGINGFACE.md):

```text
hf://buckets/weconomy235/weconomy/exports/v15-manual-global-business-only-20261112
```

Once the `hf` CLI is logged into an account with bucket read access, download both source files and build the index (from the repository root):

```powershell
hf buckets cp hf://buckets/weconomy235/weconomy/exports/v15-manual-global-business-only-20261112/claims.jsonl apps/chatbot/be/.data/evidence-source/claims.jsonl
hf buckets cp hf://buckets/weconomy235/weconomy/exports/v15-manual-global-business-only-20261112/articles.jsonl apps/chatbot/be/.data/evidence-source/articles.jsonl
$env:PYTHONPATH="apps/chatbot/be"
.\.venv\Scripts\python.exe -m app.evidence --source apps/chatbot/be/.data/evidence-source
```

This export contains 5,362 claims and 923 articles. By default, the index is written to `apps/chatbot/be/.data/evidence.sqlite3` (configurable via `EVIDENCE_INDEX_PATH`). This is a local evidence cache and does not replace the Supabase conversation database. The `.data` directory is Git-ignored, and Hugging Face is not called per message.

The CLI also accepts a directory containing `gold/relations.parquet` and `silver/articles.parquet` (requires `pyarrow`). Whenever you switch the AuraDB collection, rebuild the index from the matching export. If sources are missing, the backend reports missing evidence instead of fabricating excerpts. Previously saved snapshots with empty evidence are not updated retroactively; ask a new question or open the AuraDB example to inspect the updated data.

### Frontend Setup and Running

Open a second terminal from the repository root:

```powershell
cd apps/chatbot/ui
npm ci
if (!(Test-Path .env.local)) { Copy-Item .env.example .env.local }
npm run dev
```

`ui/.env.local` only needs:

```env
CHAT_BACKEND_URL=http://127.0.0.1:8000
```

Open http://localhost:3000. The browser calls `/api/backend/...`, and Next.js proxies requests and SSE streams to FastAPI. There is no direct LLM or database code in the frontend. Restart Next.js if you change `CHAT_BACKEND_URL`.

To run a production build from `apps/chatbot/ui`:

```powershell
npm run build
npm run start
```

The backend still needs to run separately. `CORS_ORIGINS` on the backend applies if a client calls FastAPI directly; the current UI uses the same-origin proxy.

## 2. Architecture

```mermaid
flowchart LR
    UI[Next.js + assistant-ui] --> Proxy[Next.js API proxy]
    Proxy --> API[FastAPI routes]
    API --> Safety[Rules and LLM safety guard]
    Safety -->|Pass| Domain[LLM: domain JSON]
    Domain -->|Pass| Plan[LLM: plan JSON]
    Plan --> Validate[Validate plan & normalize EN-VI]
    Validate --> Graph[Neo4j: entity linking & multi-hop BFS]
    Graph --> Evidence[Lookup claims & articles in SQLite evidence]
    Evidence --> LLM[LLM synthesizes facts & sources]
    Safety -->|Block| Reply[Direct reply]
    Domain -->|Block| Reply
    Graph -->|No matching edges| Reply
    LLM --> Store[(PostgreSQL / SQLite)]
    Reply --> Store
    Store -->|SSE / history & graph| UI
```

The frontend keeps a customized assistant-ui layout and components, using a runtime adapter to talk to FastAPI. The backend uses Pydantic for validation, SQLAlchemy for conversation storage, the Neo4j Python driver for graph queries, and `httpx` for LLM streaming. No agent framework is used; the pipeline is written directly for clarity and control.

### Single-Question Pipeline

1. The backend persists the user message and creates a `pending` assistant message before processing. Resending an already completed message replays the stored result instead of re-running the pipeline.
2. **Safety guard:** checks known unsafe patterns and then runs an LLM safety classification in context.
3. **Domain guard:** a separate classification restricts topics to international economics and investment, considering recent questions for follow-ups. If either guard blocks the request, a refusal is saved with an empty graph, skipping planning, Neo4j, and answer generation. Invalid classification JSON or provider errors surface as retryable errors rather than failing open.
4. **Planning:** the LLM returns JSON with `entities`, `terms`, `relations`, and optional `entity_variants`. The backend validates the JSON and binds parameters to fixed Cypher queries.
5. **Normalization:** strips diacritics, normalizes case and whitespace, and applies English-Vietnamese aliases plus planner-supplied variants (e.g., `Mỹ` <-> `United States`, `Nhật Bản` <-> `Japan`). Exact name matches are prioritized.
6. **Multi-hop retrieval:** links names to `Entity` nodes and runs breadth-first traversal from multiple seeds. Each hop's frontier comes strictly from the previous hop's neighbors, prioritizing planned relation types, avoiding cycles, and enforcing result limits. Traversal may follow edges in either direction to discover connections, while preserving original `source -> target` direction, timestamps, and assertion/review status.
7. **Evidence and synthesis:** the backend joins each edge's `claim_id` with excerpts and articles from the SQLite index. Up to 8 sources are passed to the model (prioritizing edges relevant to the question), along with surrounding article context when matched. The reply synthesizes facts inline with citation badges that open excerpts, graph highlights, and original article links.
8. **Persistence and rendering:** saves the reply alongside its graph snapshot, plan, normalization variants, Cypher queries/parameters, and paths. The frontend receives the stream and renders the corresponding graph.

A full run invokes the model at most four times: safety guard, domain guard, planner, and synthesis.

Configurable limits in backend `.env`:

| Variable | Default | Meaning |
| --- | --- | --- |
| `GRAPH_MAX_HOPS` | `3` | Maximum traversal hops (1-4) |
| `GRAPH_MAX_SEEDS` | `4` | Maximum starting seed entities |
| `GRAPH_NEIGHBORS_PER_NODE` | `8` | Maximum neighbors fetched per node |
| `GRAPH_MAX_NODES` | `60` | Maximum nodes in the returned graph |
| `GRAPH_MAX_EDGES` | `100` | Maximum edges in the returned graph |
| `LLM_MAX_OUTPUT_TOKENS` | `1024` | Output token limit per LLM call |
| `LLM_HISTORY_MESSAGES` | `6` | Maximum prior messages sent for synthesis |

Guards receive up to the last 3 user questions (1,500 chars each). The planner receives up to 6 valid messages (2,000 chars each). During synthesis, the latest question is kept in full while older turns are capped at 2,000 chars.

Retrieval transactions time out after 20s; each guard/planner call times out after 40s; the overall stream has a 240s limit. When node, edge, or neighbor caps are reached, metadata includes `truncated=true`. Results are a query-scoped subgraph, not a full-graph search or global aggregation.

### Storage and FE-BE Protocol

- `threads`: conversation metadata, title, archive state, and update timestamp.
- `messages`: content, role, status, and `details` (`JSONB` on PostgreSQL, `JSON` on SQLite).
- `messages.details.graph`: `nodes`, `edges`, `evidence` (excerpts, URLs, claim IDs, and linked edges), stored as a snapshot per reply.
- `messages.details.metadata`: plan, `normalization`, `queries` (Cypher and parameters), `paths`, `seed_ids`, hop count, retrieval limits, and model; blocked replies include `blocked_by=safety|domain`.

Graphs are stored **per assistant message**. Asking a follow-up does not overwrite earlier graphs; deleting a thread deletes its messages and snapshots. Neo4j remains the source of truth for business data and is never duplicated into the chat database.

See [ui/docs/query-graph.example.json](ui/docs/query-graph.example.json) for the payload shape (documentation only, not loaded by the UI). The frontend validates nodes/edges and drops unsafe evidence URLs.

Streaming uses SSE with `start`, `token`, `details`, `done`, and `error` events. `done` is emitted only after the completed reply is persisted. Stopping, disconnecting, or errors save partial content with `failed` status for retry. Stale `pending` messages from a crashed process can be retried after five minutes.

Each thread allows one active generation at a time; concurrent requests return HTTP 409. Re-submitting the same ID/content replays completed replies or retries failed ones without duplicating questions. Separate threads run independently.

### Key Modules

| Path | Role |
| --- | --- |
| `be/app/main.py` | App factory, middleware, DB lifecycle, and router registration |
| `be/app/routes.py` | API routes (`threads`, `message`) and SSE stream orchestration |
| `be/app/guards.py` | Safety and domain guards plus LLM JSON validation |
| `be/app/language.py` | Reply language resolution (`vi` / `en`) from question, history, and UI locale |
| `be/app/graph_rag.py` | Planning, seed linking, multi-hop retrieval, and context assembly |
| `be/app/evidence.py` | Claim/article SQLite indexing and edge-to-excerpt joining |
| `be/app/query_normalization.py` | Text normalization and EN-VI entity aliases |
| `be/app/llm.py` | OpenAI Chat Completions / Responses streaming client |
| `be/app/store.py`, `models.py`, `schemas.py` | Persistence, SQLAlchemy models, and Pydantic schemas |
| `be/app/config.py` | Backend settings loading and validation |
| `be/app/graph_example.py` | Standalone AuraDB sample query |
| `ui/app/assistant.tsx` | Chat layout and active graph selection |
| `ui/hooks/use-backend-runtime.ts` | assistant-ui runtime adapter, history, and SSE handling |
| `ui/app/api/backend/[...path]/route.ts` | HTTP/SSE proxy to FastAPI |
| `ui/components/thread.aui.tsx` | Message rendering, composer, and per-reply graph toggle |
| `ui/components/graph-panel.tsx`, `graph-canvas.tsx` | Graph/evidence panel and NVL viewport interactions |
| `ui/components/resizable-detail-panel.tsx` | Resizable split panel |
| `ui/components/settings-menu.tsx`, `language-provider.tsx`, `theme-provider.tsx` | Language (EN/VI) and theme preferences |

## 3. Current Features

### Chat and UI

- ChatGPT-style interface with a Weconomy sidebar and thread list: create, rename, archive, and delete conversations. Initial titles are summarized by the backend from the first question.
- Streaming Markdown replies, copy/export Markdown, stop generation, and retry interrupted replies. History reloads from the backend.
- In Settings, switch the UI language between English and Vietnamese and choose light, dark, or system theme. Preferences persist in the browser.
- Reply language follows explicit requests first (e.g., "Answer in English"), then the current question's language. For bare entity lookups such as "C2i?", the chatbot falls back to the previous turn's language and then the UI language. Quoted article excerpts remain in their original language.
- On desktop, the graph panel shares width with the chat via a draggable divider (supports arrow keys, Home/End, and double-click to reset). On mobile, it overlays the chat.
- Scroll/button zoom, viewport pan, node dragging, and reset view. Uses Neo4j NVL Canvas client-side, consuming backend snapshots without connecting to AuraDB from the browser.
- The **View queried graph** link under an answer reopens that reply's snapshot. The top-bar toggle switches back to the latest message's graph and toggles the panel thereafter.
- Evidence renders beside or below the graph depending on panel width. Select a node to view direct or adjacent citations; select an edge to filter to its citations; select a citation to highlight the matching subgraph and open the source article link.

### Try AuraDB Graph

The **Try AuraDB Graph** button calls a sample endpoint returning up to six 1-2 hop paths around `TDK Ventures`. This is a fixed read-only query for UI testing and does not replace the GraphRAG pipeline. **Close example** returns to the active reply's graph.

### API Endpoints

| Method | FastAPI Path | Description |
| --- | --- | --- |
| GET | `/health` | Health status and active chat mode |
| POST | `/api/threads` | Create a thread |
| GET | `/api/threads?limit=100&offset=0` | List threads (including archived) |
| GET | `/api/threads/{id}` | Get thread metadata |
| PATCH | `/api/threads/{id}` | Rename or archive/unarchive a thread |
| DELETE | `/api/threads/{id}` | Delete a thread and its messages |
| POST | `/api/threads/{id}/title` | Generate an initial title from the first question |
| GET | `/api/threads/{id}/messages` | Get history, statuses, and graph snapshots |
| POST | `/api/threads/{id}/messages` | Send a question and stream SSE |
| POST | `/api/graph/example` | Fetch the sample AuraDB graph |

Example message payload (replace the UUID with a fresh message ID):

```json
{"id":"7220cf0e-f410-4b0b-98fa-942a95f590c2","content":"C2i?","parent_id":null,"ui_language":"en"}
```

`ui_language` accepts `vi` or `en` (defaults to `vi`). On follow-up turns, `parent_id` is the ID of the preceding assistant message. The frontend accesses FastAPI `/api/...` routes through `/api/backend/...`.

### Current Limitations

No authentication or per-user authorization; intended for local/single-user development. No file upload, message editing, branching, or regenerating completed replies. No vector search, general typo correction, or web search tools. EN-VI normalization relies on a small dictionary and does not cover every translation variant. Guards and the planner may still misclassify or emit invalid JSON. Bounded retrieval does not guarantee finding all paths or full-dataset statistics. Synthesis instructions constrain claims to supplied sources, but model compliance must be evaluated per model across both Vietnamese and English multi-hop queries.

## 4. Development Checks

Backend, from the repository root (install `pytest` if needed):

```powershell
.\.venv\Scripts\python.exe -m pip install pytest
.\.venv\Scripts\python.exe -m pytest apps/chatbot/be/tests -q
```

Automated tests use temporary SQLite databases and mocked LLM/graph providers, without touching Supabase/AuraDB or incurring API costs. They cover history persistence, replay/retry, CRUD/archive, streaming/provider errors, early guard blocks, EN-VI normalization, multi-hop traversal, and graph limits.

Frontend, from `apps/chatbot/ui`:

```powershell
npx tsc --noEmit
npm run build
```

Do not re-run commands that overwrite the assistant-ui preset without reviewing existing chat and graph customizations.
