"""
주요 라우트 통합 테스트.
- 회원가입, 로그인, 인증 필요 라우트
- 프로젝트 CRUD, 리워드 생성/조회, 후원 생성/취소
"""
from datetime import datetime, timedelta

import pytest
from fastapi.testclient import TestClient


def test_read_root(client: TestClient):
    """헬스체크 루트 경로."""
    r = client.get("/")
    assert r.status_code == 200
    assert "message" in r.json()


def test_create_user_success(client: TestClient):
    """POST /users/ 회원가입 성공 201."""
    r = client.post(
        "/users/",
        json={
            "email": "integ@example.com",
            "password": "secret123",
            "full_name": "Integration User",
            "role": "user",
        },
    )
    assert r.status_code == 201
    data = r.json()
    assert data["email"] == "integ@example.com"
    assert data["full_name"] == "Integration User"
    assert "id" in data
    assert "hashed_password" not in data


def test_create_user_duplicate_email(client: TestClient):
    """동일 이메일 중복 가입 시 400."""
    payload = {
        "email": "dupinteg@example.com",
        "password": "secret",
        "full_name": "First",
        "role": "user",
    }
    client.post("/users/", json=payload)
    r = client.post("/users/", json={**payload, "full_name": "Second"})
    assert r.status_code == 400
    assert "이메일" in r.json().get("detail", "")


def test_login_success(client: TestClient):
    """POST /login/access-token 로그인 성공 시 토큰 반환."""
    client.post(
        "/users/",
        json={
            "email": "login@example.com",
            "password": "mypassword",
            "full_name": "Login User",
            "role": "user",
        },
    )
    r = client.post(
        "/login/access-token",
        data={"username": "login@example.com", "password": "mypassword"},
    )
    assert r.status_code == 200
    data = r.json()
    assert "access_token" in data
    assert data.get("token_type") == "bearer"


def test_login_invalid_credentials(client: TestClient):
    """잘못된 비밀번호로 로그인 시 401."""
    client.post(
        "/users/",
        json={
            "email": "auth@example.com",
            "password": "correct",
            "full_name": "Auth User",
            "role": "user",
        },
    )
    r = client.post(
        "/login/access-token",
        data={"username": "auth@example.com", "password": "wrong"},
    )
    assert r.status_code == 401


def test_get_me_unauthorized(client: TestClient):
    """토큰 없이 GET /users/me 요청 시 401."""
    r = client.get("/users/me")
    assert r.status_code == 401


def test_get_me_authorized(client: TestClient):
    """토큰으로 GET /users/me 요청 시 200."""
    client.post(
        "/users/",
        json={
            "email": "me@example.com",
            "password": "pass",
            "full_name": "Me",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "me@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    r = client.get("/users/me", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert r.json()["email"] == "me@example.com"


def test_get_projects_list(client: TestClient):
    """GET /projects/ 목록 조회 200."""
    r = client.get("/projects/")
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_create_project_unauthorized(client: TestClient):
    """토큰 없이 프로젝트 생성 시 401."""
    start = datetime.now().isoformat()
    end = (datetime.now() + timedelta(days=7)).isoformat()
    r = client.post(
        "/projects/",
        json={
            "title": "P",
            "description": "D",
            "target_amount": 10000,
            "start_date": start,
            "end_date": end,
        },
    )
    assert r.status_code == 401


def test_create_project_authorized(client: TestClient):
    """토큰으로 프로젝트 생성 시 201."""
    client.post(
        "/users/",
        json={
            "email": "proj@example.com",
            "password": "pass",
            "full_name": "Proj",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "proj@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    start = datetime.now()
    end = start + timedelta(days=30)
    r = client.post(
        "/projects/",
        json={
            "title": "Integration Project",
            "description": "Desc",
            "target_amount": 50000,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    data = r.json()
    assert data["title"] == "Integration Project"
    assert data["target_amount"] == 50000
    assert "id" in data


def test_get_project_detail(client: TestClient):
    """GET /projects/{id} 상세 조회."""
    client.post(
        "/users/",
        json={
            "email": "detail@example.com",
            "password": "pass",
            "full_name": "Detail",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "detail@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    start = datetime.now()
    end = start + timedelta(days=7)
    create = client.post(
        "/projects/",
        json={
            "title": "Detail Project",
            "description": "",
            "target_amount": 1000,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = create.json()["id"]
    r = client.get(f"/projects/{project_id}")
    assert r.status_code == 200
    assert r.json()["title"] == "Detail Project"


def test_get_project_not_found(client: TestClient):
    """존재하지 않는 프로젝트 조회 시 404."""
    r = client.get("/projects/99999")
    assert r.status_code == 404


def test_create_reward_authorized(client: TestClient):
    """프로젝트 소유자가 리워드 생성 시 201."""
    client.post(
        "/users/",
        json={
            "email": "reward@example.com",
            "password": "pass",
            "full_name": "Reward",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "reward@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    start = datetime.now()
    end = start + timedelta(days=14)
    proj = client.post(
        "/projects/",
        json={
            "title": "Reward Project",
            "description": "",
            "target_amount": 10000,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = proj.json()["id"]
    r = client.post(
        f"/projects/{project_id}/rewards",
        json={
            "title": "Gold",
            "description": "Gold tier",
            "price": 5000,
            "stock": 10,
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    assert r.status_code == 201
    assert r.json()["title"] == "Gold"
    assert r.json()["price"] == 5000


def test_get_rewards_by_project(client: TestClient):
    """GET /projects/{id}/rewards 리워드 목록 조회."""
    client.post(
        "/users/",
        json={
            "email": "listr@example.com",
            "password": "pass",
            "full_name": "ListR",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "listr@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    start = datetime.now()
    end = start + timedelta(days=7)
    proj = client.post(
        "/projects/",
        json={
            "title": "List Rewards Project",
            "description": "",
            "target_amount": 5000,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = proj.json()["id"]
    client.post(
        f"/projects/{project_id}/rewards",
        json={"title": "R1", "description": "", "price": 100, "stock": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    r = client.get(f"/projects/{project_id}/rewards")
    assert r.status_code == 200
    assert len(r.json()) >= 1


def test_create_funding_authorized(client: TestClient):
    """로그인 후 후원 생성 시 200."""
    client.post(
        "/users/",
        json={
            "email": "fund@example.com",
            "password": "pass",
            "full_name": "Funder",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "fund@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    start = datetime.now()
    end = start + timedelta(days=30)
    proj = client.post(
        "/projects/",
        json={
            "title": "Fund Project",
            "description": "",
            "target_amount": 100000,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = proj.json()["id"]
    rew = client.post(
        f"/projects/{project_id}/rewards",
        json={"title": "Silver", "description": "", "price": 3000, "stock": 10},
        headers={"Authorization": f"Bearer {token}"},
    )
    reward_id = rew.json()["id"]
    # 다른 유저로 후원 (같은 유저가 자기 프로젝트에 후원해도 가능)
    client.post(
        "/users/",
        json={
            "email": "backer2@example.com",
            "password": "pass",
            "full_name": "Backer2",
            "role": "user",
        },
    )
    login2 = client.post(
        "/login/access-token",
        data={"username": "backer2@example.com", "password": "pass"},
    )
    token2 = login2.json()["access_token"]
    r = client.post(
        "/fundings/",
        json={"reward_id": reward_id, "amount": 3000},
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert r.status_code == 200
    data = r.json()
    assert data["amount"] == 3000
    assert data["reward_id"] == reward_id


def test_cancel_funding_authorized(client: TestClient):
    """후원 취소 시 200."""
    client.post(
        "/users/",
        json={
            "email": "cancel@example.com",
            "password": "pass",
            "full_name": "Cancel",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "cancel@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    start = datetime.now()
    end = start + timedelta(days=30)
    proj = client.post(
        "/projects/",
        json={
            "title": "Cancel Proj",
            "description": "",
            "target_amount": 20000,
            "start_date": start.isoformat(),
            "end_date": end.isoformat(),
        },
        headers={"Authorization": f"Bearer {token}"},
    )
    project_id = proj.json()["id"]
    rew = client.post(
        f"/projects/{project_id}/rewards",
        json={"title": "R", "description": "", "price": 1000, "stock": 5},
        headers={"Authorization": f"Bearer {token}"},
    )
    reward_id = rew.json()["id"]
    # 다른 유저가 후원 후 취소
    client.post(
        "/users/",
        json={
            "email": "cancelbacker@example.com",
            "password": "pass",
            "full_name": "CB",
            "role": "user",
        },
    )
    login2 = client.post(
        "/login/access-token",
        data={"username": "cancelbacker@example.com", "password": "pass"},
    )
    token2 = login2.json()["access_token"]
    fund = client.post(
        "/fundings/",
        json={"reward_id": reward_id, "amount": 1000},
        headers={"Authorization": f"Bearer {token2}"},
    )
    funding_id = fund.json()["id"]
    r = client.post(
        f"/fundings/{funding_id}/cancel",
        headers={"Authorization": f"Bearer {token2}"},
    )
    assert r.status_code == 200
    assert r.json()["status"] == "cancelled"


def test_get_my_fundings(client: TestClient):
    """GET /users/me/fundings 내 후원 목록."""
    client.post(
        "/users/",
        json={
            "email": "myfund@example.com",
            "password": "pass",
            "full_name": "MyFund",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "myfund@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    r = client.get("/users/me/fundings", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)


def test_get_my_projects(client: TestClient):
    """GET /users/me/projects 내 프로젝트 목록."""
    client.post(
        "/users/",
        json={
            "email": "myproj@example.com",
            "password": "pass",
            "full_name": "MyProj",
            "role": "user",
        },
    )
    login = client.post(
        "/login/access-token",
        data={"username": "myproj@example.com", "password": "pass"},
    )
    token = login.json()["access_token"]
    r = client.get("/users/me/projects", headers={"Authorization": f"Bearer {token}"})
    assert r.status_code == 200
    assert isinstance(r.json(), list)
