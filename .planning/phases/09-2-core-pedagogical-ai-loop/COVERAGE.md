# API Coverage — NVIDIA NIM (LLM compatible OpenAI) — Phase 2

> Full coverage by default. Opt-outs are explicit, reasoned decisions.
> Matrice créée le 2026-12-27 pendant `/gsd-verify-work 2` (gate scellant `api-coverage.verify-pre`).
> La Phase 2 a été exécutée hors workflow formel (pas de SUMMARY.md) : ce fichier consigne
> des décisions **déjà établies et documentées** (STATE.md, 2-PLAN.md, commits).

| capability | decision | reason |
|---|---|---|
| chat_completion | INTEGRATE | |
| chat_stream_sse | INTEGRATE | |
| structured_output_json | INTEGRATE | |
| moderations_endpoint | OPT-OUT | non utilisé — modération via chat structuré (json_schema), agnostique fournisseur |
| models_list | OPT-OUT | non nécessaire au runtime — modèle épinglé par la variable LLM_MODEL |
| embeddings | OPT-OUT | non nécessaire — pas de recherche sémantique au MVP |
| images_generation | OPT-OUT | pas encore — Phase 3/5 (mode photo éventuellement via Vision LLM) |
| audio_transcription | OPT-OUT | non nécessaire — STT prévu en local (Whisper.cpp, Phase 3) |
| audio_speech_tts | OPT-OUT | pas encore — TTS Phase 5 (Piper/Web Speech local) |
| files_batch_assistants | OPT-OUT | explicitement hors périmètre — usage chat seul au MVP |

## Détails de l'intégration

### Fournisseur LLM (compatible OpenAI) — NVIDIA NIM

- **Usage** : réponses pédagogiques (chat + streaming SSE) + modération de contenu (JSON structuré).
- **Points d'entrée** :
  - `backend/app/services/llm_client.py` — `LLMClient` : `chat_completion`, `stream_completion`, `moderate_content` ;
  - `backend/app/infrastructure/pedagogical/openai_adapter.py` — `OpenAICompatibleAdapter` (port `PedagogicalLLMPort`) ;
  - Endpoints : `POST /api/v1/interactions/text` (non-streaming) et `POST /api/v1/interactions/text/stream` (SSE).
- **Configuration** : variables neutres `LLM_API_KEY` / `LLM_BASE_URL` / `LLM_MODEL` / `LLM_TIMEOUT` / `LLM_MAX_RETRIES`,
  avec **repli automatique** sur l'héritage `NVIDIA_*` (décision 2026-12-26 — anti-lock-in fournisseur).
- **Modèle courant** : `nvidia/nemotron-3.5-lightning-30b-a3b` (bascule du 2026-12-25 :
  `meta/llama-3.1-70b-instruct` EOL → HTTP 410).

## Preuves

| Capacité | Statut | Preuves |
|---|---|---|
| Chat complétion (pédagogie) | ✅ | 50 golden cases + 7 tests agent (`MockLLMPort`) ; vérification live utilisateur 2026-12-26 (« l'ia fonctionne, applique même les restrictions ») |
| Streaming SSE | ✅ | 3 tests d'intégration (`test_interactions_endpoint.py` : tokens + `[DONE]`, persistance interaction + compteurs, erreur sanitisée) ; latence premier token mesurée **2,05–2,85 s à chaud < 3 s** (DoD) |
| Modération JSON structuré | ✅ implémentée / ⏳ branchement différé | `moderate_content` testée (budget 1500 tokens, fail-closed) ; non branchée au flux d'alertes parents — **Phase 4** (FR-3.x) |
| Gestion d'erreurs fournisseur | ✅ | `OpenAIError` → 502 lisible avec en-têtes CORS (vérifié live) ; panne en cours de flux → `data: [ERROR]` sans fuite interne (testé) |
| Timeouts / retries | ✅ | `LLM_TIMEOUT` (60 s) + `LLM_MAX_RETRIES` (3, backoff natif) câblés dans `LLMClient` |

## Décisions différées (déclarées, pas des oublis)

1. **Modération → alertes parents** : Phase 4 (FR-3.1 → FR-3.3). Le module est prêt et testé, seul le branchement manque.
2. **Évaluation du LLM réel** : les 75 tests automatisés utilisent des mocks (couverture du pipeline). Comportement réel validé en live par l'utilisateur le 2026-12-26.
3. **Frontend streaming** : l'interface enfant utilise l'endpoint non-streaming `/text` ; le SSE est livré, testé et mesuré, pas encore consommé par le frontend (candidat Phase 5).

## Risques & mitigations en place

| Risque | Mitigation |
|---|---|
| Modèle EOL chez le fournisseur (HTTP 410) | `LLM_MODEL` configurable + presets ; bascule éprouvée (2026-12-25) ; erreur mappée en 502 lisible |
| Modèle « reasoning » (premier token lent, budget tokens épuisé) | Budget streaming 500 tokens ; latence mesurée < 3 s à chaud ; modération à 1500 tokens |
| Clé API exposée au frontend | Proxy backend uniquement (NFR-2.5) ; `.env` gitignoré ; CI sans clés réelles |
| Quota / panne fournisseur | Retries automatiques (3) ; `[ERROR]` sanitisé côté enfant ; message 502 explicite côté API |
