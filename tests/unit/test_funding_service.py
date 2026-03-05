"""
FundingService 단위 테스트.
- 정상 후원 생성, 재고/가격/기간 검증
- 후원 취소(정상, 이미 취소, 마감 후)
- 사용자별 후원 목록 조회
"""
from datetime import datetime, timedelta

import pytest
from fastapi import HTTPException

from app.crud import funding as funding_crud
from app.crud import project as crud_project
from app.crud import reward as crud_reward
from app.crud import user as crud_user
from app.schemas.funding import FundingCreate
from app.services.funding_service import FundingService


@pytest.fixture
def backer_user(db):
    return crud_user.create_user(
        db=db,
        email="backer@test.com",
        hashed_password="hash",
        full_name="Backer",
        role="user",
    )


@pytest.fixture
def project_owner(db):
    return crud_user.create_user(
        db=db,
        email="owner@test.com",
        hashed_password="hash",
        full_name="Owner",
        role="user",
    )


@pytest.fixture
def sample_project(db, project_owner):
    start = datetime.now()
    end = start + timedelta(days=30)
    return crud_project.create_project(
        db=db,
        title="Funding Project",
        description="",
        target_amount=100000,
        start_date=start,
        end_date=end,
        user_id=project_owner.id,
    )


@pytest.fixture
def sample_reward(db, sample_project):
    return crud_reward.create_reward(
        db=db,
        title="Silver",
        description="Silver tier",
        price=5000,
        stock=3,
        project_id=sample_project.id,
        sold_count=0,
    )


def test_create_funding_success(db, backer_user, sample_project, sample_reward):
    """정상 후원 시 Funding이 생성되고 재고/모금액이 반영된다."""
    service = FundingService(db)
    funding_in = FundingCreate(reward_id=sample_reward.id, amount=5000)
    funding = service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    assert funding.id is not None
    assert funding.user_id == backer_user.id
    assert funding.project_id == sample_project.id
    assert funding.reward_id == sample_reward.id
    assert funding.amount == 5000
    assert funding.status == "pledged"

    db.refresh(sample_reward)
    db.refresh(sample_project)
    assert sample_reward.sold_count == 1
    assert sample_project.current_amount == 5000


def test_create_funding_reward_not_found(db, backer_user):
    """존재하지 않는 리워드로 후원 시 404이다."""
    service = FundingService(db)
    funding_in = FundingCreate(reward_id=99999, amount=1000)
    with pytest.raises(HTTPException) as exc_info:
        service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    assert exc_info.value.status_code == 404
    assert "리워드" in exc_info.value.detail


def test_create_funding_insufficient_stock(db, backer_user, sample_project, sample_reward):
    """재고가 0인 리워드에 후원 시 400이다."""
    sample_reward.stock = 1
    sample_reward.sold_count = 1
    db.commit()
    db.refresh(sample_reward)

    service = FundingService(db)
    funding_in = FundingCreate(reward_id=sample_reward.id, amount=5000)
    with pytest.raises(HTTPException) as exc_info:
        service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    assert exc_info.value.status_code == 400
    assert "품절" in exc_info.value.detail


def test_create_funding_amount_less_than_price(db, backer_user, sample_reward):
    """후원 금액이 리워드 가격보다 적으면 400이다."""
    service = FundingService(db)
    funding_in = FundingCreate(reward_id=sample_reward.id, amount=1000)  # price is 5000
    with pytest.raises(HTTPException) as exc_info:
        service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    assert exc_info.value.status_code == 400
    assert "금액" in exc_info.value.detail or "가격" in exc_info.value.detail


def test_cancel_funding_success(db, backer_user, sample_project, sample_reward):
    """마감 전 후원 취소 시 상태가 cancelled로 바뀌고 재고/모금액이 원복된다."""
    service = FundingService(db)
    funding_in = FundingCreate(reward_id=sample_reward.id, amount=5000)
    funding = service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    cancelled = service.cancel_funding(funding_id=funding.id, user_id=backer_user.id)
    assert cancelled.status == "cancelled"

    db.refresh(sample_reward)
    db.refresh(sample_project)
    assert sample_reward.sold_count == 0
    assert sample_project.current_amount == 0


def test_cancel_funding_already_cancelled(db, backer_user, sample_project, sample_reward):
    """이미 취소된 후원을 다시 취소 시 400이다."""
    service = FundingService(db)
    funding_in = FundingCreate(reward_id=sample_reward.id, amount=5000)
    funding = service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    service.cancel_funding(funding_id=funding.id, user_id=backer_user.id)
    with pytest.raises(HTTPException) as exc_info:
        service.cancel_funding(funding_id=funding.id, user_id=backer_user.id)
    assert exc_info.value.status_code == 400
    assert "이미 취소" in exc_info.value.detail


def test_cancel_funding_after_project_end(db, backer_user, project_owner):
    """프로젝트 마감일이 지난 후에는 취소할 수 없다."""
    start = datetime.now() - timedelta(days=30)
    end = datetime.now() - timedelta(days=1)
    project = crud_project.create_project(
        db=db,
        title="Ended",
        description="",
        target_amount=10000,
        start_date=start,
        end_date=end,
        user_id=project_owner.id,
    )
    reward = crud_reward.create_reward(
        db=db,
        title="R",
        description="",
        price=1000,
        stock=10,
        project_id=project.id,
        sold_count=0,
    )
    funding = funding_crud.insert_funding(
        db=db,
        user_id=backer_user.id,
        project_id=project.id,
        reward_id=reward.id,
        amount=1000,
    )
    db.commit()
    db.refresh(funding)

    service = FundingService(db)
    with pytest.raises(HTTPException) as exc_info:
        service.cancel_funding(funding_id=funding.id, user_id=backer_user.id)
    assert exc_info.value.status_code == 400
    assert "마감" in exc_info.value.detail


def test_list_user_fundings(db, backer_user, sample_project, sample_reward):
    """특정 사용자의 후원 목록을 조회한다."""
    service = FundingService(db)
    funding_in = FundingCreate(reward_id=sample_reward.id, amount=5000)
    service.create_funding(funding_in=funding_in, user_id=backer_user.id)
    fundings = service.list_user_fundings(user_id=backer_user.id)
    assert len(fundings) >= 1
    assert fundings[0].user_id == backer_user.id
