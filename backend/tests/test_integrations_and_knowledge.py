from tests.conftest import register_and_login


def test_knowledge_upload_search_and_delete(client):
    headers = register_and_login(client, "kbuser@example.com")

    content = (
        "Enterprise Warranty Policy: All Enterprise customers receive 24/7 priority support "
        "and a 99.95% uptime SLA guarantee with service credits for qualifying downtime."
    )
    upload = client.post(
        "/api/knowledge/upload",
        headers=headers,
        files={"file": ("warranty_policy.txt", content.encode("utf-8"), "text/plain")},
    )
    assert upload.status_code == 201, upload.text
    doc_id = upload.json()["id"]
    assert upload.json()["chunk_count"] >= 1

    search = client.post(
        "/api/knowledge/search",
        headers=headers,
        json={"query": "Enterprise warranty uptime SLA guarantee", "top_k": 3},
    )
    assert search.status_code == 200
    results = search.json()["results"]
    assert len(results) >= 1
    assert any(r["source_document"] == "warranty_policy.txt" for r in results)

    del_resp = client.delete(f"/api/knowledge/documents/{doc_id}", headers=headers)
    assert del_resp.status_code == 204


def test_integrations_mask_secrets_and_analytics_reflect_db(client):
    headers = register_and_login(client, "intuser@example.com")
    create_resp = client.post(
        "/api/integrations",
        headers=headers,
        json={
            "provider": "openai",
            "name": "Custom OpenAI",
            "description": "Test OpenAI connector",
            "config_public": {"model": "gpt-4o-mini"},
            "secrets": {"api_key": "sk-super-secret-value-12345"},
        },
    )
    assert create_resp.status_code == 201
    body = create_resp.json()
    assert body["has_secrets"] is True
    assert "api_key" in body["secret_keys_configured"]
    assert "sk-super-secret" not in str(body)

    analytics = client.get("/api/analytics/dashboard", headers=headers)
    assert analytics.status_code == 200
    data = analytics.json()
    assert data["total_workflows"] >= 1
    assert len(data["execution_trend"]) == 7
