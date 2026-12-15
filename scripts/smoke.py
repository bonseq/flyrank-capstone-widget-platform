"""Exercise the running API without printing credentials or tokens."""

import os
import time
from urllib.parse import urlencode

import httpx2 as httpx
from dotenv import dotenv_values


def main():
    environment = {**dotenv_values(".env"), **os.environ}
    base_url = environment.get("SMOKE_BASE_URL", "http://localhost:8000")
    demo_origin = f"http://localhost:{environment.get('DEMO_PORT', '5500')}"
    with httpx.Client(base_url=base_url, timeout=10) as client:
        health = client.get("/health")
        assert health.status_code == 200, health.status_code
        assert client.get("/api/widgets").status_code == 401
        headers = {}
        for tenant in ("a", "b"):
            response = client.post(
                "/api/auth/login",
                json={
                    "email": f"admin.{tenant}@example.com",
                    "password": environment[f"DEMO_PASSWORD_{tenant.upper()}"],
                },
            )
            assert response.status_code == 200, f"Login {tenant}: {response.status_code}"
            headers[tenant] = {"Authorization": f"Bearer {response.json()['access_token']}"}
        created = client.post(
            "/api/widgets",
            headers=headers["a"],
            json={
                "title": "Temporary smoke test",
                "fields": [{"name": "email", "label": "Email", "type": "email"}],
            },
        )
        assert created.status_code == 201, created.status_code
        path = f"/api/widgets/{created.json()['id']}"
        try:
            assert client.get(path, headers=headers["a"]).status_code == 200
            assert client.get(path, headers=headers["b"]).status_code == 404
            assert (
                client.patch(path, headers=headers["b"], json={"title": "Attack"}).status_code
                == 404
            )
            assert client.delete(path, headers=headers["b"]).status_code == 404
            updated = client.patch(path, headers=headers["a"], json={"title": "Updated"})
            assert updated.status_code == 200
            assert client.get(path, headers=headers["a"]).json()["title"] == "Updated"
        finally:
            assert client.delete(path, headers=headers["a"]).status_code == 204
        assert client.get(path, headers=headers["a"]).status_code == 404
    print("health=200; no token=401; login A/B=200; create=201; read/update=200")
    print("cross-tenant GET/PATCH/DELETE=404; delete=204; deleted=404")
    print("Stage 2 smoke test: OK")
    with httpx.Client(base_url=base_url, timeout=10) as client:
        login = client.post(
            "/api/auth/login",
            json={
                "email": "admin.a@example.com",
                "password": environment["DEMO_PASSWORD_A"],
            },
        )
        assert login.status_code == 200
        owner = {"Authorization": "Bearer " + login.json()["access_token"]}
        widgets = client.get("/api/widgets?limit=100", headers=owner).json()["items"]
        widget = next((item for item in widgets if item["title"] == "Integration smoke test"), None)
        if widget is None:
            created = client.post(
                "/api/widgets",
                headers=owner,
                json={
                    "title": "Integration smoke test",
                    "fields": [
                        {"name": "name", "label": "Name"},
                        {"name": "email", "label": "Email", "type": "email"},
                    ],
                },
            )
            assert created.status_code == 201
            widget = created.json()
        path = "/public/widgets/" + widget["public_id"] + "/submissions"
        preflight = client.options(
            path,
            headers={
                "Origin": demo_origin,
                "Access-Control-Request-Method": "POST",
                "Access-Control-Request-Headers": "Content-Type, Idempotency-Key",
            },
        )
        assert preflight.status_code == 200
        assert preflight.headers["access-control-allow-origin"] == "*"
        public_headers = {
            "Origin": demo_origin,
            "Idempotency-Key": "smoke-stage-6-english-v2",
        }
        payload = {"data": {"name": "Integration smoke test", "email": "smoke@example.com"}}
        accepted = client.post(path, headers=public_headers, json=payload)
        assert accepted.status_code in {200, 201}
        assert accepted.headers["access-control-allow-origin"] == "*"
        replay = client.post(path, headers=public_headers, json=payload)
        assert replay.status_code == 200
        assert replay.json()["id"] == accepted.json()["id"]
        dashboard = "/api/widgets/" + widget["id"]
        leads = client.get(dashboard + "/submissions", headers=owner).json()
        assert any(lead["id"] == accepted.json()["id"] for lead in leads["items"])
        stats = client.get(dashboard + "/stats", headers=owner).json()
        assert stats["total"] >= 1
        for _ in range(20):
            jobs = client.get(dashboard + "/jobs", headers=owner).json()
            job = next(item for item in jobs if item["submission_id"] == accepted.json()["id"])
            if job["status"] in {"succeeded", "failed"}:
                break
            time.sleep(0.25)
        if environment.get("NOTIFICATION_MODE", "console") == "console":
            assert job["status"] == "succeeded", f"Unexpected notification state: {job['status']}"
        print("CORS preflight=200; public response allows the demo origin")
        print("capture=2xx; replay=200; same lead; dashboard=200; total=" + str(stats["total"]))
        print("notification=" + job["status"] + "; attempts=" + str(job["attempts"]))
        demo = next(
            (item for item in widgets if item["is_active"] and item["title"] != widget["title"]),
            widget,
        )
        print(
            f"Demo: {demo_origin}/?"
            + urlencode(
                {"widget": demo["public_id"], "api": environment.get("PUBLIC_BASE_URL", base_url)}
            )
        )
    print("Stages 3–6 smoke test: OK")


if __name__ == "__main__":
    main()
