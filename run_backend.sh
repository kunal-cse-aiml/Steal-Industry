#!/usr/bin/env bash
set -euo pipefail

cd "$(dirname "$0")"

if [ ! -d ".venv" ]; then
  python3 -m venv .venv
fi

source ".venv/bin/activate"
python -m pip install --upgrade pip >/dev/null
python -m pip install -r requirements.txt

export PORT="${PORT:-5001}"
python -c "import os; print(f'Starting backend on http://127.0.0.1:{os.environ.get(\"PORT\")}')"
python -c "import os; import app; app.app.run(debug=True, port=int(os.environ['PORT']))"

