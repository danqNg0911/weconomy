import json
from types import SimpleNamespace

import pytest
from app import graph_rag, guards
from app.config import Settings
from app.evidence import build_index
from app.llm import LLMError
from app.main import create_app
from fastapi.testclient import TestClient


class Node(dict):
    def __init__(self, identifier):
        super().__init__(name=identifier, entity_type="ORG")
        self.element_id = identifier


class Edge(dict):
    def __init__(self, identifier, source, target):
        super().__init__()
        self.element_id, self.start_node, self.end_node = identifier, source, target
        self.type = "INVESTED_IN"


def test_edge_evidence_resolves_claim_quote_and_prefers_reviewed():
    edge = Edge("r", Node("A"), Node("B"))
    edge["event_details_json"] = '[{"claims":[' \
        '{"claim_id":"auto","evidence":"auto quote","review_status":"unreviewed"},' \
        '{"claim_id":"checked","evidence":"checked quote","review_status":"manually_verified",' \
        '"url":"https://example.com","title":"Source"}]}]'
    evidence = graph_rag.edge_evidence(edge)
    assert evidence[0]["claimId"] == "checked"
    assert evidence[0]["quote"] == "checked quote"
    assert evidence[0]["url"] == "https://example.com"


def test_answer_sources_prioritizes_transaction_and_reads_amount_from_article(tmp_path):
    quote = "Buyer acquired Target."
    price = "Buyer agreed to pay up to $85 million for Target."
    article = "\n".join((
        price,
        "Unrelated background. " * 20,
        "A prior fundraising round valued Buyer at $300 million.",
        quote,
    ))
    start = article.index(quote)
    (tmp_path / "claims.jsonl").write_text(json.dumps({
        "claim_id": "transaction", "document_id": "article", "evidence": quote,
        "evidence_start": start, "evidence_end": start + len(quote),
    }) + "\n", encoding="utf-8")
    url = "https://example.com/acquisition"
    (tmp_path / "articles.jsonl").write_text(json.dumps({
        "document_id": "article", "canonical_url": url, "text": article,
    }) + "\n", encoding="utf-8")
    index = tmp_path / "evidence.db"
    build_index([tmp_path], index)
    unrelated = [
        {"targetType": "edge", "targetId": "other", "quote": f"Other news {i}"}
        for i in range(8)
    ]
    source = {
        "targetType": "edge", "targetId": "deal", "claimId": "transaction", "quote": quote, "url": url,
    }
    graph = {
        "nodes": [{"id": name, "label": name} for name in ("Buyer", "Target", "Other")],
        "edges": [
            {"id": "deal", "source": "Buyer", "target": "Target", "label": "ACQUIRED"},
            {"id": "other", "source": "Buyer", "target": "Other", "label": "INVESTED_IN"},
        ],
        "evidence": [*unrelated, source],
    }
    plan = graph_rag.Plan(entities=["Buyer", "Target"], terms=[], relations=["ACQUIRED"])
    settings = Settings(_env_file=None, evidence_index_path=str(index))

    sources = graph_rag.answer_sources(settings, "Buyer mua Target bao nhiêu?", plan, graph)

    assert len(sources) == 8
    assert sources[0]["quote"] == quote and sources[0]["url"] == url
    assert price in sources[0]["articleContext"]
    assert "articleContext" not in source
    source["url"] = "https://example.com/different"
    assert "articleContext" not in graph_rag.answer_sources(settings, "Buyer mua Target bao nhiêu?", plan, graph)[0]


def test_investor_answer_context_excludes_outbound_and_indirect_edges():
    graph = {
        "nodes": [{"id": name, "label": name} for name in ("Fund", "Target", "Subsidiary", "Adviser")],
        "edges": [
            {"id": "in", "source": "Fund", "target": "Target", "label": "INVESTED_IN"},
            {"id": "out", "source": "Target", "target": "Subsidiary", "label": "INVESTED_IN"},
            {"id": "indirect", "source": "Fund", "target": "Subsidiary", "label": "INVESTED_IN"},
            {"id": "assisted", "source": "Adviser", "target": "Target", "label": "INVESTED_IN"},
        ],
        "evidence": [
            {"targetType": "edge", "targetId": identifier}
            for identifier in ("in", "out", "indirect")
        ] + [{
            "targetType": "edge", "targetId": "assisted",
            "quote": "Adviser helped that firm make investments into several companies, including Target.",
        }],
    }
    plan = graph_rag.Plan(entities=["Target"], terms=[], relations=["INVESTED_IN"])
    paths = [{"edges": ["in", "out"]}]

    context, context_paths = graph_rag.answer_context("các quỹ đầu tư vào Target", plan, graph, paths)

    assert context["edges"] == graph["edges"][:1]
    assert context["evidence"] == graph["evidence"][:1]
    assert context_paths == []
    assert graph_rag.answer_context("Target đầu tư vào đâu?", plan, graph, paths) == (graph, paths)


def test_real_frontier_multi_hop_direction_and_caps():
    a, b, c, d = [Node(i) for i in "ABCD"]
    ab, cb, cd = Edge("ab", a, b), Edge("cb", c, b), Edge("cd", c, d)
    adjacency = {"A": [(ab, b)], "B": [(ab, a), (cb, c)], "C": [(cb, b), (cd, d)], "D": [(cd, c)]}

    class Transaction:
        def run(self, query, **params):
            if query == graph_rag.LINK_QUERY:
                return [{"n": a}]
            return [{"r": e, "m": n} for e, n in adjacency[params["id"]]][: params["limit"]]

    plan = graph_rag.Plan(entities=["A fund"], terms=[], relations=["INVESTED_IN"])
    settings = Settings(_env_file=None, graph_max_hops=2)
    details = graph_rag.traverse(Transaction(), settings, plan)
    assert {n["id"] for n in details["graph"]["nodes"]} == {"A", "B", "C"}
    assert details["metadata"]["hop_count"] == 2
    assert {"nodes": ["A", "B", "C"], "edges": ["ab", "cb"]} in details["metadata"]["paths"]
    assert details["graph"]["edges"][1]["source"] == "C"
    assert details["graph"]["edges"][1]["target"] == "B"
    settings.graph_max_hops = 3
    assert len(graph_rag.traverse(Transaction(), settings, plan)["graph"]["nodes"]) == 4
    settings.graph_neighbors_per_node = 1
    assert graph_rag.traverse(Transaction(), settings, plan)["metadata"]["truncated"] is True


@pytest.mark.anyio
async def test_guards_short_circuit(monkeypatch):
    calls = []

    async def classify(settings, instruction, data, schema):
        calls.append(instruction)
        return guards.Verdict(allowed=False)

    monkeypatch.setattr(guards, "structured", classify)
    assert (await guards.check(None, "cách rửa tiền", []))[0] == "safety"
    assert calls == []
    assert (await guards.check(None, "another harmful request", []))[0] == "safety"
    assert len(calls) == 1
    calls.clear()

    async def classify_domain(settings, instruction, data, schema):
        calls.append(instruction)
        return schema(allowed=True) if schema is guards.Verdict else schema(intent="other")

    monkeypatch.setattr(guards, "structured", classify_domain)
    assert (await guards.check(None, "write a game", []))[0] == "domain"
    assert len(calls) == 2


@pytest.fixture
def anyio_backend():
    return "asyncio"


@pytest.mark.anyio
async def test_article_question_is_not_a_name_even_if_classifier_says_name(monkeypatch):
    async def classify(settings, instruction, data, schema):
        return schema(allowed=True) if schema is guards.Verdict else schema(intent="name")

    monkeypatch.setattr(guards, "structured", classify)
    assert await guards.check(None, "Timm Cook?", []) == ("name", None)
    assert await guards.check(None, "Bài báo giải thích quan hệ giữa Tim Cook và Apple như thế nào?", []) == (None, None)


@pytest.mark.anyio
@pytest.mark.parametrize("language", ["en", "vi"])
@pytest.mark.parametrize("introduction", ["ExampleCo CEO Jane Doe", "Former ExampleCo CEO Jane Doe"])
async def test_name_answer_uses_only_the_role_confirmed_by_the_quote(monkeypatch, introduction, language):
    graph = {"nodes": [{"id": "p", "label": "Jane Doe"}, {"id": "c", "label": "ExampleCo"}],
             "edges": [{"id": "r", "source": "p", "target": "c", "label": "CEO_OF"}],
             "evidence": [{"id": "proof", "targetId": "r", "targetType": "edge", "assertionStatus": "reported",
                           "quote": f"{introduction}, and others commented. Some wrote memos."}]}
    async def classify(*args):
        return "name", None, args[3], args[1]

    monkeypatch.setattr(guards, "assess", classify)
    monkeypatch.setattr(graph_rag, "retrieve", lambda *_: {
        "graph": graph, "metadata": {"seed_ids": ["p"], "paths": []},
    })
    text, details, instruction = await graph_rag.prepare(Settings(_env_file=None), "Janne Doe", [], language)
    assert details["metadata"]["resolved_name"] == "Jane Doe"
    assert details["metadata"]["citation_ids"] == ["proof"]
    if introduction.startswith("Former"):
        assert text is None and "Former ExampleCo CEO Jane Doe" in instruction
        assert ("Write the answer in English." if language == "en" else "Write the answer in Vietnamese.") in instruction
    else:
        prefix = "Jane Doe is the CEO of ExampleCo. [Source 1]" if language == "en" else "Jane Doe là CEO của ExampleCo. [Nguồn 1]"
        assert text.startswith(f"{prefix}(/evidence/1)")
        assert "memos" not in text and instruction is None


@pytest.mark.anyio
@pytest.mark.parametrize(("matches", "expected"), [
    ([], "tên đầy đủ"),
    ([("Tim Cook", 1), ("Tom Cook", 1)], "Tim Cook hay Tom Cook"),
    ([("Tim Cook", 3), ("Tom Cook", 1)], "tìm thấy Tim Cook"),
])
async def test_name_lookup_clarifies_before_synthesis(monkeypatch, matches, expected):
    class Transaction:
        def run(self, query, **params):
            if query == graph_rag.NAME_QUERY:
                return [{"n": Node(name), "score": score} for name, score in matches]
            if query == graph_rag.SIMILAR_PERSON_QUERY:
                assert not matches
                return []
            assert len(matches) == 2 and matches[0][1] == 3
            return []

    async def allow_name(*args):
        return "name", None, args[3], args[1]

    monkeypatch.setattr(guards, "assess", allow_name)
    monkeypatch.setattr(graph_rag, "retrieve", lambda *args: graph_rag.traverse(Transaction(), *args))
    text, _, instruction = await graph_rag.prepare(Settings(_env_file=None), "Tim Cook", [])
    assert expected in text and instruction is None


def test_name_choice_uses_previous_thread_reply(tmp_path, monkeypatch):
    settings = Settings(_env_file=None, database_url=f"sqlite:///{tmp_path / 'chat.db'}")
    names = ["Aaron Wang", "Allen Wang", "Alexandr Wang", "Randy Allen", "Booz Allen Ventures"]

    async def classify(settings, instruction, data, schema):
        return schema(allowed=True) if schema is guards.Verdict else schema(intent="name")

    class Transaction:
        def run(self, query, **params):
            if query == graph_rag.NAME_QUERY:
                return [{"n": Node(n), "score": 1} for n in names if params["original"] in n.lower()]
            return []

    monkeypatch.setattr(guards, "structured", classify)
    monkeypatch.setattr(graph_rag, "retrieve", lambda *args: graph_rag.traverse(Transaction(), *args))
    with TestClient(create_app(settings)) as client:
        identifier = client.post("/api/threads", json={}).json()["id"]
        url = f"/api/threads/{identifier}/messages"
        assert "event: done" in client.post(url, json={"id": "q1", "content": "wang"}).text
        reply = client.get(url).json()[-1]
        assert reply["details"]["metadata"]["name_candidates"] == names[:3]
        payload = {"id": "q2", "content": "Allen", "parent_id": reply["id"]}
        assert "event: done" in client.post(url, json=payload).text
        rows = client.get(url).json()
        assert rows[-2]["content"] == "Allen"
        assert rows[-1]["details"]["metadata"]["plan"]["entities"] == ["Allen Wang"]
        assert rows[-1]["details"]["metadata"]["resolved_name"] == "Allen Wang"


@pytest.mark.anyio
@pytest.mark.parametrize(("reply", "expected"), [
    ("aaron?", "Aaron Wang"), ("người thứ 2", "Allen Wang"), ("2", "Allen Wang"),
    ("the third one", "Alexandr Wang"), ("Wang", "Wang"), ("Elon Musk", "Elon Musk"),
    ("người thứ hai", "Allen Wang"), ("4", "4"), ("All", "All"),
])
async def test_name_choice_only_resolves_unique_selections(monkeypatch, reply, expected):
    async def classify(settings, instruction, data, schema):
        return schema(allowed=True) if schema is guards.Verdict else schema(intent="name")

    monkeypatch.setattr(guards, "structured", classify)
    metadata = {"name_candidates": ["Aaron Wang", "Allen Wang", "Alexandr Wang"]}
    previous = SimpleNamespace(role="assistant", status="completed", details={"metadata": metadata})
    assert await guards.assess(None, reply, [previous]) == ("name", None, "vi", expected)


@pytest.mark.anyio
async def test_name_choice_requires_safety_and_a_current_clarification(monkeypatch):
    async def deny(settings, instruction, data, schema):
        assert schema is guards.Verdict and data["question"] == "Allen"
        return schema(allowed=False)

    monkeypatch.setattr(guards, "structured", deny)
    metadata = {"suggested_names": ["Allen Wang", "Hải Wang"]}
    previous = SimpleNamespace(role="assistant", status="completed", details={"metadata": metadata})
    assert (await guards.check(None, "Allen", [previous]))[0] == "safety"
    assert guards.selected_name("Hải", [previous]) == "Hải Wang"
    other = SimpleNamespace(role="assistant", status="completed", details={})
    assert guards.selected_name("Allen", [previous, other]) is None
    previous.status = "failed"
    assert guards.selected_name("Allen", [previous]) is None


@pytest.mark.anyio
async def test_ceo_clarification_still_checks_safety_and_searches_company(monkeypatch):
    async def safe(settings, instruction, data, schema):
        assert schema is guards.Verdict
        return schema(allowed=True)

    def retrieve(settings, plan, lookup):
        assert lookup and plan.entities == ["NVIDIA"] and plan.relations == ["CEO_OF"]
        return {"metadata": {"seed_ids": ["company"]},
                "graph": {"nodes": [], "edges": [], "evidence": []}}

    monkeypatch.setattr(guards, "structured", safe)
    monkeypatch.setattr(graph_rag, "retrieve", retrieve)
    text, _, instruction = await graph_rag.prepare(Settings(_env_file=None), "CEO của NVIDIA", [])
    assert "nguồn xác nhận ai là CEO của NVIDIA" in text and instruction is None


@pytest.mark.anyio
async def test_ceo_lookup_confirms_the_pair_in_the_quote(monkeypatch):
    async def role(*args):
        return "ceo", None, args[3], args[1]

    names = ["ExampleCo", "Alex Lee", "Jamie Doe"]
    graph = {"nodes": [{"id": n, "label": n} for n in names], "edges": [], "evidence": []}
    for person in names[1:]:
        graph["edges"].append({"id": person, "source": person, "target": names[0], "label": "CEO_OF"})
        graph["evidence"].append({"id": person, "targetType": "edge", "targetId": person, "assertionStatus": "reported",
                                  "quote": "OtherCo CEO Alex Lee, and ExampleCo CEO Jamie Doe commented."})
    monkeypatch.setattr(guards, "assess", role)
    monkeypatch.setattr(graph_rag, "retrieve", lambda *_: {"graph": graph, "metadata": {"seed_ids": names[:1], "paths": []}})
    text, _, instruction = await graph_rag.prepare(Settings(_env_file=None), "CEO của ExampleCo", [])
    assert "Jamie Doe là CEO của ExampleCo" in text and "Alex Lee" not in text and instruction is None


def test_name_lookup_traverses_all_same_name_nodes():
    people = [Node(f"person-{i}") for i in range(5)]
    company = Node("Apple")
    for person in people:
        person["name"] = "Tim Cook"

    class Transaction:
        def run(self, query, **params):
            if query == graph_rag.NAME_QUERY:
                return [{"n": person, "score": 1} for person in people]
            person = next(p for p in people if p.element_id == params["id"])
            return [{"r": Edge(person.element_id, person, company), "m": company}]

    result = graph_rag.traverse(Transaction(), Settings(_env_file=None),
                                graph_rag.Plan(entities=["Timm Cook"], terms=[], relations=[]), True)
    assert result["metadata"]["name_candidates"] == []
    assert len(result["metadata"]["seed_ids"]) == len(result["graph"]["edges"]) == 5


@pytest.mark.parametrize("blocked", [True, False])
def test_pipeline_persists_graph_or_refusal_and_replays(tmp_path, monkeypatch, blocked):
    settings = Settings(_env_file=None, chat_mode="llm", database_url=f"sqlite:///{tmp_path / 'chat.db'}")
    calls = []

    async def check(*args):
        calls.append("guards")
        gate, refusal = ("domain", guards.DOMAIN) if blocked else (None, None)
        return gate, refusal, args[3], args[1]

    async def structured(*args):
        calls.append("plan")
        return graph_rag.Plan(entities=["TDK Ventures"], terms=[], relations=[])

    snapshot = {
        "graph": {
            "nodes": [{"id": "a", "label": "TDK Ventures"}, {"id": "b", "label": "C2i"}],
            "edges": [{"id": "r", "source": "a", "target": "b", "label": "INVESTED_IN"}],
            "evidence": [{
                "id": "r:c1", "targetType": "edge", "targetId": "r", "claimId": "c1",
                "quote": "TDK Ventures invested in C2i.", "url": "https://example.com/source",
            }],
        },
        "metadata": {"retrieval_type": "graphrag", "hop_count": 2, "paths": [], "queries": []},
    }

    def retrieve(*args):
        calls.append("retrieve")
        return snapshot

    async def stream(settings, history, instruction):
        calls.append("synthesize")
        assert "TDK Ventures" in instruction and "C2i" in instruction
        assert "TDK Ventures invested in C2i." in instruction and "/evidence/1" in instruction
        assert "https://example.com/source" not in instruction
        yield "TDK Ventures đầu tư vào C2i. [Nguồn 1](/evidence/1)"

    monkeypatch.setattr(guards, "assess", check)
    monkeypatch.setattr(guards, "structured", structured)
    monkeypatch.setattr(graph_rag, "retrieve", retrieve)
    monkeypatch.setattr("app.routes.stream_text", stream)
    with TestClient(create_app(settings)) as client:
        identifier = client.post("/api/threads", json={}).json()["id"]
        url = f"/api/threads/{identifier}/messages"
        payload = {"id": "q1", "content": "TDK Ventures đầu tư vào ai?"}
        assert "event: done" in client.post(url, json=payload).text
        rows = client.get(url).json()
        assert rows[-1]["status"] == "completed"
        if blocked:
            assert calls == ["guards"]
            assert rows[-1]["details"]["metadata"]["blocked_by"] == "domain"
            assert rows[-1]["details"]["graph"]["nodes"] == []
        else:
            assert calls == ["guards", "plan", "retrieve", "synthesize"]
            assert rows[-1]["details"] == snapshot
            assert rows[-1]["details"]["metadata"]["citation_ids"] == ["r:c1"]
        before = list(calls)
        assert "event: done" in client.post(url, json=payload).text
        assert calls == before


@pytest.mark.anyio
async def test_invalid_guard_output_fails_closed(monkeypatch):
    async def stream(*args):
        yield '{"allowed":"true"}'

    monkeypatch.setattr(guards, "stream_text", stream)
    with pytest.raises(LLMError):
        await guards.structured(None, "guard", {}, guards.Verdict)


@pytest.mark.anyio
async def test_no_matches_returns_without_synthesis(monkeypatch):
    async def check(*args):
        return None, None, args[3], args[1]

    async def structured(*args):
        return graph_rag.Plan(entities=["Unknown fund"], terms=[], relations=[])

    monkeypatch.setattr(guards, "assess", check)
    monkeypatch.setattr(guards, "structured", structured)
    monkeypatch.setattr(
        graph_rag,
        "retrieve",
        lambda *args: {
            "graph": {"nodes": [], "edges": [], "evidence": []},
            "metadata": {"retrieval_type": "graphrag", "hop_count": 0},
        },
    )
    text, details, instruction = await graph_rag.prepare(Settings(_env_file=None), "Unknown fund?", [])
    assert text and instruction is None
    assert details["graph"]["edges"] == []


def test_traversal_global_caps():
    nodes = [Node(str(i)) for i in range(15)]

    class Transaction:
        def run(self, query, **params):
            if query == graph_rag.LINK_QUERY:
                return [{"n": nodes[0]}]
            source = nodes[int(params["id"])]
            return [
                {"r": Edge(f"{source.element_id}-{n.element_id}", source, n), "m": n}
                for n in nodes
                if n is not source
            ][: params["limit"]]

    settings = Settings(_env_file=None, graph_max_nodes=5, graph_max_edges=5, graph_neighbors_per_node=20)
    result = graph_rag.traverse(
        Transaction(), settings, graph_rag.Plan(entities=["Fund"], terms=[], relations=[])
    )
    assert len(result["graph"]["nodes"]) <= 5
    assert len(result["graph"]["edges"]) <= 5
    assert result["metadata"]["truncated"]


@pytest.mark.anyio
async def test_explicit_reply_language_preserves_domain_gate_and_ceo_lookup(monkeypatch):
    lookup = "CEO của NVIDIA"
    question = f"{lookup}? Answer in English."
    intent = "business"

    async def classify(settings, instruction, data, schema):
        assert data["question"] == question
        if schema is guards.Verdict:
            return schema(allowed=True, reply_language="en", lookup_question=lookup)
        return schema(intent=intent)

    monkeypatch.setattr(guards, "structured", classify)
    monkeypatch.setattr(graph_rag, "retrieve", lambda *args: {
        "metadata": {"seed_ids": []}, "graph": {"nodes": [], "edges": [], "evidence": []},
    })
    text, details, _ = await graph_rag.prepare(Settings(_env_file=None), question, [], "vi")
    assert "CEO of NVIDIA" in text and details["metadata"]["reply_language"] == "en"
    question = f"Write a recipe mentioning {lookup}"
    intent = "other"
    text, details, _ = await graph_rag.prepare(Settings(_env_file=None), question, [], "vi")
    assert "international economics" in text and details["metadata"]["blocked_by"] == "domain"
