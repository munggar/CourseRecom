from io import BytesIO

from openpyxl import Workbook

from app.services.course_catalog import parse_course_catalog


def test_xlsx_catalog_maps_indonesian_columns_prerequisites_and_repeated_semesters():
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.append(['semester', 'kode_mk', 'nama_mk', 'kategori', 'sks', 'Mata Kuliah Prasyarat', 'Keterangan / Catatan'])
    worksheet.append(['Semester 1', 'TI001', 'Algoritma Dasar', 'Komputasi', 3, 'Tidak Ada', 'Wajib Semester 1'])
    worksheet.append(['Semester 3', 'TI002', 'Struktur Data', 'Komputasi', 2, 'Algoritma Dasar', 'Wajib Semester 3'])
    worksheet.append(['Semester 5', 'TI003', 'Komunikasi', 'Umum', 2, 'Tidak Ada', 'Dapat diambil'])
    worksheet.append(['Semester 3', 'TI003', 'Komunikasi', 'Pilihan', 2, 'Tidak Ada', 'Dapat diambil'])
    content = BytesIO()
    workbook.save(content)

    courses, replaces_catalog = parse_course_catalog(content.getvalue(), 'kurikulum.xlsx')

    assert replaces_catalog is True
    assert len(courses) == 3
    data_structures = next(course for course in courses if course['code'] == 'TI002')
    assert data_structures['prerequisite_text'] == 'Algoritma Dasar'
    assert data_structures['prerequisite_codes'] == 'TI001'
    communication = next(course for course in courses if course['code'] == 'TI003')
    assert communication['semester'] == 3
    assert communication['available_semesters'] == '3,5'
    assert communication['category'] == 'Pilihan'
    assert communication['description'] == 'Dapat diambil'


def test_admin_catalog_preserves_semester_notes_and_exact_practicum_prerequisite():
    from app.services.recommendation import is_mandatory_course

    workbook = Workbook()
    sheet = workbook.active
    sheet.append(['SEMESTER 1', 'Kode_MK', 'Nama_MK', 'Jenis_MK', 'Bobot_MK', 'Prasyarat_MK', None])
    sheet.append(['Semester 3', '03045032', 'Pemrograman Web', 'Inti', 2, '', 'Wajib Semester 3'])
    sheet.append(['Semester 3', '03045033', 'Praktikum Pemrograman Web', 'Inti', 1, '', 'Wajib Semester 3'])
    sheet.append(['SEMESTER 5'])
    sheet.append(['Semester 5', '03045052', 'Praktikum Mobile Application', 'Inti', 1,
                  'Praktikum Pemrograman Web', 'Wajib Semester 5'])
    content = BytesIO()
    workbook.save(content)
    courses, _ = parse_course_catalog(content.getvalue(), 'admin.xlsx')
    mobile = next(item for item in courses if item['code'] == '03045052')
    assert mobile['prerequisite_codes'] == '03045033'
    assert is_mandatory_course(mobile, 5)
    assert not is_mandatory_course(mobile, 6)


def test_csv_catalog_import_keeps_merge_behavior():
    content = (
        'code,name,sks,semester,category,description,prerequisite_codes\n'
        'TI001,Algoritma Dasar,3,1,Komputasi,Wajib,\n'
    ).encode()

    courses, replaces_catalog = parse_course_catalog(content, 'kurikulum.csv')

    assert replaces_catalog is False
    assert courses[0]['code'] == 'TI001'
    assert courses[0]['available_semesters'] == '1'


def test_headerless_faculty_workbook_imports_semester_blocks_and_excel_numeric_codes():
    workbook = Workbook()
    worksheet = workbook.active
    worksheet.title = 'Prasyarat Mata Kuliah'
    worksheet.append(['DAFTAR MATA KULIAH, KATEGORI, DAN PRASYARAT PENGAMBILAN'])
    worksheet.append(['Program Studi Sistem dan Teknologi Informasi (S1)'])
    worksheet.append(['SEMESTER 1'])
    worksheet.append(['Semester 1', '03045001', 'Algoritma Dasar', 'Inti Teknologi', 3, 'Tidak Ada', 'Wajib Semester 1'])
    # Numeric cells may have lost a leading zero when the workbook was edited.
    worksheet.append(['Semester 1', 3045002, 'Pendidikan Pancasila', 'MKWU', 2, 'Tidak Ada', 'Wajib Semester 1'])
    # This numeric code would collide with a different explicit text code if
    # a leading zero were added blindly; keep the numeric source value distinct.
    worksheet.append(['Semester 1', 3045022, 'Bahasa Indonesia', 'MKWU', 2, 'Tidak Ada', 'Wajib Semester 1'])
    worksheet.append(['SEMESTER 5'])
    worksheet.append(['Semester 5', 3045078, 'Inovasi dan Pemikiran Desain', 'Matkul Pengayaan', 3, 'Tidak Ada', 'Dapat diambil di semester 5/6'])
    worksheet.append(['SEMESTER 6'])
    worksheet.append(['Semester 6', '03045078', 'Inovasi dan Pemikiran Desain', 'Matkul Pengayaan', 3, 'Tidak Ada', 'Dapat diambil di semester 5/6'])
    worksheet.append(['Semester 2', '03045022', 'Bahasa Inggris', 'MKWU', 2, 'Tidak Ada', 'Wajib Semester 2'])

    content = BytesIO()
    workbook.save(content)

    courses, replaces_catalog = parse_course_catalog(content.getvalue(), 'prasyarat_mata_kuliah.xlsx')

    assert replaces_catalog is True
    assert len(courses) == 5
    pancasila = next(item for item in courses if item['name'] == 'Pendidikan Pancasila')
    assert pancasila['code'] == '03045002'
    communication = next(item for item in courses if item['name'] == 'Bahasa Indonesia')
    assert communication['code'] == '3045022'
    english = next(item for item in courses if item['name'] == 'Bahasa Inggris')
    assert english['code'] == '03045022'
    innovation = next(item for item in courses if item['name'] == 'Inovasi dan Pemikiran Desain')
    assert innovation['code'] == '03045078'
    assert innovation['available_semesters'] == '5,6'
    assert innovation['description'] == 'Dapat diambil di semester 5/6'


def test_xlsx_catalog_import_handles_missing_worksheet_dimension_metadata():
    from zipfile import ZIP_DEFLATED, ZipFile
    from xml.etree import ElementTree

    workbook = Workbook()
    sheet = workbook.active
    sheet.append(['semester', 'kode_mk', 'nama_mk', 'kategori', 'sks', 'Mata Kuliah Prasyarat', 'Keterangan / Catatan'])
    sheet.append(['Semester 1', '03045001', 'Algoritma Dasar', 'Komputasi', 3, 'Tidak Ada', 'Wajib Semester 1'])
    sheet.append(['Semester 2', '03045002', 'Struktur Data', 'Komputasi', 2, 'Algoritma Dasar', 'Wajib Semester 2'])
    original = BytesIO()
    workbook.save(original)

    # Excel files without the optional worksheet dimension tag are valid.
    # ReadOnlyWorksheet.max_row becomes None for this file in openpyxl.
    source = BytesIO(original.getvalue())
    patched = BytesIO()
    with ZipFile(source, 'r') as archive, ZipFile(patched, 'w', ZIP_DEFLATED) as output:
        for item in archive.infolist():
            payload = archive.read(item.filename)
            if item.filename == 'xl/worksheets/sheet1.xml':
                root = ElementTree.fromstring(payload)
                dimension = root.find('{http://schemas.openxmlformats.org/spreadsheetml/2006/main}dimension')
                if dimension is not None:
                    root.remove(dimension)
                payload = ElementTree.tostring(root, encoding='utf-8', xml_declaration=True)
            output.writestr(item, payload)

    courses, replaces_catalog = parse_course_catalog(patched.getvalue(), 'catalog_without_dimension.xlsx')

    assert replaces_catalog is True
    assert [course['code'] for course in courses] == ['03045001', '03045002']
    assert courses[1]['prerequisite_codes'] == '03045001'
