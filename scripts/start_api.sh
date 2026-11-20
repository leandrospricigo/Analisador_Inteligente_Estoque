#!/usr/bin/env bash
# Inicia a API de Estoque do professor na porta 8000
set -e

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
PROJECT_ROOT="$(dirname "$SCRIPT_DIR")"

cd "$PROJECT_ROOT/api-estoque"

echo "Iniciando a API de Estoque em http://127.0.0.1:8000 ..."
"$PROJECT_ROOT/.venv/bin/python3" -m uvicorn app.main:app --reload --host 127.0.0.1 --port 8000
