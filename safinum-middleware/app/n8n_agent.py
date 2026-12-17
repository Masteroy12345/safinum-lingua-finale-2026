"""Module d'intégration n8n — Agent IA Audio/NLP Safinum Lingua.

Responsabilité :
  - Envoie les requêtes audio IVR difficiles à l'agent n8n (transcription avancée,
    traduction NMT, TTS, analyse de sentiment) quand le pipeline local est insuffisant.
  - Reçoit les webhooks n8n pour des notifications asynchrones (tâches de fond).
  - Fournit un endpoint `/api/agent/process` qui fait appel à l'agent n8n pour
    traiter une commande en langue naturelle et retourner une réponse structurée.

Architecture :
  Middleware FastAPI ──POST──▶ https://n8n.kernelforge.codes/assistant
                               └── Agent n8n (NLP + TTS + traduction)
                                   └── Réponse structurée JSON ──▶ Middleware
"""
from __future__ import annotations

import logging
import os
from typing import Any

import httpx

from .config import settings

logger = logging.getLogger(__name__)

# URL de l'agent n8n auto-hébergé (Kernel Forge) — chargé depuis .env
# Webhook live sur n8n.kernelforge.codes — workflow ID: 9vb0dYasMYmxOy8G
# Endpoints disponibles (POST https://n8n.kernelforge.codes/webhook/assistant):
#   task=nlp        → intent + response_text en langue locale via gemini-3.1-flash-lite
#   task=translate  → traduction NMT via Gemini (target_language param)
#   task=tts        → synthèse vocale ElevenLabs (audio_available=True + binary)
_N8N_AGENT_URL = os.getenv("N8N_AGENT_URL", "https://n8n.kernelforge.codes/webhook/assistant")
_N8N_API_KEY = os.getenv("N8N_API_KEY", "")

# Timeout pour les appels à l'agent n8n (transcription audio peut être lente)
_N8N_TIMEOUT = httpx.Timeout(30.0, connect=5.0)

_LANG_NAMES = {
    "dua": "Duálá", "ewo": "Ewondo", "bas": "Ɓasaá", "bbj": "Ghɔmálá'",
    "byv": "Mə̀dûmbà", "fub": "Fulfulde", "hau": "Haoussa", "bum": "Bulu",
    "wes": "Pidgin Camerounais", "fr": "Français", "en": "Anglais",
}

_N8N_CLIENTS: dict[int, httpx.AsyncClient] = {}


def _get_n8n_client() -> httpx.AsyncClient:
    import asyncio
    loop_id = id(asyncio.get_running_loop())
    c = _N8N_CLIENTS.get(loop_id)
    if c is None or c.is_closed:
        c = httpx.AsyncClient(
            timeout=_N8N_TIMEOUT,
            limits=httpx.Limits(max_connections=5, max_keepalive_connections=2),
            headers={
                "Authorization": f"Bearer {_N8N_API_KEY}",
                "Content-Type": "application/json",
            },
        )
        _N8N_CLIENTS[loop_id] = c
    return c


async def call_n8n_agent(
    task: str,
    payload: dict[str, Any],
    language: str = "fr",
    timeout_override: float | None = None,
) -> dict[str, Any]:
    """Appelle l'agent n8n pour une tâche spécifique.

    Args:
        task: type de tâche ("transcribe_audio", "translate", "tts", "nlp_analyze",
              "full_ivr_pipeline", "get_balance_spoken", "confirm_transfer_spoken")
        payload: données spécifiques à la tâche
        language: code langue ISO pour la réponse (ex: "ewo", "fub", "fr")
        timeout_override: timeout custom en secondes (None = défaut 30s)

    Returns:
        dict avec "ok": bool, "result": Any, "error": str|None
    """
    lang_label = _LANG_NAMES.get(language, language)
    request_body = {
        "task": task,
        "language": language,
        "language_label": lang_label,
        "team_id": settings.team_id,
        **payload,
    }

    client = _get_n8n_client()
    effective_timeout = httpx.Timeout(timeout_override or 30.0, connect=5.0)

    try:
        resp = await client.post(
            _N8N_AGENT_URL,
            json=request_body,
            timeout=effective_timeout,
        )
        if not resp.is_success:
            logger.warning("[n8n] HTTP %d pour tâche '%s': %s", resp.status_code, task, resp.text[:200])
            return {"ok": False, "result": None, "error": f"HTTP {resp.status_code}"}
        data = resp.json()
        logger.info("[n8n] Tâche '%s' OK lang=%s -> keys=%s", task, language, list(data.keys()))
        return {"ok": True, "result": data, "error": None}
    except httpx.TimeoutException:
        logger.error("[n8n] Timeout tâche '%s' (%.0fs)", task, timeout_override or 30.0)
        return {"ok": False, "result": None, "error": "timeout"}
    except Exception as exc:
        logger.error("[n8n] Erreur tâche '%s': %s", task, exc)
        return {"ok": False, "result": None, "error": str(exc)}


async def n8n_full_ivr_pipeline(
    audio_b64: str,
    language: str,
    context: dict[str, Any] | None = None,
) -> dict[str, Any] | None:
    """Pipeline IVR complet via n8n : audio → transcription → NLU → réponse vocale.

    Utilisé comme FALLBACK quand Gemini est indisponible ou timeout.

    Returns:
        dict au format _sanitize_ivr_analysis ou None si indisponible.
    """
    result = await call_n8n_agent(
        task="full_ivr_pipeline",
        payload={
            "audio_b64": audio_b64,
            "context": context or {},
        },
        language=language,
        timeout_override=25.0,
    )
    if not result["ok"] or not result["result"]:
        return None
    data = result["result"]
    # Normaliser la réponse n8n vers le format interne Safinum
    return {
        "ok": True,
        "transcript": data.get("transcript", ""),
        "detected_language": data.get("detected_language", language),
        "feasible": bool(data.get("feasible", False)),
        "intent": data.get("intent", "UNKNOWN"),
        "parameters": data.get("parameters", {}),
        "reply_in_target_lang": data.get("reply", ""),
    }


async def n8n_translate_phrase(text: str, target_language: str) -> str | None:
    """Traduit une phrase via l'agent n8n NMT (secours au moteur local).

    Returns:
        Texte traduit ou None si indisponible.
    """
    result = await call_n8n_agent(
        task="translate",
        payload={"text": text},
        language=target_language,
        timeout_override=15.0,
    )
    if not result["ok"]:
        return None
    data = result["result"]
    return data.get("translated") or data.get("text") or None


async def n8n_tts_synthesize(text: str, language: str) -> bytes | None:
    """Synthétise de l'audio via l'agent n8n TTS (secours à ElevenLabs + MMS-TTS).

    Returns:
        Bytes WAV ou None si indisponible.
    """
    result = await call_n8n_agent(
        task="tts",
        payload={"text": text},
        language=language,
        timeout_override=20.0,
    )
    if not result["ok"]:
        return None
    import base64
    data = result["result"]
    audio_b64 = data.get("audio_b64") or data.get("audio")
    if audio_b64:
        try:
            return base64.b64decode(audio_b64)
        except Exception:
            return None
    return None


async def n8n_analyze_text(text: str, language: str) -> dict[str, Any] | None:
    """Analyse NLP (intent + entités) via n8n pour des langues non couvertes localement.

    Returns:
        dict avec intent, entities, confidence ou None.
    """
    result = await call_n8n_agent(
        task="nlp_analyze",
        payload={"text": text},
        language=language,
        timeout_override=12.0,
    )
    if not result["ok"]:
        return None
    return result["result"]


async def n8n_health_check() -> dict[str, Any]:
    """Vérifie la disponibilité de l'agent n8n.

    Returns:
        dict avec "available": bool, "latency_ms": float
    """
    import time
    t0 = time.perf_counter()
    try:
        client = _get_n8n_client()
        resp = await client.get(
            _N8N_AGENT_URL.replace("/assistant", "/health"),
            timeout=httpx.Timeout(5.0, connect=2.0),
        )
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {
            "available": resp.is_success,
            "latency_ms": latency_ms,
            "status_code": resp.status_code,
        }
    except Exception as exc:
        latency_ms = round((time.perf_counter() - t0) * 1000, 1)
        return {"available": False, "latency_ms": latency_ms, "error": str(exc)}
