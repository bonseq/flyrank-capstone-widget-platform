"""Exercise the running stage-2 API without printing credentials or tokens."""

import os

import httpx2 as httpx
from dotenv import dotenv_values


def main():
    environment = {**dotenv_values(".env"), **os.environ}
    base_url = environment.get("SMOKE_BASE_URL", "http://localhost:8000")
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
                "title": "Smoke temporal",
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
            updated = client.patch(path, headers=headers["a"], json={"title": "Actualizado"})
            assert updated.status_code == 200
            assert client.get(path, headers=headers["a"]).json()["title"] == "Actualizado"
        finally:
            assert client.delete(path, headers=headers["a"]).status_code == 204
        assert client.get(path, headers=headers["a"]).status_code == 404
    print("health=200; sin token=401; login A/B=200; crear=201; consultar/editar=200")
    print("acceso cruzado GET/PATCH/DELETE=404; eliminar=204; eliminado=404")
    print("Smoke de etapa 2: OK")


if __name__ == "__main__":
    main()
