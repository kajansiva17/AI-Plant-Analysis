from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import database_url


class Base(DeclarativeBase):
    pass


@lru_cache
def session_factory():
    engine = create_engine(database_url(), pool_pre_ping=True, pool_recycle=3600)
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    with session_factory()() as session:
        yield session
