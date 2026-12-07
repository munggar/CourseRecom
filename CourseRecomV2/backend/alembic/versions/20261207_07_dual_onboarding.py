"""Add explicit roster state for admin and self registration.

Revision ID: 20261207_07
Revises: 20261121_06
Create Date: 2026-12-07
"""

import sqlalchemy as sa
from alembic import op


revision = '20261207_07'
down_revision = '20261121_06'
branch_labels = None
depends_on = None


def upgrade() -> None:
    columns = {item['name'] for item in sa.inspect(op.get_bind()).get_columns('student_roster_entries')}
    additions = (
        sa.Column('registration_mode', sa.String(30), nullable=False, server_default='admin_created'),
        sa.Column('student_type', sa.String(40), nullable=False, server_default='regular'),
        sa.Column('self_registration_eligible', sa.Boolean(), nullable=False, server_default=sa.false()),
        sa.Column('academic_status', sa.String(30), nullable=False, server_default='enrolled'),
        sa.Column('verified_at', sa.DateTime(), nullable=True),
        sa.Column('registration_source', sa.String(40), nullable=False, server_default='admin_import'),
    )
    for column in additions:
        if column.name not in columns:
            op.add_column('student_roster_entries', column)
    op.execute("UPDATE student_roster_entries SET verified_at = registered_at WHERE registered_user_id IS NOT NULL")


def downgrade() -> None:
    op.drop_column('student_roster_entries', 'registration_source')
    op.drop_column('student_roster_entries', 'verified_at')
    op.drop_column('student_roster_entries', 'academic_status')
    op.drop_column('student_roster_entries', 'self_registration_eligible')
    op.drop_column('student_roster_entries', 'student_type')
    op.drop_column('student_roster_entries', 'registration_mode')
