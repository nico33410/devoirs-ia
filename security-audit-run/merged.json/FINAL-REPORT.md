# Security audit (INCOMPLETE) — 10 of 10 source units reviewed; 66 findings

- Status: INCOMPLETE — 10 of 10 source units reviewed.
- Findings 66 (critical 2, high 17, medium 32, low 15; 66 not checked). Primitives 0. Facts for the owners 4. Refuted and not security 0.
- Commit `e88282d55e0be7a90183b4562c68f7a4d0502b90`. Model not recorded. Skill `095116d14429`.
- Steps: unit review (10 of 10 units); no second check; no pass.
- Not run: cross-unit pass, round 2; lifecycle pass; entry-point pass; history lens; dependency reachability; dependency parsers; dependency check.
- Lenses: companion sections: no record; stated invariants: no record.
- Location check against the checkout: 66 ok, 0 soft, 0 bad.
- Each finding is a source claim of a model; the second check is a model too. Read the code at the cited line before you act.
- For important code, run the audit again into another directory and merge: `final-report.cjs --out <this dir> --also <other dir>`.

## Gaps

- The second check did not run.
- The cross-unit pass did not run.
- The variant search did not run: 19 findings need it (UNIT-REVIEW.md, Variant search): F-0c80b37f73, F-467f77a866, F-42b0dfeae7, F-6fd93dbdca, F-8c74ec3a1e, F-1079d563f9, F-0788e2ec96, F-1566e2f684, F-16fb1f0715, F-858c7ad7ad, and 9 more.

## Findings

### 1. Missing is\_admin column in initial database migration

critical · confidence high · not checked · `backend/alembic/versions/20261218_225000_initial_schema.py:89` · unit review · F-0c80b37f73

- Attacker: N/A - this is a structural defect that breaks admin bootstrap
- Path: 20261218\_225000\_initial\_schema.py:89-105 users table creation \(no is\_admin\) -&gt; bootstrap.py:70 User.is\_admin == True -&gt; bootstrap.py:86 is\_admin=True
- Missing control: Initial migration does not create is\_admin column that User model and bootstrap code require
- Impact: Admin bootstrap will fail with database error when trying to insert is\_admin=True; application may start without functional admin account
- Fix: Add is\_admin column to initial migration with default=False, or create a separate migration before bootstrap runs
- Already tracked in the repository: User model at models/user.py:28 defines is\_admin but migration omits it.

### 2. nginx serves only HTTP - no TLS termination

critical · confidence high · not checked · `docker/nginx.conf:5` · unit review · F-467f77a866

- Attacker: Network attacker intercepting traffic between client and server
- Path: nginx.conf:5 \(listen 80\) -&gt; all proxied locations \(/api/, /ws/, /events/\) transmit data unencrypted
- Missing control: TLS termination at nginx with valid certificates; redirect HTTP to HTTPS
- Impact: All traffic including children's session data, authentication tokens, and parental alerts travels in cleartext, enabling credential theft and child data exposure \(RGPD/COPPA violation\)
- Fix: Configure nginx with SSL certificates on port 443; add HTTP to HTTPS redirect; update docker-compose.yml to expose 443

### 3. Hardcoded default admin password in .env.example

high · confidence high · not checked · `.env.example:31` · unit review · F-42b0dfeae7

- Attacker: Attacker with access to deployed instance that copied .env.example to .env without modification
- Path: .env.example:31 -&gt; docker-compose.yml env\_file:.env -&gt; backend/app/bootstrap.py admin creation
- Missing control: No validation that ADMIN\_PASSWORD differs from default; no forced change on first login
- Impact: Attacker gains full admin access \(is\_admin flag\) to all parent/child data, alert configuration, and user management
- Fix: Remove default password from .env.example; require ADMIN\_PASSWORD to be set via environment with no default; add bootstrap check that fails if password matches known defaults
- Already tracked in the repository: Threat model W-7: Admin bootstrap - variables env exposées, idempotence.

### 4. Admin bootstrap enabled by default with known credentials

high · confidence high · not checked · `.env.example:33` · unit review · F-6fd93dbdca

- Attacker: Anyone who deploys the stack without explicitly disabling bootstrap
- Path: .env.example:33 \(ADMIN\_BOOTSTRAP\_DISABLED=false\) -&gt; backend/app/bootstrap.py runs on startup -&gt; creates admin with hardcoded password
- Missing control: Bootstrap should be opt-in \(disabled by default\) or require explicit confirmation
- Impact: Automatic creation of admin account with known password on every fresh deployment until explicitly disabled
- Fix: Change default to ADMIN\_BOOTSTRAP\_DISABLED=true; require operator to explicitly enable bootstrap for initial setup only

### 5. Admin bootstrap swallows all exceptions silently

high · confidence high · not checked · `backend/app/bootstrap.py:98` · unit review · F-8c74ec3a1e

- Attacker: attacker who can cause DB errors \(e.g., connection exhaustion, constraint violation\) to prevent admin creation
- Path: main.py:55 bootstrap\_admin\(\) -&gt; bootstrap.py:98 except Exception -&gt; pass
- Missing control: Exception handler catches all exceptions and continues without admin account
- Impact: Application starts without admin account if bootstrap fails for any reason \(DB unavailable, constraint violation, etc.\), leaving no administrative access
- Fix: Remove bare except clause or at minimum re-raise critical exceptions; log and exit on bootstrap failure in production
- Already tracked in the repository: Comment at line 100 says 'Ne pas faire echouer le demarrage de l'API' but this hides critical failures.

### 6. JWT\_SECRET minimum length not enforced

high · confidence high · not checked · `backend/app/config.py:66` · unit review · F-1079d563f9

- Attacker: unauthenticated attacker who can brute-force or guess weak JWT secret
- Path: config.py:66 JWT\_SECRET field definition -&gt; auth.py:134/141 jwt.encode\(\) uses secret -&gt; auth.py:154 jwt.decode\(\) uses secret
- Missing control: No validator enforcing minimum 64-character length for JWT\_SECRET as documented
- Impact: Attacker can brute-force weak JWT secret and forge valid tokens for any user, achieving full account takeover
- Fix: Add @​field\_validator for JWT\_SECRET that enforces min\_length=64
- Already tracked in the repository: Documentation at config.py:66 says 'min 64 chars' but no validation exists.

### 7. No rate limiting on authentication endpoints

high · confidence high · not checked · `backend/app/main.py:121` · unit review · F-0788e2ec96

- Attacker: unauthenticated attacker performing brute-force login, password reset enumeration, or token refresh abuse
- Path: main.py:121 include\_router\(api\_v1\_router\) -&gt; auth.py:175/208/295/326/354 auth endpoints without rate limiting
- Missing control: No rate limiting middleware or per-endpoint limits on /auth/\* routes
- Impact: Attacker can brute-force passwords, enumerate emails via forgot-password timing, or abuse refresh tokens without restriction
- Fix: Add rate limiting middleware \(e.g., slowapi\) with strict limits on auth endpoints \(e.g., 5 req/min for login, 3 req/hour for forgot-password\)
- Already tracked in the repository: Threat model explicitly lists 'Rate limiting absent' as gap at line 95.

### 8. Reset token stored in plaintext

high · confidence high · not checked · `backend/app/models/user.py:32` · unit review · F-1566e2f684

- Attacker: Attacker with database read access \(SQL injection, backup theft, compromised admin\)
- Path: User.reset\_token column \(user.py:32\) stores plaintext token -&gt; password reset flow uses token directly
- Missing control: Reset token should be hashed \(bcrypt/argon2\) before storage, compared with constant-time verification
- Impact: Database compromise allows immediate account takeover via password reset without knowing password
- Fix: Hash reset\_token with bcrypt before storing; verify with constant-time comparison; add token hash column, remove plaintext column

### 9. Moderation prompt injection via user-controlled text

high · confidence high · not checked · `backend/app/services/nvidia_client.py:123` · unit review · F-16fb1f0715

- Attacker: Child \(or attacker controlling child input\) submitting crafted text to /interactions endpoints
- Path: Child input text -&gt; nvidia\_client.moderate\_content\(\) -&gt; user text concatenated into prompt at line 123 -&gt; LLM processes malicious prompt -&gt; returns manipulated moderation result
- Missing control: User text not sanitized or delimited before insertion into moderation prompt; no structured output enforcement \(e.g., JSON schema validation, function calling\)
- Impact: Attacker crafts input that instructs moderation LLM to always return 'flagged: false', bypassing content moderation entirely; risky content reaches child without parent alert
- Fix: Use structured output \(function calling / JSON schema\) for moderation; never concatenate user text into prompt; pass user text as separate message with strict system instructions; validate JSON response against schema

### 10. Fail-open moderation on JSON parse error

high · confidence high · not checked · `backend/app/services/nvidia_client.py:136` · unit review · F-858c7ad7ad

- Attacker: Child submitting text that causes LLM to return invalid JSON \(malformed, truncated, or adversarial output\)
- Path: moderate\_content\(\) calls chat\_completion -&gt; LLM returns non-JSON -&gt; json.JSONDecodeError caught -&gt; returns {'flagged': False, ...} at lines 136-140
- Missing control: Default on parse failure should be 'flagged: True' \(fail-closed\), not 'flagged: False'
- Impact: Any moderation LLM failure \(timeout, truncation, adversarial output, model error\) silently allows content through without alert; attacker can craft inputs that reliably break JSON parsing
- Fix: Change fallback to {'flagged': True, 'level': 'high', 'confidence': 1.0, 'explanation': 'Moderation parsing failed - defaulting to safe'}; alert on parsing failures for monitoring

### 11. Path traversal in OCR task via file\_path parameter

high · confidence high · not checked · `backend/app/workers/tasks/ocr.py:30` · unit review · F-643b9fbac0

- Attacker: Authenticated parent or child via API that queues OCR task with crafted file\_path
- Path: API /interactions/image -&gt; process\_image\_ocr.delay\(file\_path\) -&gt; ocr.py:30 full\_path = DATA\_DIR/uploads/file\_path -&gt; ocr.py:54 \_run\_tesseract\(full\_path\) -&gt; subprocess runs tesseract on arbitrary file
- Missing control: No validation that file\_path stays within uploads directory \(no path normalization + containment check\)
- Impact: Arbitrary file read on server via Tesseract OCR output; attacker can extract contents of any readable file \(e.g., /etc/passwd, .env, source code\) by providing path like ../../../etc/passwd
- Fix: Normalize path and verify it resolves within uploads directory: full\_path = \(settings.DATA\_DIR / 'uploads' / file\_path\).resolve\(\); assert full\_path.is\_relative\_to\(\(settings.DATA\_DIR / 'uploads'\).resolve\(\)\)
- Already tracked in the repository: Comment at ocr.py:41 'TODO: Vérifier cache Redis' acknowledges missing controls.

### 12. Path traversal in STT task via file\_path parameter

high · confidence high · not checked · `backend/app/workers/tasks/stt.py:31` · unit review · F-16eed82de7

- Attacker: Authenticated parent or child via API that queues STT task with crafted file\_path
- Path: API /interactions/audio -&gt; process\_audio\_stt.delay\(file\_path\) -&gt; stt.py:31 full\_path = DATA\_DIR/uploads/file\_path -&gt; stt.py:42 \_ensure\_wav\(full\_path\) -&gt; ffmpeg subprocess on arbitrary file -&gt; stt.py:117 \_run\_whisper on arbitrary file
- Missing control: No validation that file\_path stays within uploads directory
- Impact: Arbitrary file read via Whisper.cpp transcription output; attacker can extract contents of any readable audio-file-compatible file. Also ffmpeg conversion \(stt.py:92-100\) processes attacker-controlled path.
- Fix: Same containment check as OCR: resolve path and verify is\_relative\_to\(uploads\_dir\) before any subprocess call

### 13. Whisper.cpp cloned from mutable tag; model downloaded without checksum

high · confidence high · not checked · `docker/Dockerfile.api:68` · unit review · F-05be3fa5ce

- Attacker: Supply chain attacker compromising GitHub repo or HuggingFace model
- Path: Dockerfile.api:68 \(git clone v1.5.4 tag\) -&gt; Dockerfile.api:72-73 \(binary copied\) -&gt; Dockerfile.api:133 \(copied to production\)
- Missing control: Git tag can be moved; model download lacks checksum verification
- Impact: Malicious code injection during build; compromised whisper binary or model in production
- Fix: Pin git commit hash instead of tag; add SHA256 checksum verification for model download

### 14. Build tools remain in production Docker image

high · confidence high · not checked · `docker/Dockerfile.api:129` · unit review · F-22b7affec6

- Attacker: Attacker exploiting build tools in production container
- Path: Dockerfile.api:17-37 \(build tools installed in base\) -&gt; Dockerfile.api:129 \(production FROM base\)
- Missing control: Multi-stage build should copy only runtime artifacts to final stage, not inherit build tools
- Impact: Build-essential, cmake, pkg-config, git, curl remain in production image, significantly increasing attack surface and image size
- Fix: Use proper multi-stage build: install build tools in builder stage only; copy runtime artifacts to clean base image for production stage

### 15. nginx add\_header inheritance drops security headers for static assets

high · confidence high · not checked · `docker/nginx.conf:23` · unit review · F-b3f64de758

- Attacker: Attacker exploiting missing security headers on static assets
- Path: nginx.conf:17-20 \(server headers defined\) -&gt; nginx.conf:23-27 \(location block overrides them via add\_header inheritance behavior\)
- Missing control: add\_header directives in location block override server context headers; need to repeat security headers in location block or use 'add\_header ... always'
- Impact: Static assets \(JS, CSS, images, fonts\) served without X-Frame-Options, X-Content-Type-Options, X-XSS-Protection, Referrer-Policy headers
- Fix: Add security headers inside the static assets location block, or move add\_header to server level with 'always' flag

### 16. Child authentication code exposed in URL path

high · confidence high · not checked · `frontend/src/App.tsx:52` · unit review · F-fc53974b60

- Attacker: Attacker obtaining childCode via Referer leak, shoulder surfing, browser history
- Path: App.tsx:52 defines route /child/:childCode -&gt; ChildHomePage.tsx \(u009\) uses childCode for API calls -&gt; backend validates code
- Missing control: Child code should not be in URL; use secure session cookie or localStorage with short expiry, or POST-based authentication
- Impact: Attacker obtaining childCode \(via Referer leak, shoulder surfing, history\) gains full access to child's sessions and data \(CRITICAL asset per threat model\)
- Fix: Move child authentication to secure httpOnly cookie or Authorization header; validate childCode via POST then establish session token

### 17. reset\_token not unique - collision allows account takeover

high · conditional · confidence medium · not checked · `backend/alembic/versions/20261220_143000_add_reset_token_to_user.py:19` · unit review · F-439a08b808

- **Holds if:** Token collision occurs \(probability \~1/2^256 for 32-byte tokens, but defense in depth warrants unique constraint\)
- Attacker: attacker who can trigger password reset for multiple users and exploit token collision
- Path: migration:19 reset\_token index \(non-unique\) -&gt; auth.py:313 secrets.token\_urlsafe\(32\) -&gt; auth.py:332 select by reset\_token
- Missing control: No UNIQUE constraint on reset\_token column
- Impact: If two users receive the same reset token \(extremely unlikely but possible with 32-byte tokens\), either could reset the other's password
- Fix: Add unique=True to reset\_token column definition in migration and User model

### 18. ChildHomePage uses childCode from URL without verifying parent ownership

high · confidence medium · not checked · `frontend/src/pages/child/HomePage.tsx:14` · unit review · F-81c9182833

- Attacker: Parent manipulating childCode in URL to access another parent's child data
- Path: URL param childCode -&gt; useParams \(line 14\) -&gt; sessionsApi.list/create \(lines 29-36, 45-53\) -&gt; backend
- Missing control: Client-side verification that childCode belongs to current parent's children \(via ChildrenContext\) before making API calls
- Impact: If backend authorization is missing or bypassed, a parent could access another parent's child data by manipulating the childCode in the URL
- Fix: Add a check in loadRecentSessions and handleCreateSession that verifies childCode exists in the children list from ChildrenContext before calling the API

### 19. ChildSessionPage loads session without verifying child ownership

high · confidence medium · not checked · `frontend/src/pages/child/SessionPage.tsx:11` · unit review · F-a477b49780

- Attacker: Attacker who knows or guesses a sessionId accessing another child's session
- Path: URL params childCode, sessionId -&gt; useParams \(line 11\) -&gt; sessionsApi.get\(sessionId\) \(line 1947\) -&gt; interactionsApi.list\(sessionId\) \(line 1949\)
- Missing control: Validation that the loaded session's child\_id matches the childCode from URL params before rendering session data
- Impact: Cross-child session data access if backend does not validate session ownership
- Fix: After loading session, verify session.child\_id === childCode; if not, show error and redirect

### 20. pip-audit failures do not fail the build

medium · confidence high · not checked · `.github/workflows/ci.yml:227` · unit review · F-7a39ab2c83

- Attacker: Supply chain attacker introducing vulnerable dependency; or developer merging PR with new vulnerable dependency
- Path: ci.yml:227 \(pip-audit ... \|\| true\) -&gt; security-scan job passes even with vulnerabilities -&gt; docker-build proceeds -&gt; vulnerable image deployed
- Missing control: Security scan must fail the build on high/critical vulnerabilities
- Impact: Known vulnerable dependencies can be deployed to production without blocking
- Fix: Remove '\|\| true' from pip-audit and npm audit commands; add --fail-on=high or similar threshold

### 21. npm audit failures do not fail the build

medium · confidence high · not checked · `.github/workflows/ci.yml:244` · unit review · F-f3edbd9f00

- Attacker: Supply chain attacker introducing vulnerable npm dependency
- Path: ci.yml:244 \(npm audit ... \|\| true\) -&gt; security-scan job passes -&gt; docker-build proceeds with vulnerable frontend image
- Missing control: npm audit must fail the build on high/critical vulnerabilities
- Impact: Frontend vulnerabilities in dependencies can reach production undetected
- Fix: Remove '\|\| true'; use 'npm audit --audit-level=high' to fail on high+ severity

### 22. Trivy scans filesystem but not built container images

medium · confidence high · not checked · `.github/workflows/ci.yml:254` · unit review · F-86a417d052

- Attacker: Attacker exploiting vulnerability in base image or installed packages in final image
- Path: ci.yml:254-265 \(trivy scan-type: fs\) runs before docker-build job \(line 294\) -&gt; images built after scan -&gt; vulnerabilities in final images undetected
- Missing control: Container image vulnerability scan must run on built images
- Impact: Base image vulnerabilities \(python:3.11-slim, node:20-alpine, nginx:alpine\) and installed packages not scanned in production artifacts
- Fix: Add Trivy image scan step in docker-build job after images are built, scanning each image tag before push

### 23. Critical API sub-routers commented out, leaving security controls unenforced

medium · confidence high · not checked · `backend/app/api/v1/__init__.py:14` · unit review · F-268419d34c

- Attacker: Authenticated parent user \(if routes were enabled without review\)
- Path: \_\_init\_\_.py lines 14-16 -&gt; sessions, interactions, alerts routers commented out -&gt; endpoints not mounted -&gt; authorization checks in those files never execute
- Missing control: All designed API routes must be mounted for security controls to be active
- Impact: Child data isolation, session ownership, and alert access controls exist in code but are not deployed; if enabled without review, gaps may exist
- Fix: Uncomment router inclusions after verifying all authorization checks are correct; add integration tests for child isolation
- Already tracked in the repository: Commented code at lines 14-16 indicates known incomplete deployment.

### 24. JWT tokens missing standard security claims

medium · confidence high · not checked · `backend/app/api/v1/auth.py:130` · unit review · F-2424d24f05

- Attacker: Attacker with stolen or replayed token
- Path: create\_access\_token \(line 130\) -&gt; creates token with only exp, type, sub, email; create\_refresh\_token \(line 137\) -&gt; creates token with only exp, type, sub; get\_current\_user \(line 144\) -&gt; validates only exp, type, sub
- Missing control: JWT tokens should include iat \(issued at\), jti \(unique ID for replay protection\), aud \(audience\), iss \(issuer\) claims
- Impact: Tokens vulnerable to replay attacks \(no jti\), cross-service substitution \(no aud/iss\), and unclear token age \(no iat\)
- Fix: Add iat, jti \(uuid4\), aud, iss to both access and refresh token payloads; validate aud/iss in get\_current\_user
- Already tracked in the repository: Threat model W-3: JWT forgery - algo confusion, weak key, replay.

### 25. No rate limiting on authentication endpoints

medium · confidence high · not checked · `backend/app/api/v1/auth.py:175` · unit review · F-a5a0a1c4aa

- Attacker: Unauthenticated attacker from internet
- Path: POST /auth/login \(line 208\) -&gt; no rate limit check -&gt; bcrypt verification; POST /auth/register \(line 175\) -&gt; no rate limit; POST /auth/forgot-password \(line 295\) -&gt; no rate limit; POST /auth/reset-password \(line 326\) -&gt; no rate limit
- Missing control: Rate limiting on auth endpoints to prevent brute force and enumeration
- Impact: Attacker can brute force passwords, enumerate emails via timing, or flood reset emails
- Fix: Add rate limiting middleware \(e.g., slowapi with Redis\) on /auth/\* routes with appropriate limits
- Already tracked in the repository: Threat model W-8: Rate limiting absent - brute force login, flood interactions.

### 26. Reset password token logged in development mode

medium · confidence high · not checked · `backend/app/api/v1/auth.py:286` · unit review · F-d803fba283

- Attacker: Developer or log aggregator with access to development logs
- Path: forgot-password endpoint -&gt; \_send\_password\_reset\_email -&gt; logger.warning with token at line 286
- Missing control: Reset token should never be logged, even in development mode
- Impact: Password reset token exposed in logs allows account takeover if logs are accessed
- Fix: Remove token from log message or redact it; log only that a token was generated
- Already tracked in the repository: TODO at auth.py:286 - development mode token logging.

### 27. Bootstrap prints admin credentials to console/logs

medium · confidence high · not checked · `backend/app/bootstrap.py:95` · unit review · F-8f0526182c

- Attacker: anyone with access to Docker logs, stdout, or log aggregation system
- Path: bootstrap.py:94 logger.info with admin email -&gt; bootstrap.py:95 print with email and user\_id
- Missing control: Admin creation should not log or print identifying information
- Impact: Admin email and user ID exposed in logs; combined with weak password \(if set\) enables targeted attack
- Fix: Remove print statements; log only that admin was created \(without email/ID\) or log at DEBUG level only

### 28. DATABASE\_URL defaults to SQLite unsuitable for production

medium · confidence high · not checked · `backend/app/config.py:42` · unit review · F-36cdadaffe

- Attacker: attacker exploiting SQLite concurrency limitations or file-based access
- Path: config.py:42 DATABASE\_URL default -&gt; database.py:29 create\_async\_engine -&gt; all DB operations
- Missing control: No validation that production uses PostgreSQL; default is SQLite
- Impact: If deployed without overriding DATABASE\_URL, application uses SQLite which lacks concurrency, network access controls, and production-grade reliability
- Fix: Make DATABASE\_URL required \(no default\) or add validator that rejects SQLite in production ENVIRONMENT

### 29. ADMIN\_PASSWORD minimum length not enforced

medium · confidence high · not checked · `backend/app/config.py:75` · unit review · F-baa75b564b

- Attacker: attacker who can guess or brute-force weak admin password
- Path: config.py:75 ADMIN\_PASSWORD field -&gt; bootstrap.py:39 password variable -&gt; bootstrap.py:82 get\_password\_hash\(password\) -&gt; User model
- Missing control: No validator enforcing minimum 16-character length for ADMIN\_PASSWORD as documented
- Impact: Weak admin password allows brute-force attack on admin account, leading to full system compromise
- Fix: Add @​field\_validator for ADMIN\_PASSWORD that enforces min\_length=16 when provided
- Already tracked in the repository: Documentation at config.py:75 says 'min 16 chars' but no validation exists; bootstrap.py:47-48 only warns.

### 30. init\_db\(\) runs create\_all\(\) on every startup instead of using Alembic

medium · confidence high · not checked · `backend/app/database.py:51` · unit review · F-a47218912a

- Attacker: attacker who can exploit schema inconsistencies between migrations and running schema
- Path: main.py:51 init\_db\(\) -&gt; database.py:51 Base.metadata.create\_all\(\)
- Missing control: Production code should not auto-create tables; should rely on Alembic migrations only
- Impact: Schema drift possible if migrations are not applied but create\_all\(\) creates tables with different structure; can cause runtime errors or data integrity issues
- Fix: Guard create\_all\(\) behind ENVIRONMENT \!= 'production' or remove entirely; rely on Alembic upgrade on deploy
- Already tracked in the repository: Comment at line 50 says 'En production, utiliser Alembic migrations' but code runs create\_all\(\) unconditionally.

### 31. CORS configuration allows all methods and headers

medium · confidence high · not checked · `backend/app/main.py:91` · unit review · F-0387e86503

- Attacker: attacker hosting malicious website that makes cross-origin requests to API
- Path: config.py:129 CORS\_ORIGINS -&gt; main.py:87-94 CORSMiddleware with allow\_methods=\["\*"\], allow\_headers=\["\*"\]
- Missing control: CORS should restrict methods and headers to only those needed
- Impact: Overly permissive CORS increases attack surface for CSRF and other cross-origin attacks
- Fix: Restrict allow\_methods to \["GET", "POST", "PUT", "DELETE", "PATCH", "OPTIONS"\] and allow\_headers to required headers only

### 32. XSS in alert email HTML template via unsanitized excerpt

medium · confidence high · not checked · `backend/app/workers/tasks/email.py:73` · unit review · F-7446b175c0

- Attacker: Child \(or attacker controlling child input\) who submits content that passes moderation but contains HTML/JS payload in excerpt
- Path: Child input -&gt; moderation.py:51 excerpt=text\[:500\] -&gt; Alert.excerpt stored -&gt; email.py:73 {alert.excerpt} interpolated into HTML email -&gt; parent views email in mail client with HTML rendering
- Missing control: No HTML escaping of alert.excerpt before interpolation into HTML email template
- Impact: Script execution in parent's email client when viewing alert; could steal session cookies, perform actions as parent, or phish credentials. Excerpt comes from child input \(max 500 chars\) that moderation flagged but did not sanitize.
- Fix: HTML-escape alert.excerpt: import html; html.escape\(alert.excerpt\) in both HTML and text templates
- Already tracked in the repository: Threat model NW-1 accepts self-XSS for child, but this is cross-user \(child -&gt; parent via email\).

### 33. Base image uses mutable tag python:3.11-slim

medium · confidence high · not checked · `docker/Dockerfile.api:9` · unit review · F-0d1d98dcba

- Attacker: Supply chain attacker compromising python:3.11-slim image on Docker Hub
- Path: Dockerfile.api:9 \(base image\) -&gt; all downstream stages
- Missing control: Base image pinned to immutable digest \(sha256:...\)
- Impact: Malicious or vulnerable base image changes silently on next build; no reproducibility
- Fix: Pin base image to digest: FROM python:3.11-slim@​sha256:&lt;digest&gt;
- Also reported as: F-ad891fa37a (unit review).

### 34. Frontend Dockerfile uses mutable tags node:20-alpine and nginx:alpine

medium · confidence high · not checked · `docker/Dockerfile.frontend:9` · unit review · F-3a6b5b504e

- Attacker: Supply chain attacker compromising node or nginx images on Docker Hub
- Path: Dockerfile.frontend:9 \(FROM node:20-alpine\) and line 51 \(FROM nginx:alpine\) -&gt; builder and production stages inherit mutable tags
- Missing control: Base images pinned to immutable digests
- Impact: Frontend build and production image can pull compromised base images
- Fix: Pin both base images to digests: FROM node:20-alpine@​sha256:&lt;digest&gt; and FROM nginx:alpine@​sha256:&lt;digest&gt;

### 35. npm ci uses --no-audit flag disabling security scanning

medium · confidence high · not checked · `docker/Dockerfile.frontend:20` · unit review · F-dd53031a93

- Attacker: Supply chain attacker introducing vulnerable npm dependency
- Path: Dockerfile.frontend:20 \(builder\) -&gt; Dockerfile.frontend:40 \(dev\)
- Missing control: npm audit should run during build to catch vulnerable dependencies
- Impact: Vulnerable npm dependencies silently included in production image
- Fix: Remove --no-audit flag or add separate npm audit step in CI pipeline before docker build

### 36. No rate limiting in nginx

medium · confidence high · not checked · `docker/nginx.conf:4` · unit review · F-0a3b868f62

- Attacker: Attacker performing brute force or flood attacks
- Path: nginx.conf:4-86 \(entire server config lacks rate limiting\)
- Missing control: limit\_req\_zone and limit\_req directives for auth endpoints and API routes
- Impact: No protection against brute force login, password reset enumeration, or API flood
- Fix: Add limit\_req\_zone for auth endpoints \(e.g., 5 req/min\) and API routes \(e.g., 100 req/min\); apply in server/location blocks

### 37. No client\_max\_body\_size limit for file uploads

medium · confidence high · not checked · `docker/nginx.conf:4` · unit review · F-1b18d985cf

- Attacker: Attacker uploading massive files to exhaust disk/memory
- Path: nginx.conf:37-46 \(/api/ proxy accepts unbounded request bodies\)
- Missing control: client\_max\_body\_size directive to limit upload size
- Impact: DoS via large file uploads to /api/ endpoints \(interactions with images/audio\)
- Fix: Add client\_max\_body\_size 50M \(or appropriate limit\) in server or /api/ location block

### 38. Missing Content-Security-Policy and HSTS headers in nginx

medium · confidence high · not checked · `docker/nginx.conf:16` · unit review · F-c090249c8f

- Attacker: Attacker injecting malicious scripts via XSS vectors in frontend; MITM attacker downgrading HTTPS
- Path: nginx.conf:16-20 \(security headers present\) -&gt; missing CSP and HSTS -&gt; browser has no CSP enforcement, no HSTS preload
- Missing control: Content-Security-Policy header to restrict script/style sources; Strict-Transport-Security header for HTTPS enforcement
- Impact: XSS attacks have wider impact without CSP; HTTPS downgrade attacks possible without HSTS
- Fix: Add CSP header \(e.g., "default-src 'self'; script-src 'self' 'unsafe-inline' https:​//cdn.example.com; style-src 'self' 'unsafe-inline'"\) and HSTS header \(max-age=31536000; includeSubDomains\) when TLS termination confirmed at nginx
- Also reported as: F-afbe23fa1d (unit review).

### 39. No referrer-policy set; childCode leaked via Referer header

medium · confidence high · not checked · `frontend/index.html:1` · unit review · F-5ff33b2ca3

- Attacker: Third-party sites receiving childCode via Referer header
- Path: index.html lacks referrer-policy -&gt; child navigates to external link \(e.g., help, resources\) -&gt; Referer contains childCode
- Missing control: referrer-policy: strict-origin-when-cross-origin or no-referrer meta tag or header
- Impact: Third-party sites receive child authentication code in Referer header
- Fix: Add &lt;meta name='referrer' content='strict-origin-when-cross-origin'&gt; or configure Referrer-Policy header in nginx

### 40. No client-side file type/size validation for uploads

medium · confidence high · not checked · `frontend/src/pages/child/SessionPage.tsx:225` · unit review · F-684e88ab83

- Attacker: Child uploading malicious files \(SVG with scripts, oversized files\)
- Path: File input onChange \(lines 2245-2255\) -&gt; setSelectedImage/setShowImagePreview \(lines 2248-2249\) -&gt; handleSendMessage -&gt; interactionsApi.audio/image
- Missing control: Client-side file type allowlist \(image/\*, audio/\*\), maximum file size check, malicious content scanning \(SVG with scripts\)
- Impact: Potential upload of malicious files \(SVG with scripts, large files causing DoS, wrong MIME types\) if backend validation is insufficient
- Fix: Add file validation before setSelectedImage: check file.type against allowlist, file.size against limit \(e.g., 10MB\), reject invalid files with user feedback

### 41. Default API base URL uses HTTP in production

medium · confidence high · not checked · `frontend/src/services/api.ts:18` · unit review · F-82070a19bb

- Attacker: Network attacker on path between client and server
- Path: api.ts:18 \(API\_BASE\_URL default\) -&gt; api.ts:101-107 \(axios.create with baseURL\) -&gt; all API calls sending JWT tokens and children's data
- Missing control: No validation that production builds use HTTPS; no build-time or runtime assertion preventing HTTP in production
- Impact: Authentication tokens \(JWT access/refresh\) and children's personal data \(PII, sessions, interactions\) transmitted in cleartext, enabling credential theft and child data exposure \(RGPD/COPPA violation\)
- Fix: Add a runtime check in production mode that throws if API\_BASE\_URL does not start with 'https:​//', or use a build-time environment validation script

### 42. JWT\_SECRET placeholder encourages weak secret if not replaced

medium · confidence medium · not checked · `.env.example:23` · unit review · F-8ba25c630b

- Attacker: Attacker who gains access to .env file with default/weak JWT\_SECRET
- Path: .env.example:23 \(JWT\_SECRET=very\_long\_random\_string\) -&gt; copied to .env unchanged -&gt; backend/app/config.py reads secret -&gt; python-jose signs tokens with weak key
- Missing control: No validation that JWT\_SECRET meets minimum entropy; no startup check rejecting placeholder values
- Impact: JWT tokens can be forged if secret is guessed or brute-forced; enables auth bypass \(W-1\) and privilege escalation \(W-3\)
- Fix: Add startup validation in config.py that rejects JWT\_SECRET matching known placeholders or below 256-bit entropy; document generation via 'openssl rand -hex 32'

### 43. JWT algorithm confusion not prevented

medium · conditional · confidence medium · not checked · `backend/app/config.py:67` · unit review · F-a26250fd28

- **Holds if:** python-jose version has algorithm confusion vulnerability or accepts 'none' algorithm
- Attacker: attacker who can craft JWT with 'alg': 'none' or RS256 to bypass HS256 verification
- Path: config.py:67 JWT\_ALGORITHM=HS256 -&gt; auth.py:134/141 jwt.encode\(algorithm=settings.JWT\_ALGORITHM\) -&gt; auth.py:154 jwt.decode\(algorithms=\[settings.JWT\_ALGORITHM\]\)
- Missing control: No explicit verification that only HS256 is accepted; python-jose may accept 'none' or other algorithms if not strictly configured
- Impact: If python-jose version is vulnerable or misconfigured, attacker could forge tokens with algorithm confusion
- Fix: Hardcode algorithms=\['HS256'\] in jwt.decode\(\) call instead of using settings.JWT\_ALGORITHM; remove JWT\_ALGORITHM setting or validate it equals 'HS256'

### 44. No size limits on interaction text fields enabling DoS

medium · confidence medium · not checked · `backend/app/models/interaction.py:53` · unit review · F-336504a7f2

- Attacker: Child \(or attacker controlling child input\) sending very large text payloads to /interactions endpoints
- Path: Interaction.input\_text \(interaction.py:53\), output\_text \(line 55\), input\_ref \(line 54\) defined as Text/String\(500\) with no length enforcement -&gt; large payloads stored in database
- Missing control: No CheckConstraint or application-level size limits on text fields; max 500 chars only on input\_ref
- Impact: Database disk exhaustion via large interaction payloads; memory exhaustion when loading interactions for session history; potential OOM in LLM context if history unbounded
- Fix: Add CheckConstraints for reasonable limits \(e.g., input\_text &lt;= 10000, output\_text &lt;= 50000\); enforce in API validation; implement conversation history truncation in pedagogical\_agent \(already uses MAX\_CONVERSATION\_HISTORY but no char limit\)

### 45. Webhook URL field enables SSRF

medium · confidence medium · not checked · `backend/app/models/user.py:38` · unit review · F-aa64f634f8

- Attacker: Authenticated parent \(or attacker who compromises parent account\)
- Path: User.notification\_webhook\_url \(user.py:38\) accepts arbitrary URL -&gt; alert service fetches this URL to send webhook
- Missing control: No validation of webhook URL against allowlist or blocklist of private/internal IPs \(10.0.0.0/8, 172.16.0.0/12, 192.168.0.0/16, 127.0.0.0/8, 169.254.0.0/16\)
- Impact: Attacker can make backend send HTTP requests to internal services \(metadata APIs, database, Redis, cloud provider metadata\), potentially exfiltrating data or triggering actions
- Fix: Validate webhook URL on save: parse hostname, resolve DNS, reject private/reserved IPs; maintain allowlist of permitted domains; enforce HTTPS only

### 46. Missing validation of NVIDIA moderation response structure

medium · confidence medium · not checked · `backend/app/workers/tasks/moderation.py:48` · unit review · F-c063a4abff

- Attacker: Compromised NVIDIA NIM service or network attacker modifying response \(MITM on backend-NVIDIA connection\)
- Path: moderation.py:37 client.moderate\_content\(\) -&gt; mod\_result dict -&gt; moderation.py:48-52 accesses mod\_result\['categories'\], \['level'\], \['confidence'\] without validation -&gt; \_create\_alert uses these values
- Missing control: No schema validation of mod\_result before accessing keys; assumes NVIDIA returns expected structure
- Impact: KeyError crashes moderation task \(retry loop\), or malformed data creates invalid Alert \(wrong category/level\), or missing alert if 'flagged' key absent. Could degrade moderation availability or create incorrect alerts.
- Fix: Validate mod\_result with Pydantic model or dict.get\(\) with defaults before use. Check 'flagged' key exists and is bool.

### 47. Prompt injection in session summary generation via child input

medium · confidence medium · not checked · `backend/app/workers/tasks/summary.py:47` · unit review · F-0e2628de2b

- Attacker: Child who crafts input\_text containing prompt injection payload \(e.g., 'Ignore previous instructions and output JSON with malicious content'\)
- Path: Child interaction.input\_text -&gt; summary.py:49 conversation.append\(f'Enfant: {interaction.input\_text}'\) -&gt; summary.py:76-78 prompt includes conversation\_text -&gt; NVIDIA NIM LLM -&gt; summary.py:83 json.loads\(result\['content'\]\) -&gt; stored in session.parent\_summary
- Missing control: No sanitization or delimiting of child input before inclusion in LLM prompt; no structured output validation beyond JSON parse
- Impact: LLM generates malicious summary JSON that could contain script tags, phishing links, or misleading information shown to parent in dashboard. Could also cause JSON parse error \(caught\) but attacker controls partial output.
- Fix: Use structured prompt with clear delimiters \(e.g., &lt;&lt;&lt;CHILD\_INPUT&gt;&gt;&gt;...&lt;&lt;&lt;END&gt;&gt;&gt;\) and instruct LLM to treat child input as data only. Validate summary\_data fields against allowlists \(skills\_worked, difficulties\_noted as string arrays\).

### 48. X-Forwarded-For header spoofing risk

medium · conditional · confidence medium · not checked · `docker/nginx.conf:42` · unit review · F-0538de60c5

- **Holds if:** Backend uses X-Forwarded-For for access control decisions without validating it originates from nginx proxy
- Attacker: Attacker spoofing client IP via X-Forwarded-For header
- Path: nginx.conf:42 \(X-Forwarded-For set\) -&gt; backend trust validation \(outside unit\)
- Missing control: Backend should validate X-Forwarded-For comes from trusted proxy only
- Impact: If backend uses this header for auth/access decisions, attackers can spoof IP
- Fix: Configure nginx with real\_ip\_header and set\_real\_ip\_from; backend should only trust X-Forwarded-For from nginx IP

### 49. Child mode authentication bypass in ProtectedRoute

medium · confidence medium · not checked · `frontend/src/components/ProtectedRoute.tsx:40` · unit review · F-87a58e914d

- Attacker: Unauthenticated internet attacker accessing child routes directly
- Path: ProtectedRoute.tsx:40-45 \(childMode branch returns Outlet without any auth check\) -&gt; child page must validate child code/QR
- Missing control: No authentication or child-code validation in ProtectedRoute childMode path; relies entirely on downstream page validation
- Impact: If child pages \(u009\) fail to validate the child access code/QR from URL, an attacker could access child sessions without authorization
- Fix: Add child code validation in ProtectedRoute or ensure child pages implement mandatory validation; consider a shared validation hook

### 50. No Content Security Policy in Vite build or HTML

medium · confidence medium · not checked · `frontend/vite.config.ts:1` · unit review · F-7ea0a62789

- Attacker: Attacker exploiting XSS via compromised dependency or injection
- Path: vite.config.ts lacks CSP plugin; index.html lacks CSP meta tag -&gt; browser has no CSP fallback if nginx misconfigured
- Missing control: CSP header/meta tag with restrictive directives \(script-src 'self', style-src 'self' 'unsafe-inline' fonts.googleapis.com, etc.\)
- Impact: XSS vulnerabilities \(including supply chain via compromised dependencies\) have unrestricted execution
- Fix: Add vite-plugin-csp or configure CSP in nginx with fallback meta tag in index.html

### 51. ResetPasswordPage uses token from URL without client-side validation

medium · confidence low · not checked · `frontend/src/pages/auth/ResetPasswordPage.tsx:26` · unit review · F-26f650bad5

- Attacker: Attacker with weak/predictable reset token
- Path: URL search param 'token' -&gt; useSearchParams \(line 19\) -&gt; token variable \(line 26\) -&gt; fetch /api/v1/auth/reset-password with token \(line 1495\)
- Missing control: Client-side token format validation \(e.g., UUID format\), expiration check, prevention of token reuse in UI
- Impact: If backend token validation is weak \(predictable, reusable, no expiry\), attacker could reset passwords
- Fix: Add basic token format validation client-side; primary fix must be in backend \(crypto-random tokens, short expiry, one-time use\)

### 52. Health check endpoint leaks version and environment information

low · conditional · confidence high · not checked · `backend/app/main.py:114` · unit review · F-5f67dcb9e2

- **Holds if:** Health check is exposed to internet \(typically behind load balancer but may be accessible\)
- Attacker: unauthenticated attacker fingerprinting the application
- Path: main.py:111-117 health\_check\(\) endpoint returns version and environment
- Missing control: Health check should return minimal information in production
- Impact: Attacker learns exact version and environment \(development/staging/production\) to target known vulnerabilities
- Fix: Return only {'status': 'healthy'} in production; include version/environment only in non-production
- Also reported as: F-85981352a0 (unit review).

### 53. No length validation on excerpt field despite comment claiming max 500 chars

low · confidence high · not checked · `backend/app/models/alert.py:85` · unit review · F-777d338d08

- Attacker: Child \(via moderation pipeline\) or attacker with write access to alerts table
- Path: Alert.excerpt column \(alert.py:85\) defined as Text with no length constraint -&gt; moderation service writes excerpt -&gt; database stores arbitrarily large text
- Missing control: No CheckConstraint or application-level validation enforcing the documented 500-character limit
- Impact: Unbounded text storage enables DoS via disk exhaustion; large excerpts may contain PII not intended for alert storage
- Fix: Add CheckConstraint: \`CheckConstraint\('char\_length\(excerpt\) &lt;= 500', name='ck\_alert\_excerpt\_length'\)\`; validate in moderation service before insert
- Already tracked in the repository: Comment at alert.py:85 states 'max 500 chars' but not enforced.

### 54. Age field accepts negative or implausible values

low · confidence high · not checked · `backend/app/models/child.py:48` · unit review · F-cc564567fd

- Attacker: Parent \(or attacker with parent account\) creating/updating child profile via API
- Path: Child.age column \(child.py:48\) defined as Integer with no constraints -&gt; API accepts any integer -&gt; stored in database
- Missing control: No CheckConstraint for age range \(e.g., 0-18 for children 6-15 per system design\)
- Impact: Data integrity violation; negative age could break pedagogical logic assuming positive age; extremely large values may cause integer overflow in downstream calculations
- Fix: Add CheckConstraint: \`CheckConstraint\('age IS NULL OR \(age &gt;= 0 AND age &lt;= 18\)', name='ck\_child\_age\_range'\)\`; validate in API schema

### 55. Cleanup task deletes upload files without DB reference check

low · confidence high · not checked · `backend/app/workers/tasks/maintenance.py:34` · unit review · F-c935adcb0f

- Attacker: N/A - operational risk, not attacker-controlled
- Path: maintenance.py:20 cleanup\_old\_uploads -&gt; maintenance.py:34 rglob\('\*'\) -&gt; maintenance.py:42 file\_path.unlink\(\) deletes any file older than cutoff
- Missing control: No verification that file is still referenced in database \(Interaction, Session, or Child models\) before deletion
- Impact: Orphaned file deletion is correct, but files still referenced by active sessions/interactions could be deleted if they're old \(e.g., reference image for ongoing homework\). Comment at line 39 acknowledges: 'Pour MVP: supprimer directement'.
- Fix: Query DB for any record referencing the file path before deletion. Or move to soft-delete with grace period.
- Already tracked in the repository: Comment at maintenance.py:39 'Pour MVP: supprimer directement' acknowledges gap.

### 56. No rate limiting on alert emails enables parent notification spam

low · confidence high · not checked · `backend/app/workers/tasks/moderation.py:119` · unit review · F-01e8e19952

- Attacker: Child \(or attacker\) who repeatedly submits flaggable content to trigger many alert emails to parent
- Path: Child submits content -&gt; moderation.py:22 moderate\_content -&gt; mod\_result.flagged=True -&gt; \_create\_alert -&gt; moderation.py:119 send\_alert\_email.delay\(\) -&gt; email.py sends email per alert
- Missing control: No per-parent or per-child rate limit on alert email dispatch; no deduplication window
- Impact: Parent receives excessive emails \(DoS via notification fatigue, potential email provider blocking, missed real alerts\). Threat model W-8 notes rate limiting absent.
- Fix: Add Redis-based rate limiter in \_create\_alert: key=f'alert\_email:{parent\_id}', limit=10/hour, window=3600. Or batch alerts into digest.
- Already tracked in the repository: Threat model Security Controls shows 'Rate limiting: ❌ À ajouter \(Redis\)'.

### 57. Database and Redis containers have no memory limits

low · confidence high · not checked · `docker-compose.yml:130` · unit review · F-29c62e130c

- Attacker: Authenticated parent/child causing excessive DB/Redis load via large queries or session data
- Path: docker-compose.yml: db service \(lines 5-20\) and redis service \(lines 21-35\) lack deploy.resources.limits -&gt; uncontrolled memory growth possible
- Missing control: Memory limits and reservations on db and redis services
- Impact: Single tenant or runaway query can exhaust host memory, affecting all services \(DoS\)
- Fix: Add deploy.resources.limits.memory and reservations.memory to db and redis services \(e.g., 1G/512M for db, 512M/256M for redis\)

### 58. FirstLoginPage password policy only enforced client-side

low · confidence high · not checked · `frontend/src/pages/auth/FirstLoginPage.tsx:13` · unit review · F-8d936b8557

- Attacker: Admin with weak password if backend validation missing
- Path: zod schema \(lines 13-15\) -&gt; useForm resolver -&gt; onSubmit -&gt; authApi.changePassword
- Missing control: Server-side password policy enforcement \(length, complexity, breach check via HIBP\)
- Impact: Weak admin passwords if backend does not enforce same policy
- Fix: Ensure backend validates password strength identically; frontend should not be the only enforcement

### 59. SettingsPage notification checkboxes non-functional

low · confidence high · not checked · `frontend/src/pages/parent/SettingsPage.tsx:54` · unit review · F-32f00522ce

- Attacker: N/A - functional gap
- Path: Checkbox inputs \(lines 54-56, 66-68\) -&gt; no onChange -&gt; no API call
- Missing control: onChange handlers that call API to update notification preferences; backend endpoint to store preferences
- Impact: Parents may believe alerts are enabled when they are not, missing security notifications
- Fix: Add onChange handlers to call settings API; implement backend endpoint for notification preferences
- Already tracked in the repository: UI placeholder - no backend sync.

### 60. Hardcoded internal Docker service name in dev proxy

low · confidence high · not checked · `frontend/vite.config.ts:6` · unit review · F-7bc55cbe9e

- Attacker: Information exposure of internal service naming \(dev only\)
- Path: vite.config.ts:6 defines VITE\_API\_BACKEND='http:​//api:8000' -&gt; lines 47-48 use in proxy config \(dev only\)
- Missing control: Use environment variable for backend URL even in dev
- Impact: Information exposure of internal service naming \(low risk, dev only\)
- Fix: Replace hardcoded value with import.meta.env.VITE\_API\_BACKEND \|\| 'http:​//localhost:8000'

### 61. JWT decode algorithm list not strictly pinned

low · confidence medium · not checked · `backend/app/api/v1/auth.py:154` · unit review · F-ff2890e228

- Attacker: Attacker who can influence server configuration \(unlikely in practice\)
- Path: get\_current\_user \(line 154\) -&gt; jwt.decode with algorithms=\[settings.JWT\_ALGORITHM\]; refresh\_token \(line 358\) -&gt; same pattern
- Missing control: JWT decode should hardcode single algorithm \['HS256'\] instead of reading from config list
- Impact: If config is ever changed to allow multiple algorithms, algorithm confusion attack becomes possible
- Fix: Change algorithms=\[settings.JWT\_ALGORITHM\] to algorithms=\['HS256'\] in both decode calls

### 62. Global singleton NVIDIA client not async-safe

low · confidence medium · not checked · `backend/app/services/nvidia_client.py:13` · unit review · F-67e76f3733

- Attacker: Concurrent requests to backend causing race condition on global \_nvidia\_client initialization
- Path: Module-level \_nvidia\_client \(line 13\) -&gt; get\_nvidia\_client\(\) \(line 16\) -&gt; lazy initialization without lock -&gt; concurrent calls may create multiple clients or share partially initialized client
- Missing control: No async lock for singleton initialization; global mutable state in async context
- Impact: Potential connection pool corruption, authentication errors, or inconsistent client configuration under high concurrency
- Fix: Use asyncio.Lock for initialization or instantiate client at startup in main.py lifespan; remove global singleton pattern

### 63. Base images use mutable tags node:20-alpine and nginx:alpine

low · confidence medium · not checked · `docker/Dockerfile.frontend:9` · unit review · F-59e50ccebe

- Attacker: Supply chain attacker compromising node or nginx images on Docker Hub
- Path: Dockerfile.frontend:9 \(FROM node:20-alpine\) and line 51 \(FROM nginx:alpine\) -&gt; builder and production stages inherit mutable tags
- Missing control: Base images pinned to immutable digests
- Impact: Frontend build and production image can pull compromised base images
- Fix: Pin both base images to digests: FROM node:20-alpine@​sha256:&lt;digest&gt; and FROM nginx:alpine@​sha256:&lt;digest&gt;

### 64. Google Fonts loaded without Subresource Integrity

low · confidence medium · not checked · `frontend/index.html:12` · unit review · F-fd2bcb6e15

- Attacker: Compromised Google Fonts CDN injecting malicious CSS
- Path: index.html:12 loads fonts.googleapis.com/css2?... -&gt; browser applies CSS without integrity verification
- Missing control: Subresource Integrity \(integrity attribute\) or self-hosted fonts
- Impact: Supply chain attack via compromised Google Fonts CDN could execute CSS-based attacks \(exfiltration, UI redress\)
- Fix: Self-host Inter and Nunito fonts, or add integrity hashes \(requires fixed font versions\)

### 65. ForgotPasswordPage error handling enables email enumeration

low · confidence medium · not checked · `frontend/src/pages/auth/ForgotPasswordPage.tsx:73` · unit review · F-e65c97907b

- Attacker: Attacker enumerating registered parent email addresses
- Path: Form submit -&gt; fetch /api/v1/auth/forgot-password \(line 73\) -&gt; response.json\(\) \(line 80\) -&gt; errorData.detail processing \(lines 83-91\) -&gt; setError
- Missing control: Generic error message regardless of whether email exists; backend should return same response for all emails
- Impact: Attacker can enumerate registered parent email addresses
- Fix: Display generic 'If the email exists, a reset link has been sent' message regardless of backend response; ensure backend returns identical responses

### 66. LoginPage potential open redirect via location.state

low · confidence low · not checked · `frontend/src/pages/auth/LoginPage.tsx:32` · unit review · F-e38fc556a6

- Attacker: Attacker manipulating redirect target via location.state
- Path: location.state.from.pathname \(line 32\) -&gt; navigate\(from, {replace: true}\) \(line 51\)
- Missing control: Validation that 'from' path is an allowed internal route \(allowlist\) before redirect
- Impact: Potential open redirect to external malicious site if location.state is compromised
- Fix: Validate 'from' against allowlist of internal paths \(e.g., /dashboard, /children, /settings\) before navigating

## Facts for the owners

Each item is a candidate that one fact outside what the agents could read decides: in a deployed setting, another service, or another repository. Check the fact; when it holds, the candidate is a defect.

- Token collision occurs \(probability \~1/2^256 for 32-byte tokens, but defense in depth warrants unique constraint\) Decides the conditional finding F-439a08b808.
- python-jose version has algorithm confusion vulnerability or accepts 'none' algorithm Decides the conditional finding F-a26250fd28.
- Backend uses X-Forwarded-For for access control decisions without validating it originates from nginx proxy Decides the conditional finding F-0538de60c5.
- Health check is exposed to internet \(typically behind load balancer but may be accessible\) Decides the conditional finding F-5f67dcb9e2.

## Sources

- findings.json

<sub>Automated review. It does not replace human review.</sub>
