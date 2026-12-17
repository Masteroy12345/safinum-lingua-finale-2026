#!/usr/bin/env bash
# ============================================================
# Safinum Lingua — Script de démarrage complet
# 1. Charge les variables d'environnement (.env)
# 2. Lance ngrok si nécessaire (ou réutilise le tunnel existant)
# 3. Enregistre l'URL /middleware sur les 6 terminaux du sandbox
#    (ussd, mobile, web, sms, atm, ivr)
# 4. Lance le middleware FastAPI (port 3000 par défaut)
# ============================================================
set -euo pipefail

SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
ROOT_DIR="$(cd "$SCRIPT_DIR/.." && pwd)"
cd "$SCRIPT_DIR"

# ── Charger .env ────────────────────────────────────────────
if [[ -f "$SCRIPT_DIR/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$SCRIPT_DIR/.env"
  set +a
elif [[ -f "$ROOT_DIR/.env" ]]; then
  set -a
  # shellcheck disable=SC1091
  source "$ROOT_DIR/.env"
  set +a
fi

PORT="${PORT:-3000}"
TEAM_KEY="${SAFINUM_TEAM_KEY:-}"
API_BASE="${SAFINUM_BANK_API_URL:-https://www.safinum.cm/api/v1}"
API_BASE="${API_BASE%/}"

if [[ -x "$ROOT_DIR/.venv/bin/python" ]]; then
  VENV_PYTHON="$ROOT_DIR/.venv/bin/python"
  VENV_UVICORN="$ROOT_DIR/.venv/bin/uvicorn"
else
  VENV_PYTHON="$(command -v python3 || command -v python)"
  VENV_UVICORN="$(command -v uvicorn)"
fi

# ── Nettoyage propre à la sortie ─────────────────────────────
NGROK_PID=""
UVICORN_PID=""
cleanup() {
  [[ -n "$UVICORN_PID" ]] && kill "$UVICORN_PID" >/dev/null 2>&1 || true
  [[ -n "$NGROK_PID" ]] && kill "$NGROK_PID" >/dev/null 2>&1 || true
}
trap cleanup EXIT INT TERM

# ── 1. Libérer le port si un ancien uvicorn tourne déjà (AVANT ngrok) ──
_port_pids() {
  if command -v lsof >/dev/null 2>&1; then
    lsof -ti ":${PORT}" 2>/dev/null || true
  else
    ss -ltnp 2>/dev/null | grep -E ":${PORT}\b" | sed -n 's/.*pid=\([0-9]*\).*/\1/p' | sort -u || true
  fi
}

OLD_PIDS="$(_port_pids)"
if [[ -n "$OLD_PIDS" ]]; then
  echo "[middleware] Arrêt de l'instance précédente sur le port $PORT (PIDs: $(echo "$OLD_PIDS" | tr '\n' ' '))..."
  pkill -f "uvicorn.*--port[= ]*${PORT}" >/dev/null 2>&1 || true
  echo "$OLD_PIDS" | xargs -r kill -TERM >/dev/null 2>&1 || true
  for _ in $(seq 1 6); do
    [[ -z "$(_port_pids)" ]] && break
    sleep 0.5
  done
  STILL_PIDS="$(_port_pids)"
  if [[ -n "$STILL_PIDS" ]]; then
    echo "[middleware] Forçage de l'arrêt sur le port $PORT (SIGKILL)..."
    echo "$STILL_PIDS" | xargs -r kill -KILL >/dev/null 2>&1 || true
    sleep 0.5
  fi
fi

# ── 2. Obtenir ou démarrer ngrok ──────────────────────────────
get_ngrok_url() {
  "$VENV_PYTHON" - <<'PY' 2>/dev/null || true
import json, urllib.request
try:
    with urllib.request.urlopen("http://127.0.0.1:4040/api/tunnels", timeout=3) as r:
        d = json.load(r)
    url = next((t["public_url"] for t in d.get("tunnels", [])
                if t.get("public_url", "").startswith("https://")), "")
    print(url, end="")
except Exception:
    print("", end="")
PY
}

TUNNEL_URL=""

if command -v ngrok >/dev/null 2>&1; then
  # Réutiliser un tunnel déjà actif si présent
  TUNNEL_URL="$(get_ngrok_url || true)"

  if [[ -z "$TUNNEL_URL" ]]; then
    echo "[ngrok] Démarrage du tunnel sur le port $PORT..."
    ngrok http "$PORT" --log=stdout > /tmp/safinum_ngrok.log 2>&1 &
    NGROK_PID=$!

    # Attendre jusqu'à 20s que le tunnel soit actif
    for _ in $(seq 1 40); do
      TUNNEL_URL="$(get_ngrok_url || true)"
      [[ -n "$TUNNEL_URL" ]] && break
      if ! kill -0 "$NGROK_PID" >/dev/null 2>&1; then
        echo "[ngrok] Arrêt inattendu de ngrok — voir /tmp/safinum_ngrok.log :"
        tail -n 10 /tmp/safinum_ngrok.log || true
        break
      fi
      sleep 0.5
    done
  else
    echo "[ngrok] Tunnel existant réutilisé : $TUNNEL_URL"
  fi

  if [[ -n "$TUNNEL_URL" ]]; then
    echo ""
    echo "================================================================="
    echo "  Tunnel public    : $TUNNEL_URL"
    echo "  Endpoint sandbox : $TUNNEL_URL/middleware"
    echo "  Studio & Audio   : $TUNNEL_URL/studio"
    echo "================================================================="
  else
    echo "[ngrok] Tunnel non disponible après 20s (vérifiez /tmp/safinum_ngrok.log)."
  fi
else
  echo "[INFO] ngrok introuvable dans le PATH."
fi

# ── Enregistrer l'URL sur le sandbox (les 6 terminaux) ────────
register_endpoints() {
  local base_url="$1"
  local mw_url="${base_url%/}/middleware"

  if [[ -z "$TEAM_KEY" ]]; then
    echo "[SKIP] SAFINUM_TEAM_KEY absent dans .env — enregistrement ignoré."
    return 0
  fi

  echo ""
  echo "[sandbox] Enregistrement de $mw_url sur les 6 terminaux (ussd, mobile, web, sms, atm, ivr)..."
  for ch in ussd mobile web sms atm ivr; do
    local resp
    resp="$(curl -s --max-time 10 -X POST "${API_BASE}/sandbox/endpoint" \
      -H "X-Team-Key: ${TEAM_KEY}" \
      -H "Accept: application/json" \
      -H "Content-Type: application/json" \
      -d "{\"channel\":\"${ch}\",\"url\":\"${mw_url}\"}" 2>/dev/null || echo '{"error":"network_timeout"}')"

    local status
    status="$(printf '%s' "$resp" | "$VENV_PYTHON" -c '
import json, sys
raw = sys.stdin.read().strip()
try:
    d = json.loads(raw)
    if d.get("locked"):
        print("LOCKED (évaluation en cours)")
    elif d.get("error"):
        msg = d.get("message") or d.get("error")
        print(f"INFO: {d.get('error')} ({msg})")
    elif d.get("errors"):
        first = next(iter(d["errors"].values()))
        print(f"INFO: {first[0] if isinstance(first, list) else first}")
    else:
        print("OK")
except Exception:
    print("ERR:", raw[:80])
' 2>/dev/null || echo "?")"

    printf "  %-8s -> %s\n" "[$ch]" "$status"
  done

  echo ""
  echo "[sandbox] Configuration active enregistrée :"
  curl -s --max-time 8 "${API_BASE}/sandbox/endpoint" \
    -H "X-Team-Key: ${TEAM_KEY}" \
    -H "Accept: application/json" 2>/dev/null \
    | "$VENV_PYTHON" -c '
import json, sys
try:
    d = json.load(sys.stdin)
    eps = d.get("endpoints") or {}
    if not eps:
        print("  (aucun endpoint renvoyé)")
    for ch, url in eps.items():
        print(f"  {ch:8s} -> {url}")
except Exception as e:
    print("  (lecture impossible:", e, ")")
' 2>/dev/null || true
  echo ""
}

if [[ -n "$TUNNEL_URL" ]]; then
  register_endpoints "$TUNNEL_URL"
elif [[ -n "${SAFINUM_PUBLIC_URL:-}" ]]; then
  echo "[INFO] Utilisation de SAFINUM_PUBLIC_URL=$SAFINUM_PUBLIC_URL"
  register_endpoints "$SAFINUM_PUBLIC_URL"
else
  echo "[WARN] Aucune URL publique disponible — enregistrement ignoré."
  echo "       Relancez avec : SAFINUM_PUBLIC_URL=https://xxxx.ngrok-free.app bash $SCRIPT_DIR/start.sh"
fi

# ── 4. Démarrer le middleware FastAPI ────────────────────────
echo ""
echo "[middleware] Démarrage sur http://0.0.0.0:$PORT ..."
"$VENV_UVICORN" app.main:app --host 0.0.0.0 --port "$PORT" --reload &
UVICORN_PID=$!
wait "$UVICORN_PID"
