from types import SimpleNamespace

import pytest

from app.ai.llm import ANSWER_SCHEMA, GroqLLM, LLMError
from app.ai.retrieval import Passage


def fake(llm, content, finish="stop"):
    calls = []

    def create(**kwargs):
        calls.append(kwargs)
        message = SimpleNamespace(content=content)
        return SimpleNamespace(choices=[SimpleNamespace(message=message, finish_reason=finish)])

    llm.client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    return calls


PASSAGE = Passage(7, "Haemoglobin carries oxygen.", 1.0, "Guide", "Team", "", "", "1", 1)


def test_request_uses_the_model_and_a_strict_schema():
    llm = GroqLLM("test-key", "openai/gpt-oss-120b")
    calls = fake(llm, '{"supported": true, "answer": "It carries oxygen.", "cited": [7]}')
    assert llm.answer("What is it?", [PASSAGE], [], "en")["cited"] == [7]
    sent = calls[0]
    assert sent["model"] == "openai/gpt-oss-120b"
    assert sent["response_format"]["json_schema"] == {"name": "answer", "strict": True, "schema": ANSWER_SCHEMA}


@pytest.mark.parametrize("content,finish", [("not json", "stop"), ('{"a":1}', "length"), ("", "stop")])
def test_bad_replies_become_errors(content, finish):
    llm = GroqLLM("test-key", "openai/gpt-oss-120b")
    fake(llm, content, finish)
    with pytest.raises(LLMError):
        llm.answer("q", [PASSAGE], [], "en")
