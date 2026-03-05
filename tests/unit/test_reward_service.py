"""
RewardService 단위 테스트.
- 리워드 생성(프로젝트 소유자만), 프로젝트 없음/권한 없음 시 에러
- 프로젝트별 리워드 목록 조회
"""
import pytest
from fastapi import HTTPException

from app.crud import project as crud_project
from app.crud import user as crud_user
from app.schemas.reward import RewardCreate
from app.services.reward_service import RewardService
from datetime import datetime, timedelta


@pytest.fixture
def owner_user(db):
    return crud_user.create_user(
        db=db,
        email="owner@test.com",
        hashed_password="hash",
        full_name="Owner",
        role="user",
    )


@pytest.fixture
def other_user(db):
    return crud_user.create_user(
        db=db,
        email="other@test.com",
        hashed_password="hash",
        full_name="Other",
        role="user",
    )


@pytest.fixture
def sample_project(db, owner_user):
    start = datetime.now()
    end = start + timedelta(days=30)
    return crud_project.create_project(
        db=db,
        title="Reward Project",
        description="",
        target_amount=10000,
        start_date=start,
        end_date=end,
        user_id=owner_user.id,
    )


def test_create_reward_for_project_success(db, owner_user, sample_project):
    """프로젝트 소유자가 리워드를 생성하면 성공한다."""
    service = RewardService(db)
    reward_in = RewardCreate(
        title="Gold Tier",
        description="Good reward",
        price=10000,
        stock=10,
    )
    reward = service.create_reward_for_project(
        reward_in=reward_in,
        project_id=sample_project.id,
        current_user_id=owner_user.id,
    )
    assert reward.id is not None
    assert reward.title == "Gold Tier"
    assert reward.project_id == sample_project.id
    assert reward.sold_count == 0
    assert reward.stock == 10


def test_create_reward_for_project_not_found(db, owner_user):
    """존재하지 않는 프로젝트에 리워드 생성 시 404이다."""
    service = RewardService(db)
    reward_in = RewardCreate(title="X", description="", price=100, stock=1)
    with pytest.raises(HTTPException) as exc_info:
        service.create_reward_for_project(
            reward_in=reward_in,
            project_id=99999,
            current_user_id=owner_user.id,
        )
    assert exc_info.value.status_code == 404
    assert "프로젝트" in exc_info.value.detail


def test_create_reward_for_project_forbidden(db, other_user, sample_project):
    """프로젝트 소유자가 아닌 유저가 리워드 생성 시 403이다."""
    service = RewardService(db)
    reward_in = RewardCreate(title="X", description="", price=100, stock=1)
    with pytest.raises(HTTPException) as exc_info:
        service.create_reward_for_project(
            reward_in=reward_in,
            project_id=sample_project.id,
            current_user_id=other_user.id,
        )
    assert exc_info.value.status_code == 403
    assert "본인의 프로젝트" in exc_info.value.detail


def test_get_rewards_by_project(db, owner_user, sample_project):
    """프로젝트의 리워드 목록을 조회한다."""
    service = RewardService(db)
    reward_in = RewardCreate(title="R1", description="", price=100, stock=5)
    service.create_reward_for_project(
        reward_in=reward_in,
        project_id=sample_project.id,
        current_user_id=owner_user.id,
    )
    rewards = service.get_rewards_by_project(project_id=sample_project.id)
    assert len(rewards) >= 1
    assert rewards[0].title == "R1"


def test_get_rewards_by_project_not_found(db):
    """존재하지 않는 프로젝트의 리워드 조회 시 404이다."""
    service = RewardService(db)
    with pytest.raises(HTTPException) as exc_info:
        service.get_rewards_by_project(project_id=99999)
    assert exc_info.value.status_code == 404
