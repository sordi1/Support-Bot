from fastapi.testclient import TestClient

from app.main import app

client = TestClient(app)


def test_health():
    resp = client.get("/health")
    assert resp.status_code == 200
    assert resp.json() == {"status": "ok"}


def test_chat_endpoint(monkeypatch):
    def fake_chat(session_id: str, message: str):
        assert session_id == "abc"
        assert message == "oi"
        return "resposta de teste", False

    monkeypatch.setattr("app.main.llm_chat", fake_chat)

    resp = client.post("/chat", json={"session_id": "abc", "message": "oi"})

    assert resp.status_code == 200
    data = resp.json()
    assert data["reply"] == "resposta de teste"
    assert data["escalated"] is False


def test_chat_endpoint_escalated(monkeypatch):
    def fake_chat(session_id: str, message: str):
        return "encaminhando para humano", True

    monkeypatch.setattr("app.main.llm_chat", fake_chat)

    resp = client.post("/chat", json={"session_id": "abc", "message": "quero falar com atendente"})

    assert resp.status_code == 200
    assert resp.json()["escalated"] is True


def test_telegram_webhook_ignores_update_without_message(monkeypatch):
    calls = []
    monkeypatch.setattr("app.main.llm_chat", lambda *a: calls.append(a) or ("", False))

    resp = client.post("/webhook/telegram", json={"update_id": 1})

    assert resp.status_code == 200
    assert resp.json() == {"ok": True}
    assert calls == []
