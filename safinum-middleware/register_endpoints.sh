#!/usr/bin/env bash
# Enregistre votre URL publique sur les 6 terminaux du sandbox SAFINUM.
# Usage :
#   ./register_endpoints.sh [TEAM_KEY] [PUBLIC_HTTPS_URL]
# Si omis, lit depuis .env (SAFINUM_TEAM_KEY / SAFINUM_PUBLIC_URL) ou ngrok local.
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$SCRIPT_DIR"

if [[ -f "$SCRIPT_DIR/.env" ]]; then
  set -a; source "$SCRIPT_DIR/.env"; set +a
fi

if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  VENV_PYTHON="$ROOT_DIR/.venv/bin/python"
else
  VENV_PYTHON="$(command -v python3 || command -v python)"
fi

TEAM_KEY="${1:-${SAFINUM_TEAM_KEY:-}}"
PUBLIC_URL="${2:-${SAFINUM_PUBLIC_URL:-}}"
if [[ -z "$PUBLIC_URL" ]]; then
  PUBLIC_URL="$("$VENV_PYTHON" -c '
import json, urllib.request
try:
    with urllib.request.urlopen("http://127.0.0.1:4040/api/tunnels", timeout=2) as r:
        d = json.load(r)
    print(next((t["public_url"] for t in d.get("tunnels", []) if t.get("public_url", "").startswith("https://")), ""), end="")
except Exception:
    pass
' 2>/dev/null || true)"
fi

API_BASE="${SAFINUM_BANK_API_URL:-https://www.safinum.cm/api/v1}"
API_BASE="${API_BASE%/}"

if [[ -z "$TEAM_KEY" || -z "$PUBLIC_URL" ]]; then
  echo "Usage: $0 <TEAM_KEY> <PUBLIC_HTTPS_URL>"
  echo "Exemple: $0 sbx_votre_cle https://xxxx.ngrok-free.app"
  exit 1
fi

MIDDLEWARE_URL="${PUBLIC_URL%/}/middleware"

echo "Enregistrement de : $MIDDLEWARE_URL"
echo ""

for ch in ussd mobile web sms atm ivr; do
  resp="$(curl -s --max-time 10 -X POST "${API_BASE}/sandbox/endpoint" \
    -H "X-Team-Key: ${TEAM_KEY}" \
    -H "Accept: application/json" \
    -H "Content-Type: application/json" \
    -d "{\"channel\":\"${ch}\",\"url\":\"${MIDDLEWARE_URL}\"}" 2>/dev/null || echo '{"error":"timeout"}')"
  status="$(printf '%s' "$resp" | "$VENV_PYTHON" -c '
import json, sys
raw = sys.stdin.read().strip()
try:
    d = json.loads(raw)
    if d.get("locked"):
        print("LOCKED")
    elif d.get("error"):
        print("INFO:", d.get("error"))
    elif d.get("errors"):
        first = next(iter(d["errors"].values()))
        print("INFO:", first[0] if isinstance(first, list) else first)
    else:
        print("OK")
except Exception:
    print("ERR:", raw[:80])
' 2>/dev/null || echo "?")"
  printf "  %-8s -> %s\n" "[$ch]" "$status"
done

echo ""
echo "Configuration enregistrée :"
curl -s --max-time 8 "${API_BASE}/sandbox/endpoint" \
  -H "X-Team-Key: ${TEAM_KEY}" \
  -H "Accept: application/json" \
  | "$VENV_PYTHON" -c '
import json, sys
try:
    d = json.load(sys.stdin)
    for ch, url in (d.get("endpoints") or {}).items():
        print(f"  {ch:8s} -> {url}")
except Exception:
    pass
' 2>/dev/null || true
echo ""
