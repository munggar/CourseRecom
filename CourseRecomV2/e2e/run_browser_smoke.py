from __future__ import annotations

import csv
import os
import platform
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from datetime import datetime, timedelta, timezone
from io import BytesIO
from pathlib import Path

from openpyxl import Workbook
from pypdf import PdfReader
from reportlab.pdfgen import canvas
from playwright.sync_api import TimeoutError as PlaywrightTimeoutError
from playwright.sync_api import sync_playwright


PROJECT_DIR = Path(__file__).resolve().parents[1]
BACKEND_DIR = PROJECT_DIR / 'backend'
FRONTEND_DIR = PROJECT_DIR / 'frontend'
BACKEND_URL = 'http://127.0.0.1:8000'
FRONTEND_URL = 'http://127.0.0.1:5173'


def wait_for_url(url: str, process: subprocess.Popen, timeout_seconds: int, log_path: Path) -> None:
    deadline = time.monotonic() + timeout_seconds
    last_error = 'not contacted yet'
    while time.monotonic() < deadline:
        if process.poll() is not None:
            log_tail = log_path.read_text(encoding='utf-8', errors='replace')[-6000:]
            raise RuntimeError(f'Server exited with code {process.returncode}: {log_tail}')
        try:
            request = urllib.request.Request(url, method='GET')
            with urllib.request.urlopen(request, timeout=3) as response:
                if response.status == 200:
                    return
        except (urllib.error.URLError, TimeoutError, OSError) as exc:
            last_error = str(exc)
        time.sleep(0.5)
    log_tail = log_path.read_text(encoding='utf-8', errors='replace')[-6000:]
    raise TimeoutError(f'Timed out waiting for {url}: {last_error}\n{log_tail}')


def login(page, username: str, password: str = 'password123') -> None:
    page.get_by_label('NIM, NIP, username, atau email').fill(username)
    page.get_by_label('Password', exact=True).fill(password)
    page.get_by_role('button', name='Masuk', exact=True).click()
    try:
        page.locator('.topbar-label').wait_for(state='visible', timeout=20000)
    except PlaywrightTimeoutError as exc:
        auth_panel = page.locator('.login-box').inner_text(timeout=5000)
        raise AssertionError(
            f'Login failed for {username}; visible auth panel: {auth_panel}'
        ) from exc


def confirm_app_dialog(page) -> None:
    page.get_by_role('dialog', name='Konfirmasi tindakan').wait_for(state='visible', timeout=5000)
    page.get_by_role('button', name='Ya, lanjutkan', exact=True).click()


def check_navigation(page):
    menu = page.locator('.sidebar button:not(.logout-button)')
    labels = menu.all_inner_texts()
    assert 'Dashboard' in labels and 'Panduan' in labels
    for label in [*labels[1:], 'Dashboard']:
        previous = page.locator('.page-transition').element_handle()
        page.locator('.sidebar').get_by_role('button', name=label, exact=True).click()
        previous.wait_for_element_state('hidden')
        page.locator('main .page-skeleton').wait_for(state='hidden')
        assert page.locator('.sidebar .active').inner_text() == label
        assert page.locator('main').inner_text().strip(), label


def check_semester_five(page, temp_path, nim, name, password, capture=None):
    # Exercise actual PDF extraction, including numeric codes with no row number.
    khs = temp_path / 'semester-1-4.pdf'
    pdf = canvas.Canvas(str(khs))
    rows = [
        f'NIM: {nim}', f'Nama Mahasiswa: {name}', 'Program Studi: Sistem dan Teknologi Informasi',
        'Semester 1', 'IPS: 3.5', '03045101 | Kalkulus | 3 | A',
        'Semester 2', 'IPS: 3.5', '030450026 | Jaringan Komputer dan Komunikasi Data | 3 | B',
        'Semester 3', 'IPS: 3.5', '03045032 | Pemrograman Web | 2 | A',
        '03045033 | Praktikum Pemrograman Web | 1 | B',
        'Semester 4', 'IPS: 3.5', '03045042 | Metodologi Pengembangan Sistem Informasi | 3 | A',
    ]
    for i, row in enumerate(rows):
        pdf.drawString(30, 800 - 24 * i, row)
    pdf.save()
    page.locator('#khs-pdf').set_input_files(str(khs))
    page.get_by_role('button', name='Baca dan Pratinjau KHS').click()
    page.get_by_label('IPS wajib semester 4').wait_for()
    assert page.locator('[aria-label^="IPS wajib semester"]').count() == 4
    if capture:
        capture('06', 'Pratinjau KHS', 'mahasiswa')
    with page.expect_response(lambda r: '/mahasiswa/kelas?semester=5' in r.url) as classes:
        with page.expect_response('**/khs/*/confirm') as confirmed:
            page.get_by_role('button', name='konfirmasi & simpan').click()
        assert confirmed.value.ok, confirmed.value.text()
    assert classes.value.ok, classes.value.text()
    if capture:
        capture('07', 'KHS terkonfirmasi', 'mahasiswa')
    page.get_by_role('button', name='Rekomendasi MK', exact=True).click()
    required = page.locator('.draft-course-item-mandatory')
    required.first.wait_for()
    core = {'03045008', '03045050', '03045051', '03045052', '03045053', '03045016'}
    actual_core = {item.split()[0] for item in required.all_inner_texts()}
    assert core == actual_core, f'Expected mandatory semester-five courses {core}, got {actual_core}'
    if capture:
        capture('09', 'Rekomendasi mata kuliah', 'mahasiswa')
        capture('10', 'Alasan dan validasi rekomendasi', 'mahasiswa')
    required.locator('select').first.wait_for()
    for select in required.locator('select').all():
        select.select_option(index=1)
    assert all(s.input_value() for s in required.locator('select').all())
    if capture:
        capture('11', 'Pemilihan kelas paralel', 'mahasiswa')
    page.get_by_text('Draft tersimpan', exact=True).wait_for()
    if capture:
        capture('12', 'Draf KRS tersimpan', 'mahasiswa')
    with page.expect_response(lambda r: r.request.method == 'POST' and
                              r.url.endswith(('/rencana-studi', '/submit'))) as submitted:
        page.get_by_role('button', name='Ajukan ke Dosen PA').click()
    assert submitted.value.ok, submitted.value.text()
    plan = submitted.value.json()
    assert plan['semester'] == 5 and plan['status'] == 'pending'
    assert {item['code'] for item in plan['courses']} == core
    assert sum(item['sks'] for item in plan['courses']) == 13
    if capture:
        capture('13', 'Pengajuan KRS', 'mahasiswa')
    page.get_by_role('button', name='Keluar').click()
    login(page, 'pa001')
    if capture:
        capture('14', 'Dashboard Dosen PA', 'dosen')
    check_navigation(page)
    page.get_by_role('button', name='Bimbingan Mahasiswa', exact=True).click()
    review = page.locator('.history-document').filter(has_text=nim)
    wib = datetime.fromisoformat(plan['updated_at']).astimezone(timezone(timedelta(hours=7)))
    review.get_by_text('Diajukan ', exact=False).wait_for()
    assert wib.strftime('%H.%M') in review.inner_text()
    with page.expect_response('**/dosen/rencana-studi/*') as approved:
        review.get_by_role('button', name='Setujui rencana studi').click()
    assert approved.value.ok, approved.value.text()
    if capture:
        capture('15', 'Persetujuan KRS oleh Dosen PA', 'dosen')
    page.get_by_role('button', name='Keluar').click()
    login(page, nim, password)
    if capture:
        page.locator('section.study-plan-summary').wait_for(state='visible', timeout=15000)
        capture('16', 'KPRS setelah persetujuan KRS', 'mahasiswa')
    with page.expect_response(lambda r: '/pdf-resmi?inline=true' in r.url) as official:
        page.get_by_role('button', name='Preview KRS').click()
    assert official.value.ok, official.value.text()
    reader = PdfReader(BytesIO(official.value.body()))
    content = ' '.join(p.extract_text() for p in reader.pages)
    assert all(code in content for code in core), content
    print('STI semester visibility, KHS 1-4, six mandatory semester-five courses (13 SKS), PA review in WIB and official KRS PDF passed.')


def run_browser_smoke() -> None:
    evidence_dir = Path(os.environ['E2E_EVIDENCE_DIR']) if os.getenv('E2E_EVIDENCE_DIR') else None
    evidence_rows = []
    if evidence_dir:
        evidence_dir.mkdir(parents=True, exist_ok=True)

    with tempfile.TemporaryDirectory(prefix='courserecom-e2e-') as temp_dir:
        temp_path = Path(temp_dir)
        database_path = temp_path / 'courserecom-e2e.sqlite3'
        backend_log = temp_path / 'backend.log'
        frontend_log = temp_path / 'frontend.log'

        environment = os.environ.copy()
        environment.update({
            'ENVIRONMENT': 'testing',
            'DATABASE_URL': f'sqlite:///{database_path}',
            'JWT_SECRET': 'courserecom-e2e-jwt-secret-value-at-least-32-bytes',
            'QR_VERIFICATION_SECRET': 'courserecom-e2e-qr-secret-value-at-least-32-bytes',
            'FRONTEND_URL': FRONTEND_URL,
            'SEED_DEMO_USERS': 'true',
            'API_PROXY_TARGET': BACKEND_URL,
        })

        with backend_log.open('w', encoding='utf-8') as backend_output, frontend_log.open('w', encoding='utf-8') as frontend_output:
            backend = subprocess.Popen(
                [
                    os.environ.get('PYTHON', 'python'),
                    '-m', 'uvicorn',
                    'app.main:app',
                    '--host', '127.0.0.1',
                    '--port', '8000',
                ],
                cwd=BACKEND_DIR,
                env=environment,
                stdout=backend_output,
                stderr=subprocess.STDOUT,
            )
            frontend = None
            try:
                wait_for_url(f'{BACKEND_URL}/api/health', backend, 90, backend_log)
                npm_command = shutil.which('npm.cmd') or shutil.which('npm')
                if not npm_command:
                    raise RuntimeError('npm was not found on PATH.')
                mode = 'preview' if os.getenv('E2E_PREVIEW') == '1' else 'dev'
                frontend_command = ['npm', 'run', mode, '--', '--host', '127.0.0.1', '--port', '5173', '--strictPort']
                if os.name == 'nt':
                    frontend_command = [os.environ.get('COMSPEC', 'cmd.exe'), '/c', npm_command, *frontend_command[1:]]
                frontend = subprocess.Popen(
                    frontend_command,
                    cwd=FRONTEND_DIR,
                    env=environment,
                    stdout=frontend_output,
                    stderr=subprocess.STDOUT,
                )
                wait_for_url(FRONTEND_URL, frontend, 60, frontend_log)

                with sync_playwright() as playwright:
                    browser = playwright.chromium.launch(headless=True, channel=os.getenv('BROWSER_CHANNEL'))
                    context = browser.new_context(timezone_id='UTC', viewport={'width': 1366, 'height': 900})
                    page = context.new_page()
                    page_errors: list[str] = []
                    page.on('pageerror', lambda error: page_errors.append(str(error)))

                    def capture(number: str, title: str, role: str) -> None:
                        if not evidence_dir:
                            return
                        filename = f'{number}_{title.lower().replace(" ", "_")}.png'
                        page.screenshot(path=str(evidence_dir / filename), full_page=True)
                        evidence_rows.append({
                            'id': number,
                            'title': title,
                            'file': filename,
                            'captured_at': datetime.now().astimezone().isoformat(timespec='seconds'),
                            'environment': 'Local isolated SQLite E2E with synthetic test users',
                            'commit': os.getenv('E2E_COMMIT', 'not supplied'),
                            'role': role,
                            'result': 'Captured from the running application',
                        })

                    # Admin journey: cookie login -> skeleton data load -> class schedule -> Excel import template.
                    page.goto(FRONTEND_URL, wait_until='domcontentloaded')
                    if mode == 'preview':
                        home = context.request.get(FRONTEND_URL, headers={'X-Forwarded-Proto': 'https'})
                        assert home.ok
                        for header in ('content-security-policy', 'strict-transport-security',
                                       'x-frame-options', 'x-content-type-options'):
                            assert home.headers[header]
                        for path in ('/docs', '/redoc', '/openapi.json'):
                            assert context.request.get(FRONTEND_URL + path).status == 404
                    for width in (390, 1366):
                        page.set_viewport_size({'width': width, 'height': 900})
                        page.get_by_role('button', name='Masuk', exact=True).wait_for()
                        assert page.evaluate('document.documentElement.scrollWidth <= innerWidth')
                        page.get_by_role('button', name='Tampilkan password').click()
                        assert page.get_by_label('Password', exact=True).get_attribute('type') == 'text'
                        page.get_by_role('button', name='Sembunyikan password').click()
                        assert page.get_by_label('Password', exact=True).get_attribute('type') == 'password'
                    capture('01', 'Login', 'public')

                    def delay_initial_admin_dashboard(route):
                        time.sleep(0.8)
                        route.continue_()

                    page.route('**/api/admin/dashboard', delay_initial_admin_dashboard)
                    login(page, 'admin')
                    page.locator('.page-skeleton').wait_for(state='visible', timeout=5000)
                    assert page.locator('.page-skeleton .skeleton-shape').count() >= 5
                    assert page.locator('.global-loading-overlay').count() == 0, (
                        'The application must not display a blocking full-screen loading overlay.'
                    )
                    page.locator('.network-activity').wait_for(state='visible', timeout=5000)
                    page.locator('.network-activity-track > span').wait_for(state='visible')
                    page.locator('.page-skeleton').wait_for(state='hidden', timeout=20000)
                    page.locator('.network-activity').wait_for(state='hidden', timeout=20000)
                    page.unroute('**/api/admin/dashboard')
                    assert page.locator('.topbar-label').inner_text() == 'Dashboard Admin Prodi'
                    capture('17', 'Dashboard Admin', 'admin')
                    assert page.locator('footer').inner_text().endswith('Kelompok 2')
                    assert page.locator('.global-loading-overlay').count() == 0
                    page_transition = page.locator('.page-transition')
                    page_transition.wait_for(state='visible', timeout=10000)
                    assert page_transition.evaluate(
                        "element => getComputedStyle(element).animationName"
                    ) == 'cr-page-enter', 'The active page should use the shared entrance animation.'

                    page.emulate_media(reduced_motion='reduce')
                    assert page_transition.evaluate(
                        "element => getComputedStyle(element).animationName"
                    ) == 'none', 'Reduced-motion preference must disable page entrance animations.'
                    page.emulate_media(reduced_motion='no-preference')

                    session_cookie = next(
                        (cookie for cookie in context.cookies() if cookie['name'] == 'course_recom_session'),
                        None,
                    )
                    assert session_cookie is not None, 'Browser login did not create the session cookie.'
                    assert session_cookie['httpOnly'] is True, 'Session cookie must be HttpOnly.'
                    assert session_cookie['sameSite'].lower() == 'lax'
                    assert page.evaluate("localStorage.getItem('courseRecomToken')") is None, (
                        'Browser login must not persist JWT in localStorage.'
                    )

                    check_navigation(page)
                    page.get_by_role('button', name='Kelas & Jadwal').click()
                    page.get_by_role('heading', name='Tambah kelas dari Excel').wait_for(
                        state='visible',
                        timeout=15000,
                    )
                    capture('18', 'Kelas dan Jadwal Admin', 'admin')
                    with page.expect_download(timeout=20000) as download_info:
                        page.get_by_role('button', name='Unduh template Excel').click()
                    download = download_info.value
                    downloaded_path = Path(download.path())
                    assert downloaded_path.read_bytes()[:2] == b'PK', 'Excel template is not a valid XLSX ZIP package.'

                    # Admin onboarding: regular import creates a student account and exports its initial credentials.
                    student_nim = 'E2E' + str(int(time.time()))[-10:]
                    student_name = 'Mahasiswa Browser Uji'
                    roster_file = temp_path / 'roster-e2e.xlsx'
                    workbook = Workbook()
                    worksheet = workbook.active
                    worksheet.title = 'Data Mahasiswa'
                    worksheet.append(['NIM', 'Nama Lengkap', 'Program Studi', 'Angkatan'])
                    worksheet.append([student_nim, student_name, 'Sistem dan Teknologi Informasi', '2022'])
                    worksheet['A2'].number_format = '@'
                    workbook.save(roster_file)

                    page.get_by_role('button', name='Impor & Akun Mahasiswa').click()
                    page.get_by_role('heading', name='Impor Data & Pembuatan Akun').wait_for(state='visible', timeout=15000)
                    page.locator('input[type="file"]').set_input_files(str(roster_file))
                    page.get_by_role('button', name='Validasi & buat akun', exact=True).click()
                    confirm_app_dialog(page)
                    page.get_by_role('heading', name='Kredensial akun awal siap diunduh').wait_for(
                        state='visible',
                        timeout=20000,
                    )
                    with page.expect_download(timeout=20000) as credentials_download_info:
                        page.get_by_role('button', name='Unduh 1 kredensial akun mahasiswa').click()
                    credentials_path = Path(credentials_download_info.value.path())
                    with credentials_path.open('r', encoding='utf-8-sig', newline='') as stream:
                        credentials = next(csv.DictReader(stream))
                    assert credentials['NIM'] == student_nim
                    assert credentials['Username'] == student_nim
                    initial_password = credentials['Password Awal']
                    assert initial_password == 'uhamka123'

                    origin = {'Origin': FRONTEND_URL}
                    if os.getenv('COURSE_CATALOG'):
                        catalog = Path(os.environ['COURSE_CATALOG'])
                        imported = context.request.post(f'{FRONTEND_URL}/api/admin/import-data', headers=origin, multipart={
                            'file': {'name': catalog.name, 'mimeType': 'application/octet-stream', 'buffer': catalog.read_bytes()},
                        })
                        assert imported.ok, imported.text()
                    assigned = context.request.patch(
                        f'{FRONTEND_URL}/api/admin/students/{student_nim}/advisor', headers=origin, data={'advisor_nim': 'pa001'},
                    )
                    assert assigned.ok, assigned.text()

                    # Reimporting the same roster row must not create or rotate credentials.
                    page.locator('input[type="file"]').set_input_files(str(roster_file))
                    page.get_by_role('button', name='Validasi & buat akun', exact=True).click()
                    confirm_app_dialog(page)
                    page.get_by_text('1 akun sudah tersedia', exact=False).wait_for(state='visible', timeout=15000)

                    # The shared initial password triggers an optional suggestion modal, not a forced change.
                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    login(page, student_nim, initial_password)
                    page.get_by_role('dialog', name='Amankan akun Anda').wait_for(state='visible', timeout=15000)
                    page.get_by_role('button', name='Nanti').click()
                    assert page.get_by_role('dialog', name='Amankan akun Anda').count() == 0
                    assert page.locator('.topbar-label').inner_text() == 'Dashboard Mahasiswa'
                    capture('02', 'Dashboard Mahasiswa', 'mahasiswa')
                    page.get_by_role('button', name='Edit Profil', exact=True).click()
                    page.locator('main .page-skeleton').wait_for(state='hidden', timeout=15000)
                    capture('03', 'Profil Mahasiswa', 'mahasiswa')
                    page.get_by_role('button', name='Minat & Profil', exact=True).click()
                    page.locator('main .page-skeleton').wait_for(state='hidden', timeout=15000)
                    capture('04', 'Peminatan Mahasiswa', 'mahasiswa')
                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    login(page, 'admin')
                    page.get_by_role('heading', name='Data Mahasiswa').wait_for(state='visible', timeout=15000)
                    student_row = page.locator('tr').filter(has_text=student_nim)
                    student_row.get_by_role('button', name='Reset password').wait_for(state='visible', timeout=15000)
                    student_row.get_by_role('button', name='Reset password').click()
                    confirm_app_dialog(page)
                    page.get_by_role('heading', name='Password sementara berhasil dibuat').wait_for(state='visible', timeout=15000)
                    temporary_password = page.locator('.notice code').inner_text()
                    assert temporary_password and temporary_password != initial_password

                    # Admin-issued temporary password is used in Lupa Password to set a personal password.
                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    assert not any(cookie['name'] == 'course_recom_session' for cookie in context.cookies())
                    assert page.get_by_role('button', name='Daftar mahasiswa lanjut studi').count() == 0
                    page.get_by_role('button', name='Lupa Password').click()
                    page.get_by_label('NIM / Username').fill(student_nim)
                    page.get_by_label('Password lama / sementara dari Admin').fill(temporary_password)
                    student_new_password = 'student-browser-password-2026'
                    page.get_by_label('Password baru (minimal 8 karakter)').fill(student_new_password)
                    page.get_by_label('Konfirmasi password baru').fill(student_new_password)
                    page.get_by_role('button', name='Simpan Password Baru').click()
                    page.get_by_role('button', name='Masuk', exact=True).wait_for(state='visible', timeout=15000)
                    login(page, student_nim, student_new_password)
                    assert page.locator('.topbar-label').inner_text() == 'Dashboard Mahasiswa'
                    check_navigation(page)
                    page.get_by_role('button', name='Kurikulum', exact=True).click()
                    terms = page.locator('.curriculum-semester')
                    terms.first.wait_for()
                    capture('08', 'Katalog Kurikulum', 'mahasiswa')
                    assert terms.count() == 8
                    for i, code in enumerate(['03045018', '03045024', '03045015', '03045049',
                                              '03045078', '03045036', '03045078', '03045038']):
                        assert code in terms.nth(i).inner_text(), (i + 1, code)
                    assert '03045078' not in terms.nth(2).inner_text()
                    assert '03045064' in terms.nth(5).inner_text()
                    assert '03045062' not in terms.nth(5).inner_text()
                    assert '6 mata kuliah wajib · 13 SKS wajib' in terms.nth(4).inner_text()
                    page.get_by_role('button', name='Upload KHS').click()
                    page.get_by_role('heading', name='Unggah KHS Lengkap').wait_for(
                        state='visible',
                        timeout=15000,
                    )
                    capture('05', 'Upload KHS', 'mahasiswa')
                    assert page.locator('input[type="file"]').count() >= 1
                    check_semester_five(page, temp_path, student_nim, student_name, student_new_password, capture)
                    page.get_by_role('button', name='Tutup', exact=True).click()

                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    assert page.get_by_role('radio').count() == 0
                    assert page.get_by_role('button', name='Tampilkan password').count() == 1
                    for attempt in range(6):
                        response = context.request.post(f'{FRONTEND_URL}/api/auth/login', data={
                            'username': student_nim, 'password': 'incorrect-test-password',
                        })
                        assert response.status == (401 if attempt < 5 else 429), (attempt + 1, response.status)
                    assert int(response.headers['retry-after']) > 0
                    assert page.evaluate("localStorage.getItem('courseRecomToken')") is None
                    assert not page_errors, f'Browser JavaScript errors: {page_errors}'

                    if evidence_rows:
                        with (evidence_dir / 'manifest.csv').open('w', encoding='utf-8-sig', newline='') as manifest:
                            writer = csv.DictWriter(manifest, fieldnames=list(evidence_rows[0]))
                            writer.writeheader()
                            writer.writerows(evidence_rows)
                        assert len(evidence_rows) == 18, f'Expected 18 real screenshots, captured {len(evidence_rows)}.'

                    browser.close()
            finally:
                for process in (frontend, backend):
                    if process is not None and process.poll() is None:
                        if os.name == 'nt':
                            subprocess.run(
                                ['taskkill', '/F', '/T', '/PID', str(process.pid)],
                                check=False,
                                stdout=subprocess.DEVNULL,
                                stderr=subprocess.DEVNULL,
                            )
                        else:
                            process.terminate()
                        try:
                            process.wait(timeout=10)
                        except subprocess.TimeoutExpired:
                            process.kill()
                            process.wait(timeout=5)


if __name__ == '__main__':
    run_browser_smoke()
    print('CourseRecom browser E2E smoke checks passed.')
