"""add status to backtest

Revision ID: 2024_01_25_add_status
Revises: 
Create Date: 2024-01-25

"""
from alembic import op
import sqlalchemy as sa

# revision identifiers, used by Alembic.
revision = '2024_01_25_add_status'
down_revision = None
branch_labels = None
depends_on = None

def upgrade():
    # 添加 status 字段到 backtest_records 表
    op.add_column('backtest_records', sa.Column('status', sa.String(20), nullable=False, server_default='pending'))

def downgrade():
    # 删除 status 字段
    op.drop_column('backtest_records', 'status') 