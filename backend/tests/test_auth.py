from tests.conftest import csrf, post


def test_signup_login_logout_refresh(client):
    created = post(client, "/api/auth/signup", {"name": "Ava Stone", "email": "ava@example.com", "password": "correct-horse"})
    assert created.status_code == 200
    assert created.json()["email"] == "ava@example.com"
    assert "access_token" in created.cookies
    assert "refresh_token" in created.cookies

    me = client.get("/api/auth/me")
    assert me.json()["user"]["name"] == "Ava Stone"

    client.post("/api/auth/logout", headers={"X-CSRF-Token": csrf_token(client)})
    assert client.get("/api/auth/me").json()["user"] is None

    logged = post(client, "/api/auth/login", {"email": "ava@example.com", "password": "correct-horse"})
    assert logged.status_code == 200
    refreshed = client.post("/api/auth/refresh", headers={"X-CSRF-Token": csrf_token(client)})
    assert refreshed.status_code == 200
    assert refreshed.json()["email"] == "ava@example.com"


def csrf_token(client) -> str:
    return client.cookies.get("csrf_token")


def test_wrong_password_is_generic(client):
    post(client, "/api/auth/signup", {"name": "Ava Stone", "email": "ava@example.com", "password": "correct-horse"})
    missing = post(client, "/api/auth/login", {"email": "missing@example.com", "password": "correct-horse"})
    wrong = post(client, "/api/auth/login", {"email": "ava@example.com", "password": "not-the-password"})
    assert missing.status_code == 401
    assert wrong.status_code == 401
    assert missing.json()["detail"] == wrong.json()["detail"]


def test_common_and_short_passwords(client):
    short = post(client, "/api/auth/signup", {"name": "Ava", "email": "ava@example.com", "password": "short"})
    common = post(client, "/api/auth/signup", {"name": "Ava", "email": "ava@example.com", "password": "password123"})
    bad_email = post(client, "/api/auth/signup", {"name": "Ava", "email": "not-an-email", "password": "correct-horse"})
    assert short.status_code == 400
    assert common.status_code == 400
    assert bad_email.status_code == 400


def test_rate_limit(client):
    statuses = []
    for index in range(6):
        response = post(client, "/api/auth/login", {"email": f"person{index}@example.com", "password": "correct-horse"})
        statuses.append(response.status_code)
    assert statuses[-1] == 429
    assert response.headers.get("retry-after")


def test_history_requires_login(client):
    assert client.get("/api/history").status_code == 401
    assert client.get("/api/audit/missing").status_code == 401


def test_user_cannot_read_another_users_audit(client):
    post(client, "/api/auth/signup", {"name": "Ava Stone", "email": "ava@example.com", "password": "correct-horse"})
    me = client.get("/api/auth/me").json()["user"]
    from app.db import SessionLocal
    from app.models import Audit, utcnow

    db = SessionLocal()
    db.add(
        Audit(
            id="audit-ava",
            user_id=me["id"],
            source_type="screenshot",
            summary_json='{"issues": 1, "by_type": {"low_contrast": 1}}',
            score=82,
            result_json='{"badge": "Estimated", "issues": [], "note": "Screenshot findings are estimates."}',
            created_at=utcnow(),
        )
    )
    db.commit()
    db.close()

    own = client.get("/api/audit/audit-ava")
    assert own.status_code == 200
    assert own.json()["score"] == 82

    client.post("/api/auth/logout", headers={"X-CSRF-Token": client.cookies.get("csrf_token")})
    post(client, "/api/auth/signup", {"name": "Bea Moss", "email": "bea@example.com", "password": "another-secret"})
    stolen = client.get("/api/audit/audit-ava")
    assert stolen.status_code == 404
    listing = client.get("/api/history")
    assert listing.status_code == 200
    assert listing.json()["audits"] == []
