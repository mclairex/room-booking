import pytest
from alembic import command
from fastapi import Depends, FastAPI
from fastapi.testclient import TestClient
from sqlalchemy.orm import Session

from app.core.dependencies import require_admin
from app.db.session import get_db
from app.models.user import User
from app.routers.auth import router as auth_router


@pytest.fixture
def admin_client(database):
    connection, config = database
    command.upgrade(config, "head")
    connection.commit()

    app = FastAPI()
    app.include_router(auth_router)

    def override_get_db():
        with Session(connection) as session:
            yield session

    app.dependency_overrides[get_db] = override_get_db

    @app.get("/admin-only")
    def admin_only(current_user: User = Depends(require_admin)):
        return {"id": current_user.id}

    with TestClient(app) as client:
        yield client


@pytest.fixture
def user_credentials(admin_client):
    registration = admin_client.post(
        "/auth/register",
        json={
            "name": "João Silva",
            "email": "joao@example.com",
            "password": "Example123!",
        },
    )
    assert registration.status_code == 201
    login = admin_client.post(
        "/auth/login",
        json={"email": "joao@example.com", "password": "Example123!"},
    )
    assert login.status_code == 200
    return registration.json()["id"], {
        "Authorization": f"Bearer {login.json()['access_token']}",
    }


@pytest.mark.parametrize("role,expected_status", [("admin", 200), ("user", 403)])
def test_admin_dependency_checks_database_role(
    admin_client, database, user_credentials, role, expected_status
):
    user_id, headers = user_credentials
    connection, _ = database
    with Session(connection) as session:
        user = session.get(User, user_id)
        user.role = role
        session.commit()

    response = admin_client.get("/admin-only", headers=headers)

    assert response.status_code == expected_status
    if expected_status == 200:
        assert response.json() == {"id": user_id}
    else:
        assert response.json() == {"detail": "Acesso restrito a administradores."}


@pytest.mark.parametrize("headers", [{}, {"Authorization": "Bearer invalid"}])
def test_admin_dependency_requires_authentication(admin_client, headers):
    response = admin_client.get("/admin-only", headers=headers)

    assert response.status_code == 401
    assert response.headers["WWW-Authenticate"] == "Bearer"


def test_admin_dependency_uses_updated_role_with_same_token(
    admin_client, database, user_credentials
):
    user_id, headers = user_credentials
    connection, _ = database
    with Session(connection) as session:
        user = session.get(User, user_id)
        user.role = "admin"
        session.commit()

    assert admin_client.get("/admin-only", headers=headers).status_code == 200

    with Session(connection) as session:
        user = session.get(User, user_id)
        user.role = "user"
        session.commit()

    assert admin_client.get("/admin-only", headers=headers).status_code == 403
