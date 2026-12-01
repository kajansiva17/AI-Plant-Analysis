from logging.config import fileConfig

from alembic import context
from sqlalchemy import create_engine, pool, text

from app.config import database_connect_args, database_url
from app.database import Base
from app import models  # noqa: F401 - registers models in metadata


config = context.config
if config.config_file_name:
    fileConfig(config.config_file_name)
target_metadata = Base.metadata


def run_migrations_offline():
    context.configure(url=database_url(), target_metadata=target_metadata, literal_binds=True, dialect_opts={"paramstyle": "named"})
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online():
    engine = create_engine(database_url(), connect_args=database_connect_args(), poolclass=pool.NullPool)
    try:
        with engine.connect() as connection:
            selected_database = connection.scalar(text("SELECT DATABASE()"))
            connection.rollback()
            if selected_database != engine.url.database:
                raise RuntimeError("The server selected an unexpected database. Migration stopped.")
            context.configure(connection=connection, target_metadata=target_metadata)
            with context.begin_transaction():
                context.run_migrations()
    finally:
        engine.dispose()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
