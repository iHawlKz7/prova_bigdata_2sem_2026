#!/usr/bin/env bash
# Interface de Execução: ./run.sh <estagio> --input <entrada> --output <saida>
set -euo pipefail
DIR="$(cd "$(dirname "$(readlink -f "${BASH_SOURCE[0]}")")" && pwd)"
export PYTHONPATH="$DIR${PYTHONPATH:+:$PYTHONPATH}"
exec "${PYTHON:-python3}" -m mercadofacil "$@"
