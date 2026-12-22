# Threat Model - Devoirs IA

## System Overview
**Devoirs IA** : Assistant pédagogique IA pour enfants (6-15 ans) - multimodal (photo, audio, texte), alertes parentales temps réel, déploiement Docker.

### Architecture
```
Frontend (React PWA) → Backend (FastAPI) → NVIDIA NIM (LLM)
                            ↓
                    ┌───────┴───────┐
                    ▼               ▼
              OCR Service       STT Service
              (Tesseract)       (Whisper.cpp)
                    ↓               ▼
              Content Moderation Service
              (Regex + Llama-Guard + LLM Judge)
                    ↓
              Database (PostgreSQL) + Redis Queue
                    ↓
              Alert Service (Email SMTP)
```

### Data Flow
1. **Enfant** → Photo/Audio/Texte → API `/interactions/*`
2. **Backend** → OCR/STT → Modération → NVIDIA NIM
3. **Modération** → Si risque → Alerte email parent (temps réel < 30s)
4. **Réponse IA** → Guidage socratique (jamais réponse directe) → Enfant
5. **Parent** → Dashboard → Alertes, Progression, Sessions

---

## Actors & Trust Boundaries

| Actor | Trust Level | Access |
|-------|-------------|--------|
| **Enfant** | Non-authentifié (code parent/QR) | `/child/{id}` - Lecture seule ses sessions |
| **Parent** | Authentifié (JWT) | `/api/v1/*` - CRUD enfants, alertes, dashboard |
| **Admin** | Authentifié (JWT + is_admin) | `/api/v1/admin/*` - Validation parents, gestion users |
| **NVIDIA NIM** | Externe (API Key) | LLM complet - pas d'accès DB |
| **SMTP/Email** | Externe | Envoi alertes seulement |
| **Attacker (Internet)** | Non-authentifié | Tente accès API, injection, XSS, etc. |

### Trust Boundaries (haute → basse confiance)
1. **Admin ↔ Backend** : JWT + is_admin flag
2. **Parent ↔ Backend** : JWT standard
3. **Enfant ↔ Backend** : Code parent / QR (pas de pwd)
4. **Backend ↔ NVIDIA** : API Key seulement
5. **Backend ↔ DB** : Credentials .env
6. **Backend ↔ Redis** : Queue Celery
7. **Backend ↔ SMTP** : Credentials email

---

## Assets (à protéger)

| Asset | Classification | Impact si compromis |
|-------|----------------|---------------------|
| **Données enfants** (sessions, interactions, réponses) | **CRITICAL** | RGPD/COPPA, vie privée mineurs |
| **Mots de passe parents** (hash bcrypt) | **HIGH** | Prise de compte, accès données enfants |
| **JWT Secrets** | **HIGH** | Forgery tokens, escalade privilèges |
| **NVIDIA API Key** | **MEDIUM** | Coût usage, quota |
| **Alertes sécurité** (contenu modéré) | **MEDIUM** | Fuite info sensible |
| **Code source / Config** | **LOW** | Déjà public (repo) |

---

## Attack Surface

### Entry Points (53 routes)
| Category | Routes | Risk |
|----------|--------|------|
| **Auth** | `/auth/register`, `/auth/login`, `/auth/refresh`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/change-password`, `/auth/me` | HIGH |
| **Admin Bootstrap** | Auto au démarrage (env vars) | MEDIUM |
| **Children** | `/children` (CRUD), `/children/{id}/avatar` | HIGH |
| **Sessions** | `/sessions`, `/sessions/{id}`, `/interactions/*` | HIGH |
| **Alerts** | `/alerts`, `/alerts/{id}` | MEDIUM |
| **Dashboard** | `/dashboard/*` | MEDIUM |
| **Health** | `/health` (tous services) | LOW |

### Parsers (untrusted input)
| Parser | Input | Location |
|--------|-------|----------|
| **python-multipart** | Form data, files (photos) | `/interactions/image` |
| **python-jose** | JWT tokens | Auth middleware |
| **pyyaml** | Config .env / docker-compose | Startup |

---

## Security Controls (existant)

| Control | Status | Gap |
|---------|--------|-----|
| **JWT Auth** (HS256, 30min access, 7j refresh) | ✅ | Rotation clé manuelle |
| **bcrypt** (mots de passe) | ✅ | - |
| **Rate limiting** | ❌ | À ajouter (Redis) |
| **Input validation** (Pydantic) | ✅ | - |
| **CORS** | ✅ | Origins restrictives ? |
| **Security headers** (nginx) | ✅ | CSP, HSTS, etc. |
| **Modération multi-couches** | ✅ | Regex + Llama-Guard + LLM Judge |
| **Alerte temps réel** | ✅ | Email SMTP |
| **Docker non-root** | ✅ | user appuser |
| **Secrets .env** | ✅ | Pas en dur dans code |
| **Healthchecks** | ✅ | Tous services |

---

## Threats (STRIDE)

| Threat | Exemple | Likelihood | Impact | Mitigation |
|--------|---------|------------|--------|------------|
| **Spoofing** | JWT forged, session hijack | Medium | High | JWT secret rotation, short expiry |
| **Tampering** | Injection SQL/NoSQL, param pollution | Low | High | Pydantic + SQLAlchemy ORM |
| **Repudiation** | Parent nie action, enfant nie interaction | Medium | Medium | Audit logs (à ajouter) |
| **Information Disclosure** | Données enfants leak, alertes exposées | Medium | Critical | RBAC strict, chiffrement DB |
| **DoS** | Flood /interactions, gros fichiers | Medium | High | Rate limit, taille max upload |
| **Elevation of Privilege** | Parent → Admin, Enfant → Parent | Low | Critical | is_admin flag, RBAC |

---

## Wanted (ce qu'on veut détecter)

| ID | Description | Priority |
|----|-------------|----------|
| W-1 | **Auth bypass** : Accès endpoints parent/admin sans JWT valide | CRITICAL |
| W-2 | **Child data leak** : Enfant A voit données Enfant B | CRITICAL |
| W-3 | **JWT forgery** : Clé faible, algo confusion, replay | HIGH |
| W-4 | **File upload** : Path traversal, malware, XXE via images | HIGH |
| W-5 | **Moderation bypass** : Contenu risqué non détecté → pas d'alerte | HIGH |
| W-6 | **Reset password** : Token prévisible, réutilisable, pas d'expiration | MEDIUM |
| W-7 | **Admin bootstrap** : Variables env exposées, idempotence | MEDIUM |
| W-8 | **Rate limiting absent** : Brute force login, flood interactions | MEDIUM |
| W-9 | **Dependency vuln** : python-jose, pyyaml, python-multipart | MEDIUM |
| W-10 | **Secrets in logs** : JWT, passwords, API keys dans logs structurés | LOW |

---

## Not Wanted (faux positifs acceptés)

| ID | Description | Reason |
|----|-------------|--------|
| NW-1 | **Self-XSS enfant** : Enfant injecte script dans sa propre session | Same-origin, pas d'impact cross-user |
| NW-2 | **DoS local** : Parent flood son propre endpoint | Rate limit futur, impact limité |
| NW-3 | **NVIDIA API abuse** : Clé volée → usage LLM | Coût seulement, pas données |
| NW-4 | **Email spoofing** : Alerte parent falsifiée | SMTP auth, DKIM/SPF côté email |

---

## Validation Requirements

| Check | Method |
|-------|--------|
| **Auth bypass** | Test endpoints sans JWT, JWT expired, JWT tampered |
| **Child isolation** | Créer 2 enfants, tenter cross-access via API |
| **JWT security** | Tester algo confusion (HS256 vs RS256), clé courte, replay |
| **File upload** | Upload path traversal, SVG avec script, gros fichiers |
| **Moderation** | Injecter contenu risqué (7 catégories) → vérifier alerte |
| **Reset password** | Token brute force, réutilisation, expiration |
| **Rate limit** | Burst 100 req/login, 50 req/interactions |
| **Dependencies** | `pip-audit`, `npm audit`, Trivy scan |
| **Secrets in logs** | Grep logs pour patterns JWT/password/key |

---

## Scope

**In Scope** : Backend (FastAPI), Frontend (React), Docker, CI/CD, Config
**Out of Scope** : NVIDIA NIM infrastructure, SMTP provider, OS/hardware, DNS

---

## Assumptions

1. **Déploiement** : VPS unique, Docker Compose, reverse proxy nginx (TLS)
2. **Secrets** : `.env` non commité, injecté au runtime
3. **Network** : DB/Redis non exposés Internet, seulement interne Docker network
4. **Updates** : Watchtower auto-update images GHCR
5. **Backup** : Volume `db_data` snapshots réguliers

---

## Open Questions

1. **TLS termination** : nginx (port 443) → backend (8000) ? Ou Cloudflare Tunnel ?
2. **WAF** : ModSecurity / Cloudflare WAF devant nginx ?
3. **Audit logs** : Qui fait quoi quand ? (GDPR Art. 30)
4. **Key rotation** : JWT secret rotation automatisée ?
5. **Child auth** : Code parent / QR / Magic link - implémentation finale ?
6. **Data retention** : Auto-delete sessions > 1 an ? Anonymisation ?

---

*Generated for security audit. Review and approve before audit starts.*