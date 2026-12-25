import csv
import io
import re
import unicodedata
from zipfile import BadZipFile
from xml.etree.ElementTree import ParseError

from openpyxl import load_workbook
from openpyxl.utils.exceptions import InvalidFileException


FIELD_ALIASES = {
    'semester': {'semester'},
    'code': {'code', 'kodemk'},
    'name': {'name', 'namamk'},
    'category': {'category', 'kategori', 'jenis', 'jenismk'},
    'sks': {'sks', 'bobotmk'},
    'prerequisite_text': {'prerequisite', 'prasyarat', 'prasyaratmk', 'matakuliahprasyarat', 'prerequisitecodes'},
    'description': {'description', 'keterangan', 'keterangancatatan', 'catatan'},
    'day': {'day', 'hari'},
    'time': {'time', 'waktu'},
}
REQUIRED_FIELDS = {'semester', 'code', 'name', 'category', 'sks'}
STI_PROGRAM = 'Sistem dan Teknologi Informasi'


def _offered_semesters(description: str) -> set[int]:
    """Read explicit lists in the notes, not arbitrary numbers in prerequisites."""
    offers = set()
    for match in re.finditer(
        r'\bdapat\s+diambil\s+(?:di\s+|mulai\s+)?sem(?:ester)?\.?\s+'
        r'(\d{1,2}(?:\s*/\s*\d{1,2})+)(?!\d)', description, re.IGNORECASE,
    ):
        values = {int(value) for value in match[1].split('/')}
        if all(1 <= number <= 14 for number in values):
            offers.update(values)
    return offers


def _normalized_header(value: object) -> str:
    return re.sub(r'[^a-z0-9]', '', str(value or '').casefold())


def _normalized_name(value: str) -> str:
    value = unicodedata.normalize('NFKD', value).casefold()
    value = ''.join(character for character in value if not unicodedata.combining(character))
    return ' '.join(re.findall(r'[a-z0-9]+', value))


def _normalize_headers(headers: list[object]) -> dict[int, str]:
    normalized: dict[int, str] = {}
    for index, value in enumerate(headers):
        header = _normalized_header(value)
        if re.fullmatch(r'semester\d+', header):
            normalized[index] = 'semester'
            continue
        for field, aliases in FIELD_ALIASES.items():
            if header in aliases:
                normalized[index] = field
                break
    return normalized


def _semester_number(value: object, row_number: int) -> int:
    match = re.search(r'\d{1,2}', str(value or ''))
    if not match or not 1 <= int(match.group()) <= 14:
        raise ValueError(f'Baris {row_number}: semester harus bernilai 1 sampai 14.')
    return int(match.group())


def _credits(value: object, row_number: int) -> int:
    try:
        number = float(value)
    except (TypeError, ValueError) as exc:
        raise ValueError(f'Baris {row_number}: SKS harus berupa angka bulat.') from exc
    if not number.is_integer() or not 1 <= number <= 10:
        raise ValueError(f'Baris {row_number}: SKS harus bernilai 1 sampai 10.')
    return int(number)


def _read_rows(headers: list[object], data_rows: list[tuple[object, ...]], first_data_row: int) -> list[dict]:
    header_map = _normalize_headers(headers)
    # Some faculty workbooks leave the trailing notes header blank while
    # populating that column with labels such as "Wajib Semester 1".
    if 'description' not in header_map.values():
        populated_trailing_columns = [
            index for index in range(len(headers))
            if index not in header_map
            and all(index > mapped_index for mapped_index in header_map)
            and any(index < len(row) and str(row[index] or '').strip() for row in data_rows)
        ]
        if populated_trailing_columns:
            header_map[populated_trailing_columns[-1]] = 'description'
    missing = REQUIRED_FIELDS - set(header_map.values())
    if missing:
        raise ValueError(f'Kolom wajib belum lengkap: {", ".join(sorted(missing))}.')

    courses_by_code: dict[str, dict] = {}
    for row_number, values in enumerate(data_rows, start=first_data_row):
        row = {
            field: str(values[index] or '').strip()
            for index, field in header_map.items()
            if index < len(values)
        }
        if not any(row.get(field) for field in ('code', 'name', 'sks', 'category')):
            continue

        code = row.get('code', '').upper()
        name = row.get('name', '')
        category = row.get('category', '')
        if not code or not name or not category:
            raise ValueError(f'Baris {row_number}: kode, nama, dan kategori wajib diisi.')
        if len(code) > 20 or len(name) > 120 or len(category) > 60:
            raise ValueError(f'Baris {row_number}: kode, nama, atau kategori melebihi batas panjang.')

        semester = _semester_number(row.get('semester'), row_number)
        sks = _credits(row.get('sks'), row_number)
        course = courses_by_code.get(code)
        if course and course['sks'] != sks:
            raise ValueError(f'Baris {row_number}: data SKS untuk kode {code} tidak konsisten.')

        if not course:
            course = {
                'code': code,
                'name': name,
                'sks': sks,
                'semester': semester,
                'available_semesters': {semester},
                'category': category,
                'description': row.get('description', ''),
                'prerequisite_text': row.get('prerequisite_text', ''),
                'prerequisite_codes': '',
                'day': row.get('day', ''),
                'time': row.get('time', ''),
            }
            courses_by_code[code] = course
        else:
            course['available_semesters'].add(semester)
            course['semester'] = min(course['semester'], semester)
            course['category'] = category
            if len(name) > len(course['name']):
                course['name'] = name
            for field in ('description', 'prerequisite_text', 'day', 'time'):
                value = row.get(field, '')
                if value and value not in course[field].split('\n'):
                    course[field] = '\n'.join(filter(None, [course[field], value]))

    courses = list(courses_by_code.values())
    name_to_codes: dict[str, set[str]] = {}
    for course in courses:
        name_to_codes.setdefault(_normalized_name(course['name']), set()).add(course['code'])

    for course in courses:
        course['available_semesters'].update(_offered_semesters(course['description']))
        course['semester'] = min(course['available_semesters'])
        prerequisites = course['prerequisite_text']
        normalized_prerequisites = _normalized_name(prerequisites)
        if normalized_prerequisites in {'', 'tidak ada', 'none', 'n a'}:
            resolved_codes: set[str] = set()
        elif normalized_prerequisites in name_to_codes:
            # A single practicum prerequisite must not also require the lecture
            # just because its shorter name occurs inside the practicum name.
            resolved_codes = name_to_codes[normalized_prerequisites]
        else:
            resolved_codes = set()
            # The STI workbook abbreviates these two names in compound requirements.
            aliases = {
                'algoritma': 'algoritma dan dasar pemrograman',
                'sistem informasi manajemen': 'pengembangan sistem informasi manajemen',
            }
            for part in re.split(r'[,;\n]', prerequisites):
                target = aliases.get(_normalized_name(part))
                if target and len(name_to_codes.get(target, ())) == 1:
                    resolved_codes.update(name_to_codes[target])
            for name, codes in name_to_codes.items():
                if name and f' {name} ' in f' {normalized_prerequisites} ':
                    resolved_codes.update(codes)
            for code in courses_by_code:
                if re.search(rf'(?<![A-Z0-9]){re.escape(code)}(?![A-Z0-9])', prerequisites, re.IGNORECASE):
                    resolved_codes.add(code)
        course['prerequisite_codes'] = ','.join(sorted(resolved_codes - {course['code']}))
        course['available_semesters'] = ','.join(
            str(number) for number in sorted(course['available_semesters'])
        )

    return courses


def _looks_like_positional_course_row(values: tuple[object, ...]) -> bool:
    """Recognize the faculty workbook layout: semester, code, name, category, SKS, prerequisite, note."""
    if len(values) < 5:
        return False
    semester, code, name, category, sks = values[:5]
    if not re.search(r'\bsemester\b', str(semester or ''), re.IGNORECASE):
        return False
    if code is None or not str(code).strip() or not str(name or '').strip() or not str(category or '').strip():
        return False
    try:
        float(sks)
    except (TypeError, ValueError):
        return False
    return True


def _normalize_positional_excel_code(
    value: object,
    course_name: object,
    text_code_names: dict[str, set[str]],
) -> str:
    """Restore an Excel-stripped leading zero when other rows confirm the same course."""
    if isinstance(value, bool):
        return str(value).strip().upper()
    if isinstance(value, (int, float)) and float(value).is_integer():
        raw_code = str(int(value))
        padded_code = f'0{raw_code}'
        existing_names = text_code_names.get(padded_code, set())
        normalized_name = _normalized_name(str(course_name or ''))
        # Do not merge two different courses when a padded numeric code collides
        # with an explicit text code already used by another course in the file.
        if existing_names and normalized_name not in existing_names:
            return raw_code
        return padded_code
    return str(value or '').strip().upper()


def parse_course_catalog(content: bytes, filename: str) -> tuple[list[dict], bool]:
    if filename.lower().endswith('.xlsx'):
        try:
            # Non-read-only loading lets openpyxl calculate worksheet dimensions when
            # an Excel producer omits the optional <dimension> metadata. In
            # read-only mode max_row can be None, which breaks the header scan.
            workbook = load_workbook(io.BytesIO(content), data_only=True, read_only=False)
            worksheet = None
            header_row_number = None
            scan_limit = 30
            for candidate in workbook.worksheets:
                preview_rows = list(candidate.iter_rows(
                    min_row=1,
                    max_row=min(candidate.max_row, scan_limit),
                    values_only=True,
                ))
                detected_header = next(
                    (
                        row_number for row_number, row in enumerate(preview_rows, start=1)
                        if REQUIRED_FIELDS.issubset(set(_normalize_headers(row).values()))
                    ),
                    None,
                )
                has_faculty_layout = any(_looks_like_positional_course_row(row) for row in preview_rows)
                if detected_header is not None or has_faculty_layout:
                    worksheet = candidate
                    header_row_number = detected_header
                    break

            if worksheet is None:
                raise ValueError(
                    'Format katalog tidak dikenali. Gunakan header katalog standar atau format daftar prodi '
                    'dengan kolom Semester, Kode, Nama Mata Kuliah, Kategori, SKS, Prasyarat, dan Keterangan.'
                )

            if header_row_number is not None:
                rows = list(
                    worksheet.iter_rows(
                        min_row=header_row_number + 1,
                        max_row=worksheet.max_row,
                        values_only=True,
                    )
                )
                headers = next(
                    worksheet.iter_rows(
                        min_row=header_row_number,
                        max_row=header_row_number,
                        values_only=True,
                    )
                )
                courses = _read_rows(list(headers), rows, header_row_number + 1)
            else:
                # Faculty workbook layout has title rows and semester divider rows,
                # but no literal column-header row. Its course fields are in A:G.
                raw_rows = list(worksheet.iter_rows(
                    min_row=1,
                    max_row=worksheet.max_row,
                    values_only=True,
                ))
                text_code_names: dict[str, set[str]] = {}
                for row in raw_rows:
                    if _looks_like_positional_course_row(row) and isinstance(row[1], str):
                        text_code_names.setdefault(str(row[1]).strip().upper(), set()).add(
                            _normalized_name(str(row[2] or ''))
                        )

                positional_headers = [
                    'semester',
                    'kode_mk',
                    'nama_mk',
                    'kategori',
                    'sks',
                    'Mata Kuliah Prasyarat',
                    'Keterangan / Catatan',
                ]
                positional_rows = []
                detected_rows = 0
                for row in raw_rows:
                    if not _looks_like_positional_course_row(row):
                        positional_rows.append(())
                        continue
                    values = list(row[:7])
                    values[1] = _normalize_positional_excel_code(
                        values[1], values[2], text_code_names,
                    )
                    positional_rows.append(tuple(values))
                    detected_rows += 1

                if not detected_rows:
                    raise ValueError('Tidak ditemukan baris mata kuliah pada format daftar prodi.')
                courses = _read_rows(positional_headers, positional_rows, 1)

            if not courses:
                raise ValueError('File Excel tidak berisi data mata kuliah.')
            return courses, True
        except (OSError, ValueError, KeyError, BadZipFile, InvalidFileException, ParseError) as exc:
            raise ValueError(f'Excel tidak dapat dibaca: {exc}') from exc
        finally:
            if 'workbook' in locals():
                workbook.close()

    if filename.lower().endswith('.csv'):
        try:
            reader = csv.reader(io.StringIO(content.decode('utf-8-sig')))
            rows = list(reader)
        except (UnicodeDecodeError, csv.Error) as exc:
            raise ValueError(f'CSV tidak dapat dibaca: {exc}') from exc
        if not rows:
            raise ValueError('CSV tidak memiliki baris header.')
        courses = _read_rows(rows[0], [tuple(row) for row in rows[1:]], 2)
        if not courses:
            raise ValueError('File CSV tidak berisi data mata kuliah.')
        return courses, False

    raise ValueError('Impor katalog hanya mendukung file Excel (.xlsx) atau CSV.')
