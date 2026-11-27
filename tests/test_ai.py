from types import SimpleNamespace

import httpx

from app.services import ai_engine


def make_incident():
    return SimpleNamespace(
        id=999,
        http_status=500,
        error_message="Internal Server Error",
        response_time_ms=1200,
    )


def test_ollama_success(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "message": {
                    "content": (
                        '{"root_cause":"Server failure",'
                        '"confidence":0.8,'
                        '"recommendation":"Inspect server logs."}'
                    )
                }
            }

    monkeypatch.setattr(
        ai_engine.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(),
    )

    result = ai_engine.analyze_incident(make_incident())

    assert result["analysis_type"] == "ollama_llm"
    assert result["root_cause"] == "Server failure"
    assert result["requires_human_approval"] is True


def test_ollama_unavailable_uses_fallback(monkeypatch):
    def raise_connection_error(*args, **kwargs):
        raise httpx.ConnectError("Ollama unavailable")

    monkeypatch.setattr(
        ai_engine.httpx,
        "post",
        raise_connection_error,
    )

    result = ai_engine.analyze_incident(make_incident())

    assert result["analysis_type"] == "evidence_based"
    assert result["root_cause"] == "Server-side failure"
    assert result["requires_human_approval"] is True


def test_invalid_json_uses_fallback(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {"message": {"content": "invalid json"}}

    monkeypatch.setattr(
        ai_engine.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(),
    )

    result = ai_engine.analyze_incident(make_incident())

    assert result["analysis_type"] == "evidence_based"
    assert result["requires_human_approval"] is True


def test_invalid_confidence_uses_fallback(monkeypatch):
    class FakeResponse:
        def raise_for_status(self):
            pass

        def json(self):
            return {
                "message": {
                    "content": (
                        '{"root_cause":"Unknown",'
                        '"confidence":2.0,'
                        '"recommendation":"Investigate."}'
                    )
                }
            }

    monkeypatch.setattr(
        ai_engine.httpx,
        "post",
        lambda *args, **kwargs: FakeResponse(),
    )

    result = ai_engine.analyze_incident(make_incident())

    assert result["analysis_type"] == "evidence_based"
    assert result["requires_human_approval"] is True
