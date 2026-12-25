"""FTII UHAMKA program-specific academic interest catalog.

Only STI labels are retained as the user's requested legacy choices. Other
programs are explicitly described as academic-interest areas unless a formal
specialization is confirmed by the program's published curriculum.
"""
import re
import json

from app.models import SystemSetting


PROGRAM_INTERESTS = {
    "Sistem dan Teknologi Informasi": {
        "kind": "Peminatan resmi program studi",
        "options": ["Manajemen Sistem Informasi", "Kecerdasan Bisnis"],
        "note": "Mengikuti dua peminatan STI yang digunakan dalam data akademik CourseRecom.",
    },
    "Teknik Informatika": {
        "kind": "Arah minat berdasarkan profil lulusan",
        "options": [
            "Software Engineer",
            "Manajer Proyek TI",
            "Data Scientist",
            "Analisis dan Rekayasa Jaringan",
            "Perancangan UI/UX",
        ],
        "note": "Pilihan dirangkum dari profil lulusan dan capaian pembelajaran di laman resmi Prodi Teknik Informatika; bukan peminatan formal.",
    },
    "Teknik Mesin": {
        "kind": "Arah minat berdasarkan bidang keilmuan",
        "options": ["Manufaktur", "Energi dan Konversi Energi", "Material", "Sistem Mekanikal"],
        "note": "Dirangkum dari visi dan misi Prodi Teknik Mesin UHAMKA yang menyebut bidang manufaktur, energi, material, dan mekanikal; bukan klaim jalur peminatan formal.",
    },
    "Teknik Elektro": {
        "kind": "Spesialisasi bidang program studi",
        "options": ["Teknik Telekomunikasi"],
        "note": "Laman resmi Prodi Teknik Elektro menyebut spesialisasi bidang Teknik Telekomunikasi; tidak memecahnya menjadi subpeminatan yang belum terverifikasi.",
    },
    "Teknologi Rekayasa Mekatronika": {
        "kind": "Arah minat berdasarkan profil lulusan",
        "options": [
            "Pengembangan Robotika",
            "Pemeliharaan Industri",
            "Manajemen Proyek Mekatronika",
        ],
        "note": "Mengikuti tiga profil lulusan resmi TRM: Robotics Development Engineer, Industrial Maintenance Engineer, dan Mechatronics Project Manager; bukan peminatan formal.",
    },
}


def get_program_interest_catalog(db=None):
    catalog = {program: {**value, 'options': list(value['options'])} for program, value in PROGRAM_INTERESTS.items()}
    if db is None:
        return catalog
    setting = db.query(SystemSetting).filter(SystemSetting.key == 'program_interest_options').first()
    if not setting:
        return catalog
    try:
        options_by_program = json.loads(setting.value)
    except (TypeError, json.JSONDecodeError):
        return catalog
    if not isinstance(options_by_program, dict):
        return catalog
    for program, options in options_by_program.items():
        if program not in catalog or not isinstance(options, list):
            continue
        cleaned = [' '.join(str(option).strip().split()) for option in options]
        cleaned = [option for option in cleaned if option]
        if cleaned and len(cleaned) <= 20 and len({option.casefold() for option in cleaned}) == len(cleaned) and all(len(option) <= 100 for option in cleaned):
            catalog[program]['options'] = cleaned
    return catalog


def normalize_program_name(value: str) -> str:
    normalized = " ".join((value or "").strip().lower().split())
    normalized = re.sub(r"^(?:program studi|prodi)\s*[:\-]?\s*", "", normalized)
    normalized = re.sub(r"\s*\((?:sti|ti|tm|te|trm)\)\s*$", "", normalized)
    aliases = {
        "sti": "Sistem dan Teknologi Informasi",
        "sistem informasi": "Sistem dan Teknologi Informasi",
        "sistem dan teknologi informasi": "Sistem dan Teknologi Informasi",
        "ti": "Teknik Informatika",
        "teknik informatika": "Teknik Informatika",
        "tm": "Teknik Mesin",
        "teknik mesin": "Teknik Mesin",
        "te": "Teknik Elektro",
        "teknik elektro": "Teknik Elektro",
        "trm": "Teknologi Rekayasa Mekatronika",
        "teknologi rekayasa mekatronika": "Teknologi Rekayasa Mekatronika",
    }
    return aliases.get(normalized, "")


def validate_program_interest(program_study: str, interest: str, catalog: dict | None = None) -> tuple[str, str]:
    program = normalize_program_name(program_study)
    if not program:
        raise ValueError("Pilih salah satu program studi FTII UHAMKA.")
    option = " ".join((interest or "").strip().split())
    catalog = catalog or PROGRAM_INTERESTS
    aliases = {'manajemen teknologi informasi': 'manajemen sistem informasi'}
    option = aliases.get(option.casefold(), option)
    canonical = next(
        (
            item for item in catalog[program]["options"]
            if item.casefold() == option.casefold()
        ),
        None,
    )
    if canonical is None:
        raise ValueError("Bidang minat tidak sesuai dengan program studi yang dipilih.")
    return program, canonical
