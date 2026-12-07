"""Backfill existing active student accounts into the access roster.

Revision ID: 20261207_08
Revises: 20261207_07
Create Date: 2026-12-07
"""

from datetime import datetime, timezone
import re

import sqlalchemy as sa
from alembic import op


revision = '20261207_08'
down_revision = '20261207_07'
branch_labels = None
depends_on = None

_REVIEW_NAME = 'Akun legacy perlu verifikasi'
_REVIEW_PROGRAM = 'Belum diverifikasi'
_REVIEW_ANGKATAN = '0000'


def _normalized(value: object) -> str:
    return ' '.join(str(value or '').strip().casefold().split())


def _legacy_identity(user) -> tuple[dict, bool] | None:
    raw_nim = user.get('nim')
    nim = str(raw_nim or '').strip()

    # NIM is the durable account key. Do not rewrite it or infer a new NIM.
    if not nim or nim != str(raw_nim or '') or not 2 <= len(nim) <= 20:
        return None

    full_name = str(user.get('full_name') or '').strip()
    program_study = str(user.get('program_study') or '').strip()
    angkatan = str(user.get('angkatan') or '').strip()
    needs_review = False

    # The roster schema requires these fields. Keep any valid existing value;
    # explicitly mark placeholders so Admin can repair them from an official roster.
    if not 2 <= len(full_name) <= 120:
        full_name = f'{_REVIEW_NAME} ({nim})'[:120]
        needs_review = True
    if not 1 <= len(program_study) <= 120:
        program_study = _REVIEW_PROGRAM
        needs_review = True
    if not re.fullmatch(r'\d{4}', angkatan):
        angkatan = _REVIEW_ANGKATAN
        needs_review = True

    return ({
        'nim': nim,
        'full_name': full_name,
        'program_study': program_study,
        'angkatan': angkatan,
    }, needs_review)


def _identity_matches(roster, identity: dict) -> bool:
    return (
        roster['nim'] == identity['nim']
        and _normalized(roster['full_name']) == _normalized(identity['full_name'])
        and _normalized(roster['program_study']) == _normalized(identity['program_study'])
        and str(roster['angkatan'] or '').strip() == identity['angkatan']
    )


def _columns_present(table, values: dict) -> dict:
    return {key: value for key, value in values.items() if key in table.c}


def upgrade() -> None:
    bind = op.get_bind()
    metadata = sa.MetaData()
    users = sa.Table('users', metadata, autoload_with=bind)
    roster_entries = sa.Table('student_roster_entries', metadata, autoload_with=bind)
    now = datetime.now(timezone.utc).replace(tzinfo=None)

    active_clause = (
        users.c.is_active.is_(True)
        if 'is_active' in users.c
        else sa.true()
    )
    legacy_students = bind.execute(
        sa.select(users).where(
            users.c.role == 'mahasiswa',
            active_clause,
        ).order_by(users.c.id)
    ).mappings().all()

    for user in legacy_students:
        resolved = _legacy_identity(user)
        if not resolved:
            # An account without a usable NIM cannot be safely keyed to a roster.
            continue
        identity, identity_needs_review = resolved

        linked_elsewhere = bind.execute(
            sa.select(roster_entries.c.id).where(
                roster_entries.c.registered_user_id == user['id'],
                roster_entries.c.nim != identity['nim'],
            ).limit(1)
        ).first()
        if linked_elsewhere:
            # Never move an account away from an already linked NIM.
            continue

        existing = bind.execute(
            sa.select(roster_entries).where(
                roster_entries.c.nim == identity['nim']
            )
        ).mappings().first()

        if existing:
            # An inactive official roster is an intentional access restriction.
            # A row already linked to a different account is an identity conflict.
            if not existing['is_active']:
                continue
            if existing['registered_user_id'] is not None:
                # It is already linked to this user or is owned by another account.
                continue

            matches = _identity_matches(existing, identity)
            needs_review = identity_needs_review or not matches
            updates = {
                'registered_user_id': user['id'],
                'registered_at': existing['registered_at'] or now,
                'registration_mode': 'legacy_migration',
                'student_type': 'legacy_existing',
                'self_registration_eligible': False,
                'academic_status': 'legacy_needs_review' if needs_review else 'legacy_migrated',
                'registration_code_hash': None,
                'registration_code_expires_at': None,
            }
            bind.execute(
                roster_entries.update()
                .where(roster_entries.c.id == existing['id'])
                .values(**_columns_present(roster_entries, updates))
            )
            continue

        values = {
            **identity,
            'is_active': True,
            'registration_mode': 'legacy_migration',
            'student_type': 'legacy_existing',
            'self_registration_eligible': False,
            'academic_status': 'legacy_needs_review' if identity_needs_review else 'legacy_migrated',
            'verified_at': None,
            'registration_source': 'legacy_migration',
            'registration_code_hash': None,
            'registration_code_expires_at': None,
            'registered_user_id': user['id'],
            'imported_by': None,
            'imported_at': now,
            'registered_at': now,
        }
        bind.execute(
            roster_entries.insert().values(
                **_columns_present(roster_entries, values)
            )
        )


def downgrade() -> None:
    # This migration creates/link roster records for existing accounts.
    # Automatic deletion or unlinking could lock users out; keep data intact.
    raise RuntimeError(
        'Legacy roster backfill is intentionally irreversible. '
        'Do not unlink accounts automatically during downgrade.'
    )
