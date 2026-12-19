from fastapi.testclient import TestClient

from app.main import app


client = TestClient(app)


def test_root_and_health_endpoints_report_service_status():
    root = client.get("/")
    health = client.get("/api/health")

    assert root.status_code == 200
    assert root.json() == {"service": "AI Continuity", "status": "online"}
    assert health.status_code == 200
    assert health.json() == {"status": "ok", "service": "ai-continuity"}


def test_analyze_endpoint_returns_dependency_findings():
    response = client.post(
        "/api/analyze",
        json={
            "dependencies": [
                {
                    "application": "Customer Support AI",
                    "provider": "Provider A",
                    "model": "Model X",
                    "business_process": "Customer Support",
                    "annual_revenue_exposure": 2100000,
                    "criticality": "critical",
                }
            ]
        },
    )

    assert response.status_code == 200
    result = response.json()
    assert result["total_dependencies"] == 1
    assert result["critical_dependencies"] == 1
    assert any(
        finding["title"] == "No fallback provider configured"
        for finding in result["findings"]
    )


def test_analyze_endpoint_rejects_negative_revenue_exposure():
    response = client.post(
        "/api/analyze",
        json={
            "dependencies": [
                {
                    "application": "Sales AI",
                    "provider": "Provider A",
                    "model": "Model X",
                    "business_process": "Sales",
                    "annual_revenue_exposure": -1,
                    "criticality": "high",
                }
            ]
        },
    )

    assert response.status_code == 422
