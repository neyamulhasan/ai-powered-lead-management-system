def _sample_payload(**overrides):
    data = {
        "name": "Jane Doe",
        "email": "jane@acme.com",
        "phone": "+1-555-0199",
        "company": "Acme Inc",
        "message": "We need an enterprise demo this week.",
    }
    data.update(overrides)
    return data


def test_create_and_get_lead(client):
    res = client.post("/api/leads", json=_sample_payload())
    assert res.status_code == 201
    body = res.json()
    lead = body["lead"]
    assert lead["name"] == "Jane Doe"
    assert lead["email"] == "jane@acme.com"
    assert lead["status"] == "New"

    get_res = client.get(f"/api/leads/{lead['id']}")
    assert get_res.status_code == 200
    assert get_res.json()["id"] == lead["id"]


def test_list_search_and_filter_leads(client):
    client.post("/api/leads", json=_sample_payload(name="Alice", company="Alpha", email="a@alpha.io"))
    second = client.post(
        "/api/leads",
        json=_sample_payload(name="Bob", company="Beta", email="b@beta.io", status="Qualified"),
    ).json()["lead"]

    all_res = client.get("/api/leads")
    assert all_res.status_code == 200
    assert all_res.json()["total"] == 2

    search_res = client.get("/api/leads", params={"search": "Beta"})
    assert search_res.status_code == 200
    assert search_res.json()["total"] == 1
    assert search_res.json()["items"][0]["id"] == second["id"]

    status_res = client.get("/api/leads", params={"status": "Qualified"})
    assert status_res.status_code == 200
    assert status_res.json()["total"] == 1
    assert status_res.json()["items"][0]["name"] == "Bob"


def test_update_lead_and_status(client):
    created = client.post("/api/leads", json=_sample_payload()).json()["lead"]
    lead_id = created["id"]

    put_res = client.put(
        f"/api/leads/{lead_id}",
        json={"name": "Jane Updated", "company": "Acme Global", "phone": None},
    )
    assert put_res.status_code == 200
    assert put_res.json()["name"] == "Jane Updated"
    assert put_res.json()["company"] == "Acme Global"
    assert put_res.json()["phone"] is None

    patch_res = client.patch(f"/api/leads/{lead_id}/status", json={"status": "Contacted"})
    assert patch_res.status_code == 200
    assert patch_res.json()["status"] == "Contacted"


def test_search_escapes_sql_wildcards(client):
    client.post("/api/leads", json=_sample_payload(name="Regular Lead", message="Standard inquiry"))
    client.post("/api/leads", json=_sample_payload(name="Discount Lead", email="d@example.com", message="100% ready"))

    res = client.get("/api/leads", params={"search": "100%"})
    assert res.status_code == 200
    assert res.json()["total"] == 1
    assert res.json()["items"][0]["name"] == "Discount Lead"


def test_delete_lead(client):
    created = client.post("/api/leads", json=_sample_payload()).json()["lead"]
    lead_id = created["id"]

    del_res = client.delete(f"/api/leads/{lead_id}")
    assert del_res.status_code == 204

    missing_res = client.get(f"/api/leads/{lead_id}")
    assert missing_res.status_code == 404


def test_invalid_input_returns_422(client):
    bad_email = client.post("/api/leads", json=_sample_payload(email="not-an-email"))
    assert bad_email.status_code == 422

    blank_name = client.post("/api/leads", json=_sample_payload(name="   "))
    assert blank_name.status_code == 422

    blank_message = client.post("/api/leads", json=_sample_payload(message="   "))
    assert blank_message.status_code == 422

    created = client.post("/api/leads", json=_sample_payload()).json()["lead"]
    bad_status = client.patch(f"/api/leads/{created['id']}/status", json={"status": "Unknown"})
    assert bad_status.status_code == 422


def test_missing_lead_returns_404(client):
    assert client.get("/api/leads/9999").status_code == 404
    assert client.put("/api/leads/9999", json={"name": "No One"}).status_code == 404
    assert client.patch("/api/leads/9999/status", json={"status": "Closed"}).status_code == 404
    assert client.delete("/api/leads/9999").status_code == 404


def test_dashboard_stats(client):
    client.post("/api/leads", json=_sample_payload(status="New"))
    client.post("/api/leads", json=_sample_payload(status="Qualified", email="q@example.com"))

    res = client.get("/api/dashboard/stats")
    assert res.status_code == 200
    stats = res.json()
    assert stats["total_leads"] == 2
    assert stats["by_status"]["New"] == 1
    assert stats["by_status"]["Qualified"] == 1
    assert stats["by_status"]["Contacted"] == 0
    assert stats["by_status"]["Closed"] == 0
    assert stats["by_temperature"]["Unanalyzed"] == 2
