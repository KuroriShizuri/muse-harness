# Konfigurasi verify.sh pilot muse-harness (1.4.1).
# Perintah tes persis AGENTS.md repo; arsip/ tidak disentuh,
# tidak masuk build/tes/lint (status advisory terisolasi).

BUILD_CMD="python3 -m compileall -q judge.py tests contoh"
TEST_CMD="python3 -m unittest discover -s tests -v"

# ruff/mypy dipatok di pyproject dev-deps dan jalan di CI.
# Di VM ini ruff belum terpasang, jadi lint lokal dicatat skipped
# di ledger (bukan pass) sampai tool-nya ada.
LINT_CMD="ruff check judge.py tests contoh"
LINT_OPTIONAL=1

# Artefak hasil compileall; glob karena nama .pyc tergantung versi
# Python (cpython-312, cpython-313, ...).
BINARY_PAIRS=("__pycache__/judge.cpython-*.pyc:judge.py")

# Probe/tes tidak boleh menulis berkas run di akar repo.
# Bila baterai terbukti sah menciptakannya, pindahkan ke
# --allow-create dengan bukti, jangan diam-diam dilonggarkan.
PROTECTED_FILES=("judge-runs.jsonl")

# Profil docx polos opt-in saja; repo ini tidak punya docx organisasi.
DOCX_FILES=()
