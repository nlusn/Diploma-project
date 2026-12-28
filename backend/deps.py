"""FastAPI dependencies. Tests replace get_classifier through app.dependency_overrides."""
from collections.abc import Iterator

from fastapi import Request
from sqlalchemy.orm import Session

from backend.config import Settings


def get_settings(request: Request) -> Settings:
    return request.app.state.settings


def get_db(request: Request) -> Iterator[Session]:
    with request.app.state.sessionmaker() as session:
        yield session


def get_classifier(request: Request):
    return request.app.state.classifier
