"""
테스트용 DB 세션 및 FastAPI TestClient 픽스처.
SQLite 메모리 DB를 사용하여 PostgreSQL 없이 테스트를 실행합니다.
"""
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker, Session
from fastapi.testclient import TestClient

from app.db.base import Base
from app.db.session import get_db
from app.main import app

# 모델을 Base.metadata에 등록하기 위해 import
from app import models  # noqa: F401


@pytest.fixture(scope="function")
def engine():
    """테스트마다 새 SQLite 인메모리 엔진을 생성합니다."""
    _engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
    )
    Base.metadata.create_all(bind=_engine)
    return _engine


@pytest.fixture(scope="function")
def db(engine) -> Session:
    """테스트용 DB 세션. 서비스/CRUD 단위 테스트에서 사용합니다."""
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


@pytest.fixture(scope="function")
def client(engine):
    """
    get_db를 테스트 엔진의 세션으로 대체한 TestClient.
    동일한 엔진을 사용하므로 db 픽스처로 준비한 데이터를 API에서 조회할 수 있습니다.
    """
    SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

    def override_get_db():
        session = SessionLocal()
        try:
            yield session
        finally:
            session.close()

    app.dependency_overrides[get_db] = override_get_db
    with TestClient(app) as c:
        yield c
    app.dependency_overrides.clear()
