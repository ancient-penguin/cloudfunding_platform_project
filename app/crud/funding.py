from sqlalchemy.orm import Session

from app.models.funding import Funding
from app.models.reward import Reward
from app.models.project import Project


def get_reward_for_update(db: Session, reward_id: int) -> Reward | None:
    """
    동시성 제어를 위해 해당 리워드를 for update 락과 함께 조회한다.
    """
    return (
        db.query(Reward)
        .filter(Reward.id == reward_id)
        .with_for_update()
        .first()
    )


def get_reward_by_id(db: Session, reward_id: int) -> Reward | None:
    """
    리워드를 단순 조회한다.
    """
    return db.query(Reward).filter(Reward.id == reward_id).first()


def get_project_by_id(db: Session, project_id: int) -> Project | None:
    """
    프로젝트를 단순 조회한다.
    """
    return db.query(Project).filter(Project.id == project_id).first()


def insert_funding(
    db: Session,
    *,
    user_id: int,
    project_id: int,
    reward_id: int,
    amount: int,
) -> Funding:
    """
    새로운 후원 레코드를 생성한다.

    트랜잭션 제어(commit/rollback)는 서비스 레이어에서 담당한다.
    """
    db_funding = Funding(
        user_id=user_id,
        project_id=project_id,
        reward_id=reward_id,
        amount=amount,
    )
    db.add(db_funding)
    db.flush()  # ID 등을 미리 채워놓기 위해 flush
    return db_funding


def get_fundings_by_user(db: Session, user_id: int) -> list[Funding]:
    """
    특정 사용자의 후원 내역을 모두 조회한다.
    """
    return db.query(Funding).filter(Funding.user_id == user_id).all()


def get_funding_by_id_and_user(
    db: Session,
    *,
    funding_id: int,
    user_id: int,
) -> Funding | None:
    """
    특정 사용자의 특정 후원 내역을 조회한다.
    """
    return (
        db.query(Funding)
        .filter(Funding.id == funding_id, Funding.user_id == user_id)
        .first()
    )

