#!/usr/bin/env bash
set -euo pipefail

# Resolve the repository root so the script works from any current directory.
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"

# Copy example env files only when local env files do not already exist.
if [[ ! -f "${ROOT_DIR}/backend/.env" ]]; then
  cp "${ROOT_DIR}/backend/.env.example" "${ROOT_DIR}/backend/.env"
fi

if [[ ! -f "${ROOT_DIR}/front/.env" ]]; then
  cp "${ROOT_DIR}/front/.env.example" "${ROOT_DIR}/front/.env"
fi

# Sync backend dependencies and create the SQLite schema before first API start.
(
  cd "${ROOT_DIR}/backend"
  uv sync
  uv run python init_db.py
)

# Use npx so local development does not require a globally installed pnpm.
(
  cd "${ROOT_DIR}/front"
  npx pnpm@latest install
)

printf 'FilmCreator development environment is ready.\n'
