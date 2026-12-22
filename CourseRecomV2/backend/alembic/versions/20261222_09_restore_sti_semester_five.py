"""Restore curriculum labels lost when revision 05 installed the class schedule."""

from alembic import op
import sqlalchemy as sa


revision = '20261222_09'
down_revision = '20261207_08'
branch_labels = None
depends_on = None


# Only the unchanged schedule notes from revision 05 are eligible. A later
# catalog import or manual edit must retain the administrator's classification.
_NOTES = {
    'Contoh KRS 19 November 2026: kelas 5A dan 5B.': ('03045008', '03045050'),
    'Contoh KRS 19 November 2026: kelas 5A.': ('03045016', '03045051', '03045053'),
    'KRS 19 November 2026 mencatat FTTI2; KRS 15 September 2026 sebelumnya menggunakan FTTI1.': ('03045052',),
}


def _change_notes(restore):
    courses = sa.table('courses', sa.column('code'), sa.column('semester'), sa.column('description'))
    for note, codes in _NOTES.items():
        labeled = f'Wajib Semester 5\n{note}'
        before, after = (note, labeled) if restore else (labeled, note)
        op.execute(courses.update().where(
            courses.c.semester == 5,
            courses.c.code.in_(codes),
            courses.c.description == before,
        ).values(description=after))


def upgrade():
    _change_notes(True)


def downgrade():
    _change_notes(False)
