from pathlib import Path
from alembic import command
from alembic.config import Config
from sqlalchemy import create_engine, inspect

from app import create_app
from models.db import db


def test_alembic_upgrade_downgrade_cycle(tmp_path):
    db_file = tmp_path / 'alembic_test.db'
    db_url = f'sqlite:///{db_file.as_posix()}'

    # Seed base tables as an existing production DB would have
    app = create_app('testing')
    app.config['SQLALCHEMY_DATABASE_URI'] = db_url
    with app.app_context():
        engine = create_engine(db_url)
        db.metadata.create_all(engine)
        engine.dispose()

    ielts_dir = Path(__file__).resolve().parents[1]
    cfg = Config(str(ielts_dir / 'alembic.ini'))
    cfg.set_main_option('script_location', str(ielts_dir / 'migrations'))
    cfg.set_main_option('sqlalchemy.url', db_url)

    command.upgrade(cfg, 'head')
    engine = create_engine(db_url)
    insp = inspect(engine)
    assert 'token_blocklist' in insp.get_table_names()
    user_indexes = {ix['name'] for ix in insp.get_indexes('users')}
    assert 'ix_users_teacher_id' in user_indexes
    engine.dispose()

    command.downgrade(cfg, 'base')
    engine = create_engine(db_url)
    insp = inspect(engine)
    assert 'token_blocklist' not in insp.get_table_names()
    engine.dispose()

    command.upgrade(cfg, 'head')
    engine = create_engine(db_url)
    insp = inspect(engine)
    assert 'token_blocklist' in insp.get_table_names()
    engine.dispose()
