import pytest
from google.genai import errors

import llm


class FakeModels:
    def __init__(self, exc=None, text="ok"):
        self.exc, self.text = exc, text

    def generate_content(self, **kwargs):
        if self.exc:
            raise self.exc
        return type("Response", (), {"text": self.text})()


def run(monkeypatch, exc=None, text="ok"):
    fake = FakeModels(exc, text)
    monkeypatch.setattr(llm.genai, "Client", lambda **kw: type("C", (), {"models": fake})())
    return llm.generate_text("prompt", "key", "gemini-3.8-flash", "system")


def test_success_returns_text(monkeypatch):
    assert run(monkeypatch, text=" Hello [Source 1] ") == "Hello [Source 1]"


@pytest.mark.parametrize(
    "exc, fragment",
    [
        (errors.ClientError(429, {"error": {"message": "quota"}}), "rate-limiting"),
        (errors.ClientError(400, {"error": {"message": "API key not valid"}}), "API key"),
        (errors.ClientError(404, {"error": {"message": "nf"}}), "not found"),
        (errors.ServerError(503, {"error": {"message": "x"}}), "temporarily unavailable"),
        (ConnectionError("boom"), "Could not reach Gemini"),
    ],
)
def test_errors_become_readable_messages(monkeypatch, exc, fragment):
    with pytest.raises(llm.LLMError, match=fragment):
        run(monkeypatch, exc=exc)


def test_empty_answer_is_an_error(monkeypatch):
    with pytest.raises(llm.LLMError, match="empty answer"):
        run(monkeypatch, text="   ")
