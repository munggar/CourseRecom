from __future__ import annotations

import csv
import os
import shutil
import subprocess
import tempfile
import time
import urllib.error
import urllib.request
from pathlib import Path

from openpyxl import Workbook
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
    page.get_by_label('NIM atau Username').fill(username)
    page.get_by_label('Password', exact=True).fill(password)
    page.get_by_role('button', name='Masuk', exact=True).click()
    try:
        page.locator('.topbar-label').wait_for(state='visible', timeout=20000)
    except PlaywrightTimeoutError as exc:
        auth_panel = page.locator('.login-box').inner_text(timeout=5000)
        raise AssertionError(
            f'Login failed for {username} as {role_label}; visible auth panel: {auth_panel}'
        ) from exc


def run_browser_smoke() -> None:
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
                frontend_command = ['npm', 'run', 'dev', '--', '--host', '127.0.0.1', '--port', '5173', '--strictPort']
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
                    browser = playwright.chromium.launch(headless=True)
                    context = browser.new_context(viewport={'width': 1440, 'height': 1000})
                    page = context.new_page()
                    page_errors: list[str] = []
                    page.on('pageerror', lambda error: page_errors.append(str(error)))

                    # Admin journey: cookie login -> skeleton data load -> class schedule -> Excel import template.
                    page.goto(FRONTEND_URL, wait_until='domcontentloaded')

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
                    page.locator('.page-skeleton').wait_for(state='hidden', timeout=20000)
                    page.unroute('**/api/admin/dashboard')
                    assert page.locator('.topbar-label').inner_text() == 'Dashboard Admin Prodi'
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

                    page.get_by_role('button', name='Kelas & Jadwal').click()
                    page.get_by_role('heading', name='Tambah kelas dari Excel').wait_for(
                        state='visible',
                        timeout=15000,
                    )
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
                    page.once('dialog', lambda dialog: dialog.accept())
                    page.get_by_role('button', name='Validasi & buat akun', exact=True).click()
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

                    # Reimporting the same roster row must not create or rotate credentials.
                    page.locator('input[type="file"]').set_input_files(str(roster_file))
                    page.once('dialog', lambda dialog: dialog.accept())
                    page.get_by_role('button', name='Validasi & buat akun', exact=True).click()
                    page.get_by_text('1 akun sudah tersedia', exact=False).wait_for(state='visible', timeout=15000)

                    # The shared initial password triggers an optional suggestion modal, not a forced change.
                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    login(page, student_nim, initial_password)
                    page.get_by_role('dialog', name='Amankan akun Anda').wait_for(state='visible', timeout=15000)
                    page.get_by_role('button', name='Nanti').click()
                    assert page.get_by_role('dialog', name='Amankan akun Anda').count() == 0
                    assert page.locator('.topbar-label').inner_text() == 'Dashboard Mahasiswa'
                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    login(page, 'admin')
                    page.get_by_role('heading', name='Data Mahasiswa').wait_for(state='visible', timeout=15000)
                    student_row = page.locator('tr').filter(has_text=student_nim)
                    student_row.get_by_role('button', name='Reset password').wait_for(state='visible', timeout=15000)
                    page.once('dialog', lambda dialog: dialog.accept())
                    student_row.get_by_role('button', name='Reset password').click()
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
                    page.get_by_role('button', name='Upload KHS').click()
                    page.get_by_role('heading', name='Unggah KHS Lengkap').wait_for(
                        state='visible',
                        timeout=15000,
                    )
                    assert page.locator('input[type="file"]').count() >= 1

                    page.get_by_role('button', name='Keluar').click()
                    page.get_by_text('Rencanakan Studi Lebih Cerdas').wait_for(state='visible', timeout=15000)
                    assert page.get_by_role('radio').count() == 0
                    assert page.get_by_role('button', name='Tampilkan password').count() == 1
                    assert page.evaluate("localStorage.getItem('courseRecomToken')") is None
                    assert not page_errors, f'Browser JavaScript errors: {page_errors}'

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
    try:
        run_browser_smoke()
    except PlaywrightTimeoutError as exc:
        raise SystemExit(f'Browser E2E timed out: {exc}') from exc
    print('CourseRecom browser E2E smoke checks passed.')
