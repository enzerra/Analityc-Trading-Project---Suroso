from sqlalchemy import create_engine

from alembic import context
from app.config import Settings
from app.tables import metadata


def migrate(connection):
    context.configure(connection=connection, target_metadata=metadata)
    with context.begin_transaction():
        context.run_migrations()


if "connection" in context.config.attributes:
    migrate(context.config.attributes["connection"])
else:
    engine = create_engine(Settings().db_url, hide_parameters=True)
    with engine.connect() as connection:
        migrate(connection)
    engine.dispose()
