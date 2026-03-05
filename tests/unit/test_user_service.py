"""
UserService 단위 테스트.
- 회원가입 시 비밀번호 해시 저장
- 이메일 중복 시 400
"""
import pytest
from fastapi import HTTPException

from app.schemas.user import UserCreate
from app.services.user_service import UserService


def test_create_user_success(db):
    """정상 회원가입 시 유저가 생성되고 비밀번호가 해시되어 저장된다."""
    service = UserService(db)
    user_in = UserCreate(
        email="test@example.com",
        password="plainpassword123",
        full_name="Test User",
        role="user",
    )
    user = service.create_user(user_in=user_in)
    assert user.id is not None
    assert user.email == "test@example.com"
    assert user.full_name == "Test User"
    assert user.role == "user"
    assert user.hashed_password != "plainpassword123"
    assert len(user.hashed_password) > 20


def test_create_user_duplicate_email_raises(db):
    """동일 이메일로 가입 시 HTTPException 400이 발생한다."""
    service = UserService(db)
    user_in = UserCreate(
        email="dup@example.com",
        password="secret",
        full_name="First",
        role="user",
    )
    service.create_user(user_in=user_in)
    with pytest.raises(HTTPException) as exc_info:
        service.create_user(user_in=UserCreate(
            email="dup@example.com",
            password="other",
            full_name="Second",
            role="user",
        ))
    assert exc_info.value.status_code == 400
    assert "이미 등록된 이메일" in exc_info.value.detail


def test_get_user_by_email_found(db):
    """이메일로 조회 시 존재하면 유저를 반환한다."""
    service = UserService(db)
    user_in = UserCreate(email="find@example.com", password="pwd", full_name="Find", role="user")
    created = service.create_user(user_in=user_in)
    found = service.get_user_by_email(email="find@example.com")
    assert found is not None
    assert found.id == created.id
    assert found.email == "find@example.com"


def test_get_user_by_email_not_found(db):
    """존재하지 않는 이메일로 조회 시 None을 반환한다."""
    service = UserService(db)
    found = service.get_user_by_email(email="nonexistent@example.com")
    assert found is None
