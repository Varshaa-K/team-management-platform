import os
import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

# Isolated test database; application runs against PostgreSQL.
os.environ["APP_TESTING"] = "1"
os.environ["DATABASE_URL"] = "sqlite://"

from app.database import Base, get_db
from app.main import app
from app.models import User, Project
from app.auth import hash_password

engine = create_engine("sqlite://", connect_args={"check_same_thread": False}, poolclass=StaticPool)
TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine)
Base.metadata.create_all(bind=engine)


def override_db():
    db = TestingSession()
    try:
        yield db
    finally:
        db.close()


app.dependency_overrides[get_db] = override_db
client = TestClient(app)


@pytest.fixture(autouse=True)
def clean_database():
    Base.metadata.drop_all(bind=engine)
    Base.metadata.create_all(bind=engine)
    yield


def seed_user(name, email, role):
    db = TestingSession()
    user = User(name=name, email=email, password_hash=hash_password("Password123"), role=role)
    db.add(user)
    db.commit()
    db.refresh(user)
    db.close()
    return user


def login(email):
    response = client.post("/api/auth/login", json={"email": email, "password": "Password123"})
    assert response.status_code == 200
    return response.json()["token"]


def auth(token):
    return {"Authorization": f"Bearer {token}"}


def test_register_login_and_first_user_is_admin():
    result = client.post("/api/auth/register", json={"name":"Root Admin","email":"admin@test.com","password":"Password123","role":"developer"})
    assert result.status_code == 201
    assert result.json()["user"]["role"] == "admin"
    login_result = client.post("/api/auth/login", json={"email":"admin@test.com","password":"Password123"})
    assert login_result.status_code == 200


def test_registration_cannot_assign_admin_role():
    seed_user("Existing Admin", "admin@test.com", "admin")
    response = client.post("/api/auth/register", json={
        "name": "Self Admin",
        "email": "self-admin@test.com",
        "password": "Password123",
        "role": "admin",
    })
    assert response.status_code == 422


def test_role_authorization_blocks_developer_project_create():
    seed_user("Admin","admin@test.com","admin")
    developer = seed_user("Dev","dev@test.com","developer")
    token = login("dev@test.com")
    result = client.post("/api/projects", headers=auth(token), json={"name":"Private","description":"","status":"planned","developer_ids":[]})
    assert result.status_code == 403


def test_project_crud_for_admin():
    seed_user("Admin","admin@test.com","admin")
    manager = seed_user("Manager","manager@test.com","project_manager")
    token = login("admin@test.com")
    created = client.post("/api/projects", headers=auth(token), json={"name":"Assessment","description":"Build app","status":"active","manager_id":manager.id,"developer_ids":[]})
    assert created.status_code == 201
    project_id = created.json()["id"]
    fetched = client.get(f"/api/projects/{project_id}", headers=auth(token))
    assert fetched.status_code == 200
    deleted = client.delete(f"/api/projects/{project_id}", headers=auth(token))
    assert deleted.status_code == 204


def test_admin_can_add_developers_to_existing_project():
    seed_user("Admin","admin@test.com","admin")
    manager = seed_user("Manager","manager@test.com","project_manager")
    developer = seed_user("Dev","dev@test.com","developer")
    token = login("admin@test.com")
    created = client.post("/api/projects", headers=auth(token), json={
        "name":"Existing Project",
        "manager_id":manager.id,
        "developer_ids":[],
    })
    assert created.status_code == 201

    updated = client.patch(f"/api/projects/{created.json()['id']}", headers=auth(token), json={
        "name":"Existing Project",
        "description":"",
        "status":"planned",
        "start_date":None,
        "end_date":None,
        "manager_id":manager.id,
        "developer_ids":[developer.id],
    })
    assert updated.status_code == 200
    assert [member["id"] for member in updated.json()["developers"]] == [developer.id]


def test_task_assignment_and_unauthorized_task_access():
    seed_user("Admin","admin@test.com","admin")
    manager = seed_user("Manager","manager@test.com","project_manager")
    developer1 = seed_user("Dev One","dev1@test.com","developer")
    developer2 = seed_user("Dev Two","dev2@test.com","developer")
    admin_token = login("admin@test.com")
    project_response = client.post("/api/projects", headers=auth(admin_token), json={"name":"Project P","description":"","status":"active","manager_id":manager.id,"developer_ids":[developer1.id,developer2.id]})
    assert project_response.status_code == 201, project_response.text
    project = project_response.json()
    task = client.post("/api/tasks", headers=auth(admin_token), json={"title":"API","description":"","project_id":project["id"],"assigned_developer_id":developer1.id,"priority":"high","status":"pending","start_date":None,"due_date":None})
    assert task.status_code == 201
    dev2_token = login("dev2@test.com")
    denied = client.get(f"/api/tasks/{task.json()['id']}", headers=auth(dev2_token))
    assert denied.status_code == 403


def test_invalid_input_is_rejected():
    seed_user("Admin","admin@test.com","admin")
    token = login("admin@test.com")
    response = client.post("/api/projects", headers=auth(token), json={"name":"","description":"","status":"bad"})
    assert response.status_code == 422


def test_dashboard_uses_database_records():
    seed_user("Admin","admin@test.com","admin")
    token = login("admin@test.com")
    dashboard = client.get("/api/dashboard", headers=auth(token))
    assert dashboard.status_code == 200
    assert dashboard.json()["total_projects"] == 0
    assert dashboard.json()["completion_percentage"] == 0


def test_health_checks_database_connection():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok", "database": "connected"}
