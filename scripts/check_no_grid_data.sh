#!/bin/sh
# Pre-commit guard: refuse to commit GRID hackathon data or derivatives.
# Install: cp scripts/check_no_grid_data.sh .git/hooks/pre-commit && chmod +x .git/hooks/pre-commit
staged=$(git diff --cached --name-only)
bad=$(printf '%s\n' "$staged" | grep -E '(^|/)(stl-hackathon-2026-grid-starter|data/local|dist-grid|web-bundle-grid)/|(^|/)web-bundle-grid\.json$|\.jsonl(\.zst)?$' || true)
if [ -n "$bad" ]; then
  echo "REFUSING COMMIT: staged files look like GRID data or derivatives (license forbids redistribution):"
  printf '%s\n' "$bad"
  echo "See docs/GRID_DATA.md. Unstage them (git restore --staged <file>)."
  exit 1
fi
