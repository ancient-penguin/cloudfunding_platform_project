from datetime import date

from sqlalchemy.orm import Session

from app.models.project import Project


def create_project(
    db: Session,
    *,
    title: str,
    description: str,
    target_amount: int,
    start_date: date,
    end_date: date,
    user_id: int,
) -> Project:
    """
    단일 프로젝트 레코드를 생성한다.

    어떤 유저의 프로젝트인지(user_id)는 상위 레이어에서 결정하여 전달한다.
    """
    db_project = Project(
        title=title,
        description=description,
        target_amount=target_amount,
        start_date=start_date,
        end_date=end_date,
        user_id=user_id,
    )

    db.add(db_project)
    db.commit()
    db.refresh(db_project)
    return db_project


def get_project(db: Session, project_id: int) -> Project | None:
    """
    프로젝트를 단일 조회한다.
    """
    return db.query(Project).filter(Project.id == project_id).first()


def get_projects(db: Session, skip: int = 0, limit: int = 10) -> list[Project]:
    """
    프로젝트 목록을 페이지네이션하여 조회한다.
    """
    return db.query(Project).offset(skip).limit(limit).all()


def get_projects_by_user(db: Session, user_id: int) -> list[Project]:
    """
    특정 사용자가 소유한 프로젝트 목록을 조회한다.
    """
    return db.query(Project).filter(Project.user_id == user_id).all()