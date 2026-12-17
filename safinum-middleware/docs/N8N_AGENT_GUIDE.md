# Guide — Agent IA n8n (Kernel Forge)

**URL :** `https://n8n.kernelforge.codes/assistant`  
**Instance :** n8n auto-hébergé — Kernel Forge

---

## Architecture

```
Middleware FastAPI (port 3000)
  │
  ├─ POST /api/agent/process   → NLP analyse texte
  ├─ POST /api/agent/translate → Traduction NMT
  ├─ POST /api/agent/tts       → Synthèse vocale (triple fallback)
  ├─ POST /api/agent/ivr       → Pipeline IVR complet (audio → réponse)
  └─ GET  /api/agent/health    → Statut disponibilité n8n
          │
          ▼ Bearer JWT
  n8n.kernelforge.codes/assistant
  (workflow : n8n_agent_workflow.json)
          │
          ├─ Gemini 2.0 Flash → NLP + traduction
          ├─ Gemini Audio     → Transcription IVR
          └─ Réponse JSON structurée → Middleware
```

---

## Importer le Workflow

1. Ouvrir `https://n8n.kernelforge.codes`
2. **Menu latéral → Workflows → Import from file**
3. Sélectionner `/safinum-middleware/docs/n8n_agent_workflow.json`
4. **Credentials** → Ajouter "Google Gemini API" avec la clé `GEMINI_API_KEY` du `.env`
5. **Activer** le workflow (toggle en haut à droite)

Le Webhook est alors actif sur `POST https://n8n.kernelforge.codes/assistant`.

---

## Endpoints Middleware liés

| Endpoint | Rôle |
|---|---|
| `GET /api/agent/health` | Ping n8n, latence |
| `POST /api/agent/process` | NLP générique (`task`, `text`, `language`) |
| `POST /api/agent/translate` | Traduction avec fallback local |
| `POST /api/agent/tts` | Audio WAV avec triple fallback (n8n → ElevenLabs → MMS) |
| `POST /api/agent/ivr` | Pipeline IVR audio complet |

---

## Format de Requête

```json
{
  "task": "nlp_analyze",
  "text": "Mòni wom a lig ma a ne tan ya ?",
  "language": "ewo",
  "language_label": "Ewondo",
  "context": {}
}
```

**Tasks disponibles :**
- `nlp_analyze` — intention + entités + réponse
- `translate` — traduction NMT
- `tts` — synthèse vocale (retourne `audio_b64` WAV)
- `full_ivr_pipeline` — audio_b64 + NLU + réponse complète

---

## Authentification

```
Authorization: Bearer eyJhbGciOiJIUzI1NiIsInR5cCI6IkpXVCJ9...
```

La clé JWT est stockée dans `n8n_agent.py` (variable `_N8N_API_KEY`).  
Pour la changer : modifier `N8N_API_KEY` dans le `.env` et mettre à jour `config.py`.

---

## Fallback automatique

Si n8n est indisponible (timeout / HTTP non-2xx), le middleware bascule **automatiquement** sur :

1. **Gemini API direct** (pour IVR et NLP)
2. **Moteur local** (pour traduction, TTS : ElevenLabs → MMS-TTS)

Aucune interruption de service pour l'utilisateur final.
