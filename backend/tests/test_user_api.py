import pytest
from alembic import command
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.db.session import get_db
from app.main import app
from app.models.user import User
from app.schemas.user import UserCreate
from app.services.auth import create_admin_user


@pytest.fixture
def user_client(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    def override_get_db():
        with Session(connection) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        del app.dependency_overrides[get_db]


def login_headers(client, email="joao@example.com", password="Example123!"):
    response = client.post("/auth/login", json={"email": email, "password": password})
    assert response.status_code == 200
    return {"Authorization": f"Bearer {response.json()['access_token']}"}


@pytest.fixture
def admin(user_client, database):
    connection, _ = database
    with Session(connection) as session:
        admin = create_admin_user(
            session,
            UserCreate(name="João Silva", email="joao@example.com", password="Example123!"),
        )
        admin_id = admin.id
    return admin_id, login_headers(user_client)


@pytest.fixture
def regular_user(user_client):
    data = {"name": "Maria Souza", "email": "maria@example.com", "password": "Example123!"}
    response = user_client.post("/auth/register", json=data)
    assert response.status_code == 201
    return response.json()["id"], login_headers(user_client, data["email"], data["password"])


def test_admin_can_list_users(user_client, admin, regular_user):
    admin_id, admin_headers = admin
    user_id, _ = regular_user

    response = user_client.get("/users", headers=admin_headers)

    assert response.status_code == 200
    data = response.json()
    assert [item["name"] for item in data] == ["João Silva", "Maria Souza"]
    assert {item["id"] for item in data} == {admin_id, user_id}
    for item in data:
        assert set(item) == {"id", "name", "email", "role", "created_at"}


def test_regular_user_cannot_list_users(user_client, regular_user):
    _, headers = regular_user

    response = user_client.get("/users", headers=headers)

    assert response.status_code == 403
    assert response.json() == {"detail": "Acesso restrito a administradores."}


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_list_users_requires_authentication(user_client, headers):
    response = user_client.get("/users", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_admin_can_promote_user_to_admin(user_client, database, admin, regular_user):
    _, admin_headers = admin
    user_id, _ = regular_user

    response = user_client.patch(
        f"/users/{user_id}/role", json={"role": "admin"}, headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["role"] == "admin"
    connection, _ = database
    with Session(connection) as session:
        assert session.get(User, user_id).role == "admin"


def test_admin_can_demote_another_admin(user_client, database, admin, regular_user):
    admin_id, admin_headers = admin
    user_id, user_headers = regular_user
    user_client.patch(f"/users/{user_id}/role", json={"role": "admin"}, headers=admin_headers)

    response = user_client.patch(
        f"/users/{user_id}/role", json={"role": "user"}, headers=admin_headers
    )

    assert response.status_code == 200
    assert response.json()["role"] == "user"


def test_admin_cannot_demote_self(user_client, admin):
    admin_id, admin_headers = admin

    response = user_client.patch(
        f"/users/{admin_id}/role", json={"role": "user"}, headers=admin_headers
    )

    assert response.status_code == 409
    assert response.json() == {
        "detail": "Não é possível alterar o próprio papel de administrador."
    }


# A proteção contra remover o último admin só é alcançável por uma corrida
# real entre duas requisições concorrentes (coberta em test_user_concurrency.py):
# em qualquer chamada sequencial isolada, a proteção de autorrebaixamento acima
# já impede que o sistema fique sem nenhum administrador.


def test_regular_user_cannot_change_roles(user_client, admin, regular_user):
    _, admin_headers = admin
    user_id, user_headers = regular_user

    response = user_client.patch(
        f"/users/{user_id}/role", json={"role": "admin"}, headers=user_headers
    )

    assert response.status_code == 403
    assert response.json() == {"detail": "Acesso restrito a administradores."}


def test_change_role_returns_not_found(user_client, admin):
    _, admin_headers = admin

    response = user_client.patch(
        "/users/999999/role", json={"role": "admin"}, headers=admin_headers
    )

    assert response.status_code == 404
    assert response.json() == {"detail": "Usuário não encontrado."}


def test_change_role_rejects_invalid_role(user_client, admin, regular_user):
    _, admin_headers = admin
    user_id, _ = regular_user

    response = user_client.patch(
        f"/users/{user_id}/role", json={"role": "owner"}, headers=admin_headers
    )

    assert response.status_code == 422


