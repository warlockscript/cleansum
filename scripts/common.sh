# Shared by build_linux.sh and build_macos.sh: environment, tests, build, check.
set -euo pipefail
ROOT="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$ROOT"
fail() { echo; echo "[ERROR] $*"; echo "*** BUILD FAILED ***"; exit 1; }

prepare() { # name of this system
    local venv="build/venv-$1"
    [ -x "$venv/bin/python" ] || { echo "Making the build environment..."; "${PYTHON:-python3}" -m venv "$venv" || fail "Python's venv module is missing."; }
    VPY="$ROOT/$venv/bin/python"
    "$VPY" -c 'import sys; sys.exit(sys.version_info < (3, 11))' || fail "Python 3.11 or newer is needed (set PYTHON=...)."
    echo "Installing the pinned libraries..."
    "$VPY" -m pip install -q --disable-pip-version-check -r requirements-build.txt || fail "pip failed."
    VERSION="$("$VPY" -c 'import cleansum; print(cleansum.__version__)')"
    echo "CleanSum $VERSION"
    echo "Tests..."
    "$VPY" -m unittest discover -s tests || fail "The tests failed. Nothing is built."
    echo "Building..."
    rm -rf "dist-$1"
    "$VPY" -m PyInstaller --noconfirm --clean --log-level WARN --distpath "dist-$1" --workpath "build/$1" packaging/cleansum.spec || fail "PyInstaller failed."
}

check() { # program, folder for the pictures, then an optional wrapper
    local program="$1" shots="$2"
    shift 2
    rm -f "$shots/result.txt"
    CLEANSUM_SHOTS="$shots" "$@" "$program" || { cat "$shots/result.txt" 2>/dev/null; fail "The built app did not start cleanly."; }
    grep -qx OK "$shots/result.txt" || fail "The built app reported problems: $shots/result.txt"
    echo "The built app opened every page. Pictures: $shots"
}
