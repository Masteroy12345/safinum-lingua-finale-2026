"""Canal IVR intelligent (Serveur Vocal Interactif) — Safinum Innovate Challenge 2026.

Contrat officiel Safinum :
- input.type == "dtmf"  → saisie clavier (chiffre ou vide au décroché)
- input.type == "audio" → WAV PCM 16 bits mono base64 (8 ou 16 kHz, max 30s)
  → envoyé directement à Gemini (`gemini-2.5-flash` avec thinkingBudget=0, repli `gemini-3.1-flash-lite`)
  → l'IA transcrit, comprend la demande, détermine si l'opération bancaire est POSSIBLE ou NON,
     extrait les paramètres exacts (montant entier, nom propre intact, numéro intact, facturier, opérateur)
     et prépare une réponse dans la langue configurée si la demande est hors-périmètre.
- Réponse : contrat USSD/IVR (response.text <= 400 chars UTF-8, interpretation, transaction), délai <= 8 s.
"""
from __future__ import annotations

import json
import logging
import re
from typing import Any

import httpx

from .config import settings
from .gsm7 import fit_channel_constraints
from .languages import normalize_language
from .models import Intent
from .nlu import BILLERS, OPERATORS, extract_amount, extract_phone

logger = logging.getLogger(__name__)

# Modèle Gemini audio principal : gemini-3.1-flash-lite (repli gemini-2.5-flash)
_GEMINI_PRIMARY_MODEL = "gemini-3.1-flash-lite"
_GEMINI_FALLBACK_MODEL = "gemini-2.5-flash"
_GEMINI_BASE = "https://generativelanguage.googleapis.com/v1beta/models"

IVR_MAX_CHARS = 400

_VALID_INTENTS = {i.value for i in Intent}

_LANG_NAMES = {
    "dua": "Duálá (Cameroun)",
    "ewo": "Ewondo (Cameroun)",
    "bas": "Ɓasaá (Cameroun)",
    "bbj": "Ghɔmálá' (Cameroun)",
    "byv": "Mə̀dûmbà (Cameroun)",
    "fub": "Fulfulde (Cameroun)",
    "hau": "Haoussa (Cameroun)",
    "bum": "Bulu (Cameroun)",
    "wes": "Pidgin Camerounais (Kamtok)",
    "fr": "Français",
    "en": "Anglais",
}

_HTTP_CLIENTS: dict[int, httpx.AsyncClient] = {}


def _get_client() -> httpx.AsyncClient:
    import asyncio

    loop_id = id(asyncio.get_running_loop())
    c = _HTTP_CLIENTS.get(loop_id)
    if c is None or c.is_closed:
        c = httpx.AsyncClient(
            timeout=httpx.Timeout(7.0, connect=2.5),
            limits=httpx.Limits(max_connections=10, max_keepalive_connections=5),
        )
        _HTTP_CLIENTS[loop_id] = c
    return c


def _extract_json_block(raw: str) -> dict[str, Any] | None:
    if not raw:
        return None
    s = raw.strip()
    # Retirer d'éventuelles balises ```json ... ```
    m = re.search(r"\{.*\}", s, re.DOTALL)
    if not m:
        return None
    try:
        return json.loads(m.group(0))
    except Exception:
        return None


def _sanitize_ivr_analysis(data: dict[str, Any], configured_lang: str) -> dict[str, Any]:
    """Valide et nettoie la sortie structurée de Gemini selon le contrat bancaire strict SAFINUM."""
    transcript = str(data.get("transcript") or "").strip()
    raw_intent = str(data.get("intent") or "UNKNOWN").strip().upper()
    if raw_intent not in _VALID_INTENTS:
        raw_intent = "UNKNOWN"

    feasible = bool(data.get("feasible", raw_intent != "UNKNOWN"))
    if raw_intent == "UNKNOWN":
        feasible = False

    raw_params = data.get("parameters") if isinstance(data.get("parameters"), dict) else {}
    params: dict[str, Any] = {}

    # 1. Montant : entier strictement positif (jamais inventé)
    raw_amt = raw_params.get("amount")
    if isinstance(raw_amt, (int, float)) and int(raw_amt) > 0:
        params["amount"] = int(round(raw_amt))
    elif isinstance(raw_amt, str):
        parsed_amt = extract_amount(raw_amt)
        if parsed_amt:
            params["amount"] = parsed_amt

    # 2. Téléphone : extraction exacte (jamais altéré)
    raw_phone = raw_params.get("to_phone") or raw_params.get("phone")
    if isinstance(raw_phone, str) and raw_phone.strip():
        ph = extract_phone(raw_phone)
        if ph:
            params["to_phone"] = ph

    # 3. Nom du bénéficiaire : conservé intact (jamais traduit)
    raw_ben = raw_params.get("beneficiary")
    if isinstance(raw_ben, str) and raw_ben.strip():
        ben_clean = raw_ben.strip()
        if not ben_clean.isdigit() and ben_clean.lower() not in {"null", "none", "inconnu"}:
            params["beneficiary"] = ben_clean

    # 4. Facturier & Opérateur
    raw_biller = str(raw_params.get("biller") or "").strip().upper()
    if raw_biller in BILLERS:
        params["biller"] = raw_biller
    raw_op = str(raw_params.get("operator") or "").strip().upper()
    if raw_op in OPERATORS:
        params["operator"] = raw_op

    # 5. Terme financier (Scénario 10)
    raw_term = str(raw_params.get("term") or "").strip().lower()
    if raw_term in {"frais", "solde", "plafond", "beneficiaire", "reference"}:
        params["term"] = raw_term

    # 6. Changement de langue (Scénario 8)
    raw_tgt_lang = normalize_language(str(raw_params.get("target_language") or ""))
    if raw_tgt_lang:
        params["target_language"] = raw_tgt_lang

    # 7. Type d'opération pour frais/retrait
    raw_type = str(raw_params.get("type") or "").strip().lower()
    if raw_type in {"transfer", "bill", "airtime", "withdrawal"}:
        params["type"] = raw_type
        if raw_type == "withdrawal" and raw_intent == "TRANSFER":
            params["op_subtype"] = "withdrawal"

    detected_lang = normalize_language(str(data.get("detected_language") or "")) or configured_lang
    reply_msg = str(data.get("reply_in_target_lang") or "").strip()

    return {
        "ok": True,
        "transcript": transcript,
        "detected_language": detected_lang,
        "feasible": feasible,
        "intent": raw_intent,
        "parameters": params,
        "reply_in_target_lang": reply_msg,
    }


async def analyze_ivr_audio_gemini(
    audio_b64: str,
    sample_rate: int,
    language: str | None,
    has_pending_tx: bool = False,
    pending_op: dict[str, Any] | None = None,
    awaiting_field: str | None = None,
) -> dict[str, Any]:
    """Envoie l'audio vocal IVR directement à Gemini pour :
    1) transcrire fidèlement,
    2) déterminer si la requête bancaire est POSSIBLE ou NON,
    3) extraire intent + paramètres exacts (montant, nom, téléphone intacts),
    4) formuler un retour clair dans la langue configurée si hors-périmètre.
    """
    configured_lang = normalize_language(language) or "fr"
    api_key = (settings.gemini_api_key or "").strip()
    if not api_key or not audio_b64:
        logger.warning("[IVR] GEMINI_API_KEY ou audio absent")
        return {"ok": False, "transcript": "", "feasible": False, "intent": "CLARIFICATION_NEEDED", "parameters": {}, "reply_in_target_lang": ""}

    lang_label = _LANG_NAMES.get(configured_lang, configured_lang)
    ctx_lines = []
    if has_pending_tx and pending_op:
        ctx_lines.append(f"Une opération est actuellement EN ATTENTE de confirmation : {json.dumps(pending_op, ensure_ascii=False)}.")
    if awaiting_field:
        ctx_lines.append(f"Le serveur attend précisément ce champ : {awaiting_field}.")
    ctx_str = " ".join(ctx_lines) if ctx_lines else "Aucune opération en attente."

    prompt = (
        "Tu es le cerveau vocal bancaire intelligent de Safinum Pay (Cameroun).\n"
        f"Langue configurée pour la réponse : {lang_label} (code: {configured_lang}).\n"
        f"Contexte de l'appel : {ctx_str}\n\n"
        "Écoute l'enregistrement audio téléphonique de l'utilisateur et retourne UNIQUEMENT un objet JSON valide :\n"
        "{\n"
        '  "transcript": "transcription exacte de ce que dit la personne (vide si silence/bruit)",\n'
        '  "detected_language": "code iso (dua|ewo|bas|bbj|byv|fub|hau|bum|wes|fr|en)",\n'
        '  "feasible": true ou false,\n'
        '  "intent": "BALANCE_INQUIRY|TRANSFER|FEE_INQUIRY|TRANSACTION_HISTORY|AIRTIME_PURCHASE|BILL_PAYMENT|CONFIRM|CANCEL|CORRECTION|CLARIFICATION_NEEDED|TERM_EXPLANATION|LANGUAGE_SWITCH|UNKNOWN",\n'
        '  "parameters": {\n'
        '    "amount": entier en FCFA ou null,\n'
        '    "beneficiary": "nom exact de la personne SANS le traduire" ou null,\n'
        '    "to_phone": "numéro de téléphone exact en chiffres" ou null,\n'
        '    "biller": "ENEO|CAMWATER|CANAL|CAMTEL" ou null,\n'
        '    "operator": "MTN|ORANGE|CAMTEL" ou null,\n'
        '    "term": "frais|solde|plafond|beneficiaire|reference" ou null,\n'
        '    "target_language": "code iso" ou null,\n'
        '    "type": "transfer|bill|airtime|withdrawal" ou null\n'
        "  },\n"
        f'  "reply_in_target_lang": "Si feasible=false (demande impossible ou hors services bancaires), explique poliment en {lang_label} (max 280 caractères) que cette demande n\'est pas possible ici et cite les services possibles (solde, transfert, frais, historique, crédit, facture). Sinon chaîne vide."\n'
        "}\n\n"
        "RÈGLES STRICTES :\n"
        "1. Ne traduis JAMAIS un nom de client/bénéficiaire, un montant ni un numéro de téléphone.\n"
        "2. Convertis les montants parlés en entier exact (ex: 'quinze mille francs' -> 15000). Ne devine JAMAIS un montant ou un destinataire non prononcé.\n"
        "3. Si l'utilisateur demande quelque chose d'impossible / hors banque (météo, billet d'avion, prêt immobilier, blague, etc.), mets feasible=false et intent='UNKNOWN', et rédige reply_in_target_lang en "
        f"{lang_label} SANS inventer de faux mots phonétiques (garde intacts les mots techniques sans équivalent comme internet, télévision, téléphone, service, code).\n"
        "4. Si c'est du silence ou inaudible, mets transcript='', feasible=false, intent='CLARIFICATION_NEEDED'.\n"
        "5. Si une opération est en attente et l'utilisateur dit oui/confirmer/hee/yebe/tabbitin/tabbatar -> intent='CONFIRM', feasible=true. Si non/annuler -> intent='CANCEL', feasible=true."
    )

    payload = {
        "contents": [
            {
                "parts": [
                    {"inlineData": {"mimeType": "audio/wav", "data": audio_b64}},
                    {"text": prompt},
                ]
            }
        ],
        "generationConfig": {
            "temperature": 0.0,
            "maxOutputTokens": 320,
            "responseMimeType": "application/json",
            "thinkingConfig": {"thinkingBudget": 0},
        },
    }

    client = _get_client()
    for model_name in (_GEMINI_PRIMARY_MODEL, _GEMINI_FALLBACK_MODEL):
        url = f"{_GEMINI_BASE}/{model_name}:generateContent?key={api_key}"
        try:
            req_payload = {
                **payload,
                "generationConfig": (
                    {
                        "temperature": 0.0,
                        "maxOutputTokens": 256,
                        "responseMimeType": "application/json",
                        "thinkingConfig": {"thinkingBudget": 0},
                    }
                    if model_name == "gemini-2.5-flash"
                    else {
                        "temperature": 0.0,
                        "maxOutputTokens": 256,
                        "responseMimeType": "application/json",
                        "thinkingConfig": {"thinkingLevel": "minimal"},
                    }
                ),
            }
            resp = await client.post(url, json=req_payload, headers={"Content-Type": "application/json"})
            if not resp.is_success:
                logger.warning("[IVR] Gemini %s HTTP %d: %s", model_name, resp.status_code, resp.text[:200])
                continue
            data = resp.json()
            candidates = data.get("candidates") or []
            if not candidates:
                continue
            parts = candidates[0].get("content", {}).get("parts") or []
            raw_text = " ".join(p.get("text", "") for p in parts).strip()
            parsed = _extract_json_block(raw_text)
            if parsed is not None:
                cleaned = _sanitize_ivr_analysis(parsed, configured_lang)
                logger.info(
                    "[IVR] Gemini %s (%s) -> feasible=%s intent=%s params=%s transcript=%r",
                    model_name, configured_lang, cleaned["feasible"], cleaned["intent"],
                    cleaned["parameters"], cleaned["transcript"][:80],
                )
                return cleaned
        except httpx.TimeoutException:
            logger.error("[IVR] Gemini %s timeout", model_name)
        except Exception as exc:
            logger.error("[IVR] Gemini %s error: %s", model_name, exc)

    return {"ok": False, "transcript": "", "feasible": False, "intent": "CLARIFICATION_NEEDED", "parameters": {}, "reply_in_target_lang": ""}


async def transcribe_audio_gemini(
    audio_b64: str,
    sample_rate: int,
    language: str | None,
) -> str:
    """Compatibilité ascendante : renvoie uniquement la transcription texte."""
    res = await analyze_ivr_audio_gemini(audio_b64, sample_rate, language)
    return res.get("transcript", "")


async def handle_ivr_audio(
    audio_payload: dict[str, Any] | str,
    language: str | None,
    has_pending_tx: bool = False,
    pending_op: dict[str, Any] | None = None,
    awaiting_field: str | None = None,
) -> dict[str, Any]:
    """Extrait l'audio du payload IVR et lance l'analyse IA complète (transcription + faisabilité + intent + paramètres)."""
    if not audio_payload:
        return {"ok": False, "transcript": "", "feasible": False, "intent": "CLARIFICATION_NEEDED", "parameters": {}, "reply_in_target_lang": ""}
    if isinstance(audio_payload, str):
        b64_data = audio_payload
        sample_rate = 16000
    else:
        b64_data = audio_payload.get("data") or audio_payload.get("base64") or ""
        sample_rate = int(audio_payload.get("sample_rate") or 16000)
    if not b64_data:
        return {"ok": False, "transcript": "", "feasible": False, "intent": "CLARIFICATION_NEEDED", "parameters": {}, "reply_in_target_lang": ""}
    return await analyze_ivr_audio_gemini(
        b64_data,
        sample_rate,
        language,
        has_pending_tx=has_pending_tx,
        pending_op=pending_op,
        awaiting_field=awaiting_field,
    )


def build_ivr_response_text(text: str, channel: str = "ivr") -> str:
    """Tronque la réponse IVR à 400 caractères UTF-8 (contrat vocal)."""
    if not text:
        return ""
    fitted, _ = fit_channel_constraints(
        text,
        channel=channel,
        max_chars=IVR_MAX_CHARS,
        charset="utf8",
    )
    return fitted
