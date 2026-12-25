"""Claude 제공자는 가짜 클라이언트로만 시험한다. 실제 호출은 하지 않는다."""

import json
from types import SimpleNamespace

import pytest

from mlgraph_knowledge.ingest import ingest
from mlgraph_knowledge.interpret import interpret
from mlgraph_knowledge.llm import _TASKS, ClaudeProvider, RuleProvider, UngroundedOutput, make_provider
from mlgraph_knowledge.store import OntologyStore


class FakeClient:
    def __init__(self, reply, stop="end_turn"):
        self.reply, self.stop, self.sent = reply, stop, []
        self.beta = SimpleNamespace(messages=SimpleNamespace(create=self.create))

    def create(self, **kw):
        self.sent.append(kw)
        payload = json.loads(kw["messages"][0]["content"].split("\n\n", 1)[1])
        return SimpleNamespace(
            stop_reason=self.stop, model=kw["model"], usage=SimpleNamespace(input_tokens=10, output_tokens=5),
            content=[SimpleNamespace(type="thinking"), SimpleNamespace(type="text", text=json.dumps(self.reply(payload)))])


def lesson_citing(pick):
    return lambda p: {"lesson": {"title": "t", "body": "b", "evidence": pick(p)}, "proposals": []}


def test_paid_calls_need_consent_and_a_key(monkeypatch):
    monkeypatch.delenv("ANTHROPIC_API_KEY", raising=False)
    with pytest.raises(RuntimeError, match="allow-paid"):
        make_provider("claude")
    with pytest.raises(RuntimeError, match="ANTHROPIC_API_KEY"):
        make_provider("claude", allow_paid=True)


def test_claude_lessons_are_marked_and_grounded(fake_records):
    fake = FakeClient(lesson_citing(lambda p: [t["id"] for t in p["tests"]][:1]))
    provider = ClaudeProvider(client=fake)
    with OntologyStore() as store:
        ingest(store, fake_records)
        assert interpret(store, provider)
        for n in store.nodes("lesson"):
            assert (n.provenance, n.generator) == ("llm", "claude-opus-5-6")
        calls = provider.usage["calls"]
        assert interpret(store, provider) == [] and provider.usage["calls"] == calls  # 바뀐 것이 없으면 부르지 않는다
    sent = fake.sent[0]
    assert sent["output_config"]["format"]["schema"] == _TASKS["lesson"][1]
    assert "temperature" not in sent and "thinking" not in sent


@pytest.mark.parametrize("pick", [lambda p: [], lambda p: ["bc-01"], lambda p: ["지어낸-id"]])
def test_ungrounded_model_output_is_not_stored(fake_records, pick):
    with OntologyStore() as store:
        ingest(store, fake_records)
        with pytest.raises(UngroundedOutput):
            interpret(store, ClaudeProvider(client=FakeClient(lesson_citing(pick))))
        assert store.nodes("lesson") == []


@pytest.mark.parametrize("stop", ["refusal", "max_tokens", "schema_enforcement_failed"])
def test_unusable_responses_are_rejected(stop):
    with pytest.raises(RuntimeError, match=stop):
        ClaudeProvider(client=FakeClient(lambda p: {}, stop)).run("answer", {})


def test_request_is_accepted_by_the_installed_sdk():
    """설치된 SDK가 이 요청 모양을 받아들이는지 네트워크 없이 확인한다."""
    anthropic = pytest.importorskip("anthropic")
    import httpx2

    seen = {}

    def reply(request):
        seen.update(json.loads(request.content), beta=request.headers.get("anthropic-beta"))
        return httpx2.Response(200, json={
            "id": "msg_1", "type": "message", "role": "assistant", "model": "claude-opus-5-6", "stop_reason": "end_turn",
            "stop_sequence": None, "usage": {"input_tokens": 1, "output_tokens": 1},
            "content": [{"type": "text", "text": '{"sentences": []}'}]})

    client = anthropic.Anthropic(api_key="test", http_client=anthropic.DefaultHttpxClient(
        transport=httpx2.MockTransport(reply)))
    assert ClaudeProvider(client=client).run("answer", {"question": "q", "items": []}) == {"sentences": []}
    assert seen["fallbacks"] == "default" and "server-side-fallback-2026-07-01" in seen["beta"]


def test_rule_lesson_separates_mixed_results():
    t = {"dataset_label": "D", "change": "c", "param_label": "p", "numeric": False, "has_followup": False, "error": None}
    tests = [{**t, "id": "bc-01", "verdict": "supports", "outcome": "improved", "diff": 0.1},
             {**t, "id": "bc-02", "verdict": "refutes", "outcome": "worsened", "diff": -0.1}]
    out = RuleProvider().run("lesson", {"hypothesis": {"title": "가설"}, "tests": tests})
    assert "갈린다" in out["lesson"]["title"] and out["proposals"] == []
