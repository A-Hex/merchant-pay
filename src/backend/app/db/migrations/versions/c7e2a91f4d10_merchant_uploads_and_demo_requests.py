"""merchant uploads provenance and public demo requests

Revision ID: c7e2a91f4d10
Revises: 8ab0d7911dc5
Create Date: 2026-12-04

Additive only: new nullable columns on import_batches and a new demo_requests table.
"""
from collections.abc import Sequence

import sqlalchemy as sa
from alembic import op

revision: str = 'c7e2a91f4d10'
down_revision: str | None = '8ab0d7911dc5'
branch_labels: str | Sequence[str] | None = None
depends_on: str | Sequence[str] | None = None


def upgrade() -> None:
    op.add_column('import_batches', sa.Column('merchant_id', sa.String(length=64), nullable=True))
    op.add_column('import_batches', sa.Column('uploaded_by', sa.Integer(), nullable=True))
    op.add_column('import_batches', sa.Column('file_sha256', sa.String(length=64), nullable=True))
    op.add_column('import_batches', sa.Column('skipped_rows', sa.Integer(), server_default='0', nullable=False))
    op.create_index('ix_import_batches_merchant_id', 'import_batches', ['merchant_id'])
    op.create_table(
        'demo_requests',
        sa.Column('id', sa.Integer(), autoincrement=True, nullable=False),
        sa.Column('name', sa.String(length=120), nullable=False),
        sa.Column('organization', sa.String(length=160), nullable=False),
        sa.Column('email', sa.String(length=254), nullable=False),
        sa.Column('phone', sa.String(length=40), nullable=True),
        sa.Column('message', sa.Text(), nullable=False),
        sa.Column('locale', sa.String(length=8), nullable=False),
        sa.Column('status', sa.String(length=16), nullable=False),
        sa.Column('created_at', sa.DateTime(timezone=True), nullable=False),
        sa.PrimaryKeyConstraint('id'),
    )


def downgrade() -> None:
    op.drop_table('demo_requests')
    op.drop_index('ix_import_batches_merchant_id', table_name='import_batches')
    op.drop_column('import_batches', 'skipped_rows')
    op.drop_column('import_batches', 'file_sha256')
    op.drop_column('import_batches', 'uploaded_by')
    op.drop_column('import_batches', 'merchant_id')
