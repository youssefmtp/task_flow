
from __future__ import annotations

import os

import pytest
from unittest.mock import Mock

from app.services.task_services import TaskService
from app.repositories.task_repository import TaskRepository
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from app.db.database import Base
from app.main import app

from app.api.dependencies import get_db

from fastapi.testclient import TestClient

from dotenv import load_dotenv

load_dotenv(".env.test")

TEST_DATABASE_URL = os.getenv("TEST_DATABASE_URL")

if not TEST_DATABASE_URL:
    raise RuntimeError("TEST_DATABASE_URL is not configured")

test_engine = create_engine(TEST_DATABASE_URL)

TestingSessionLocal = sessionmaker(
    bind=test_engine,
    autoflush=False,
    autocommit=False,
)

@pytest.fixture(scope="session", autouse=True)
def setup_database():
    Base.metadata.create_all(bind=test_engine)

    yield

    Base.metadata.drop_all(bind=test_engine)
    test_engine.dispose()

@pytest.fixture
def db_session():
    connection = test_engine.connect()
    transaction = connection.begin()

    session = TestingSessionLocal(
        bind=connection,
        join_transaction_mode="create_savepoint"
    )

    try:
        yield session
    finally:
        session.close()
        transaction.rollback()
        connection.close()


@pytest.fixture
def client(db_session):
    previous_overrides = app.dependency_overrides.copy()

    def override_get_db():
        yield db_session

    app.dependency_overrides[get_db] = override_get_db

    try:
        with TestClient(app) as test_client:
            yield test_client
    finally:
        app.dependency_overrides = previous_overrides

@pytest.fixture
def repository():
    return Mock(spec=TaskRepository)

@pytest.fixture
def service(repository: TaskRepository):
    return TaskService(repository)


@pytest.fixture
def email_payload():
    return {
        "sender": "noreply@taskflow.com",
        "recipient": "john.doe@example.com",
        "subject": "Your report is ready",
        "body": "Your monthly sales report has been successfully generated."
    }


@pytest.fixture
def report_payload():
    return {
        "user_id": 123,
        "format": "csv",
        "start_date": "2026-01-01",
        "end_date": "2026-01-31",
        "include_summary": True
    }

@pytest.fixture
def process_data_payload():
    return {
        "source": "customers_database",
        "operation": "clean",
        "remove_duplicates": True,
        "normalize": True,
        "records": [
            {
                "id": 1,
                "name": "John Doe",
                "email": "john@example.com"
            },
            {
                "id": 2,
                "name": "Jane Smith",
                "email": "jane@example.com"
            },
            {
                "id": 3,
                "name": "John Doe",
                "email": "john@example.com"
            }
        ]
    }
