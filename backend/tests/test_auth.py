# Devoirs IA - Tests Auth
# change-password (succès/échec) + reset-password (lien email+token,
# liaison token↔email, usage unique, expiration)

import re
from datetime import datetime, timedelta, timezone
from urllib.parse import unquote

import pytest
from fastapi import HTTPException
from sqlalchemy import select

import app.api.v1.auth as auth_module
from app.api.v1.auth import (
    ChangePasswordRequest,
    ForgotPasswordRequest,
    ResetPasswordRequest,
    change_password,
    forgot_password,
    get_password_hash,
    reset_password,
    verify_password,
)
from app.models.user import User

# --- Helpers ------------------------------------------------------------------


async def _capture_reset_emails(monkeypatch) -> list:
    """Remplace l'envoi SMTP par une capture en mémoire des messages."""
    sent: list = []

    async def fake_send(message, **kwargs):
        sent.append(message)

    monkeypatch.setattr(auth_module.aiosmtplib, "send", fake_send)
    return sent


def _extract_token(body: str) -> str:
    """Extrait le token du lien de réinitialisation (regex souple)."""
    match = re.search(r"reset-password\?token=([^&\s]+)", body)
    assert match is not None, f"Aucun lien de reset dans l'email : {body}"
    return match.group(1)


def _extract_reset_link(body: str) -> tuple:
    """Extrait (token, email) du lien — le lien DOIT porter les deux."""
    match = re.search(r"reset-password\?token=([^&\s]+)&email=([^&\s]+)", body)
    assert match is not None, f"Lien de reset sans token+email : {body}"
    return match.group(1), unquote(match.group(2))


def _make_user(session, email: str) -> User:
    user = User(
        email=email,
        password_hash=get_password_hash("CurrentPass123!"),
        full_name=f"Test {email}",
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    return user


# --- change-password ----------------------------------------------------------


@pytest.mark.asyncio
async def test_change_password_success(db_session):
    """Mot de passe actuel correct -> 204 (pas d'exception), hash mis a jour, must_change_password=False."""
    # db_session est une factory, créer la session
    session = db_session()

    # Creer un utilisateur avec un mot de passe connu
    user = User(
        email="user@test.com",
        password_hash=get_password_hash("CurrentPass123!"),
        full_name="Test User",
        is_active=True,
        is_verified=True,
        must_change_password=False,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)
    user_id = user.id

    # Relire l'utilisateur
    result = await session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()

    request = ChangePasswordRequest(
        current_password="CurrentPass123!",
        new_password="NewSecurePass456!",
        confirm_password="NewSecurePass456!",
    )

    # Appel direct de l'endpoint : 204 = pas de retour, pas d'exception
    await change_password(request=request, current_user=user, db=session)

    # Verifier que le flag est mis a jour
    assert user.must_change_password is False

    # Verifier que le nouveau mot de passe fonctionne et l'ancien ne fonctionne plus
    assert verify_password("NewSecurePass456!", user.password_hash)
    assert not verify_password("CurrentPass123!", user.password_hash)

    await session.close()


@pytest.mark.asyncio
async def test_change_password_wrong_current_password(db_session):
    """Mot de passe actuel incorrect -> HTTPException 400, mot de passe inchangé."""
    session = db_session()

    user = User(
        email="user2@test.com",
        password_hash=get_password_hash("CurrentPass123!"),
        full_name="Test User 2",
        is_active=True,
        is_verified=True,
        must_change_password=False,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    result = await session.execute(select(User).where(User.email == "user2@test.com"))
    user = result.scalar_one()

    request = ChangePasswordRequest(
        current_password="WrongPassword123!",
        new_password="NewSecurePass456!",
        confirm_password="NewSecurePass456!",
    )

    with pytest.raises(HTTPException) as exc_info:
        await change_password(request=request, current_user=user, db=session)

    assert exc_info.value.status_code == 400
    assert "incorrect" in exc_info.value.detail.lower()

    # Verifier que le mot de passe n'a pas change
    assert verify_password("CurrentPass123!", user.password_hash)
    assert not verify_password("NewSecurePass456!", user.password_hash)

    await session.close()


# --- reset-password -----------------------------------------------------------


@pytest.mark.asyncio
async def test_forgot_password_link_contains_token_and_email(db_session, monkeypatch):
    """
    Régression : le lien du mail doit contenir token ET email.
    Le frontend les lit depuis l'URL (searchParams) ; sans email dans le
    lien, le reset échoue en 422 « value is not a valid email address ».
    """
    session = db_session()
    _make_user(session, "reset@test.com")
    await session.commit()

    sent = await _capture_reset_emails(monkeypatch)
    await forgot_password(
        request=ForgotPasswordRequest(email="reset@test.com"), db=session
    )

    assert len(sent) == 1, "Aucun email de réinitialisation généré"
    token, email_in_link = _extract_reset_link(sent[0].get_content())
    assert email_in_link == "reset@test.com"

    # Le reset complet fonctionne avec les valeurs du lien
    await reset_password(
        request=ResetPasswordRequest(
            email=email_in_link,
            token=token,
            new_password="NewSecurePass456!",
            confirm_password="NewSecurePass456!",
        ),
        db=session,
    )
    user = (
        await session.execute(select(User).where(User.email == "reset@test.com"))
    ).scalar_one()
    assert verify_password("NewSecurePass456!", user.password_hash)
    assert user.reset_token_hash is None  # token à usage unique
    await session.close()


@pytest.mark.asyncio
async def test_reset_token_bound_to_its_email(db_session, monkeypatch):
    """
    Sécurité : un token émis pour l'email A ne réinitialise que le compte A.
    Test crucial : BOB possède lui aussi un token valide — utiliser le token
    d'ALICE sur BOB doit échouer (le hash bcrypt ne correspond pas).
    """
    session = db_session()
    user_a = _make_user(session, "alice@test.com")
    user_b = _make_user(session, "bob@test.com")
    await session.commit()

    sent = await _capture_reset_emails(monkeypatch)

    # ALICE puis BOB demandent chacun un lien (token distinct)
    await forgot_password(
        request=ForgotPasswordRequest(email="alice@test.com"), db=session
    )
    token_a = _extract_token(sent[-1].get_content())
    await forgot_password(
        request=ForgotPasswordRequest(email="bob@test.com"), db=session
    )
    token_b = _extract_token(sent[-1].get_content())
    assert token_a != token_b

    # Le token d'ALICE refusé sur le compte BOB (qui a son propre token)
    with pytest.raises(HTTPException) as exc:
        await reset_password(
            request=ResetPasswordRequest(
                email="bob@test.com",
                token=token_a,
                new_password="HackPass123!",
                confirm_password="HackPass123!",
            ),
            db=session,
        )
    assert exc.value.status_code == 400

    # Même session = mêmes instances : les objets sont à jour après les commits
    assert verify_password(
        "CurrentPass123!", user_b.password_hash
    ), "Le mot de passe de BOB a changé alors que le token d'ALICE a été utilisé !"

    # Le token de BOB fonctionne sur BOB
    await reset_password(
        request=ResetPasswordRequest(
            email="bob@test.com",
            token=token_b,
            new_password="BobNewPass123!",
            confirm_password="BobNewPass123!",
        ),
        db=session,
    )

    # Et le token d'ALICE fonctionne toujours sur ALICE (lié ≠ invalidé)
    await reset_password(
        request=ResetPasswordRequest(
            email="alice@test.com",
            token=token_a,
            new_password="AliceNewPass123!",
            confirm_password="AliceNewPass123!",
        ),
        db=session,
    )
    assert verify_password("AliceNewPass123!", user_a.password_hash)
    assert verify_password("BobNewPass123!", user_b.password_hash)
    assert not verify_password("CurrentPass123!", user_a.password_hash)
    await session.close()


@pytest.mark.asyncio
async def test_reset_token_single_use(db_session, monkeypatch):
    """Un token ne permet qu'UNE réinitialisation ; une nouvelle demande
    en génère un nouveau et l'ancien reste mort."""
    session = db_session()
    # Garder la référence : lâchée, l'instance peut être GC et rechargée
    # de SQLite (datetime naïf) — le test resterait déterministe des deux
    # côtés grâce à la normalisation tz dans l'endpoint.
    u = _make_user(session, "once@test.com")
    await session.commit()

    sent = await _capture_reset_emails(monkeypatch)
    await forgot_password(
        request=ForgotPasswordRequest(email="once@test.com"), db=session
    )
    token = _extract_token(sent[-1].get_content())

    request = ResetPasswordRequest(
        email="once@test.com",
        token=token,
        new_password="NewSecurePass456!",
        confirm_password="NewSecurePass456!",
    )
    await reset_password(request=request, db=session)
    assert u.reset_token_hash is None  # token nettoyé après usage

    # Second usage du même token → refusé
    with pytest.raises(HTTPException) as exc:
        await reset_password(request=request, db=session)
    assert exc.value.status_code == 400

    # Nouvelle demande → nouveau token ; l'ancien (et la requête rejouée) reste refusé
    await forgot_password(
        request=ForgotPasswordRequest(email="once@test.com"), db=session
    )
    with pytest.raises(HTTPException) as exc_old:
        await reset_password(request=request, db=session)
    assert exc_old.value.status_code == 400
    await session.close()


@pytest.mark.asyncio
async def test_reset_token_expired(db_session, monkeypatch):
    """Un token de plus d'une heure est refusé (« Token expiré »)."""
    session = db_session()
    _make_user(session, "expired@test.com")
    await session.commit()

    sent = await _capture_reset_emails(monkeypatch)
    await forgot_password(
        request=ForgotPasswordRequest(email="expired@test.com"), db=session
    )
    token = _extract_token(sent[-1].get_content())

    user = (
        await session.execute(select(User).where(User.email == "expired@test.com"))
    ).scalar_one()
    # Expire le token manuellement (2h dans le passé)
    user.reset_token_expires = datetime.now(timezone.utc) - timedelta(hours=2)
    await session.commit()

    with pytest.raises(HTTPException) as exc:
        await reset_password(
            request=ResetPasswordRequest(
                email="expired@test.com",
                token=token,
                new_password="NewSecurePass456!",
                confirm_password="NewSecurePass456!",
            ),
            db=session,
        )
    assert exc.value.status_code == 400
    assert "expiré" in exc.value.detail.lower()
    await session.close()
