#!/usr/bin/env bash
set -euo pipefail

required=(
  README.md
  README.txt
  USER-MANUAL.md
  USER-MANUAL.txt
  CHANGELOG.md
  CONTRIBUTING.md
  LICENSE
  LICENSE-CODE
  LICENSE-DOCS
  SECURITY.md
  SUPPORT.md
  CODE_OF_CONDUCT.md
  docs/index.html
  docs/IMPLEMENTATION_PLAN.md
  docs/MILESTONES.md
  docs/RECONCILIATION.md
  docs/github-discussions-seed.md
  docs/AGENT-API.md
  docs/llms.txt
  install-manifest.json
  townlight_comms/agent_ready.py
  tests/test_agent_ready.py
)

echo "==> Required-artifact check"
for file in "${required[@]}"; do
  if [[ ! -s "$file" ]]; then
    echo "FAIL: required artifact missing or empty: $file" >&2
    exit 1
  fi
done

echo "==> Current-facing shipped/planned truth check"
if grep -RInE 'system-of-record integrations are online|autonomous publication is implemented|campaign content is supported|legal advice is implemented|live LLM calls are online' README.md README.txt USER-MANUAL.md USER-MANUAL.txt docs/index.html; then
  echo "FAIL: stale or overstated Townlight Communications copy found" >&2
  exit 1
fi

core_pin="$(grep -oE 'townlight-core==[0-9A-Za-z.+-]+' pyproject.toml | head -n 1)"
core_version="${core_pin#townlight-core==}"
if [[ -z "$core_version" ]]; then
  echo "FAIL: no townlight-core pin found in pyproject.toml" >&2
  exit 1
fi

for token in "Townlight Communications" "Windows 1.11.0.1" "Windows 1.10.0.1" "0.2.1" "townlight-comms" "townlight_comms" "Core" "$core_version"; do
  if ! grep -RIn "$token" README.md USER-MANUAL.md docs/index.html CHANGELOG.md >/dev/null; then
    echo "FAIL: expected token missing from current-facing docs: $token" >&2
    exit 1
  fi
done

echo "VERIFY-DOCS: PASSED"
