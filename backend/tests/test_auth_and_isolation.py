from tests.conftest import register_and_login


def test_auth_flow_and_user_isolation(client):
    headers_a = register_and_login(client, "alice@example.com", name="Alice")
    headers_b = register_and_login(client, "bob@example.com", name="Bob")

    me_a = client.get("/api/auth/me", headers=headers_a)
    assert me_a.status_code == 200
    assert me_a.json()["email"] == "alice@example.com"

    # Reject unauthenticated requests
    assert client.get("/api/workflows").status_code == 401

    # Alice creates a workflow
    create_resp = client.post(
        "/api/workflows",
        headers=headers_a,
        json={
            "name": "Alice Private Flow",
            "description": "Only Alice should see this",
            "nodes": [{"id": "t1", "type": "trigger", "label": "Start"}],
            "edges": [],
        },
    )
    assert create_resp.status_code == 201
    wf_id = create_resp.json()["id"]

    # Bob cannot view, update, or delete Alice's workflow
    assert client.get(f"/api/workflows/{wf_id}", headers=headers_b).status_code == 404
    assert client.put(f"/api/workflows/{wf_id}", headers=headers_b, json={"name": "Hacked"}).status_code == 404
    assert client.delete(f"/api/workflows/{wf_id}", headers=headers_b).status_code == 404


def test_invalid_login_rejected(client):
    resp = client.post("/api/auth/login", json={"email": "nobody@example.com", "password": "wrong"})
    assert resp.status_code == 401
