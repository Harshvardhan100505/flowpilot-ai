from tests.conftest import register_and_login


def test_conditional_branch_and_demo_workflow_execution(client):
    headers = register_and_login(client, "runner@example.com")

    # Run demo support workflow via webhook endpoint with High-priority wording
    high_resp = client.post(
        "/api/executions/demo/support-webhook",
        headers=headers,
        json={
            "customer_email": "maya.patel@northstarlogistics.io",
            "subject": "Urgent production outage",
            "message": "Our production API is down and customers were charged twice.",
            "channel": "web_portal",
        },
    )
    assert high_resp.status_code == 200, high_resp.text
    ex = high_resp.json()
    assert ex["status"] == "succeeded"

    step_status = {s["node_key"]: s["status"] for s in ex["steps"]}
    assert step_status["priority_branch"] == "succeeded"
    assert step_status["notify_urgent"] == "succeeded"
    assert step_status["notify_standard"] == "skipped"

    urgent_step = next(s for s in ex["steps"] if s["node_key"] == "notify_urgent")
    assert urgent_step["output_data"]["delivery_mode"] == "mock"
    assert urgent_step["output_data"]["delivered_externally"] is False

    # Retry execution preserves lineage
    retry_resp = client.post(f"/api/executions/{ex['id']}/retry", headers=headers)
    assert retry_resp.status_code == 200
    assert retry_resp.json()["retry_of_execution_id"] == ex["id"]
    assert retry_resp.json()["status"] == "succeeded"


def test_failure_on_unreachable_api_is_recorded_and_not_faked(client):
    headers = register_and_login(client, "failtest@example.com")
    create_resp = client.post(
        "/api/workflows",
        headers=headers,
        json={
            "name": "Unavailable API Flow",
            "nodes": [
                {"id": "t1", "type": "trigger", "label": "Start"},
                {
                    "id": "api1",
                    "type": "api_request",
                    "label": "Call Bad Host",
                    "config": {"url": "http://127.0.0.1:9/unreachable", "method": "GET"},
                },
                {"id": "e1", "type": "end", "label": "Done"},
            ],
            "edges": [
                {"id": "edge1", "source": "t1", "target": "api1"},
                {"id": "edge2", "source": "api1", "target": "e1"},
            ],
        },
    )
    assert create_resp.status_code == 201
    wf_id = create_resp.json()["id"]

    run_resp = client.post("/api/executions/run", headers=headers, json={"workflow_id": wf_id})
    assert run_resp.status_code == 200
    ex = run_resp.json()
    assert ex["status"] == "failed"
    assert ex["error_message"] is not None
    # Verify blocked SSRF host or failed request is reported honestly
    assert "blocked" in ex["error_message"].lower() or "failed" in ex["error_message"].lower()
