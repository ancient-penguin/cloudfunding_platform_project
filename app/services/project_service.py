from sqlalchemy.orm import Session

from app.crud import project as crud_project
from app.schemas.project import ProjectCreate


class ProjectService:
    """
    Project 도메인의 비즈니스 로직을 담당하는 서비스 레이어.

    - 프로젝트 생성/조회는 이 서비스를 통해서만 라우터에서 사용합니다.
    """

    def __init__(self, db: Session):
        self.db = db

    def create_project_for_user(self, project_in: ProjectCreate, user_id: int):
        """
        로그인한 유저를 프로젝트 소유자로 연결하여 프로젝트를 생성합니다.
        """
        return crud_project.create_project(
            db=self.db,
            title=project_in.title,
            description=project_in.description,
            target_amount=project_in.target_amount,
            start_date=project_in.start_date,
            end_date=project_in.end_date,
            user_id=user_id,
        )

    def get_projects(self, skip: int = 0, limit: int = 10):
        """전체 프로젝트 목록을 페이지네이션하여 조회합니다."""
        return crud_project.get_projects(self.db, skip=skip, limit=limit)

    def get_project(self, project_id: int):
        """프로젝트를 단일 조회합니다. 없으면 None을 반환합니다."""
        return crud_project.get_project(self.db, project_id=project_id)

    def get_projects_by_user(self, user_id: int):
        """특정 사용자가 소유한 프로젝트 목록을 조회합니다."""
        return crud_project.get_projects_by_user(self.db, user_id=user_id)


__all__ = ["ProjectService"]

