"""Configurație de migrare GetFit."""

import os

from alembic import context
from sqlalchemy import create_engine, pool

from getfit.db import Base

config = context.config
url = config.attributes.get("explicit_url") or os.environ.get(
    "GETFIT_DATABASE_URL", config.get_main_option("sqlalchemy.url")
)
if context.is_offline_mode():
    context.configure(url=url, target_metadata=Base.metadata, literal_binds=True)
    with context.begin_transaction():
        context.run_migrations()
else:
    engine = create_engine(url, poolclass=pool.NullPool)
    with engine.connect() as connection:
        context.configure(connection=connection, target_metadata=Base.metadata, render_as_batch=True)
        with context.begin_transaction():
            context.run_migrations()
