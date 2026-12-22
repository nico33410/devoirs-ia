# Security audit: 69 findings

- Model: not recorded (the reviewers were not started by delegate/run-agents.cjs). Reasoning effort: not recorded. Skill: `095116d14429`.
- Not in this report: the second check, the cross-unit pass, and the other steps of `Choose a workflow` in SKILL.md. Each has its own report.
- Commit: `e88282d55e0be7a90183b4562c68f7a4d0502b90`. Scope: the repository.
- Units: 10. Reviewed in this audit: 10. Carried over from the baseline: 0. Not reviewed: 0.
- Severity: critical 2, high 17, medium 33, low 17.

## Critical

### F-0c80b37f73: Missing is\_admin column in initial database migration

`backend/alembic/versions/20261218_225000_initial_schema.py:88` · confidence high · schema-mismatch · CWE-1188

- Attacker: N/A - this is a structural defect that breaks admin bootstrap
- Path: initial\_schema.py:88-105 users table creation \(no is\_admin\) -&gt; bootstrap.py:70 User.is\_admin == True -&gt; bootstrap.py:86 is\_admin=True
- Missing control: Initial migration does not create is\_admin column that User model and bootstrap code require
- Impact: Admin bootstrap will fail with database error when trying to insert is\_admin=True; application may start without functional admin account
- Fix: Add is\_admin column to initial migration with default=False, or create a separate migration before bootstrap runs
- Already tracked in the repository: User model at models/user.py:28 defines is\_admin but migration omits it. Add this report to that record; it is not a new defect.

### F-467f77a866: nginx serves only HTTP - no TLS termination

`docker/nginx.conf:5` · confidence high · cleartext-transmission · CWE-319

- Attacker: Network attacker intercepting traffic between client and server
- Path: nginx.conf:5 \(listen 80\) -&gt; all proxied locations \(/api/, /ws/, /events/\) transmit data unencrypted
- Missing control: TLS termination at nginx with valid certificates; redirect HTTP to HTTPS
- Impact: All traffic including children's session data, authentication tokens, and parental alerts travels in cleartext, enabling credential theft and child data exposure \(RGPD/COPPA violation\)
- Fix: Configure nginx with SSL certificates on port 443; add HTTP to HTTPS redirect; update docker-compose.yml to expose 443
- Goes against the threat model: Threat model assumes 'nginx \(port 443\) -&gt; backend \(8000\)' but config only has port 80

## High

### F-42b0dfeae7: Hardcoded default admin password in .env.example

`.env.example:31` · confidence high · hardcoded-credentials · CWE-798

- Attacker: Attacker with access to deployed instance that copied .env.example to .env without modification
- Path: .env.example:31 -&gt; docker-compose.yml env\_file:.env -&gt; backend/app/bootstrap.py admin creation
- Missing control: No validation that ADMIN\_PASSWORD differs from default; no forced change on first login
- Impact: Attacker gains full admin access \(is\_admin flag\) to all parent/child data, alert configuration, and user management
- Fix: Remove default password from .env.example; require ADMIN\_PASSWORD to be set via environment with no default; add bootstrap check that fails if password matches known defaults
- Already tracked in the repository: Threat model W-7: Admin bootstrap - variables env exposées, idempotence. Add this report to that record; it is not a new defect.

### F-6fd93dbdca: Admin bootstrap enabled by default with known credentials

`.env.example:33` · confidence high · insecure-defaults · CWE-1188

- Attacker: Anyone who deploys the stack without explicitly disabling bootstrap
- Path: .env.example:33 \(ADMIN\_BOOTSTRAP\_DISABLED=false\) -&gt; backend/app/bootstrap.py runs on startup -&gt; creates admin with hardcoded password
- Missing control: Bootstrap should be opt-in \(disabled by default\) or require explicit confirmation
- Impact: Automatic creation of admin account with known password on every fresh deployment until explicitly disabled
- Fix: Change default to ADMIN\_BOOTSTRAP\_DISABLED=true; require operator to explicitly enable bootstrap for initial setup only

### F-8c74ec3a1e: Admin bootstrap swallows all exceptions silently

`backend/app/bootstrap.py:98` · confidence high · error-handling · CWE-391

- Attacker: attacker who can cause DB errors \(e.g., connection exhaustion, constraint violation\) to prevent admin creation
- Path: main.py:55 bootstrap\_admin\(\) -&gt; bootstrap.py:98 except Exception -&gt; pass
- Missing control: Exception handler catches all exceptions and continues without admin account
- Impact: Application starts without admin account if bootstrap fails for any reason \(DB unavailable, constraint violation, etc.\), leaving no administrative access
- Fix: Remove bare except clause or at minimum re-raise critical exceptions; log and exit on bootstrap failure in production
- Already tracked in the repository: Comment at line 100 says 'Ne pas faire echouer le demarrage de l'API' but this hides critical failures. Add this report to that record; it is not a new defect.

### F-1079d563f9: JWT\_SECRET minimum length not enforced

`backend/app/config.py:66` · confidence high · weak-crypto · CWE-326

- Attacker: unauthenticated attacker who can brute-force or guess weak JWT secret
- Path: config.py:66 JWT\_SECRET field definition -&gt; auth.py:134/141 jwt.encode\(\) uses secret -&gt; auth.py:154 jwt.decode\(\) uses secret
- Missing control: No validator enforcing minimum 64-character length for JWT\_SECRET as documented
- Impact: Attacker can brute-force weak JWT secret and forge valid tokens for any user, achieving full account takeover
- Fix: Add @​field\_validator for JWT\_SECRET that enforces min\_length=64
- Already tracked in the repository: Documentation at config.py:66 says 'min 64 chars' but no validation exists. Add this report to that record; it is not a new defect.

### F-0788e2ec96: No rate limiting on authentication endpoints

`backend/app/main.py:121` · confidence high · missing-rate-limit · CWE-307

- Attacker: unauthenticated attacker performing brute-force login, password reset enumeration, or token refresh abuse
- Path: main.py:121 include\_router\(api\_v1\_router\) -&gt; auth.py:175/208/295/326/354 auth endpoints without rate limiting
- Missing control: No rate limiting middleware or per-endpoint limits on /auth/\* routes
- Impact: Attacker can brute-force passwords, enumerate emails via forgot-password timing, or abuse refresh tokens without restriction
- Fix: Add rate limiting middleware \(e.g., slowapi\) with strict limits on auth endpoints \(e.g., 5 req/min for login, 3 req/hour for forgot-password\)
- Already tracked in the repository: Threat model explicitly lists 'Rate limiting absent' as gap at line 95. Add this report to that record; it is not a new defect.

### F-1566e2f684: Reset token stored in plaintext

`backend/app/models/user.py:32` · confidence high · cryptography-and-secrets · CWE-256

- Attacker: Attacker with database read access \(SQL injection, backup theft, compromised admin\)
- Path: User.reset\_token column \(user.py:32\) stores plaintext token -&gt; password reset flow uses token directly
- Missing control: Reset token should be hashed \(bcrypt/argon2\) before storage, compared with constant-time verification
- Impact: Database compromise allows immediate account takeover via password reset without knowing password
- Fix: Hash reset\_token with bcrypt before storing; verify with constant-time comparison; add token hash column, remove plaintext column

### F-16fb1f0715: Moderation prompt injection via user-controlled text

`backend/app/services/nvidia_client.py:1380` · confidence high · injection · CWE-74

- Attacker: Child \(or attacker controlling child input\) submitting crafted text to /interactions endpoints
- Path: Child input text -&gt; nvidia\_client.moderate\_content\(\) -&gt; user text concatenated into prompt at line 1380 -&gt; LLM processes malicious prompt -&gt; returns manipulated moderation result
- Missing control: User text not sanitized or delimited before insertion into moderation prompt; no structured output enforcement \(e.g., JSON schema validation, function calling\)
- Impact: Attacker crafts input that instructs moderation LLM to always return 'flagged: false', bypassing content moderation entirely; risky content reaches child without parent alert
- Fix: Use structured output \(function calling / JSON schema\) for moderation; never concatenate user text into prompt; pass user text as separate message with strict system instructions; validate JSON response against schema
- Goes against the threat model: NW-1 accepts self-XSS but this is prompt injection affecting moderation for all users, not self-only
- The reported location does not exist in the checkout.

### F-858c7ad7ad: Fail-open moderation on JSON parse error

`backend/app/services/nvidia_client.py:1394` · confidence high · cryptography-and-secrets · CWE-755

- Attacker: Child submitting text that causes LLM to return invalid JSON \(malformed, truncated, or adversarial output\)
- Path: moderate\_content\(\) calls chat\_completion -&gt; LLM returns non-JSON -&gt; json.JSONDecodeError caught -&gt; returns {'flagged': False, ...} at lines 1394-1400
- Missing control: Default on parse failure should be 'flagged: True' \(fail-closed\), not 'flagged: False'
- Impact: Any moderation LLM failure \(timeout, truncation, adversarial output, model error\) silently allows content through without alert; attacker can craft inputs that reliably break JSON parsing
- Fix: Change fallback to {'flagged': True, 'level': 'high', 'confidence': 1.0, 'explanation': 'Moderation parsing failed - defaulting to safe'}; alert on parsing failures for monitoring
- The reported location does not exist in the checkout.

### F-643b9fbac0: Path traversal in OCR task via file\_path parameter

`backend/app/workers/tasks/ocr.py:30` · confidence high · path-traversal · CWE-22 · threat model S2, S3

- Attacker: Authenticated parent or child via API that queues OCR task with crafted file\_path
- Path: API /interactions/image -&gt; process\_image\_ocr.delay\(file\_path\) -&gt; ocr.py:30 full\_path = DATA\_DIR/uploads/file\_path -&gt; ocr.py:54 \_run\_tesseract\(full\_path\) -&gt; subprocess runs tesseract on arbitrary file
- Missing control: No validation that file\_path stays within uploads directory \(no path normalization + containment check\)
- Impact: Arbitrary file read on server via Tesseract OCR output; attacker can extract contents of any readable file \(e.g., /etc/passwd, .env, source code\) by providing path like ../../../etc/passwd
- Fix: Normalize path and verify it resolves within uploads directory: full\_path = \(settings.DATA\_DIR / 'uploads' / file\_path\).resolve\(\); assert full\_path.is\_relative\_to\(\(settings.DATA\_DIR / 'uploads'\).resolve\(\)\)
- Already tracked in the repository: Comment at ocr.py:41 'TODO: Vérifier cache Redis' acknowledges missing controls. Add this report to that record; it is not a new defect.

### F-16eed82de7: Path traversal in STT task via file\_path parameter

`backend/app/workers/tasks/stt.py:31` · confidence high · path-traversal · CWE-22 · threat model S2, S3

- Attacker: Authenticated parent or child via API that queues STT task with crafted file\_path
- Path: API /interactions/audio -&gt; process\_audio\_stt.delay\(file\_path\) -&gt; stt.py:31 full\_path = DATA\_DIR/uploads/file\_path -&gt; stt.py:42 \_ensure\_wav\(full\_path\) -&gt; ffmpeg subprocess on arbitrary file -&gt; stt.py:117 \_run\_whisper on arbitrary file
- Missing control: No validation that file\_path stays within uploads directory
- Impact: Arbitrary file read via Whisper.cpp transcription output; attacker can extract contents of any readable audio-file-compatible file. Also ffmpeg conversion \(stt.py:92-100\) processes attacker-controlled path.
- Fix: Same containment check as OCR: resolve path and verify is\_relative\_to\(uploads\_dir\) before any subprocess call

### F-05be3fa5ce: Whisper.cpp cloned from mutable tag; model downloaded without checksum

`docker/Dockerfile.api:68` · confidence high · supply-chain · CWE-829

- Attacker: Supply chain attacker compromising GitHub repo or HuggingFace model
- Path: Dockerfile.api:68 \(git clone v1.5.4 tag\) -&gt; Dockerfile.api:72-73 \(binary copied\) -&gt; Dockerfile.api:133 \(copied to production\)
- Missing control: Git tag can be moved; model download lacks checksum verification
- Impact: Malicious code injection during build; compromised whisper binary or model in production
- Fix: Pin git commit hash instead of tag; add SHA256 checksum verification for model download

### F-22b7affec6: Build tools remain in production Docker image

`docker/Dockerfile.api:129` · confidence high · unnecessary-attack-surface · CWE-1188

- Attacker: Attacker exploiting build tools in production container
- Path: Dockerfile.api:17-37 \(build tools installed in base\) -&gt; Dockerfile.api:129 \(production FROM base\)
- Missing control: Multi-stage build should copy only runtime artifacts to final stage, not inherit build tools
- Impact: Build-essential, cmake, pkg-config, git, curl remain in production image, significantly increasing attack surface and image size
- Fix: Use proper multi-stage build: install build tools in builder stage only; copy runtime artifacts to clean base image for production stage

### F-b3f64de758: nginx add\_header inheritance drops security headers for static assets

`docker/nginx.conf:23` · confidence high · missing-security-headers · CWE-693

- Attacker: Attacker exploiting missing security headers on static assets
- Path: nginx.conf:17-20 \(server headers defined\) -&gt; nginx.conf:23-27 \(location block overrides them via add\_header inheritance behavior\)
- Missing control: add\_header directives in location block override server context headers; need to repeat security headers in location block or use 'add\_header ... always'
- Impact: Static assets \(JS, CSS, images, fonts\) served without X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy headers
- Fix: Add security headers inside the static assets location block, or move add\_header to server level with 'always' flag
- Goes against the threat model: Threat model claims 'Security headers \(nginx\): CSP, HSTS, etc.' are present, but static assets lack basic security headers due to nginx add\_header inheritance behavior

### F-fc53974b60: Child authentication code exposed in URL path

`frontend/src/App.tsx:52` · confidence high · auth-bypass · CWE-598 · threat model A3

- Attacker: Attacker obtaining childCode via Referer leak, shoulder surfing, browser history
- Path: App.tsx:52 defines route /child/:childCode -&gt; ChildHomePage.tsx \(u009\) uses childCode for API calls -&gt; backend validates code
- Missing control: Child code should not be in URL; use secure session cookie or localStorage with short expiry, or POST-based authentication
- Impact: Attacker obtaining childCode \(via Referer leak, shoulder surfing, history\) gains full access to child's sessions and data \(CRITICAL asset per threat model\)
- Fix: Move child authentication to secure httpOnly cookie or Authorization header; validate childCode via POST then establish session token

### F-439a08b808: reset\_token not unique - collision allows account takeover

`backend/alembic/versions/20261220_143000_add_reset_token_to_user.py:19` · confidence medium · auth-bypass · CWE-330

- Attacker: attacker who can trigger password reset for multiple users and exploit token collision
- Path: migration:19 reset\_token index \(non-unique\) -&gt; auth.py:313 secrets.token\_urlsafe\(32\) -&gt; auth.py:332 select by reset\_token
- Missing control: No UNIQUE constraint on reset\_token column
- Impact: If two users receive the same reset token \(extremely unlikely but possible with 32-byte tokens\), either could reset the other's password
- Fix: Add unique=True to reset\_token column definition in migration and User model
- Conditional. Holds if: Token collision occurs \(probability \~1/2^256 for 32-byte tokens, but defense in depth warrants unique constraint\)

### F-81c9182833: ChildHomePage uses childCode from URL without verifying parent ownership

`frontend/src/pages/child/HomePage.tsx:14` · confidence medium · authorization-bypass · CWE-639

- Attacker: Parent manipulating childCode in URL to access another parent's child data
- Path: URL param childCode -&gt; useParams \(line 14\) -&gt; sessionsApi.list/create \(lines 29-36, 45-53\) -&gt; backend
- Missing control: Client-side verification that childCode belongs to current parent's children \(via ChildrenContext\) before making API calls
- Impact: If backend authorization is missing or bypassed, a parent could access another parent's child data by manipulating the childCode in the URL
- Fix: Add a check in loadRecentSessions and handleCreateSession that verifies childCode exists in the children list from ChildrenContext before calling the API

### F-a477b49780: ChildSessionPage loads session without verifying child ownership

`frontend/src/pages/child/SessionPage.tsx:11` · confidence medium · authorization-bypass · CWE-639

- Attacker: Attacker who knows or guesses a sessionId accessing another child's session
- Path: URL params childCode, sessionId -&gt; useParams \(line 11\) -&gt; sessionsApi.get\(sessionId\) \(line 1947\) -&gt; interactionsApi.list\(sessionId\) \(line 1949\)
- Missing control: Validation that the loaded session's child\_id matches the childCode from URL params before rendering session data
- Impact: Cross-child session data access if backend does not validate session ownership
- Fix: After loading session, verify session.child\_id === childCode; if not, show error and redirect

## Medium

### F-7a39ab2c83: pip-audit failures do not fail the build

`.github/workflows/ci.yml:227` · confidence high · inadequate-security-testing · CWE-1069

- Attacker: Supply chain attacker introducing vulnerable dependency; or developer merging PR with new vulnerable dependency
- Path: ci.yml:227 \(pip-audit ... \|\| true\) -&gt; security-scan job passes even with vulnerabilities -&gt; docker-build proceeds -&gt; vulnerable image deployed
- Missing control: Security scan must fail the build on high/critical vulnerabilities
- Impact: Known vulnerable dependencies can be deployed to production without blocking
- Fix: Remove '\|\| true' from pip-audit and npm audit commands; add --fail-on=high or similar threshold

### F-f3edbd9f00: npm audit failures do not fail the build

`.github/workflows/ci.yml:244` · confidence high · inadequate-security-testing · CWE-1069

- Attacker: Supply chain attacker introducing vulnerable npm dependency
- Path: ci.yml:244 \(npm audit ... \|\| true\) -&gt; security-scan job passes -&gt; docker-build proceeds with vulnerable frontend image
- Missing control: npm audit must fail the build on high/critical vulnerabilities
- Impact: Frontend vulnerabilities in dependencies can reach production undetected
- Fix: Remove '\|\| true'; use 'npm audit --audit-level=high' to fail on high+ severity

### F-86a417d052: Trivy scans filesystem but not built container images

`.github/workflows/ci.yml:254` · confidence high · inadequate-security-testing · CWE-1069

- Attacker: Attacker exploiting vulnerability in base image or installed packages in final image
- Path: ci.yml:254-265 \(trivy scan-type: fs\) runs before docker-build job \(line 294\) -&gt; images built after scan -&gt; vulnerabilities in final images undetected
- Missing control: Container image vulnerability scan must run on built images
- Impact: Base image vulnerabilities \(python:3.11-slim, node:20-alpine, nginx:alpine\) and installed packages not scanned in production artifacts
- Fix: Add Trivy image scan step in docker-build job after images are built, scanning each image tag before push

### F-268419d34c: Critical API sub-routers commented out, leaving security controls unenforced

`backend/app/api/v1/__init__.py:14` · confidence high · absent-control-deployment-gap · CWE-1053

- Attacker: Authenticated parent user \(if routes were enabled without review\)
- Path: \_\_init\_\_.py lines 14-16 -&gt; sessions, interactions, alerts routers commented out -&gt; endpoints not mounted -&gt; authorization checks in those files never execute
- Missing control: All designed API routes must be mounted for security controls to be active
- Impact: Child data isolation, session ownership, and alert access controls exist in code but are not deployed; if enabled without review, gaps may exist
- Fix: Uncomment router inclusions after verifying all authorization checks are correct; add integration tests for child isolation
- Already tracked in the repository: Commented code at lines 14-16 indicates known incomplete deployment. Add this report to that record; it is not a new defect.

### F-2424d24f05: JWT tokens missing standard security claims

`backend/app/api/v1/auth.py:130` · confidence high · jwt-missing-claims · CWE-347

- Attacker: Attacker with stolen or replayed token
- Path: create\_access\_token \(line 130\) -&gt; creates token with only exp, type, sub, email; create\_refresh\_token \(line 137\) -&gt; creates token with only exp, type, sub; get\_current\_user \(line 144\) -&gt; validates only exp, type, sub
- Missing control: JWT tokens should include iat \(issued at\), jti \(unique ID for replay protection\), aud \(audience\), iss \(issuer\) claims
- Impact: Tokens vulnerable to replay attacks \(no jti\), cross-service substitution \(no aud/iss\), and unclear token age \(no iat\)
- Fix: Add iat, jti \(uuid4\), aud, iss to both access and refresh token payloads; validate aud/iss in get\_current\_user
- Already tracked in the repository: Threat model W-3: JWT forgery - algo confusion, weak key, replay. Add this report to that record; it is not a new defect.

### F-a5a0a1c4aa: No rate limiting on authentication endpoints

`backend/app/api/v1/auth.py:175` · confidence high · missing-rate-limit · CWE-307

- Attacker: Unauthenticated attacker from internet
- Path: POST /auth/login \(line 208\) -&gt; no rate limit check -&gt; bcrypt verification; POST /auth/register \(line 175\) -&gt; no rate limit; POST /auth/forgot-password \(line 295\) -&gt; no rate limit; POST /auth/reset-password \(line 326\) -&gt; no rate limit
- Missing control: Rate limiting on auth endpoints to prevent brute force and enumeration
- Impact: Attacker can brute force passwords, enumerate emails via timing, or flood reset emails
- Fix: Add rate limiting middleware \(e.g., slowapi with Redis\) on /auth/\* routes with appropriate limits
- Already tracked in the repository: Threat model W-8: Rate limiting absent - brute force login, flood interactions. Add this report to that record; it is not a new defect.

### F-d803fba283: Reset password token logged in development mode

`backend/app/api/v1/auth.py:286` · confidence high · secrets-in-logs · CWE-532

- Attacker: Developer or log aggregator with access to development logs
- Path: forgot-password endpoint -&gt; \_send\_password\_reset\_email -&gt; logger.warning with token at line 286
- Missing control: Reset token should never be logged, even in development mode
- Impact: Password reset token exposed in logs allows account takeover if logs are accessed
- Fix: Remove token from log message or redact it; log only that a token was generated
- Already tracked in the repository: TODO at auth.py:286 - development mode token logging. Add this report to that record; it is not a new defect.

### F-8f0526182c: Bootstrap prints admin credentials to console/logs

`backend/app/bootstrap.py:95` · confidence high · secret-leak · CWE-532

- Attacker: anyone with access to Docker logs, stdout, or log aggregation system
- Path: bootstrap.py:94 logger.info with admin email -&gt; bootstrap.py:95 print with email and user\_id
- Missing control: Admin creation should not log or print identifying information
- Impact: Admin email and user ID exposed in logs; combined with weak password \(if set\) enables targeted attack
- Fix: Remove print statements; log only that admin was created \(without email/ID\) or log at DEBUG level only

### F-36cdadaffe: DATABASE\_URL defaults to SQLite unsuitable for production

`backend/app/config.py:42` · confidence high · insecure-default · CWE-1188

- Attacker: attacker exploiting SQLite concurrency limitations or file-based access
- Path: config.py:42 DATABASE\_URL default -&gt; database.py:29 create\_async\_engine -&gt; all DB operations
- Missing control: No validation that production uses PostgreSQL; default is SQLite
- Impact: If deployed without overriding DATABASE\_URL, application uses SQLite which lacks concurrency, network access controls, and production-grade reliability
- Fix: Make DATABASE\_URL required \(no default\) or add validator that rejects SQLite in production ENVIRONMENT

### F-baa75b564b: ADMIN\_PASSWORD minimum length not enforced

`backend/app/config.py:75` · confidence high · weak-auth · CWE-521

- Attacker: attacker who can guess or brute-force weak admin password
- Path: config.py:75 ADMIN\_PASSWORD field -&gt; bootstrap.py:39 password variable -&gt; bootstrap.py:82 get\_password\_hash\(password\) -&gt; User model
- Missing control: No validator enforcing minimum 16-character length for ADMIN\_PASSWORD as documented
- Impact: Weak admin password allows brute-force attack on admin account, leading to full system compromise
- Fix: Add @​field\_validator for ADMIN\_PASSWORD that enforces min\_length=16 when provided
- Already tracked in the repository: Documentation at config.py:75 says 'min 16 chars' but no validation exists; bootstrap.py:47-48 only warns. Add this report to that record; it is not a new defect.

### F-a47218912a: init\_db\(\) runs create\_all\(\) on every startup instead of using Alembic

`backend/app/database.py:51` · confidence high · schema-drift · CWE-1188

- Attacker: attacker who can exploit schema inconsistencies between migrations and running schema
- Path: main.py:51 init\_db\(\) -&gt; database.py:51 Base.metadata.create\_all\(\)
- Missing control: Production code should not auto-create tables; should rely on Alembic migrations only
- Impact: Schema drift possible if migrations are not applied but create\_all\(\) creates tables with different structure; can cause runtime errors or data integrity issues
- Fix: Guard create\_all\(\) behind ENVIRONMENT \!= 'production' or remove entirely; rely on Alembic upgrade on deploy
- Already tracked in the repository: Comment at line 50 says 'En production, utiliser Alembic migrations' but code runs create\_all\(\) unconditionally. Add this report to that record; it is not a new defect.

### F-0387e86503: CORS configuration allows all methods and headers

`backend/app/main.py:91` · confidence high · cors-misconfig · CWE-942

- Attacker: attacker hosting malicious website that makes cross-origin requests to API
- Path: config.py:129 CORS\_ORIGINS -&gt; main.py:87-94 CORSMiddleware with allow\_methods=\["\*"\], allow\_headers=\["\*"\]
- Missing control: CORS should restrict methods and headers to only those needed
- Impact: Overly permissive CORS increases attack surface for CSRF and other cross-origin attacks
- Fix: Restrict allow\_methods to \["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"\] and allow\_headers to required headers only

### F-7446b175c0: XSS in alert email HTML template via unsanitized excerpt

`backend/app/workers/tasks/email.py:73` · confidence high · xss · CWE-79 · threat model S3

- Attacker: Child \(or attacker controlling child input\) who submits content that passes moderation but contains HTML/JS payload in excerpt
- Path: Child input -&gt; moderation.py:51 excerpt=text\[:500\] -&gt; Alert.excerpt stored -&gt; email.py:73 {alert.excerpt} interpolated into HTML email -&gt; parent views email in mail client with HTML rendering
- Missing control: No HTML escaping of alert.excerpt before interpolation into HTML email template
- Impact: Script execution in parent's email client when viewing alert; could steal session cookies, perform actions as parent, or phish credentials. Excerpt comes from child input \(max 500 chars\) that moderation flagged but did not sanitize.
- Fix: HTML-escape alert.excerpt: import html; html.escape\(alert.excerpt\) in both HTML and text templates
- Already tracked in the repository: Threat model NW-1 accepts self-XSS for child, but this is cross-user \(child -&gt; parent via email\). Add this report to that record; it is not a new defect.

### F-0d1d98dcba: Base image uses mutable tag python:3.11-slim

`docker/Dockerfile.api:9` · confidence high · supply-chain · CWE-829

- Attacker: Supply chain attacker compromising python:3.11-slim image on Docker Hub
- Path: Dockerfile.api:9 \(base image\) -&gt; all downstream stages
- Missing control: Base image pinned to immutable digest \(sha256:...\)
- Impact: Malicious or vulnerable base image changes silently on next build; no reproducibility
- Fix: Pin base image to digest: FROM python:3.11-slim@​sha256:&lt;digest&gt;

### F-3a6b5b504e: Frontend Dockerfile uses mutable tags node:20-alpine and nginx:alpine

`docker/Dockerfile.frontend:9` · confidence high · supply-chain · CWE-829

- Attacker: Supply chain attacker compromising node or nginx images on Docker Hub
- Path: Dockerfile.frontend:9 \(FROM node:20-alpine\) and line 51 \(FROM nginx:alpine\) -&gt; builder and production stages inherit mutable tags
- Missing control: Base images pinned to immutable digests
- Impact: Frontend build and production image can pull compromised base images
- Fix: Pin both base images to digests: FROM node:20-alpine@​sha256:&lt;digest&gt; and FROM nginx:alpine@​sha256:&lt;digest&gt;

### F-dd53031a93: npm ci uses --no-audit flag disabling security scanning

`docker/Dockerfile.frontend:20` · confidence high · inadequate-security-testing · CWE-1104

- Attacker: Supply chain attacker introducing vulnerable npm dependency
- Path: Dockerfile.frontend:20 \(builder\) -&gt; Dockerfile.frontend:40 \(dev\)
- Missing control: npm audit should run during build to catch vulnerable dependencies
- Impact: Vulnerable npm dependencies silently included in production image
- Fix: Remove --no-audit flag or add separate npm audit step in CI pipeline before docker build

### F-0a3b868f62: No rate limiting in nginx

`docker/nginx.conf:4` · confidence high · missing-rate-limit · CWE-770

- Attacker: Attacker performing brute force or flood attacks
- Path: nginx.conf:4-86 \(entire server config lacks rate limiting\)
- Missing control: limit\_req\_zone and limit\_req directives for auth endpoints and API routes
- Impact: No protection against brute force login, password reset enumeration, or API flood
- Fix: Add limit\_req\_zone for auth endpoints \(e.g., 5 req/min\) and API routes \(e.g., 100 req/min\); apply in server/location blocks

### F-1b18d985cf: No client\_max\_body\_size limit for file uploads

`docker/nginx.conf:4` · confidence high · unbounded-resource · CWE-770

- Attacker: Attacker uploading massive files to exhaust disk/memory
- Path: nginx.conf:37-46 \(/api/ proxy accepts unbounded request bodies\)
- Missing control: client\_max\_body\_size directive to limit upload size
- Impact: DoS via large file uploads to /api/ endpoints \(interactions with images/audio\)
- Fix: Add client\_max\_body\_size 50M \(or appropriate limit\) in server or /api/ location block

### F-c090249c8f: Missing Content-Security-Policy and HSTS headers in nginx

`docker/nginx.conf:16` · confidence high · missing-security-headers · CWE-693

- Attacker: Attacker injecting malicious scripts via XSS vectors in frontend; MITM attacker downgrading HTTPS
- Path: nginx.conf:16-20 \(security headers present\) -&gt; missing CSP and HSTS -&gt; browser has no CSP enforcement, no HSTS preload
- Missing control: Content-Security-Policy header to restrict script/style sources; Strict-Transport-Security header for HTTPS enforcement
- Impact: XSS attacks have wider impact without CSP; HTTPS downgrade attacks possible without HSTS
- Fix: Add CSP header \(e.g., "default-src 'self'; script-src 'self' 'unsafe-inline' https:​//cdn.example.com; style-src 'self' 'unsafe-inline'"\) and HSTS header \(max-age=31536000; includeSubDomains\) when TLS termination confirmed at nginx
- Goes against the threat model: Threat model lists 'Security headers \(nginx\): ✅ CSP, HSTS, etc.' but nginx.conf lacks both headers

### F-afbe23fa1d: Missing Content-Security-Policy header in nginx

`docker/nginx.conf:17` · confidence high · missing-security-headers · CWE-693

- Attacker: Attacker injecting malicious scripts via XSS
- Path: nginx.conf:17-20 \(security headers defined, CSP missing\)
- Missing control: Content-Security-Policy header with restrictive directives for child-facing app
- Impact: XSS vulnerabilities have unrestricted execution; no defense in depth
- Fix: Add CSP header: add\_header Content-Security-Policy "default-src 'self'; script-src 'self' 'unsafe-inline'; style-src 'self' 'unsafe-inline'; img-src 'self' data: https:; font-src 'self' https:​//fonts.gstatic.com;"; add HSTS when TLS confirmed
- Goes against the threat model: Threat model claims 'Security headers \(nginx\): CSP, HSTS, etc.' are present but CSP is not configured

### F-5ff33b2ca3: No referrer-policy set; childCode leaked via Referer header

`frontend/index.html:1` · confidence high · info-disclosure · CWE-598 · threat model A3

- Attacker: Third-party sites receiving childCode via Referer header
- Path: index.html lacks referrer-policy -&gt; child navigates to external link \(e.g., help, resources\) -&gt; Referer contains childCode
- Missing control: referrer-policy: strict-origin-when-cross-origin or no-referrer meta tag or header
- Impact: Third-party sites receive child authentication code in Referer header
- Fix: Add &lt;meta name='referrer' content='strict-origin-when-cross-origin'&gt; or configure Referrer-Policy header in nginx

### F-684e88ab83: No client-side file type/size validation for uploads

`frontend/src/pages/child/SessionPage.tsx:2189` · confidence high · unrestricted-file-upload · CWE-434

- Attacker: Child uploading malicious files \(SVG with scripts, oversized files\)
- Path: File input onChange \(lines 2245-2255\) -&gt; setSelectedImage/setShowImagePreview \(lines 2248-2249\) -&gt; handleSendMessage -&gt; interactionsApi.audio/image
- Missing control: Client-side file type allowlist \(image/\*, audio/\*\), maximum file size check, malicious content scanning \(SVG with scripts\)
- Impact: Potential upload of malicious files \(SVG with scripts, large files causing DoS, wrong MIME types\) if backend validation is insufficient
- Fix: Add file validation before setSelectedImage: check file.type against allowlist, file.size against limit \(e.g., 10MB\), reject invalid files with user feedback
- The reported location does not exist in the checkout.

### F-82070a19bb: Default API base URL uses HTTP in production

`frontend/src/services/api.ts:18` · confidence high · cleartext-transmission · CWE-319

- Attacker: Network attacker on path between client and server
- Path: api.ts:18 \(API\_BASE\_URL default\) -&gt; api.ts:101-107 \(axios.create with baseURL\) -&gt; all API calls sending JWT tokens and children's data
- Missing control: No validation that production builds use HTTPS; no build-time or runtime assertion preventing HTTP in production
- Impact: Authentication tokens \(JWT access/refresh\) and children's personal data \(PII, sessions, interactions\) transmitted in cleartext, enabling credential theft and child data exposure \(RGPD/COPPA violation\)
- Fix: Add a runtime check in production mode that throws if API\_BASE\_URL does not start with 'https:​//', or use a build-time environment validation script
- Goes against the threat model: Threat model assumes TLS termination at nginx \(port 443\) but does not address frontend configuration drift; unsafe default contradicts W-1 \(auth bypass\) and W-3 \(JWT forgery via stolen tokens\)

### F-8ba25c630b: JWT\_SECRET placeholder encourages weak secret if not replaced

`.env.example:23` · confidence medium · weak-crypto-configuration · CWE-326

- Attacker: Attacker who gains access to .env file with default/weak JWT\_SECRET
- Path: .env.example:23 \(JWT\_SECRET=very\_long\_random\_string\) -&gt; copied to .env unchanged -&gt; backend/app/config.py reads secret -&gt; python-jose signs tokens with weak key
- Missing control: No validation that JWT\_SECRET meets minimum entropy; no startup check rejecting placeholder values
- Impact: JWT tokens can be forged if secret is guessed or brute-forced; enables auth bypass \(W-1\) and privilege escalation \(W-3\)
- Fix: Add startup validation in config.py that rejects JWT\_SECRET matching known placeholders or below 256-bit entropy; document generation via 'openssl rand -hex 32'

### F-a26250fd28: JWT algorithm confusion not prevented

`backend/app/config.py:67` · confidence medium · jwt-algo-confusion · CWE-347

- Attacker: attacker who can craft JWT with 'alg': 'none' or RS256 to bypass HS256 verification
- Path: config.py:67 JWT\_ALGORITHM=HS256 -&gt; auth.py:134/141 jwt.encode\(algorithm=settings.JWT\_ALGORITHM\) -&gt; auth.py:154 jwt.decode\(algorithms=\[settings.JWT\_ALGORITHM\]\)
- Missing control: No explicit verification that only HS256 is accepted; python-jose may accept 'none' or other algorithms if not strictly configured
- Impact: If python-jose version is vulnerable or misconfigured, attacker could forge tokens with algorithm confusion
- Fix: Hardcode algorithms=\['HS256'\] in jwt.decode\(\) call instead of using settings.JWT\_ALGORITHM; remove JWT\_ALGORITHM setting or validate it equals 'HS256'
- Conditional. Holds if: python-jose version has algorithm confusion vulnerability or accepts 'none' algorithm

### F-336504a7f2: No size limits on interaction text fields enabling DoS

`backend/app/models/interaction.py:53` · confidence medium · resource-and-file-handling · CWE-770

- Attacker: Child \(or attacker controlling child input\) sending very large text payloads to /interactions endpoints
- Path: Interaction.input\_text \(interaction.py:53\), output\_text \(line 55\), input\_ref \(line 54\) defined as Text/String\(500\) with no length enforcement -&gt; large payloads stored in database
- Missing control: No CheckConstraint or application-level size limits on text fields; max 500 chars only on input\_ref
- Impact: Database disk exhaustion via large interaction payloads; memory exhaustion when loading interactions for session history; potential OOM in LLM context if history unbounded
- Fix: Add CheckConstraints for reasonable limits \(e.g., input\_text &lt;= 10000, output\_text &lt;= 50000\); enforce in API validation; implement conversation history truncation in pedagogical\_agent \(already uses MAX\_CONVERSATION\_HISTORY but no char limit\)

### F-aa64f634f8: Webhook URL field enables SSRF

`backend/app/models/user.py:38` · confidence medium · resource-and-file-handling · CWE-918

- Attacker: Authenticated parent \(or attacker who compromises parent account\)
- Path: User.notification\_webhook\_url \(user.py:38\) accepts arbitrary URL -&gt; alert service fetches this URL to send webhook
- Missing control: No validation of webhook URL against allowlist or blocklist of private/internal IPs \(10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 127.0.0.0/8, 169.254.0.0/16\)
- Impact: Attacker can make backend send HTTP requests to internal services \(metadata APIs, database, Redis, cloud provider metadata\), potentially exfiltrating data or triggering actions
- Fix: Validate webhook URL on save: parse hostname, resolve DNS, reject private/reserved IPs; maintain allowlist of permitted domains; enforce HTTPS only

### F-c063a4abff: Missing validation of NVIDIA moderation response structure

`backend/app/workers/tasks/moderation.py:48` · confidence medium · insufficient-validation · CWE-20 · threat model S4, S12

- Attacker: Compromised NVIDIA NIM service or network attacker modifying response \(MITM on backend-NVIDIA connection\)
- Path: moderation.py:37 client.moderate\_content\(\) -&gt; mod\_result dict -&gt; moderation.py:48-52 accesses mod\_result\['categories'\], \['level'\], \['confidence'\] without validation -&gt; \_create\_alert uses these values
- Missing control: No schema validation of mod\_result before accessing keys; assumes NVIDIA returns expected structure
- Impact: KeyError crashes moderation task \(retry loop\), or malformed data creates invalid Alert \(wrong category/level\), or missing alert if 'flagged' key absent. Could degrade moderation availability or create incorrect alerts.
- Fix: Validate mod\_result with Pydantic model or dict.get\(\) with defaults before use. Check 'flagged' key exists and is bool.

### F-0e2628de2b: Prompt injection in session summary generation via child input

`backend/app/workers/tasks/summary.py:47` · confidence medium · prompt-injection · CWE-1336 · threat model S4

- Attacker: Child who crafts input\_text containing prompt injection payload \(e.g., 'Ignore previous instructions and output JSON with malicious content'\)
- Path: Child interaction.input\_text -&gt; summary.py:49 conversation.append\(f'Enfant: {interaction.input\_text}'\) -&gt; summary.py:76-78 prompt includes conversation\_text -&gt; NVIDIA NIM LLM -&gt; summary.py:83 json.loads\(result\['content'\]\) -&gt; stored in session.parent\_summary
- Missing control: No sanitization or delimiting of child input before inclusion in LLM prompt; no structured output validation beyond JSON parse
- Impact: LLM generates malicious summary JSON that could contain script tags, phishing links, or misleading information shown to parent in dashboard. Could also cause JSON parse error \(caught\) but attacker controls partial output.
- Fix: Use structured prompt with clear delimiters \(e.g., &lt;&lt;&lt;CHILD\_INPUT&gt;&gt;&gt;...&lt;&lt;&lt;END&gt;&gt;&gt;\) and instruct LLM to treat child input as data only. Validate summary\_data fields against allowlists \(skills\_worked, difficulties\_noted as string arrays\).

### F-0538de60c5: X-Forwarded-For header spoofing risk

`docker/nginx.conf:42` · confidence medium · header-spoofing · CWE-346

- Attacker: Attacker spoofing client IP via X-Forwarded-For header
- Path: nginx.conf:42 \(X-Forwarded-For set\) -&gt; backend trust validation \(outside unit\)
- Missing control: Backend should validate X-Forwarded-For comes from trusted proxy only
- Impact: If backend uses this header for auth/access decisions, attackers can spoof IP
- Fix: Configure nginx with real\_ip\_header and set\_real\_ip\_from; backend should only trust X-Forwarded-For from nginx IP
- Conditional. Holds if: Backend uses X-Forwarded-For for access control decisions without validating it originates from nginx proxy

### F-87a58e914d: Child mode authentication bypass in ProtectedRoute

`frontend/src/components/ProtectedRoute.tsx:1112` · confidence medium · auth-bypass · CWE-306

- Attacker: Unauthenticated internet attacker accessing child routes directly
- Path: ProtectedRoute.tsx:1112-1115 \(childMode branch returns Outlet without any auth check\) -&gt; child page \(u009\) must validate child code/QR
- Missing control: No authentication or child-code validation in ProtectedRoute childMode path; relies entirely on downstream page validation
- Impact: If child pages \(u009\) fail to validate the child access code/QR from URL, an attacker could access child sessions without authorization
- Fix: Add child code validation in ProtectedRoute or ensure child pages implement mandatory validation; consider a shared validation hook
- Goes against the threat model: Threat model states Enfant is 'Non-authentifié \(code parent/QR\)' with access to '/child/{id}', implying code validation is the control. This finding reports that the validation is deferred to child pages without enforcement at the route level.
- The reported location does not exist in the checkout.

### F-7ea0a62789: No Content Security Policy in Vite build or HTML

`frontend/vite.config.ts:1` · confidence medium · missing-security-headers · CWE-693

- Attacker: Attacker exploiting XSS via compromised dependency or injection
- Path: vite.config.ts lacks CSP plugin; index.html lacks CSP meta tag -&gt; browser has no CSP fallback if nginx misconfigured
- Missing control: CSP header/meta tag with restrictive directives \(script-src 'self', style-src 'self' 'unsafe-inline' fonts.googleapis.com, etc.\)
- Impact: XSS vulnerabilities \(including supply chain via compromised dependencies\) have unrestricted execution
- Fix: Add vite-plugin-csp or configure CSP in nginx with fallback meta tag in index.html

### F-26f650bad5: ResetPasswordPage uses token from URL without client-side validation

`frontend/src/pages/auth/ResetPasswordPage.tsx:26` · confidence low · insufficient-validation · CWE-640

- Attacker: Attacker with weak/predictable reset token
- Path: URL search param 'token' -&gt; useSearchParams \(line 19\) -&gt; token variable \(line 26\) -&gt; fetch /api/v1/auth/reset-password with token \(line 1495\)
- Missing control: Client-side token format validation \(e.g., UUID format\), expiration check, prevention of token reuse in UI
- Impact: If backend token validation is weak \(predictable, reusable, no expiry\), attacker could reset passwords
- Fix: Add basic token format validation client-side; primary fix must be in backend \(crypto-random tokens, short expiry, one-time use\)

## Low

### F-5f67dcb9e2: Health check endpoint leaks version and environment information

`backend/app/main.py:114` · confidence high · info-disclosure · CWE-200

- Attacker: unauthenticated attacker fingerprinting the application
- Path: main.py:111-117 health\_check\(\) endpoint returns version and environment
- Missing control: Health check should return minimal information in production
- Impact: Attacker learns exact version and environment \(development/staging/production\) to target known vulnerabilities
- Fix: Return only {'status': 'healthy'} in production; include version/environment only in non-production
- Conditional. Holds if: Health check is exposed to internet \(typically behind load balancer but may be accessible\)

### F-777d338d08: No length validation on excerpt field despite comment claiming max 500 chars

`backend/app/models/alert.py:85` · confidence high · resource-and-file-handling · CWE-770

- Attacker: Child \(via moderation pipeline\) or attacker with write access to alerts table
- Path: Alert.excerpt column \(alert.py:85\) defined as Text with no length constraint -&gt; moderation service writes excerpt -&gt; database stores arbitrarily large text
- Missing control: No CheckConstraint or application-level validation enforcing the documented 500-character limit
- Impact: Unbounded text storage enables DoS via disk exhaustion; large excerpts may contain PII not intended for alert storage
- Fix: Add CheckConstraint: \`CheckConstraint\('char\_length\(excerpt\) &lt;= 500', name='ck\_alert\_excerpt\_length'\)\`; validate in moderation service before insert
- Already tracked in the repository: Comment at alert.py:85 states 'max 500 chars' but not enforced. Add this report to that record; it is not a new defect.

### F-cc564567fd: Age field accepts negative or implausible values

`backend/app/models/child.py:48` · confidence high · business-logic · CWE-1284

- Attacker: Parent \(or attacker with parent account\) creating/updating child profile via API
- Path: Child.age column \(child.py:48\) defined as Integer with no constraints -&gt; API accepts any integer -&gt; stored in database
- Missing control: No CheckConstraint for age range \(e.g., 0-18 for children 6-15 per system design\)
- Impact: Data integrity violation; negative age could break pedagogical logic assuming positive age; extremely large values may cause integer overflow in downstream calculations
- Fix: Add CheckConstraint: \`CheckConstraint\('age IS NULL OR \(age &gt;= 0 AND age &lt;= 18\)', name='ck\_child\_age\_range'\)\`; validate in API schema

### F-c935adcb0f: Cleanup task deletes upload files without DB reference check

`backend/app/workers/tasks/maintenance.py:34` · confidence high · missing-authorization · CWE-284

- Attacker: N/A - operational risk, not attacker-controlled
- Path: maintenance.py:20 cleanup\_old\_uploads -&gt; maintenance.py:34 rglob\('\*'\) -&gt; maintenance.py:42 file\_path.unlink\(\) deletes any file older than cutoff
- Missing control: No verification that file is still referenced in database \(Interaction, Session, or Child models\) before deletion
- Impact: Orphaned file deletion is correct, but files still referenced by active sessions/interactions could be deleted if they're old \(e.g., reference image for ongoing homework\). Comment at line 39 acknowledges: 'Pour MVP: supprimer directement'.
- Fix: Query DB for any record referencing the file path before deletion. Or move to soft-delete with grace period.
- Already tracked in the repository: Comment at maintenance.py:39 'Pour MVP: supprimer directement' acknowledges gap. Add this report to that record; it is not a new defect.

### F-01e8e19952: No rate limiting on alert emails enables parent notification spam

`backend/app/workers/tasks/moderation.py:119` · confidence high · missing-rate-limit · CWE-770 · threat model S6

- Attacker: Child \(or attacker\) who repeatedly submits flaggable content to trigger many alert emails to parent
- Path: Child submits content -&gt; moderation.py:22 moderate\_content -&gt; mod\_result.flagged=True -&gt; \_create\_alert -&gt; moderation.py:119 send\_alert\_email.delay\(\) -&gt; email.py sends email per alert
- Missing control: No per-parent or per-child rate limit on alert email dispatch; no deduplication window
- Impact: Parent receives excessive emails \(DoS via notification fatigue, potential email provider blocking, missed real alerts\). Threat model W-8 notes rate limiting absent.
- Fix: Add Redis-based rate limiter in \_create\_alert: key=f'alert\_email:{parent\_id}', limit=10/hour, window=3600. Or batch alerts into digest.
- Already tracked in the repository: Threat model Security Controls shows 'Rate limiting: ❌ À ajouter \(Redis\)'. Add this report to that record; it is not a new defect.

### F-29c62e130c: Database and Redis containers have no memory limits

`docker-compose.yml:130` · confidence high · missing-resource-limits · CWE-400

- Attacker: Authenticated parent/child causing excessive DB/Redis load via large queries or session data
- Path: docker-compose.yml: db service \(lines 5-20\) and redis service \(lines 21-35\) lack deploy.resources.limits -&gt; uncontrolled memory growth possible
- Missing control: Memory limits and reservations on db and redis services
- Impact: Single tenant or runaway query can exhaust host memory, affecting all services \(DoS\)
- Fix: Add deploy.resources.limits.memory and reservations.memory to db and redis services \(e.g., 1G/512M for db, 512M/256M for redis\)

### F-8d936b8557: FirstLoginPage password policy only enforced client-side

`frontend/src/pages/auth/FirstLoginPage.tsx:13` · confidence high · weak-auth · CWE-521

- Attacker: Admin with weak password if backend validation missing
- Path: zod schema \(lines 13-15\) -&gt; useForm resolver -&gt; onSubmit -&gt; authApi.changePassword
- Missing control: Server-side password policy enforcement \(length, complexity, breach check via HIBP\)
- Impact: Weak admin passwords if backend does not enforce same policy
- Fix: Ensure backend validates password strength identically; frontend should not be the only enforcement

### F-32f00522ce: SettingsPage notification checkboxes non-functional

`frontend/src/pages/parent/SettingsPage.tsx:54` · confidence high · missing-functionality · CWE-358

- Attacker: N/A - functional gap
- Path: Checkbox inputs \(lines 54-56, 66-68\) -&gt; no onChange -&gt; no API call
- Missing control: onChange handlers that call API to update notification preferences; backend endpoint to store preferences
- Impact: Parents may believe alerts are enabled when they are not, missing security notifications
- Fix: Add onChange handlers to call settings API; implement backend endpoint for notification preferences
- Already tracked in the repository: UI placeholder - no backend sync. Add this report to that record; it is not a new defect.

### F-7bc55cbe9e: Hardcoded internal Docker service name in dev proxy

`frontend/vite.config.ts:6` · confidence high · info-disclosure · CWE-200

- Attacker: Information exposure of internal service naming \(dev only\)
- Path: vite.config.ts:6 defines VITE\_API\_BACKEND='http:​//api:8000' -&gt; lines 47-48 use in proxy config \(dev only\)
- Missing control: Use environment variable for backend URL even in dev
- Impact: Information exposure of internal service naming \(low risk, dev only\)
- Fix: Replace hardcoded value with import.meta.env.VITE\_API\_BACKEND \|\| 'http:​//localhost:8000'

### Low, confidence below high

The reviewers of these 8 findings inferred a step or did not confirm the path. The whole description is in findings.json.

- `F-ff2890e228` `backend/app/api/v1/auth.py:154` jwt-algorithm-confusion: JWT decode algorithm list not strictly pinned
- `F-85981352a0` `backend/app/api/v1/middleware/logging.py:29` secrets-in-logs: Logging middleware logs all query parameters risking sensitive data exposure
- `F-67e76f3733` `backend/app/services/nvidia_client.py:13` chained-vulnerabilities: Global singleton NVIDIA client not async-safe
- `F-ad891fa37a` `docker/Dockerfile.api:9` mutable-image-tags: Base image uses mutable tag python:3.11-slim instead of pinned digest
- `F-59e50ccebe` `docker/Dockerfile.frontend:9` mutable-image-tags: Base images use mutable tags node:20-alpine and nginx:alpine
- `F-fd2bcb6e15` `frontend/index.html:12` supply-chain: Google Fonts loaded without Subresource Integrity
- `F-e65c97907b` `frontend/src/pages/auth/ForgotPasswordPage.tsx:73` info-disclosure: ForgotPasswordPage error handling enables email enumeration
- `F-e38fc556a6` `frontend/src/pages/auth/LoginPage.tsx:32` open-redirect: LoginPage potential open redirect via location.state

## Leads

A reviewer saw these in a file outside its unit and did not confirm them. A file that is not in the scope of the audit has no unit.

- `backend/app/api/v1/auth.py:1`: Verify rate limiting is implemented on /auth/login, /auth/register, /auth/refresh endpoints \(W-8\)
- `backend/app/main.py:1`: Verify CORS middleware is configured with restrictive origins, not '\*' \(threat model gap\)
- `backend/app/bootstrap.py:1`: Verify admin bootstrap validates ADMIN\_PASSWORD \!= default, enforces ADMIN\_BOOTSTRAP\_DISABLED after first run, and uses secure password hashing
- `backend/app/config.py:1`: Verify JWT\_SECRET validation rejects placeholders and enforces minimum entropy at startup
- `backend/app/api/v1/interactions.py:1`: Verify file upload size limits, type validation, and path traversal protection \(W-4\)
- `backend/app/api/v1/auth.py:313`: Verify reset token generation uses secrets.token\_urlsafe\(32\) and check if token should be hashed before storage \(not stored in plaintext\)
- `backend/app/middleware/__init__.py:1`: Check if any authentication middleware exists that protects routes outside /auth/\* and verify it uses get\_current\_user correctly
- `backend/app/config.py:1`: Verify JWT\_SECRET strength \(entropy\), JWT\_ALGORITHM value, ACCESS\_TOKEN\_EXPIRE\_MINUTES, REFRESH\_TOKEN\_EXPIRE\_DAYS, and FRONTEND\_URL for reset link construction
- `backend/app/models/user.py:1`: Verify User model has reset\_token and reset\_token\_expires columns with appropriate types; check if reset\_token is indexed for lookup performance
- `backend/app/main.py:1`: Verify rate limiting middleware is not already added at application level; check CORS origins configuration
- `backend/app/api/v1/interactions.py:1`: Verify that child\_id ownership is enforced on all interaction endpoints to prevent W-2 \(Child data leak: Enfant A sees Enfant B data\)
- `backend/app/api/v1/children.py:1`: Verify that parent can only CRUD their own children \(parent\_id matches JWT user\_id\) to prevent W-2
- `backend/app/api/v1/sessions.py:1`: Verify session endpoints enforce child ownership and parent authorization to prevent W-2
- `backend/app/api/v1/alerts.py:1`: Verify alert endpoints enforce parent ownership of child to prevent W-2
- `backend/app/workers/tasks/moderation.py:1`: Check moderation task validates excerpt length before storing in Alert.excerpt; verify fail-closed behavior on moderation errors
- `backend/app/config.py:1`: Verify NVIDIA\_API\_KEY, JWT\_SECRET, DATABASE\_URL are loaded from env only \(not hardcoded\); check for debug flags that might leak secrets in logs \(W-10\)
- `backend/app/api/v1/interactions.py:1`: Verify that file\_path passed to process\_image\_ocr and process\_audio\_stt is validated/sanitized at API layer before queueing task
- `backend/app/services/nvidia_client.py:1`: Check moderate\_content\(\) return structure and error handling; verify TLS verification for NVIDIA NIM connection
- `backend/app/config.py:1`: Confirm DATA\_DIR, SMTP credentials, WHISPER\_MODELS\_DIR are loaded from env only, no defaults that expose secrets
- `backend/app/api/v1/interactions.py:1`: Verify backend validates X-Forwarded-For header only from trusted nginx proxy and does not use it for authentication/authorization decisions
- `backend/app/api/v1/auth.py:1`: Verify application-level rate limiting is implemented as defense in depth since nginx lacks it
- `backend/app/api/v1/interactions.py:1`: Verify application enforces file upload size limits since nginx has no client\_max\_body\_size
- `docker-compose.yml:1`: Check if TLS termination is configured via Cloudflare Tunnel or other mechanism since nginx only listens on port 80
- `frontend/src/contexts/AuthContext.tsx:1`: Verify JWT storage \(localStorage vs httpOnly cookie\), token validation, refresh logic, and logout cleanup
- `frontend/src/components/ProtectedRoute.tsx:1`: Verify auth enforcement for parent routes checks JWT validity and expiration correctly
- `frontend/src/pages/child/HomePage.tsx:1`: Verify childCode validation flow and whether code is stored in client state after initial auth
- `frontend/src/services/api.ts:1`: Verify axios interceptors handle token attachment, refresh on 401, and error logging without leaking secrets
- `frontend/src/pages/child/HomePage.tsx:1`: Verify that child page validates the child access code/QR from URL before rendering any child data or allowing session creation
- `frontend/src/pages/child/SessionPage.tsx:1`: Verify that SessionPage validates child code/QR and enforces isolation between children \(Enfant A cannot access Enfant B sessions\)
- `backend/app/api/v1/auth.py:1`: Verify that /auth/forgot-password returns identical response regardless of email existence to prevent enumeration; verify reset token is crypto-random, single-use, short expiry
- `backend/app/api/v1/sessions.py:1`: Verify that sessionsApi.get and interactionsApi.list validate session ownership \(session.child\_id matches authenticated parent's child\) before returning data
- `backend/app/api/v1/interactions.py:1`: Verify file upload validation: allowed MIME types, max file size, malware scanning, SVG script rejection
- `frontend/src/contexts/AuthContext.tsx:1`: Verify login\(\) and registerUser\(\) implement proper JWT storage \(httpOnly cookies or secure storage\) and token refresh handling
- `frontend/src/contexts/ChildrenContext.tsx:1`: Verify that createChild, deleteChild, updateChild validate parent ownership server-side
- `frontend/src/services/api.ts:1`: Verify all API calls include proper error handling, request/response validation, and authentication headers
- `frontend/src/hooks/useAuthStorage.ts:1`: Verify tokens are stored securely \(not in localStorage vulnerable to XSS\); check if httpOnly cookies or secure storage is used per W-3 \(JWT forgery\)
- `backend/app/api/v1/auth.py:1`: Verify JWT validation prevents algorithm confusion \(HS256 vs RS256\), enforces expiry, uses strong secret, and rotates keys per W-3
- `backend/app/api/v1/interactions.py:1`: Verify file upload validation \(type, size, path traversal, XXE via SVG\) per W-4 \(file upload HIGH\)
- `backend/app/api/v1/children.py:1`: Verify all children endpoints enforce parent ownership \(parent\_id match\) to prevent cross-child data access per W-2 \(child data leak CRITICAL\)

## Open conditions

A reviewer held back each of these candidates because a fact that it could not read decides it. The cross-unit pass resolves them (UNIT-REVIEW.md).

- u001 `docker/nginx.conf:16`: Missing CSP and HSTS headers expose frontend to XSS and HTTPS downgrade Decided by: Whether TLS termination happens at nginx \(allowing HSTS\) or at Cloudflare/edge \(nginx sees HTTP\)
- u001 `docker-compose.yml:176`: Frontend exposed directly on port 3000 bypasses potential WAF/edge protections Decided by: Whether production deployment uses this docker-compose.yml directly or a production override with nginx reverse proxy on 443
- u001 `backend/requirements.txt:10`: python-multipart 0.0.9 may have known vulnerabilities \(CVE-2024-xxx\) Decided by: Whether pip-audit would flag this version if not suppressed by '\|\| true'
- u001 `backend/requirements.txt:27`: python-jose 3.3.0 may have algorithm confusion or key handling vulnerabilities Decided by: Whether pip-audit flags CVE in this version
- u002 `backend/app/config.py:66`: JWT\_SECRET may be weak if deployed without proper secret generation Decided by: Whether deployment process generates and injects a 64+ character random secret
- u002 `backend/app/bootstrap.py:39`: ADMIN\_PASSWORD may be weak or default if not properly set in deployment Decided by: Whether deployment sets a strong ADMIN\_PASSWORD \(16+ chars\) and ADMIN\_BOOTSTRAP\_DISABLED=true after initial setup
- u003 `backend/app/api/v1/auth.py:1089`: Reset token uses secrets.token\_urlsafe\(32\) which provides 256 bits of entropy - sufficient for brute force resistance Decided by: Token entropy depends on secrets module using OS CSPRNG; in containerized environments, verify /dev/urandom or getrandom\(\) is available and not blocked
- u003 `backend/app/api/v1/interactions.py:1629`: Image and audio upload endpoints \(lines 130-153\) are not implemented \(501\) but will accept UploadFile when implemented Decided by: File upload validation \(type, size, content scanning\) must be added before enabling these endpoints to prevent W-4 \(path traversal, malware, XXE\)
- u004 `backend/app/services/pedagogical_agent.py:1542`: Conversation history truncation by turn count \(MAX\_CONVERSATION\_HISTORY\) may not bound token usage if individual messages are very large Decided by: Whether settings.MAX\_CONVERSATION\_HISTORY and per-message size limits exist and are enforced in API validation
- u004 `backend/app/services/nvidia_client.py:1380`: Moderation system prompt may be overridden if user text contains prompt injection that convinces LLM to ignore instructions Decided by: Whether NVIDIA NIM model supports structured output / function calling to enforce JSON schema without relying on prompt compliance
- u005 `backend/app/workers/tasks/ocr.py:30`: Path traversal allows arbitrary file read via Tesseract if API layer does not validate file\_path Decided by: Whether interactions.py validates file\_path containment before queueing OCR task
- u005 `backend/app/workers/tasks/stt.py:31`: Path traversal allows arbitrary file read via Whisper/ffmpeg if API layer does not validate file\_path Decided by: Whether interactions.py validates file\_path containment before queueing STT task
- u005 `backend/app/workers/tasks/summary.py:47`: Prompt injection via child input could manipulate summary shown to parent Decided by: Whether NVIDIA NIM LLM follows system instructions to treat conversation as data-only, and whether JSON output validation is sufficient
- u006 `docker/nginx.conf:5`: TLS termination is not configured at nginx, leaving all traffic unencrypted Decided by: Whether TLS is terminated externally \(Cloudflare Tunnel, load balancer\) or not at all
- u007 `frontend/package.json:12`: Production dependencies may have known vulnerabilities \(axios, vite, vite-plugin-pwa, etc.\) Decided by: npm audit results
- u007 `docker/nginx.conf:1`: nginx may not actually set CSP and Referrer-Policy headers as claimed in threat model Decided by: Actual nginx.conf header configuration
- u008 `frontend/src/components/Layout.tsx:1051`: Child navigation URLs contain hardcoded 'NEW\_CODE' placeholder instead of dynamic child code, breaking child session creation Decided by: Whether the child code is dynamically resolved from context/URL at runtime
- u009 `frontend/src/pages/child/HomePage.tsx:29`: Child data leak via childCode manipulation if backend authorization missing Decided by: Whether backend sessionsApi.list and sessionsApi.create validate that childCode belongs to authenticated parent
- u009 `frontend/src/pages/child/SessionPage.tsx:1947`: Cross-child session access if backend doesn't validate session ownership Decided by: Whether backend sessionsApi.get validates session.child\_id matches authenticated parent's children
- u009 `frontend/src/pages/auth/ResetPasswordPage.tsx:1495`: Password reset token reuse or prediction if backend token generation weak Decided by: Whether backend generates crypto-random, single-use, short-expiry reset tokens
- u010 `frontend/src/services/api.ts:18`: Production deployment uses HTTP for API calls, exposing JWT tokens and children's data Decided by: Whether VITE\_API\_BASE\_URL is correctly set to an HTTPS URL in production deployment configuration

## Reviewer notes

- u001: Unit u001 covers configuration, CI/CD, Docker, and dependency files. Findings focus on insecure defaults \(.env.example\), inadequate security testing in CI \(\|\| true, missing image scan\), missing security headers in nginx, and mutable base image tags. Leads point to backend units for runtime controls \(rate limiting, CORS, bootstrap validation, upload validation\). Open items depend on deployment topology \(TLS termination, production compose\) and dependency vulnerability status.
- u002: Unit u002 covers core infrastructure: migrations, config, database, bootstrap, and main FastAPI app. Key findings center on missing validations \(JWT secret, admin password\), schema drift risks \(create\_all in prod, missing is\_admin column\), insufficient hardening \(rate limiting, CORS, health check\), and operational security \(secret logging, exception swallowing\). Several findings relate to W-7 \(Admin bootstrap\) and W-8 \(Rate limiting\) from threat model. The missing is\_admin column in initial migration is critical as it breaks admin bootstrap entirely.
- u003: Unit u003 covers API v1 routes and middleware. Key threat model priorities W-1 \(auth bypass\), W-2 \(child data leak\), W-3 \(JWT forgery\), W-8 \(rate limiting\) addressed. Routers for sessions, interactions, alerts are commented out in \_\_init\_\_.py - this is a deployment gap where security controls exist in code but are not active. No rate limiting on any auth endpoints. JWT tokens lack replay protection \(jti\) and audience binding. Reset token logged in dev mode. Logging middleware logs all query params.
- u004: Unit u004 covers data models, prompts, and core AI services. Primary risks: W-2 \(child data isolation\) depends on API layer enforcement \(outside this unit\); W-5 \(moderation bypass\) has two confirmed findings in nvidia\_client.py \(prompt injection, fail-open\); W-6 \(reset token\) confirmed in user.py; W-4 \(SSRF\) via webhook\_url in user.py. No findings for W-1, W-3, W-7, W-8, W-9 in this unit \(auth, JWT, bootstrap, rate limit, deps are in other units\).
- u005: Unit u005 covers Celery worker tasks \(OCR, STT, moderation, email, maintenance, progress, summary\). Main risks: path traversal in file processing tasks \(OCR/STT\) if API doesn't validate paths; XSS in alert emails via unsanitized excerpt; prompt injection in summary generation; missing rate limiting on alert emails. Several TODOs indicate known gaps \(cache, batch moderation, PDF OCR, incremental progress\). Threat model W-4 \(file upload\) and W-5 \(moderation bypass\) are most relevant. No secrets found in logs. Docker non-root user \(appuser\) limits impact of arbitrary file read to appuser-readable files.
- u006: Unit u006 covers Dockerfiles and nginx configuration. Critical finding: nginx serves only HTTP \(port 80\) with no TLS, exposing children's data \(CRITICAL asset per threat model\) in cleartext. High finding: nginx add\_header inheritance bug removes security headers from static assets. Multiple supply chain risks from unpinned base images and unverified downloads in Dockerfile.api. Missing rate limiting and upload size limits at nginx layer despite threat model W-8 and W-4 explicitly wanting them.
- u007: Unit u007 covers frontend build configuration and routing entry points. Child authentication via code-in-URL is the primary risk \(W-2\). NW-1 \(Self-XSS enfant\) is accepted per threat model but CSP would provide defense in depth. Service Worker registration is standard PWA practice. Dev-only proxy configuration exposes internal topology but not production risk.
- u008: Unit u008 covers frontend auth, children contexts, and layout components. Child authentication is intentionally code/QR-based per threat model \(Enfant: Non-authentifié\). ProtectedRoute childMode bypass is by design but creates trust boundary dependency on child pages \(u009\). No XSS, injection, or crypto issues found in this unit. Tokens stored in localStorage \(standard SPA pattern\); HttpOnly cookies would improve XSS resilience but require backend changes. 'NEW\_CODE' placeholder in Layout.tsx appears to be a functional bug preventing child session creation.
- u009: Self-XSS in child session messages \(SessionPage MessageBubble renders interaction.input\_text/output\_text directly\) is accepted per threat model NW-1. Rate limiting \(W-8\) is primarily a backend concern; no client-side evidence found but not a frontend defect. JWT security \(W-3\) depends on backend implementation in auth.py and middleware. Admin bootstrap \(W-7\) is in backend/bootstrap.py. Dependency vulnerabilities \(W-9\) require pip-audit/npm audit on full project. Secrets in logs \(W-10\) requires checking backend logging middleware.
- u010: The extractErrorMessage function \(api.ts:156-183\) correctly avoids leaking internal error structures or secrets in error messages, aligning with W-10 \(secrets in logs\). Password strength validation \(passwordStrength.ts\) is client-side only; backend must enforce equivalent rules. Token refresh flow correctly uses raw axios.post to avoid sending Authorization header with refresh token. No findings in types/index.ts \(declarations only\).

<sub>Automated review, one reviewer for each unit of files. It does not replace human review.</sub>
