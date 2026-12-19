from unittest.mock import AsyncMock, patch

import pytest

from tests.conftest import register_and_login


def test_generate_workflow_without_api_key_returns_503(client):
    headers = register_and_login(client, "nokey@example.com")
    resp = client.post(
        "/api/ai/generate-workflow",
        headers=headers,
        json={"prompt": "When a customer submits a support request, classify priority and notify support."},
    )
    assert resp.status_code == 503
    assert "openai" in resp.json()["error"]["message"].lower()


def test_generate_workflow_rejects_malformed_ai_output(client):
    headers = register_and_login(client, "malformed@example.com")
    with patch("app.ai.workflow_generator.get_owner_openai_key", return_value="sk-fake-test"), \
         patch("app.ai.llm_client.OpenAIClient.generate_json", new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = {"name": "Bad Output", "nodes": [{"bad": "shape"}]}
        resp = client.post(
            "/api/ai/generate-workflow",
            headers=headers,
            json={"prompt": "Build an automated support escalation workflow for billing issues."},
        )
    assert resp.status_code == 422
    assert resp.json()["error"]["code"] == "invalid_ai_workflow"


def test_generate_workflow_accepts_valid_ai_output(client):
    headers = register_and_login(client, "validai@example.com")
    valid_payload = {
        "name": "Support Triage Flow",
        "description": "AI triage flow",
        "trigger_type": "webhook",
        "tags": ["support"],
        "nodes": [
            {"id": "trig", "type": "trigger", "label": "Webhook", "position_x": 0, "position_y": 0, "config": {}},
            {"id": "end", "type": "end", "label": "End", "position_x": 260, "position_y": 0, "config": {}},
        ],
        "edges": [{"id": "e1", "source": "trig", "target": "end"}],
    }
    with patch("app.ai.workflow_generator.get_owner_openai_key", return_value="sk-fake-test"), \
         patch("app.ai.llm_client.OpenAIClient.generate_json", new_callable=AsyncMock) as mock_gen:
        mock_gen.return_value = valid_payload
        resp = client.post(
            "/api/ai/generate-workflow",
            headers=headers,
            json={"prompt": "Create a webhook workflow that triggers and completes."},
        )
    assert resp.status_code == 200
    body = resp.json()
    assert body["validation"]["valid"] is True
    assert body["workflow"]["name"] == "Support Triage Flow"


def test_unregistered_tool_rejected(client):
    headers = register_and_login(client, "toolsec@example.com")
    resp = client.post(
        "/api/ai/execute-tool",
        headers=headers,
        json={"tool_name": "run_shell_command", "arguments": {"cmd": "ls"}},
    )
    assert resp.status_code == 403
