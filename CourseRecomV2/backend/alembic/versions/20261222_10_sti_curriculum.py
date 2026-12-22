"""Complete STI semester offerings without replacing administrative data."""

import csv
from pathlib import Path

import sqlalchemy as sa
from alembic import op


revision = '20261222_10'
down_revision = '20261222_09'
branch_labels = None
depends_on = None

PROGRAM = 'Sistem dan Teknologi Informasi'
SNAPSHOT = Path(__file__).resolve().parents[1] / 'data' / '20261222_sti.csv'


def upgrade():
    bind = op.get_bind()
    # The baseline also creates fresh databases from the current model.
    inspector = sa.inspect(bind)
    if 'proposal_passed_at' not in {col['name'] for col in inspector.get_columns('users')}:
        op.add_column('users', sa.Column('proposal_passed_at', sa.DateTime(), nullable=True))
    if 'program_study' not in {col['name'] for col in inspector.get_columns('courses')}:
        op.add_column('courses', sa.Column('program_study', sa.String(120), nullable=True))

    table = sa.Table('courses', sa.MetaData(), autoload_with=bind)
    existing = {row['code']: row for row in bind.execute(sa.select(table)).mappings()}
    with SNAPSHOT.open(encoding='utf-8', newline='') as stream:
        rows = list(csv.DictReader(stream))
    if len({row['code'] for row in rows}) != 83:
        raise ValueError('Incomplete STI curriculum snapshot')

    for item in rows:
        code = item['code']
        item.update(semester=int(item['semester']), sks=int(item['sks']), program_study=PROGRAM)
        current = existing.get(code)
        if current is None:
            bind.execute(table.insert().values(**item, capacity=40, is_active=True))
            continue
        note = current['description'] or ''
        seeded = (
            (code in {'03045008', '03045050', '03045051', '03045052', '03045053',
                      '03045016', '03045097', '03045104', '03045037'})
            and note.removeprefix('Wajib Semester 5\n').startswith((
                'Contoh KRS 19 November 2026:', 'KRS 19 November 2026 mencatat FTTI2',
                'KRS example 19 November 2026 lists class 7B',
            ))
        )
        if seeded:
            changes = {'program_study': PROGRAM}
            if 'Wajib Semester' not in note:
                changes['description'] = item['description'] + '\n' + note
            if not current['prerequisite_codes'] and not current['prerequisite_text']:
                changes.update(prerequisite_codes=item['prerequisite_codes'],
                               prerequisite_text=item['prerequisite_text'])
        elif current['name'] == item['name'] and current['category'] == item['category']:
            changes = {'program_study': PROGRAM}
            # Recover offers and dependencies omitted by the earlier importer
            # only where the source notes still match the import.
            if note == item['description'] and '3/5/7' in note:
                offers = set((current['available_semesters'] or str(current['semester'])).split(','))
                offers.update(item['available_semesters'].split(','))
                changes['available_semesters'] = ','.join(sorted(offers))
            if current['prerequisite_text'] == item['prerequisite_text']:
                old = current['prerequisite_codes'] or ''
                if old in ('', '03045032,03045033', '03045012,03045024'):
                    changes['prerequisite_codes'] = item['prerequisite_codes']
        else:
            continue
        bind.execute(table.update().where(table.c.code == code).values(**changes))


def downgrade():
    raise RuntimeError('Restore the pre-upgrade backup to preserve KRS and proposal history.')
