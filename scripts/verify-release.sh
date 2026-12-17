#!/usr/bin/env bash
set -euo pipefail

VERSION="0.2.1"

python_cmd() {
  local candidates=()
  if [[ -n "${TOWNLIGHT_COMMS_RELEASE_PYTHON:-}" ]]; then
    candidates+=("${TOWNLIGHT_COMMS_RELEASE_PYTHON}")
  fi
  candidates+=(python python3 "py -3")

  for candidate in "${candidates[@]}"; do
    if $candidate -c "import build, pytest, ruff" >/dev/null 2>&1
    then
      echo "$candidate"
      return
    fi
  done

  echo "ERROR: no Python candidate has build, pytest, and ruff installed" >&2
  exit 1
}

PYTHON="$(python_cmd)"

echo "==> Version surface check"
"$PYTHON" - <<'PY'
from pathlib import Path
import tomllib

root = Path.cwd()
pyproject = tomllib.loads((root / "pyproject.toml").read_text(encoding="utf-8"))
version = pyproject["project"]["version"]
init = (root / "townlight_comms" / "__init__.py").read_text(encoding="utf-8")
readme = (root / "README.md").read_text(encoding="utf-8")
changelog = (root / "CHANGELOG.md").read_text(encoding="utf-8")
assert version == "0.2.1", version
assert '__version__ = "0.2.1"' in init
assert readme.splitlines()[0] == "# Townlight Communications 0.2.1"
assert "Townlight for Windows 1.11.0.1" in readme
assert "Townlight for Windows 1.10.0.1" in readme
assert "## [0.2.1] - Townlight Windows 1.11.0.1" in changelog
assert "## [0.2.0] - Townlight Windows 1.10.0.1" in changelog
assert "townlight-core==1.3.0.dev3" in pyproject["project"]["dependencies"]
core_pin = next(
    dep for dep in pyproject["project"]["dependencies"] if dep.startswith("townlight-core==")
)
assert core_pin in readme, core_pin
print("PASS: version surfaces synchronized")
PY

echo "==> Test suite"
"$PYTHON" -m pytest -q

echo "==> Documentation gate"
bash scripts/verify-docs.sh

echo "==> Placeholder import gate"
"$PYTHON" scripts/check-civiccore-placeholder-imports.py

echo "==> Ruff"
"$PYTHON" -m ruff check .

echo "==> Build artifacts"
mkdir -p "dist/${VERSION}"
"$PYTHON" -m build --outdir "dist/${VERSION}"
(
  cd "dist/${VERSION}"
  sha256sum "townlight_comms-${VERSION}-py3-none-any.whl" "townlight_comms-${VERSION}.tar.gz" > SHA256SUMS.txt
)
test -f "dist/${VERSION}/townlight_comms-${VERSION}-py3-none-any.whl"
test -f "dist/${VERSION}/townlight_comms-${VERSION}.tar.gz"
test -s "dist/${VERSION}/SHA256SUMS.txt"
echo "PASS: build artifacts and SHA256SUMS.txt created"

echo "VERIFY-RELEASE: PASSED"
