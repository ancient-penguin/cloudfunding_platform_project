from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.core.security import get_password_hash
from app.crud import user as crud_user
from app.schemas.user import UserCreate


class UserService:
    """
    User 도메인의 비즈니스 로직을 담당하는 서비스 레이어.

    - 회원가입(이메일 중복 검사, 비밀번호 해시)
    - CRUD는 순수 데이터 접근만 수행하도록 하고, 여기서 유스케이스를 처리합니다.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_user(self, user_in: UserCreate):
        """
        회원가입 유스케이스: 이메일 중복 검사 → 비밀번호 해시 → CRUD로 저장.
        """
        db_user = crud_user.get_user_by_email(self.db, email=user_in.email)
        if db_user:
            raise HTTPException(status_code=400, detail="이미 등록된 이메일입니다.")
        hashed_password = get_password_hash(user_in.password)
        return crud_user.create_user(
            db=self.db,
            email=user_in.email,
            hashed_password=hashed_password,
            full_name=user_in.full_name,
            role=user_in.role,
        )

    def get_user_by_email(self, email: str):
        """이메일로 유저를 조회합니다. 없으면 None을 반환합니다."""
        return crud_user.get_user_by_email(self.db, email=email)


__all__ = ["UserService"]

