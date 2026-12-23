"""HTTP API tests against the seeded demo backend."""
from __future__ import annotations


def test_health(client):
    response = client.get("/api/health")
    assert response.status_code == 200
    body = response.json()
    assert body["status"] == "ok"
    assert body["version"] == "1.0.0"
    assert "Suyash Mauli Mane" in body["author"]
    assert body["db_mode"].startswith("demo")


def test_root_and_docs(client):
    assert client.get("/").json()["app"] == "AI Data Analyst Agent"
    assert client.get("/docs").status_code == 200


def test_schema_endpoint(client):
    response = client.get("/api/schema")
    assert response.status_code == 200
    names = {c["name"] for c in response.json()["collections"]}
    assert names == {"products", "customers", "orders"}
    orders = next(c for c in response.json()["collections"] if c["name"] == "orders")
    assert "items[].line_total" in " ".join(orders["fields"]) or any(
        "line_total" in f for f in orders["fields"]
    )


def test_query_endpoint_happy_path_returns_pipeline_used(client):
    response = client.post("/api/query", json={"question": "Which product category generated the most revenue?"})
    assert response.status_code == 200
    body = response.json()
    assert body["success"] is True
    assert body["answer"]
    assert body["table"] and body["chart"]
    assert body["collection_used"] == "orders"
    assert isinstance(body["pipeline_used"], list) and len(body["pipeline_used"]) >= 2
    assert "$limit" in body["pipeline_used"][-1]
    assert body["provider"] == "mock"


def test_query_endpoint_rejects_empty_question(client):
    response = client.post("/api/query", json={"question": "   "})
    assert response.status_code == 422


def test_query_endpoint_returns_503_when_db_unavailable():
    from fastapi.testclient import TestClient

    from app.db.mongo import DatabaseUnavailableError
    from app.main import app, get_db_dep

    def _down():
        raise DatabaseUnavailableError("MongoDB unreachable")

    app.dependency_overrides[get_db_dep] = _down
    try:
        with TestClient(app) as tc:
            resp = tc.get("/api/health")
            assert resp.status_code == 503
            assert "unreachable" in resp.json()["detail"].lower()
    finally:
        app.dependency_overrides.clear()


def test_seed_requires_confirm(client):
    response = client.post("/api/seed", json={"confirm": False})
    assert response.status_code == 400
    response = client.post("/api/seed", json={"confirm": True})
    assert response.status_code == 200
    counts = response.json()["seeded"]
    assert counts["orders"] > 3000 and counts["products"] == 120 and counts["customers"] == 220
