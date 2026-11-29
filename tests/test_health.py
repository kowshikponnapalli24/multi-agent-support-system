from fastapi.testclient import TestClient
from app.main import app

client = TestClient(app)

def test_root():
    response = client.get("/")
    assert response.status_code == 200
    assert response.json()["status"] == "running"

def test_health():
    assert client.get("/health").json()["status"] == "healthy"

def test_chat_requires_auth():
    response = client.post("/api/v1/chat", json={"message": "hello"})
    assert response.status_code == 401

def test_retrieval_contract():
    from app.agents.nodes import knowledge_base
    result = knowledge_base.search("return policy refund", top_k=3)
    assert "relevant" in result and "mode" in result and "threshold" in result
    assert result["mode"] in {"sentence_transformers_cosine", "lexical_fallback"}
    if result["relevant"]:
        assert result["matches"]
        assert result["matches"][0]["score"] >= result["threshold"]
