#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/../../../.." && pwd)"
cd "$ROOT_DIR"

SCOPE="${1:-auto}"

run_backend=false
run_frontend=false

if [[ "$SCOPE" == "all" ]]; then
  run_backend=true
  run_frontend=true
elif [[ "$SCOPE" == "backend" ]]; then
  run_backend=true
elif [[ "$SCOPE" == "frontend" ]]; then
  run_frontend=true
else
  # Auto-detect touched directories compared to origin/main + working tree
  changed_files="$(
    {
      git diff --name-only origin/main...HEAD 2>/dev/null || true
      git diff --name-only 2>/dev/null || true
      git diff --name-only --cached 2>/dev/null || true
      git ls-files --others --exclude-standard 2>/dev/null || true
    } | sort -u
  )"

  if echo "$changed_files" | grep -q '^backend/'; then
    run_backend=true
  fi
  if echo "$changed_files" | grep -q '^frontend/'; then
    run_frontend=true
  fi

  if [[ "$run_backend" == false && "$run_frontend" == false ]]; then
    echo "No backend/ or frontend/ changes detected; running both suites."
    run_backend=true
    run_frontend=true
  fi
fi

if [[ "$run_backend" == true ]]; then
  echo "=== [Gate 1/2] Backend: Laravel Pint style check ==="
  (cd "$ROOT_DIR/backend" && ./vendor/bin/pint --test)

  echo "=== [Gate 2/2] Backend: PHPUnit / Artisan test suite ==="
  (cd "$ROOT_DIR/backend" && php artisan test)
fi

if [[ "$run_frontend" == true ]]; then
  echo "=== [Gate 1/3] Frontend: TypeScript check (tsc --noEmit) ==="
  (cd "$ROOT_DIR/frontend" && npx tsc --noEmit)

  echo "=== [Gate 2/3] Frontend: ESLint (npm run lint) ==="
  (cd "$ROOT_DIR/frontend" && npm run lint)

  echo "=== [Gate 3/3] Frontend: Production build (npm run build) ==="
  (cd "$ROOT_DIR/frontend" && npm run build)
fi

echo "All requested verification gates passed."
