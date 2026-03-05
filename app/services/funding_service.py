import logging
from datetime import datetime
from typing import List

from fastapi import HTTPException, status
from sqlalchemy.orm import Session

from app.crud import funding as funding_crud
from app.models.funding import Funding
from app.schemas.funding import FundingCreate


logger = logging.getLogger(__name__)


class FundingService:
    """
    Funding 도메인에 대한 비즈니스 로직을 담당하는 서비스 레이어.

    - 재고/가격/기간 검증
    - 프로젝트/리워드/후원 레코드 간의 트랜잭션 처리
    - 에러 처리 및 로깅
    """

    def __init__(self, db: Session):
        self.db = db

    def create_funding(self, funding_in: FundingCreate, user_id: int) -> Funding:
        """
        새로운 후원을 생성하고, 연관된 리워드/프로젝트 정보를 갱신한다.
        """
        db = self.db

        try:
            # 1. 리워드 정보 가져오기 (동시성 제어를 위해 for update)
            reward = funding_crud.get_reward_for_update(db, funding_in.reward_id)
            if not reward:
                raise HTTPException(status_code=404, detail="리워드를 찾을 수 없습니다.")

            # 2. 유효성 검사 (재고 & 가격)
            remaining_stock = reward.stock - reward.sold_count
            if remaining_stock < 1:
                raise HTTPException(status_code=400, detail="품절된 리워드입니다.")

            if funding_in.amount < reward.price:
                raise HTTPException(
                    status_code=400,
                    detail="후원 금액이 리워드 가격보다 적습니다.",
                )

            # 3. 프로젝트 정보 가져오기 (모금액 업데이트를 위해)
            project = funding_crud.get_project_by_id(db, reward.project_id)
            if not project:
                raise HTTPException(
                    status_code=404,
                    detail="프로젝트가 존재하지 않습니다.",
                )

            # ---------------- 트랜잭션 시작 (여기서부터 DB 변경) ----------------
            # A. 후원 레코드 생성 (아직 commit 전)
            db_funding = funding_crud.insert_funding(
                db=db,
                user_id=user_id,
                project_id=project.id,
                reward_id=reward.id,
                amount=funding_in.amount,
            )

            # B. 리워드 판매량 증가
            reward.sold_count += 1

            # C. 프로젝트 모금액 증가
            project.current_amount += funding_in.amount

            # D. 모든 변경사항 확정 (Commit)
            db.commit()
            db.refresh(db_funding)

            logger.info(
                "Funding success: user_id=%s, project_id=%s, reward_id=%s, amount=%s",
                user_id,
                project.id,
                reward.id,
                funding_in.amount,
            )

            return db_funding

        except HTTPException:
            db.rollback()
            raise
        except Exception as e:  # pragma: no cover - 예외 케이스 로깅
            db.rollback()
            logger.error(
                "Unexpected error during funding creation: %s",
                str(e),
                exc_info=True,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="후원 처리 중 알 수 없는 오류가 발생하였습니다.",
            )

    def cancel_funding(self, funding_id: int, user_id: int) -> Funding:
        """
        기존 후원을 취소하고, 연관된 리워드/프로젝트 정보를 원복한다.
        """
        db = self.db

        # 1. 후원 내역 찾기 (내 것인지 확인)
        funding = funding_crud.get_funding_by_id_and_user(
            db=db,
            funding_id=funding_id,
            user_id=user_id,
        )
        if not funding:
            raise HTTPException(status_code=404, detail="후원 내역을 찾을 수 없습니다.")

        # 2. 이미 취소된 건인지 확인
        if funding.status == "cancelled":
            raise HTTPException(status_code=400, detail="이미 취소된 후원입니다.")

        # 3. 프로젝트 기간 확인
        project = funding_crud.get_project_by_id(db, funding.project_id)
        if not project:
            raise HTTPException(status_code=404, detail="프로젝트가 존재하지 않습니다.")

        if datetime.now() > project.end_date:
            raise HTTPException(
                status_code=400,
                detail="프로젝트가 마감되어 취소할 수 없습니다.",
            )

        try:
            # 4. 트랜잭션 시작 (3가지 동시 변경)

            # A. 리워드 재고 원복
            reward = funding_crud.get_reward_by_id(db, funding.reward_id)
            if reward:
                reward.sold_count -= 1

            # B. 프로젝트 모금액 차감
            project.current_amount -= funding.amount

            # C. 후원 상태 변경 ('cancelled') -> 삭제하지 않음!
            funding.status = "cancelled"

            db.commit()
            db.refresh(funding)
            return funding

        except Exception as e:  # pragma: no cover - 예외 케이스 로깅
            db.rollback()
            logger.error(
                "Unexpected error during funding cancellation: %s",
                str(e),
                exc_info=True,
            )
            raise HTTPException(
                status_code=status.HTTP_500_INTERNAL_SERVER_ERROR,
                detail="후원 취소 처리 중 알 수 없는 오류가 발생하였습니다.",
            )

    def list_user_fundings(self, user_id: int) -> List[Funding]:
        """
        특정 사용자의 후원 내역을 모두 조회한다.
        """
        return funding_crud.get_fundings_by_user(self.db, user_id=user_id)


__all__ = ["FundingService"]

