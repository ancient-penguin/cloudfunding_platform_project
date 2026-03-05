from sqlalchemy.orm import Session

from app.models.reward import Reward


def create_reward(
    db: Session,
    *,
    title: str,
    description: str,
    price: int,
    stock: int,
    project_id: int,
    sold_count: int,
) -> Reward:
    """
    단일 리워드 레코드를 생성한다.

    초기 판매량(sold_count) 등의 기본값은 상위 레이어에서 결정하여 전달한다.
    """
    db_reward = Reward(
        title=title,
        description=description,
        price=price,
        stock=stock,
        project_id=project_id,
        sold_count=sold_count,
    )

    db.add(db_reward)
    db.commit()
    db.refresh(db_reward)
    return db_reward


def get_rewards_by_project(db: Session, project_id: int) -> list[Reward]:
    """
    특정 프로젝트에 속한 리워드 목록을 조회한다.
    """
    return db.query(Reward).filter(Reward.project_id == project_id).all()


def get_reward(db: Session, reward_id: int) -> Reward | None:
    """
    리워드를 단일 조회한다.
    """
    return db.query(Reward).filter(Reward.id == reward_id).first()