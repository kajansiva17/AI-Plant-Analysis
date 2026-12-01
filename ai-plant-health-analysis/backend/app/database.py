from functools import lru_cache

from sqlalchemy import create_engine
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.config import database_connect_args, database_url


class Base(DeclarativeBase):
    pass


@lru_cache
def session_factory():
    engine = create_engine(
        database_url(),
        connect_args=database_connect_args(),
        pool_pre_ping=True,
        pool_recycle=300,
    )
    return sessionmaker(bind=engine, autoflush=False, expire_on_commit=False)


def get_db():
    with session_factory()() as session:
        yield session
