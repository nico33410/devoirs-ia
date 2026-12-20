# CONCERNS.md — Points de vigilance, dettes techniques et risques

**Projet :** Devoirs IA — Assistant pédagogique multimodal pour enfants (6-15 ans)
**Répertoire analysé :** `G:\code\devoirs`
**Date d'analyse :** 2026-12-20
**Agent :** concerns (flux gsd-map-codebase)

Ce fichier recense les points de vigilance, dettes techniques potentielles, risques, manquements et gaps identifiés lors de l'analyse du codebase. Il est classé par criticité (Critique / Élevé / Moyen / Faible). Chaque entrée comporte : description, impact, et action suggérée.

Aucun fichier existant n'a été modifié. Aucune commit n'a été effectuée.

---

## Sommaire

- [Critique](#critique) — 8 entrées
- [Élevé](#élevé) — 16 entrées
- [Moyen](#moyen) — 8 entrées
- [Faible](#faible) — 6 entrées
- [Synthèse des fichiers sensibles détectés](#synthèse-des-fichiers-sensibles)
- [Synthèse des manquements tests/monitoring/CI](#synthèse-des-manquements)

---

<a id="critique"></a>
## 🔴 Critique (8)

### C-1. Secrets réels présents en clair dans `.env` sur le disque

**Description :** Le fichier `.env` à la racine contient de vrais secrets de production :
- `NVIDIA_API_KEY` : clé API NVIDIA NIM réelle (`nvapi-mOA-...`)
- `SMTP_PASSWORD` : clé SendGrid réelle (`xsmtpsib-2f1636...`)
- `SMTP_USER` / `ALERT_FROM_EMAIL` / `ADMIN_EMAIL` : email personnel réel (`n.desenne.pro@gmail.com`)
- `JWT_SECRET` : secret JWT réel
- `POSTGRES_PASSWORD` et `ADMIN_PASSWORD` : `MegaPasswordDeSesMorts(16200)` (identiques, faibles)

Bien que `.env` soit listé dans `.gitignore` (ligne 13), le fichier existe sur le disque avec des valeurs réelles. En cas de commit forcé (`git add -f`), de changement de `.gitignore`, de sauvegarde du disque ou de compromission de la machine, ces secrets fuient.

**Impact :** Compromission complète du service (accès API NVIDIA, envoi d'emails via le compte SMTP personnel, génération de tokens JWT, accès admin). Violation de la vie privée (emails personnels exposés).

**Action suggérée :**
- Vider immédiatement les valeurs réelles de `.env` et ne conserver que des placeholders (aligner sur `.env.example`).
- Vérifier l'historique git (`git log --all --full-history -- .env`) pour s'assurer que `.env` n'a jamais été committé ; si oui, purger l'historique (git filter-repo / BFG).
- Adopter un gestionnaire de secrets (HashiCorp Vault, AWS Secrets Manager, GitHub Secrets pour CI) en production ; jamais de `.env` avec valeurs réelles sur le disque du serveur.

---

### C-2. Mots de passe faibles et prévisibles (DB et Admin identiques)

**Description :** `POSTGRES_PASSWORD` et `ADMIN_PASSWORD` utilisent la même valeur faible `MegaPasswordDeSesMorts(16200)`. Le fichier `.env.example` propose également des exemples faibles (`change_me_secure_password`, `Chang3MeN0w!SecurePassword123`). La validation du bootstrap admin ne fait qu'un avertissement (log) si < 16 caractères, sans bloquer le démarrage (`bootstrap.py` lignes 47-49).

**Impact :** Attaque par dictionnaire / brute force facilitée sur la base de données et le compte administrateur. Compromission du compte admin = suppression de comptes, modification d'alertes, accès aux données des enfants.

**Action suggérée :**
- Imposer une politique de mot de passe forte (≥16 caractères, complexe) avec blocage au démarrage si non respectée.
- Générer des secrets aléatoires (`openssl rand -base64 32`) pour chaque déploiement.
- Ne jamais réutiliser le même mot de passe pour la DB et l'admin.

---

### C-3. Absence totale de rate limiting

**Description :** Aucun endpoint n'est protégé par un limiteur de taux : `/auth/login`, `/auth/register`, `/auth/forgot-password`, `/auth/reset-password`, `/auth/refresh`, `/interactions/*`, `/alerts`. Rien dans le code backend, ni middleware, ni dépendance (pas de `slowapi`, `redis-limiter`, etc.).

**Impact :** Brute force sur les mots de passe, énumération d'emails, épuisement des quotas API NVIDIA, déni de service, spam d'alertes emails.

**Action suggérée :**
- Ajouter un rate limiting par IP et/ou par utilisateur (ex. `slowapi` + Redis) sur tous les endpoints sensibles, en particulier auth et reset-password.
- Définir des quotas d'usage NVIDIA par session/enfant.

---

### C-4. JWT sans rotation de clé, sans révocation, sans blacklist

**Description :** Les tokens JWT sont signés avec un secret statique (`JWT_SECRET`) et l'algorithme est configurable (`JWT_ALGORITHM`, défaut HS256) sans restriction. Il n'existe pas :
- de mécanisme de rotation de clé,
- de blacklist / revocation des tokens (access ou refresh),
- d'endpoint de déconnexion qui invalide les tokens,
- de rotation des refresh tokens avec révocation de l'ancien (un nouveau refresh token est émis à chaque refresh mais l'ancien reste valide jusqu'à son expiration à J+30).

**Impact :** Vol d'un refresh token = accès illimité jusqu'à expiration (30 jours). Compromission du `JWT_SECRET` = possibilité de forger des tokens admin. Pas de réaction possible en cas de token volé.

**Action suggérée :**
- Restreindre `JWT_ALGORITHM` à HS256 (refuser `none` et RS256 non configuré).
- Implémenter une blacklist de tokens (Redis avec TTL) et un endpoint `/auth/logout`.
- Rotation des refresh tokens avec révocation immédiate de l'ancien.
- Rotation périodique du `JWT_SECRET`.

---

### C-5. Token de réinitialisation de mot de passe stocké en clair et réutilisable

**Description :** Dans `auth.py`, le token reset est généré avec `secrets.token_urlsafe(32)` et stocké en clair dans `user.password_reset_token` (modèle `User`). Il n'est pas invalidé après utilisation et reste réutilisable jusqu'à son expiration (1 heure). Aucune limite de tentative sur `/forgot-password` et `/reset-password`.

**Impact :** Vol ou brute force du token = prise de contrôle du compte. Réutilisation du token après changement de mot de passe réussie.

**Action suggérée :**
- Hasher le reset token avant stockage (bcrypt) et ne conserver que le hash.
- Invalidier le token après première utilisation (le mettre à `None` après reset).
- Ajouter un rate limiting strict sur forgot-password / reset-password.

---

### C-6. Pas de gestionnaire de secrets ; secrets en clair dans `.env`

**Description :** Tous les secrets (API keys, JWT, SMTP, mots de passe) transitent en clair via `.env` et `env_file: .env` dans `docker-compose.yml`. Aucun coffre-fort, aucun chiffrement au repos des secrets, aucune variable injectée via un secret manager.

**Impact :** Toute personne ayant accès au fichier `.env` ou au conteneur a accès à tous les secrets. Pas de rotation possible sans redéploiement.

**Action suggérée :**
- Migrer vers un secret manager (Vault, AWS Secrets Manager, Docker Secrets, GitHub Actions secrets) pour la production.
- Chiffrer au repos les fichiers de configuration sensibles.

---

### C-7. Pas de secrets scanning bloquant en CI

**Description :** Le workflow `.github/workflows/ci.yml` exécute `pip-audit` et `npm audit` avec `|| true` (lignes 220 et 237), donc une vulnérabilité détectée ne fait pas échouer le pipeline. Aucun scan de secrets (ex. `trufflehog`, `gitleaks`, `detect-secrets`) n'est configuré.

**Impact :** Vulnérabilités connues et secrets committés passent inaperçus et arrivent en production.

**Action suggérée :**
- Supprimer `|| true` sur les audits de sécurité ou les faire échouer en cas de vulnérabilité critique/haute.
- Ajouter un step de scan de secrets (gitleaks/trufflehog) qui bloque le push si un secret est détecté.

---

### C-8. Aucun test frontend E2E configuré

**Description :** Le `package.json` frontend ne contient aucun script `test`, Playwright ni Cypress ne figurent dans `devDependencies`, il n'y a aucun `playwright.config.*`. Pourtant, le CI référencie `npx playwright test` (ligne 186 de `ci.yml`) et le README mentionne "npm run test (à configurer)" (ligne 256). Rien n'est installé ni configuré.

**Impact :** Régressions non détectées sur l'interface enfant/parent (auth, envoi photo/audio, alertes). La définition de "tests passent en CI" (acceptance criterion) n'est pas tenue pour le frontend.

**Action suggérée :**
- Installer Playwright (ou Cypress) dans le frontend, ajouter `playwright.config.ts`, un script `test` dans `package.json`, et des scénarios E2E critiques (login, envoi message, alerte).

---

<a id="élevé"></a>
## 🟠 Élevé (16)

### E-1. Pas de package-lock.json commitée (dépendances frontend non verrouillées)

**Description :** `frontend/package-lock.json` est absent (vérifié). Les dépendances utilisent des plages semver (`^18.2.0`, etc.) sans verrouillage. Les builds ne sont pas reproductibles et une version mineure peut introduire des régressions ou des vulnérabilités silencieusement.

**Impact :** Builds non déterministes, risque de régression ou de vulnérabilité introduite par une dépendance transitive non verrouillée.

**Action suggérée :** Générer et committer `package-lock.json` (`npm install`), utiliser `npm ci` en CI (déjà fait dans le workflow).

---

### E-2. Absence de `.dockerignore` — secrets et fichiers sensibles dans le contexte de build Docker

**Description :** Aucun fichier `.dockerignore` n'existe. Le contexte de build inclut donc `.env`, `.git`, `node_modules`, `.venv`, `__pycache__`, `data/`, `logs/`. Ces éléments peuvent être copiés dans les images Docker et donc dans le registry.

**Impact :** Secrets (NVIDIA key, SMTP password, JWT secret) embarqués dans les images publiques/privées ; historique Git exposé ; surface d'attaque accrue.

**Action suggérée :** Créer un `.dockerignore` couvrant au minimum : `.env*`, `.git/`, `node_modules/`, `.venv*/`, `__pycache__/`, `*.pyc`, `data/`, `logs/`, `.planning/`.

---

### E-3. Aucun monitoring / alerting réellement configuré

**Description :** Le README annonce "Métriques Prometheus sur port 9090" et `config.py` définit `ENABLE_METRICS` / `METRICS_PORT`, mais il n'existe aucun fichier de configuration Prometheus, aucun endpoint `/metrics`, aucun middleware de collecte, aucun dashboard Grafana, aucun backend de logs (Loki/ELK), aucune alerte critique (PagerDuty/email). Le health check `/health` retourne simplement "healthy" sans vérifier DB ni Redis.

**Impact :** Indisponibilité non détectée, impossibilité de diagnostiquer les incidents, pas d'alerte en cas de panne (DB, Redis, NVIDIA API, file d'attente Celery).

**Action suggérée :** Ajouter un endpoint `/metrics` (Prometheus client déjà en dépendance), configurer Prometheus + Grafana, centraliser les logs (structlog JSON déjà présent, ajouter un shipper), et configurer des alertes sur les dépendances critiques.

---

### E-4. Aucune stratégie de sauvegarde/restauration de la base de données

**Description :** Aucun job de backup automatisé (pg_dump, snapshot volume, script de restore testé). Le volume `db_data` n'est pas sauvegardé. La roadmap le reporte à la phase 7.6 (future).

**Impact :** Perte définitive des données (comptes, sessions, alertes, progression des enfants) en cas de panne disque ou suppression accidentelle.

**Action suggérée :** Mettre en place des sauvegardes programmées (ex. `pg_dump` quotidien vers stockage distant/object storage) et tester la procédure de restauration.

---

### E-5. CORS trop permissif et sans validation d'origine en production

**Description :** `CORSMiddleware` est configuré avec `allow_origins=settings.CORS_ORIGINS`, `allow_credentials=True`, `allow_methods=["*"]`, `allow_headers=["*"]`. Les origines par défaut sont `localhost:3000` et `localhost:5173`. En production, si `CORS_ORIGINS` est mal configuré (vide ou wildcard), n'importe quel site peut effectuer des requêtes authentifiées (credentials inclus).

**Impact :** Attaques Cross-Site Request Forgery (CSRF) et exfiltration de données depuis un site malveillant.

**Action suggérée :** Restreindre `allow_methods` et `allow_headers` au nécessaire, interdire les wildcards avec `allow_credentials=True`, valider strictement les origines en production, ajouter `TrustedHostMiddleware`.

---

### E-6. Pas de Content Security Policy, pas de HSTS, pas de TLS dans nginx

**Description :** `docker/nginx.conf` écoute uniquement sur le port 80 (HTTP). Il définit quelques headers de sécurité (X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy) mais il manque : Content Security Policy (CSP), Strict-Transport-Security (HSTS), et toute configuration de terminaison TLS (Let's Encrypt).

**Impact :** Communications en clair interceptables, vulnérabilité aux attaques XSS et clickjacking, downgrade HTTPS.

**Action suggérée :** Ajouter CSP, HSTS, configurer le TLS (reverse proxy ou certificats), forcer la redirection HTTP → HTTPS en production.

---

### E-7. Aucune sanitisation des données personnelles (PII) dans les logs

**Description :** `LoggingMiddleware` loggue les requêtes/réponses. `structlog` est configuré en JSON en production. Rien ne filtre les noms d'enfants, emails, contenus de devoirs, ou extraits d'alertes avant écriture dans les logs. La NFR-2.3 ("Aucune donnée enfant dans logs") n'est pas implémentée.

**Impact :** Données sensibles des mineurs stockées en clair dans les logs (violation RGPD/COPPA), exposition en cas de fuite des logs.

**Action suggérée :** Implémenter un processeur structlog qui masque/sanitise les champs PII avant écriture dans les logs ; ne logger que des identifiants opaques.

---

### E-8. `init_db()` utilise `create_all` au lieu d'Alembic en production

**Description :** `database.py` ligne 51 : `await conn.run_sync(Base.metadata.create_all)` avec un commentaire indiquant qu'en production il faudrait utiliser Alembic. Aucune migration n'est appliquée automatiquement au démarrage. Risque de dérive de schéma entre environnements.

**Impact :** Schéma inconsistent, échecs de migration en production, perte de données potentielle lors d'un changement de modèle.

**Action suggérée :** Appliquer `alembic upgrade head` au démarrage (ou dans le Dockerfile/entrypoint) et retirer `create_all` du chemin de production.

---

### E-9. Pas de `TrustedHostMiddleware` (attaques par en-tête Host)

**Description :** FastAPI est exposé derrière Nginx sans middleware de validation d'en-tête `Host`. Une requête avec un en-tête `Host` arbitraire est acceptée.

**Impact :** Empoisonnement du cache, reset de mot de passe envoyé vers un domaine attaquant, génération de liens de réinitialisation vers un site malveillant.

**Action suggérée :** Ajouter `TrustedHostMiddleware` avec les noms de domaine autorisés.

---

### E-10. Health check `/health` ne vérifie pas les dépendances (DB, Redis)

**Description :** L'endpoint `/health` (main.py lignes 111-117) retourne statiquement `"status": "healthy"` sans tester la connectivité base de données ni Redis. Un service peut se déclarer sain alors que ses dépendances sont hors service.

**Impact :** Le load balancer/Docker continue d'envoyer du trafic vers un service dégradé ; faux positifs de santé.

**Action suggérée :** Faire vérifier `/health` la connectivité DB (requête `SELECT 1`) et Redis (`PING`), retourner 503 en cas d'échec.

---

### E-11. Modération reposant uniquement sur LLM-as-judge (NVIDIA)

**Description :** `moderation_content` dans `nvidia_client.py` appelle exclusivement le LLM NVIDIA avec un prompt système. Pas de couche regex/mots-clés de secours, pas de modèle dédié local, pas de fallback. Cela crée un point de défaillance unique, une dépendance coût/latence NVIDIA, et aucun mécanisme de moindre coût pour les cas simples.

**Impact :** Indisponibilité de la modération si l'API NVIDIA est en panne ; coûts élevés ; latence ; pas de détection rapide par motifs connus.

**Action suggérée :** Implémenter la modération multi-couches prévue (regex + modèle dédié + LLM-as-judge) avec fallback local et mise en cache des résultats.

---

### E-12. Pas de limite de taille globale du corps de requête, ni de scan antivirus sur les uploads

**Description :** `MAX_UPLOAD_SIZE` (10 Mo) et les types MIME autorisés sont définis dans `config.py`, mais les endpoints image/audio retournent 501 (non implémentés). Quand ils le seront, rien ne protège contre : upload de fichiers malveillants, path traversal, bombes de décompression, MIME spoofé. Pas d'antivirus (ClamAV) ni de validation du contenu réel du fichier.

**Impact :** Exécution de code à distance, déni de service par fichier volumineux/malveillant, stockage de contenu illicite.

**Action suggérée :** Valider l'extension et le contenu réel (magic bytes), limiter la taille globale du corps de requête, scanner les fichiers uploads, stocker hors de la racine web avec noms aléatoires.

---

### E-13. `bootstrap.py` avale toutes les exceptions silencieusement (`pass`)

**Description :** Ligne 98-100 de `bootstrap.py` : `except Exception as e: logger.error(...); pass`. Si le bootstrap admin échoue (DB inaccessible, contrainte, etc.), l'API démarre quand même sans admin, sans alerte claire.

**Impact :** Absence silencieuse du compte administrateur, impossibilité de gérer la plateforme, debugging difficile.

**Action suggérée :** Faire échouer le démarrage (ou alerter fortement) si le bootstrap est requis et échoue, au lieu d'avaler l'exception.

---

### E-14. Dépendances Python anciennes avec vulnérabilités potentielles

**Description :** `python-jose[cryptography]==3.3.0`, `passlib[bcrypt]==1.7.4`, `PyYAML==6.0.1`, `python-dotenv==1.0.1` sont des versions anciennes présentant des CVE connues (notamment sur le parsing JWT/YAML). Le CI utilise `pip-audit` avec `|| true` (voir C-7).

**Impact :** Exploitation de vulnérabilités connues dans les dépendances (désérialisation, bypass de signature JWT, etc.).

**Action suggérée :** Mettre à jour les dépendances vers des versions corrigées, activer le blocage CI sur vulnérabilités critiques.

---

### E-15. Pas de vérification de hash sur l'installation pip

**Description :** Aucune option `--require-hashes` ni fichier de hash (`requirements.txt` avec hashes). L'installation `pip install -r requirements.txt` télécharge les paquets sans vérification d'intégrité.

**Impact :** Attaque de la chaîne d'approvisionnement (paquet compromis, typo-squatting).

**Action suggérée :** Générer un `requirements.txt` avec hashes (`pip freeze --all` ou `pip hash`) et utiliser `--require-hashes` en CI/production.

---

### E-16. Tokens stockés dans `localStorage` (frontend) — vulnérables au vol XSS

**Description :** `useAuthStorage.ts` stocke `access_token` et `refresh_token` dans `localStorage` sous la clé `devoirs_auth_tokens`. Aucun cookie `HttpOnly`/`Secure`. Tout code JS (y compris script tiers injecté par XSS) peut lire les tokens.

**Impact :** Vol des tokens d'authentification via XSS, prise de contrôle des comptes parent/enfant.

**Action suggérée :** Stocker les tokens dans des cookies `HttpOnly`, `Secure`, `SameSite=Strict` (gérés par le backend), ou au minimum ajouter une protection CSP stricte et éviter les scripts tiers non fiables.

---

### E-17. Incohérence de politique de mot de passe (inscription 8 vs changement 12 vs admin 16)

**Description :** `UserCreate.password_complexity` exige 8 caractères minimum à l'inscription (auth.py ligne 56). `ChangePasswordRequest` exige 12 pour le nouveau mot de passe (ligne 87). Le bootstrap admin recommande 16 mais ne fait qu'un warning (ligne 47-49). Pas de règle unifiée.

**Impact :** Mots de passe faibles autorisés à l'inscription, expérience incohérente, comptes vulnérables.

**Action suggérée :** Définir une politique unique (≥12 caractères, complexité) appliquée partout, et bloquer le bootstrap si le mot de passe admin est trop faible.

---

<a id="moyen"></a>
## 🟡 Moyen (8)

### M-1. `.planning/` non ignoré dans `.gitignore` (commenté)

**Description :** La ligne 92-93 de `.gitignore` contient `# .planning/` (commenté). La documentation interne (PROJECT.md, STATE.md, ROADMAP.md, SPEC, PLAN) pourrait être committée et exposée dans le repository public.

**Impact :** Fuite d'informations internes (architecture, décisions, roadmap, questions ouvertes) si le repo est rendu public.

**Action suggérée :** Décommenter `.planning/` dans `.gitignore` (ou lister explicitement les fichiers à exclure), sauf si une version publique est souhaitée.

---

### M-2. `.env.example` contient des exemples de mots de passe faibles

**Description :** `POSTGRES_PASSWORD=change_me_secure_password`, `ADMIN_PASSWORD=Chang3MeN0w!SecurePassword123`, `JWT_SECRET=change_me_very_long_random_secret_at_least_64_chars`. Ces exemples incitent à des valeurs faibles si copiées telles quelles.

**Impact :** Utilisation de mots de passe par défaut faibles en production si un utilisateur copie `.env.example` sans modifier.

**Action suggérée :** Remplacer les exemples par des valeurs clairement indiquées comme "à générer" (ex. `<générer avec openssl rand -base64 32>`) et ajouter un avertissement.

---

### M-3. `datetime.utcnow()` déprécié (dépréciation technique)

**Description :** Utilisé dans `auth.py`, `database.py`, `dashboard.py`, `alerts.py`. Déprécié depuis Python 3.12 en faveur de `datetime.now(timezone.utc)`.

**Impact :** Dépréciation technique, warnings à venir, comportement fuseau horaire implicite.

**Action suggérée :** Remplacer `datetime.utcnow()` par `datetime.now(timezone.utc)` partout.

---

### M-4. Pas de versioning / dépréciation des endpoints API

**Description :** Les routes sont préfixées `/api/v1` mais il n'existe aucune politique de versioning, d'en-tête `Deprecation`, ni de stratégie de retrait des anciennes versions.

**Impact :** Difficulté à faire évoluer l'API sans casser les clients (frontend, applications tierces).

**Action suggérée :** Définir une politique de versioning et d'en-têtes de dépréciation.

---

### M-5. WebSocket / SSE référencés dans nginx mais non implémentés dans l'API

**Description :** `nginx.conf` définit des locations `/ws/` et `/events/` (SSE), mais les routes FastAPI correspondantes n'existent pas encore (interactions/image et audio renvoient 501, pas de route streaming/WS dans `api/v1`).

**Impact :** Fonctionnalités annoncées (streaming de réponse, temps réel) non disponibles ; configuration nginx inutile.

**Action suggérée :** Implémenter les endpoints streaming/WebSocket ou retirer les locations nginx correspondantes.

---

### M-6. Pas de tests de charge (Locust annoncé, absent)

**Description :** La roadmap phase 7.1 prévoit des tests de charge Locust (50 utilisateurs simultanés). Aucun script de charge n'existe actuellement.

**Impact :** Capacité inconnue du système sous charge, risque de dégradation en production.

**Action suggérée :** Ajouter un scénario de charge Locust et l'intégrer en CI ou avant chaque release.

---

### M-7. Fichiers binaires potentiellement committables (.pyc, app.db)

**Description :** Aucun `.pyc` ni `app.db` n'a été trouvé sur le disque (glob vide), et `.gitignore` couvre `__pycache__/`, `*.py[cod]`, `*.db`, `backend/data/`. Cependant, la présence du dossier `backend/data/` et `.venv/` sur le disque mérite vigilance : si `.gitignore` est modifié, ces fichiers pourraient être committés.

**Impact :** Base de données avec données sensibles committée ; bytecode inutile dans le repo.

**Action suggérée :** Maintenir `.gitignore` à jour, vérifier `git status` avant chaque commit, ajouter un pre-commit check.

---

### M-8. Pas de documentation de runbook / procédures d'incident

**Description :** La roadmap phase 7.8 (runbook) est future. Aucun document ne décrit les procédures en cas d'incident (panne DB, fuite de secret, alerte non envoyée).

**Impact :** Temps de résolution allongé, erreurs lors de la gestion d'incident.

**Action suggérée :** Rédiger un runbook (contacts, procédures de restore, rotation de secrets, escalade).

---

<a id="faible"></a>
## 🟢 Faible (6)

### F-1. Licence non définie

**Description :** README.md (ligne 405) indique "Projet personnel/éducatif - À définir selon usage." Aucun fichier `LICENSE`.

**Impact :** Incertitude juridique sur la réutilisation/contribution.

**Action suggérée :** Choisir et ajouter une licence (ex. MIT, Apache-2.0) adaptée à un projet éducatif.

---

### F-2. Pas de `CONTRIBUTING.md` ni `CODE_OF_CONDUCT.md`

**Description :** Le README invite aux contributions (ligne 409) mais aucun guide de contribution ni code de conduite n'est fourni.

**Impact :** Contributions mal formatées, difficultés d'intégration de nouveaux contributeurs.

**Action suggérée :** Ajouter `CONTRIBUTING.md` et `CODE_OF_CONDUCT.md`.

---

### F-3. Dépendances frontend avec plages semver (`^`) sans lockfile

**Description :** Voir E-1. Les versions `^` permettent des mises à jour mineures automatiques. Sans `package-lock.json`, la reproductibilité n'est pas garantie.

**Impact :** Régressions mineures possibles à chaque `npm install`.

**Action suggérée :** Commiter `package-lock.json` et utiliser `npm ci`.

---

### F-4. Image/audio endpoints en stub (501)

**Description :** `interactions.py` lignes 130-153 : les endpoints `/interactions/image` et `/interactions/audio` retournent `HTTP 501 "OCR non implémenté - Phase 3"` / `"STT non implémenté - Phase 3"`. La fonctionnalité multimodale annoncée n'est pas disponible.

**Impact :** L'enfant ne peut pas envoyer de photo ni d'audio (fonctionnalités cœur du MVP reportées à la Phase 3).

**Action suggérée :** Implémenter OCR (Tesseract) et STT (Whisper) via les workers Celery prévus.

---

### F-5. Pas de `requirements.txt` avec hashes ni vérification d'intégrité

**Description :** Voir E-15. Les dépendances Python sont épinglées (`==`) mais sans hashes.

**Impact :** Risque chaîne d'approvisionnement (faible car versions épinglées).

**Action suggérée :** Ajouter les hashes ou utiliser un lockfile Python (`pip-compile` / `poetry.lock`).

---

### F-6. Clé API NVIDIA nécessaire en `.env` (risque inhérent)

**Description :** `NVIDIA_API_KEY` est obligatoire et doit figurer dans `.env`. C'est un secret sensible qui doit circuler.

**Impact :** Inévitable mais à protéger strictement (voir C-1, C-6).

**Action suggérée :** Ne jamais committer `.env`, utiliser un secret manager en production, restreindre les permissions d'accès au fichier.

---

<a id="synthèse-des-fichiers-sensibles"></a>
## Synthèse des fichiers sensibles détectés

| Fichier | Statut | Sensibilité | Recommandation |
|---------|--------|-------------|----------------|
| `.env` | Présent sur le disque, ignoré par git | 🔴 Critique — vrais secrets (NVIDIA key, SMTP, JWT, emails, mots de passe) | Vider valeurs réelles, ne garder que placeholders, secret manager |
| `.env.example` | Présent, committable | 🟠 Élevé — exemples de mots de passe faibles | Remplacer par des générateurs de secrets |
| `app.db` | Absent (non trouvé sur le disque) | 🔴 Critique si présent | Maintenir `.gitignore` sur `*.db`, `backend/data/` |
| `.pyc` | Aucun trouvé | 🟢 Faible | `__pycache__/` déjà ignoré |
| `.planning/` | Présent, `.gitignore` commenté | 🟡 Moyen — docs internes | Décommenter l'ignore |

---

<a id="synthèse-des-manquements"></a>
## Synthèse des manquements (tests, monitoring, CI/CD, sécurité)

| Domaine | État | Détail |
|---------|------|--------|
| Tests backend | ✅ Présents | pytest, coverage ≥80%, tests bootstrap admin |
| Tests frontend unitaires | ❌ Absents | Aucun script `test` dans `package.json` |
| Tests frontend E2E | ❌ Absents | Playwright non installé, non configuré, CI en fait référence |
| Lint / type-check | ✅ Présents | ruff, black, isort, mypy (backend) ; ESLint, tsc (frontend) |
| CI/CD | ✅ Présent | GitHub Actions (lint, tests, security scan, docker build, deploy) |
| Secrets scanning | ⚠️ Partiel | pip-audit/npm-audit avec `|| true` (non bloquant) ; aucun scan de secrets |
| Monitoring / alerting | ❌ Absent | Prometheus annoncé mais aucun fichier de config, endpoint `/metrics`, ni dashboard |
| Sauvegarde DB | ❌ Absent | Aucun job de backup ni procédure de restore |
| Gestion de secrets | ❌ Absent | Tout en clair dans `.env`, pas de vault |
| Rate limiting | ❌ Absent | Aucun endpoint protégé |
| Référentiel de verrouillage (lockfile) | ❌ Absent | `package-lock.json` manquant ; Python sans hashes |

---

**Total des préoccupations recensées : 38 (8 Critique + 16 Élevé + 8 Moyen + 6 Faible)**

**Priorité de traitement recommandée :** C-1, C-2, C-3, C-4, C-5, C-6 (secrets et authentification) → E-2, E-3, E-4 (Docker, monitoring, backup) → E-8 (E-8 migrations) → E-1 (lockfile) → E-8 (C-8 tests E2E).
