# app/api/v1/endpoints/reward.py

from typing import List

from fastapi import APIRouter, Depends, status
from sqlalchemy.orm import Session

from app.api.deps import get_current_user
from app.db.session import get_db
from app.models.user import User
from app.schemas.reward import RewardCreate, RewardResponse
from app.services.reward_service import RewardService

router = APIRouter()

# 1. 리워드 생성 (특정 프로젝트에 리워드 추가)
@router.post("/{project_id}/rewards", response_model=RewardResponse, status_code=status.HTTP_201_CREATED)
def create_reward(
    project_id: int,
    reward_in: RewardCreate,
    db: Session = Depends(get_db),
    current_user: User = Depends(get_current_user)
    ):
    service = RewardService(db)
    return service.create_reward_for_project(
        reward_in=reward_in,
        project_id=project_id,
        current_user_id=current_user.id,
    )


# 2. 특정 프로젝트의 리워드 목록 조회 (누구나 가능)
@router.get("/{project_id}/rewards", response_model=List[RewardResponse])
def read_rewards(
    project_id: int,
    db: Session = Depends(get_db)
):
    service = RewardService(db)
    return service.get_rewards_by_project(project_id=project_id)