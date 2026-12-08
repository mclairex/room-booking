import pytest
from fastapi.testclient import TestClient
from sqlalchemy.exc import IntegrityError, OperationalError

from app.core.security import create_access_token
from app.db.session import get_db
from app.main import app


@pytest.mark.parametrize("body", [
    {"name": "Pessoa", "email": "valid@example.com", "password": "secr3t"},
    {"name": "Pessoa", "email": "invalid", "password": "SecretPassword123!"},
    {"name": "Pessoa", "email": "valid@example.com", "password": {"secret": "SecretPassword123!"}},
    {"name": "Pessoa", "email": "valid@example.com", "password": "SecretPassword123!", "token": "private-token-value"},
])
def test_validation_does_not_echo_input_or_context(body):
    with TestClient(app) as client:
        response = client.post("/auth/register", json=body)
    assert response.status_code == 422
    assert "SecretPassword123!" not in response.text
    assert "secr3t" not in response.text
    assert "private-token-value" not in response.text
    for issue in response.json()["detail"]:
        assert set(issue) == {"loc", "msg", "type"}
        assert not issue["msg"].startswith("Value error")


def test_malformed_json_is_redacted_and_explained_in_portuguese():
    with TestClient(app) as client:
        response = client.post(
            "/auth/register", content='{"password":"private-password",',
            headers={"Content-Type": "application/json"},
        )
    assert response.status_code == 422
    assert "private-password" not in response.text
    assert response.json()["detail"][0]["msg"] == "O corpo da requisição deve conter um JSON válido."


def test_error_responses_preserve_authentication_and_method_headers():
    with TestClient(app) as client:
        unauthorized = client.get("/auth/me")
        unsupported = client.get("/auth/register")
        missing = client.get("/does-not-exist")
    assert unauthorized.status_code == 401
    assert unauthorized.headers["WWW-Authenticate"] == "Bearer"
    assert unsupported.status_code == 405
    assert unsupported.headers["Allow"] == "POST"
    assert unsupported.json() == {"detail": "Método não permitido."}
    assert missing.status_code == 404
    assert missing.json() == {"detail": "Recurso não encontrado."}


@pytest.mark.parametrize("error,status", [
    (OperationalError("SELECT private", {"password": "private-password"}, RuntimeError("private-driver-detail")), 503),
    (IntegrityError("INSERT private", {"password": "private-password"}, RuntimeError("private-driver-detail")), 500),
    (RuntimeError("private-password"), 500),
])
def test_unexpected_errors_do_not_expose_details_or_log_secrets(error, status, caplog):
    def fail_database():
        raise error

    app.dependency_overrides[get_db] = fail_database
    try:
        with TestClient(app) as client:
            response = client.post("/auth/register", json={
                "name": "Pessoa", "email": "valid@example.com", "password": "Example123!",
            })
    finally:
        del app.dependency_overrides[get_db]
    assert response.status_code == status
    assert set(response.json()) == {"detail"}
    for secret in ("private-password", "private-driver-detail", "SELECT private", "INSERT private"):
        assert secret not in response.text
        assert secret not in caplog.text


def test_out_of_range_jwt_subject_is_rejected_before_querying_database():
    class UnusedDatabase:
        def get(self, *args):
            pytest.fail("Um identificador fora do INTEGER não deve chegar ao banco")

    app.dependency_overrides[get_db] = lambda: UnusedDatabase()
    try:
        with TestClient(app) as client:
            response = client.get("/auth/me", headers={
                "Authorization": f"Bearer {create_access_token(2147483648)}",
            })
    finally:
        del app.dependency_overrides[get_db]
    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_openapi_matches_redacted_validation_contract():
    schema = app.openapi()["components"]["schemas"]["ValidationIssue"]
    assert set(schema["properties"]) == {"loc", "msg", "type"}
    operation = app.openapi()["paths"]["/auth/register"]["post"]
    assert {"422", "500", "503"} <= set(operation["responses"])
