# SPEC: Admin Bootstrap - Phase 1

## Phase Reference
- **Phase**: 1 - Foundation & Infrastructure
- **Feature**: Admin Bootstrap (création compte admin au premier démarrage)
- **Dependencies**: Task 1.3 (DB), 1.4 (Models), 1.5 (Auth)

---

## 1. Problem Statement

### 1.1 Contexte
L'application nécessite un compte administrateur pour valider les inscriptions des parents (workflow `is_verified`). Sans admin initial, personne ne peut valider le premier admin → problème "chicken-and-egg".

### 1.2 Problème
- Pas de mécanisme pour créer le premier administrateur
- Déploiement `docker-compose up` ne suffit pas pour avoir un admin opérationnel
- Script manuel requis → friction, risque d'erreur, pas d'audit trail

### 1.3 Solution
Bootstrap automatique au premier démarrage de l'API via variables d'environnement, avec sécurité par défaut (mot de passe fort, rotation forcée, logs uniques).

---

## 2. Requirements (Falsifiable)

### 2.1 Functional Requirements

| ID | Requirement | Verification |
|----|-------------|--------------|
| FR-1 | Au démarrage API, si aucun `User.is_admin=true` existe → créer admin par défaut | Test unitaire : DB vide → admin créé |
| FR-2 | Lecture config via variables d'environnement `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME` | Test : variables manquantes → erreur claire |
| FR-3 | Si variables manquantes + `ADMIN_INTERACTIVE=true` → prompt interactif | Test manuel : stdin → admin créé |
| FR-4 | Admin créé avec : `is_verified=true`, `is_active=true`, `is_admin=true`, `must_change_password=true` | Assertion DB |
| FR-5 | Mot de passe hashé avec bcrypt (via `get_password_hash`) | Vérification hash |
| FR-6 | Log unique au démarrage : `✅ Admin créé : email (ID: uuid)` + avertissement rotation | Capture logs |
| FR-7 | Si admin existe déjà → ne rien faire (idempotent) | Deuxième démarrage = pas de log création |
| FR-8 | Variable `ADMIN_BOOTSTRAP_DISABLED=true` → désactive le bootstrap | Test : variable=true → pas de création |

### 2.2 Non-Functional Requirements

| ID | Requirement | Target |
|----|-------------|--------|
| NFR-1 | Temps ajout démarrage | < 500ms |
| NFR-2 | Aucune régression si DB indisponible | Retry/erreur claire, pas de crash |
| NFR-3 | Mot de passe par défaut fort si non fourni | Min 16 chars, complexité |

---

## 3. Boundaries (Explicit Out of Scope)

| Item | Reason |
|------|--------|
| Interface web pour créer admin | Phase 6 (Dashboard Admin) |
| Multi-admin / rôles granulaires | Phase 6 |
| Invitation codes | Alternative séparée |
| SSO / LDAP | Hors périmètre MVP |
| Rotation auto mot de passe après X jours | Optionnel v2 |

---

## 4. Acceptance Criteria (Definition of Done)

### 4.1 Scénarios de Test

```gherkin
Scenario: Premier démarrage avec variables d'env
  Given Docker compose up sur DB vide
  And ADMIN_EMAIL="admin@test.com" ADMIN_PASSWORD="SecurePass123!" ADMIN_FULL_NAME="Admin Test"
  When API démarre
  Then Un User avec email=admin@test.com, is_admin=true, is_verified=true existe
  And Log contient "✅ Admin créé : admin@test.com"
  And must_change_password = true

Scenario: Démarrage sans admin existant, sans variables d'env
  Given ADMIN_INTERACTIVE=false (défaut)
  When API démarre
  Then Log avertissement "ADMIN_EMAIL/ADMIN_PASSWORD non définis"
  And Aucun admin créé

Scenario: Idempotence - admin existe déjà
  Given Admin déjà en base
  When API redémarre
  Then Aucun log de création
  And Admin inchangé

Scenario: Bootstrap désactivé
  Given ADMIN_BOOTSTRAP_DISABLED=true
  When API démarre
  Then Aucune tentative de création
```

### 4.2 Critères Techniques

- [ ] Code ajouté dans `backend/app/bootstrap.py`
- [ ] Appel dans `lifespan()` de `main.py`
- [ ] Variables documentées dans `.env.example`
- [ ] Tests unitaires : `test_bootstrap_admin.py` (3 tests min)
- [ ] Migration Alembic pour champ `must_change_password` sur `User`
- [ ] Écran forcé changement mot de passe à 1ère connexion (frontend)

---

## 5. Technical Design

### 5.1 Fichiers à Modifier/Créer

| Fichier | Action |
|---------|--------|
| `backend/app/models/user.py` | Ajout champ `must_change_password: Mapped[bool] = mapped_column(Boolean, default=False)` |
| `backend/app/bootstrap.py` | **Nouveau** - Logique bootstrap |
| `backend/app/main.py` | Import + appel `await bootstrap_admin()` dans `lifespan` |
| `backend/alembic/versions/..._add_must_change_password.py` | Migration auto-générée |
| `.env.example` | Variables `ADMIN_EMAIL`, `ADMIN_PASSWORD`, `ADMIN_FULL_NAME`, `ADMIN_INTERACTIVE`, `ADMIN_BOOTSTRAP_DISABLED` |
| `backend/tests/test_bootstrap_admin.py` | **Nouveau** - Tests unitaires |
| `frontend/src/pages/auth/FirstLoginPage.tsx` | **Nouveau** - Écran rotation mot de passe |

### 5.2 Algorithme Bootstrap

```python
async def bootstrap_admin() -> None:
    async with get_session() as db:
        # 1. Vérifier admin existant
        result = await db.execute(select(User).where(User.is_admin == True))
        if result.scalar_one_or_none():
            return
        
        # 2. Lire config
        email = os.getenv("ADMIN_EMAIL")
        password = os.getenv("ADMIN_PASSWORD")
        full_name = os.getenv("ADMIN_FULL_NAME", "Administrateur")
        
        # 3. Fallback interactif
        if not email or not password:
            if os.getenv("ADMIN_INTERACTIVE", "false").lower() == "true":
                email = input("Admin email: ")
                password = input("Admin password: ")
            else:
                logger.warning("admin_bootstrap_skipped", reason="missing_env_vars")
                return
        
        # 4. Validation mot de passe
        if len(password) < 16:
            logger.warning("admin_bootstrap_weak_password", length=len(password))
        
        # 5. Créer admin
        admin = User(
            email=email,
            password_hash=get_password_hash(password),
            full_name=full_name,
            is_verified=True,
            is_active=True,
            is_admin=True,
            must_change_password=True,
        )
        db.add(admin)
        await db.commit()
        await db.refresh(admin)
        
        # 6. Log unique
        logger.info("admin_created", email=admin.email, user_id=str(admin.id))
        print(f"✅ Admin créé : {admin.email} (ID: {admin.id})")
        print("   ⚠️  CHANGEZ LE MOT DE PASSE À LA PREMIÈRE CONNEXION !")
```

### 5.3 Frontend - Première Connexion

```typescript
// Détection must_change_password dans /auth/me
// Redirection vers /first-login si true
// Formulaire : ancien mot de passe + nouveau (2x) + confirmation
// Appel PATCH /auth/me/password
// Reset flag must_change_password = false
```

---

## 6. Security Considerations

| Risque | Mitigation |
|--------|------------|
| Mot de passe par défaut faible | Validation longueur ≥ 16, warning log |
| Variables d'env en clair dans logs | Jamais logger `password`, seulement `email` |
| Admin créé sans le savoir | Log visible + print console explicite |
| Désactivation bootstrap en prod | `ADMIN_BOOTSTRAP_DISABLED=true` |
| Attaque timing sur bootstrap | Requête unique, index unique sur `is_admin` |

---

## 7. Rollback Plan

Si problème détecté :
1. `ADMIN_BOOTSTRAP_DISABLED=true` → redéployer
2. Supprimer admin manuellement : `DELETE FROM users WHERE is_admin=true;`
3. Corriger code → redéployer sans flag

---

## 8. Ambiguity Score

| Dimension | Score (0-1) | Notes |
|-----------|-------------|-------|
| **Functional Clarity** | 0.05 | Requirements précis, scénarios Gherkin |
| **Technical Approach** | 0.05 | Code existant, patterns établis |
| **Boundary Definition** | 0.05 | Out-of-scope explicite |
| **Verification Plan** | 0.05 | 4 scénarios + critères techniques |

**Score Global: 0.05** ✅ **PASSE** (seuil ≤ 0.20)

---

## 9. Sign-off

- [ ] SPEC validée par l'équipe
- [ ] Phase 1 discutée (`/gsd-discuss-phase 1`)
- [ ] Plan détaillé (`/gsd-plan-phase 1`)
- [ ] Exécution (`/gsd-execute-phase 1`)

---

*Generated by GSD Spec Phase - Phase 1 Foundation*