from logging.config import fileConfig
import os
import sys
from pathlib import Path

from sqlalchemy import engine_from_config, pool
from alembic import context

# Ensure IELTS root is on sys.path
ROOT_DIR = Path(__file__).resolve().parents[1]
if str(ROOT_DIR) not in sys.path:
    sys.path.insert(0, str(ROOT_DIR))

from config import normalize_database_url
from models.db import db
import models.user  # noqa: F401
import models.plan  # noqa: F401
import models.task  # noqa: F401
import models.student_plan  # noqa: F401
import models.submission  # noqa: F401
import models.batch  # noqa: F401
import models.login_request  # noqa: F401
import models.notification  # noqa: F401
import models.session  # noqa: F401
import models.quiz  # noqa: F401
import models.resource  # noqa: F401
import models.practice_attempt  # noqa: F401
import models.announcement  # noqa: F401
import models.vocabulary  # noqa: F401
import models.speaking_topic  # noqa: F401
import models.attendance  # noqa: F401
import models.mistake  # noqa: F401
import models.booking_slot  # noqa: F401
import models.job_token  # noqa: F401
import models.review_audit  # noqa: F401
import models.token_blocklist  # noqa: F401

config = context.config

if config.config_file_name is not None:
    fileConfig(config.config_file_name)

target_metadata = db.metadata


def get_url():
    configured = config.get_main_option("sqlalchemy.url")
    if configured and configured != "driver://user:pass@localhost/dbname":
        return configured
    return normalize_database_url(os.getenv("DATABASE_URL", "sqlite:///ielts.db"))


def run_migrations_offline() -> None:
    url = get_url()
    context.configure(
        url=url,
        target_metadata=target_metadata,
        literal_binds=True,
        dialect_opts={"paramstyle": "named"},
        render_as_batch=True,
    )
    with context.begin_transaction():
        context.run_migrations()


def run_migrations_online() -> None:
    configuration = config.get_section(config.config_ini_section, {})
    configuration["sqlalchemy.url"] = get_url()
    connectable = engine_from_config(
        configuration,
        prefix="sqlalchemy.",
        poolclass=pool.NullPool,
    )
    with connectable.connect() as connection:
        context.configure(
            connection=connection,
            target_metadata=target_metadata,
            render_as_batch=True,
        )
        with context.begin_transaction():
            context.run_migrations()


if context.is_offline_mode():
    run_migrations_offline()
else:
    run_migrations_online()
