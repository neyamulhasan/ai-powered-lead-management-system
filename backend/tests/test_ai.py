import json

import httpx

from app.core.config import Settings
from app.main import app
from app.services.ai_service import GeminiAIService, get_ai_service


def _settings_with_key() -> Settings:
    return Settings(GEMINI_API_KEY="test-gemini-key", GEMINI_MODEL="gemini-2.5-flash")


def _sample_lead_payload(**overrides):
    data = {
        "name": "Sarah Connor",
        "email": "sarah@skynet.io",
        "phone": "+1-555-0142",
        "company": "Cyberdyne",
        "message": "Looking to deploy an enterprise plan for 200 seats next month.",
    }
    data.update(overrides)
    return data


def _mock_gemini_client(handler) -> httpx.Client:
    return httpx.Client(transport=httpx.MockTransport(handler))


def test_gemini_success_creates_lead_and_stores_analysis(client):
    def handler(request: httpx.Request) -> httpx.Response:
        assert request.headers["x-goog-api-key"] == "test-gemini-key"
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "lead_temperature": "Hot",
                                            "summary": "Enterprise buyer seeking 200 seats next month.",
                                            "recommended_action": "Schedule an enterprise demo within 24 hours.",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    service = GeminiAIService(settings=_settings_with_key(), http_client=_mock_gemini_client(handler))
    app.dependency_overrides[get_ai_service] = lambda: service

    res = client.post("/api/leads", json=_sample_lead_payload())
    assert res.status_code == 201
    body = res.json()
    assert body["ai_analysis"]["status"] == "succeeded"
    assert body["lead"]["status"] == "New"  # AI never mutates business status
    assert body["lead"]["latest_analysis"]["temperature"] == "Hot"
    assert "200 seats" in body["lead"]["latest_analysis"]["summary"]

    stats = client.get("/api/dashboard/stats").json()
    assert stats["by_temperature"]["Hot"] == 1


def test_gemini_failure_does_not_block_lead_creation_and_supports_retry(client):
    call_count = 0

    def handler(_request: httpx.Request) -> httpx.Response:
        nonlocal call_count
        call_count += 1
        if call_count == 1:
            return httpx.Response(429, json={"error": {"message": "Rate limit exceeded"}})
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "lead_temperature": "Warm",
                                            "summary": "Lead wants product information.",
                                            "recommended_action": "Send follow-up email with deck.",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    service = GeminiAIService(settings=_settings_with_key(), http_client=_mock_gemini_client(handler))
    app.dependency_overrides[get_ai_service] = lambda: service

    # First attempt fails (429), but lead is still created!
    create_res = client.post("/api/leads", json=_sample_lead_payload())
    assert create_res.status_code == 201
    body = create_res.json()
    lead_id = body["lead"]["id"]
    assert body["ai_analysis"]["status"] == "failed"
    assert "rate limit" in body["ai_analysis"]["detail"].lower()
    assert body["lead"]["latest_analysis"] is None

    # Lead persists in DB
    assert client.get(f"/api/leads/{lead_id}").status_code == 200

    # Retry succeeds
    retry_res = client.post(f"/api/leads/{lead_id}/analyze")
    assert retry_res.status_code == 200
    assert retry_res.json()["analysis"]["temperature"] == "Warm"
    assert retry_res.json()["lead"]["latest_analysis"]["temperature"] == "Warm"


def test_gemini_timeout_and_invalid_json_handled_safely(client):
    def timeout_handler(_request: httpx.Request) -> httpx.Response:
        raise httpx.ReadTimeout("Timed out")

    timeout_service = GeminiAIService(
        settings=_settings_with_key(),
        http_client=_mock_gemini_client(timeout_handler),
    )
    app.dependency_overrides[get_ai_service] = lambda: timeout_service

    res_timeout = client.post("/api/leads", json=_sample_lead_payload())
    assert res_timeout.status_code == 201
    lead_id = res_timeout.json()["lead"]["id"]
    assert res_timeout.json()["ai_analysis"]["status"] == "failed"
    assert "timed out" in res_timeout.json()["ai_analysis"]["detail"].lower()

    # Invalid JSON from Gemini on retry
    def bad_json_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={"candidates": [{"content": {"parts": [{"text": "not valid json {"}]}}]},
        )

    bad_json_service = GeminiAIService(
        settings=_settings_with_key(),
        http_client=_mock_gemini_client(bad_json_handler),
    )
    app.dependency_overrides[get_ai_service] = lambda: bad_json_service

    retry_bad = client.post(f"/api/leads/{lead_id}/analyze")
    assert retry_bad.status_code == 502
    assert "malformed json" in retry_bad.json()["detail"].lower()

    # Invalid temperature enum from Gemini
    def bad_schema_handler(_request: httpx.Request) -> httpx.Response:
        return httpx.Response(
            200,
            json={
                "candidates": [
                    {
                        "content": {
                            "parts": [
                                {
                                    "text": json.dumps(
                                        {
                                            "lead_temperature": "Scorching",
                                            "summary": "Looks great.",
                                            "recommended_action": "Call now.",
                                        }
                                    )
                                }
                            ]
                        }
                    }
                ]
            },
        )

    bad_schema_service = GeminiAIService(
        settings=_settings_with_key(),
        http_client=_mock_gemini_client(bad_schema_handler),
    )
    app.dependency_overrides[get_ai_service] = lambda: bad_schema_service

    retry_schema = client.post(f"/api/leads/{lead_id}/analyze")
    assert retry_schema.status_code == 502
    assert "schema validation" in retry_schema.json()["detail"].lower()
