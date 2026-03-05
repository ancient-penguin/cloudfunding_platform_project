from fastapi import HTTPException
from sqlalchemy.orm import Session

from app.crud import project as crud_project
from app.crud import reward as crud_reward
from app.schemas.reward import RewardCreate


class RewardService:
    """
    Reward 도메인의 비즈니스 로직을 담당하는 서비스 레이어.

    - 리워드 생성 시 프로젝트 존재 여부 및 소유자 권한 검증
    - 리워드 목록 조회 시 프로젝트 존재 여부 검증
    """

    def __init__(self, db: Session):
        self.db = db

    def create_reward_for_project(
        self,
        reward_in: RewardCreate,
        project_id: int,
        current_user_id: int,
    ):
        """
        특정 프로젝트에 리워드를 추가합니다.
        프로젝트가 존재하고, 로그인한 유저가 해당 프로젝트 소유자일 때만 허용합니다.
        """
        project = crud_project.get_project(self.db, project_id=project_id)
        if not project:
            raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
        if project.user_id != current_user_id:
            raise HTTPException(
                status_code=403,
                detail="본인의 프로젝트에만 리워드를 등록할 수 있습니다.",
            )
        return crud_reward.create_reward(
            db=self.db,
            title=reward_in.title,
            description=reward_in.description,
            price=reward_in.price,
            stock=reward_in.stock,
            project_id=project_id,
            sold_count=0,
        )

    def get_rewards_by_project(self, project_id: int):
        """
        특정 프로젝트의 리워드 목록을 조회합니다.
        프로젝트가 없으면 404를 반환합니다.
        """
        project = crud_project.get_project(self.db, project_id=project_id)
        if not project:
            raise HTTPException(status_code=404, detail="프로젝트를 찾을 수 없습니다.")
        return crud_reward.get_rewards_by_project(self.db, project_id=project_id)


__all__ = ["RewardService"]

