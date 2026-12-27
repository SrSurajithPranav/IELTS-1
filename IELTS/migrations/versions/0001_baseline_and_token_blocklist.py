"""Baseline schema, token_blocklist, and performance indexes.

Revision ID: 0001_baseline
Revises:
Create Date: 2026-12-27
"""
from alembic import op
import sqlalchemy as sa
from sqlalchemy import inspect

revision = '0001_baseline'
down_revision = None
branch_labels = None
depends_on = None


def _has_index(inspector, table_name, index_name):
    try:
        return any(ix.get('name') == index_name for ix in inspector.get_indexes(table_name))
    except Exception:
        return False


def upgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_tables = set(inspector.get_table_names())

    if 'token_blocklist' not in existing_tables:
        op.create_table(
            'token_blocklist',
            sa.Column('id', sa.Integer(), primary_key=True),
            sa.Column('jti', sa.String(length=64), nullable=False),
            sa.Column('token_type', sa.String(length=16), nullable=False, server_default='access'),
            sa.Column('user_id', sa.Integer(), nullable=True),
            sa.Column('created_at', sa.DateTime(), nullable=False),
            sa.Column('expires_at', sa.DateTime(), nullable=True),
        )
        op.create_index('ix_token_blocklist_jti', 'token_blocklist', ['jti'], unique=True)
        op.create_index('ix_token_blocklist_user_id', 'token_blocklist', ['user_id'], unique=False)

    # Add performance indexes for frequently queried columns when tables exist
    index_specs = [
        ('users', 'ix_users_teacher_id', ['teacher_id']),
        ('users', 'ix_users_role', ['role']),
        ('submissions', 'ix_submissions_student_id', ['student_id']),
        ('submissions', 'ix_submissions_status', ['status']),
        ('student_plans', 'ix_student_plans_student_active', ['student_id', 'is_active']),
        ('notifications', 'ix_notifications_user_read', ['user_id', 'is_read']),
    ]
    for table, idx_name, cols in index_specs:
        if table in existing_tables and not _has_index(inspector, table, idx_name):
            existing_cols = {c['name'] for c in inspector.get_columns(table)}
            if all(c in existing_cols for c in cols):
                op.create_index(idx_name, table, cols, unique=False)


def downgrade() -> None:
    bind = op.get_bind()
    inspector = inspect(bind)
    existing_tables = set(inspector.get_table_names())

    for table, idx_name in [
        ('notifications', 'ix_notifications_user_read'),
        ('student_plans', 'ix_student_plans_student_active'),
        ('submissions', 'ix_submissions_status'),
        ('submissions', 'ix_submissions_student_id'),
        ('users', 'ix_users_role'),
        ('users', 'ix_users_teacher_id'),
    ]:
        if table in existing_tables and _has_index(inspector, table, idx_name):
            op.drop_index(idx_name, table_name=table)

    if 'token_blocklist' in existing_tables:
        if _has_index(inspector, 'token_blocklist', 'ix_token_blocklist_user_id'):
            op.drop_index('ix_token_blocklist_user_id', table_name='token_blocklist')
        if _has_index(inspector, 'token_blocklist', 'ix_token_blocklist_jti'):
            op.drop_index('ix_token_blocklist_jti', table_name='token_blocklist')
        op.drop_table('token_blocklist')
