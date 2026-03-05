from sqlalchemy.orm import Session
from app.models.user import User


def create_user(
    db: Session,
    *,
    email: str,
    hashed_password: str,
    full_name: str | None = None,
    role: str | None = None,
) -> User:
    """
    이미 해시된 비밀번호를 포함한 유저 레코드를 생성한다.

    비밀번호 해시 및 회원가입 정책은 상위 레이어(서비스/라우터)에서 처리한다.
    """
    db_user = User(
        email=email,
        hashed_password=hashed_password,
        full_name=full_name,
        role=role,
    )
    db.add(db_user)
    db.commit()
    db.refresh(db_user)
    return db_user


def get_user_by_email(db: Session, email: str) -> User | None:
    """
    이메일로 유저를 단순 조회한다.
    """
    return db.query(User).filter(User.email == email).first()