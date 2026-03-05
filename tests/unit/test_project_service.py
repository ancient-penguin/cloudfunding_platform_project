"""
ProjectService 단위 테스트.
- 프로젝트 생성/조회
"""
from datetime import datetime, timedelta

import pytest

from app.crud import user as crud_user
from app.schemas.project import ProjectCreate
from app.services.project_service import ProjectService


@pytest.fixture
def sample_user(db):
    """테스트용 유저를 생성한다."""
    return crud_user.create_user(
        db=db,
        email="owner@example.com",
        hashed_password="hashed",
        full_name="Owner",
        role="user",
    )


def test_create_project_for_user(db, sample_user):
    """로그인 유저를 소유자로 프로젝트가 생성된다."""
    service = ProjectService(db)
    start = datetime.now()
    end = start + timedelta(days=30)
    project_in = ProjectCreate(
        title="Test Project",
        description="Desc",
        target_amount=1_000_000,
        start_date=start,
        end_date=end,
    )
    project = service.create_project_for_user(project_in=project_in, user_id=sample_user.id)
    assert project.id is not None
    assert project.title == "Test Project"
    assert project.user_id == sample_user.id
    assert project.target_amount == 1_000_000
    assert project.current_amount == 0


def test_get_projects(db, sample_user):
    """전체 프로젝트 목록을 페이지네이션하여 조회한다."""
    service = ProjectService(db)
    projects = service.get_projects(skip=0, limit=10)
    assert isinstance(projects, list)


def test_get_project_found(db, sample_user):
    """존재하는 프로젝트 ID로 조회 시 프로젝트를 반환한다."""
    service = ProjectService(db)
    start = datetime.now()
    end = start + timedelta(days=7)
    project_in = ProjectCreate(
        title="One",
        description="",
        target_amount=5000,
        start_date=start,
        end_date=end,
    )
    created = service.create_project_for_user(project_in=project_in, user_id=sample_user.id)
    got = service.get_project(project_id=created.id)
    assert got is not None
    assert got.id == created.id
    assert got.title == "One"


def test_get_project_not_found(db):
    """존재하지 않는 프로젝트 ID로 조회 시 None을 반환한다."""
    service = ProjectService(db)
    got = service.get_project(project_id=99999)
    assert got is None


def test_get_projects_by_user(db, sample_user):
    """특정 유저가 소유한 프로젝트 목록을 조회한다."""
    service = ProjectService(db)
    start = datetime.now()
    end = start + timedelta(days=1)
    project_in = ProjectCreate(
        title="Mine",
        description="",
        target_amount=100,
        start_date=start,
        end_date=end,
    )
    service.create_project_for_user(project_in=project_in, user_id=sample_user.id)
    projects = service.get_projects_by_user(user_id=sample_user.id)
    assert len(projects) >= 1
    assert all(p.user_id == sample_user.id for p in projects)
