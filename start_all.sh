#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
cd "$ROOT_DIR"

echo "Démarrage des 3 services SAFINUM Lingua (Dev space ICT) + ngrok + enregistrement 6 terminaux..."
echo "  - Middleware Principal (6 terminaux + Studio) : http://localhost:3000"
echo "  - Service IA Traduction + Correction T5       : http://localhost:3001"
echo "  - Traduction Lexicale Mot-à-Mot               : http://localhost:3002"

(cd "$ROOT_DIR/traduction_service_google" && "$ROOT_DIR/.venv/bin/uvicorn" app:app --host 0.0.0.0 --port 3001) &
PID2=$!
(cd "$ROOT_DIR/traduction_mot_a_mot" && "$ROOT_DIR/.venv/bin/uvicorn" app:app --host 0.0.0.0 --port 3002) &
PID3=$!
bash "$ROOT_DIR/safinum-middleware/start.sh" &
PID1=$!

trap 'kill "$PID1" "$PID2" "$PID3" 2>/dev/null || true' EXIT INT TERM
wait
