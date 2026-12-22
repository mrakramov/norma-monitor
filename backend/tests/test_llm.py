"""ClaudeLLM against a fake HTTP transport: request shape and parsing."""

import json

import anthropic
import httpx2 as httpx  # the Anthropic SDK ships its own httpx fork
import pytest

from app.ai.llm import AIUnavailable, ClaudeLLM
from app.ai.schemas import ClassifyOut, DetailedOut, QueryPlanOut


def make_llm(reply: dict, seen: list) -> ClaudeLLM:
    def handler(request: httpx.Request) -> httpx.Response:
        seen.append(json.loads(request.content))
        return httpx.Response(
            200,
            json={
                "id": "msg_1",
                "type": "message",
                "role": "assistant",
                "model": "claude-haiku-5-5",
                "content": [{"type": "text", "text": json.dumps(reply, ensure_ascii=False)}],
                "stop_reason": "end_turn",
                "stop_sequence": None,
                "usage": {"input_tokens": 10, "output_tokens": 5},
            },
        )

    llm = ClaudeLLM(api_key="test")
    llm._client = anthropic.Anthropic(api_key="test", http_client=httpx.Client(transport=httpx.MockTransport(handler)))
    return llm


def test_parse_sends_cached_system_and_schema():
    seen: list = []
    reply = {"keywords": ["soliq"], "route": "ANY", "since_days": None, "sector_codes": ["tax"]}
    out = make_llm(reply, seen).parse(model="claude-haiku-5-5", system="ҚОИДАЛАР", content="савол", output_type=QueryPlanOut)
    assert out == QueryPlanOut(**reply)
    body = seen[0]
    assert body["model"] == "claude-haiku-5-5"
    assert body["system"][0]["cache_control"] == {"type": "ephemeral"}
    assert body["output_config"]["format"]["type"] == "json_schema"
    assert "keywords" in json.dumps(body["output_config"]["format"]["schema"])


@pytest.mark.parametrize("model_type", [ClassifyOut, DetailedOut])
def test_schemas_are_accepted_by_sdk(model_type):
    seen: list = []
    sample = {
        ClassifyOut: {"sector_codes": [], "title": "", "kind": "", "number": "", "doc_date": None, "effective": "", "authority": "", "discussion_end": None},
        DetailedOut: {"passport": [{"key": "hujjat", "value": "x"}], "sections": [{"key": "qisqacha", "paragraphs": ["Гап."]}]},
    }[model_type]
    out = make_llm(sample, seen).parse(model="m", system="s", content="c", output_type=model_type)
    assert isinstance(out, model_type)


def test_missing_key_is_reported():
    with pytest.raises(AIUnavailable):
        ClaudeLLM(api_key="")
