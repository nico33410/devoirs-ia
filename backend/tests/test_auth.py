# Devoirs IA - Tests Auth (change-password)
# Teste l'endpoint POST /auth/change-password : succes et echec mot de passe actuel incorrect.

import pytest
from fastapi import HTTPException
from sqlalchemy import select

from app.models.user import User
from app.api.v1.auth import (
    change_password,
    ChangePasswordRequest,
    verify_password,
    get_password_hash,
)


@pytest.mark.asyncio
async def test_change_password_success(db_session):
    """Mot de passe actuel correct -> 204 (pas d'exception), hash mis a jour, must_change_password=False."""
    # Creer un utilisateur avec un mot de passe connu
    user = User(
        email="user@test.com",
        password_hash=get_password_hash("CurrentPass123!"),
        full_name="Test User",
        is_active=True,
        is_verified=True,
        must_change_password=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    user_id = user.id

    # Relire l'utilisateur dans une nouvelle session (meme fichier DB)
    # Note: db_session est la même session (fixture function scope)
    result = await db_session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()

    request = ChangePasswordRequest(
        current_password="CurrentPass123!",
        new_password="NewSecurePass456!",
        confirm_password="NewSecurePass456!",
    )

    # Appel direct de l'endpoint : 204 = pas de retour, pas d'exception
    await change_password(request=request, current_user=user, db=db_session)

    # Verifier que le flag est mis a jour
    assert user.must_change_password is False

    # Verifier que le nouveau mot de passe fonctionne et l'ancien ne fonctionne plus
    assert verify_password("NewSecurePass456!", user.password_hash)
    assert not verify_password("CurrentPass123!", user.password_hash)


@pytest.mark.asyncio
async def test_change_password_wrong_current_password(db_session):
    """Mot de passe actuel incorrect -> HTTPException 400, mot de passe inchangé."""
    user = User(
        email="user2@test.com",
        password_hash=get_password_hash("CurrentPass123!"),
        full_name="Test User 2",
        is_active=True,
        is_verified=True,
        must_change_password=False,
    )
    db_session.add(user)
    await db_session.commit()
    await db_session.refresh(user)
    user_id = user.id

    result = await db_session.execute(select(User).where(User.id == user_id))
    user = result.scalar_one()

    request = ChangePasswordRequest(
        current_password="WrongPassword123!",
        new_password="NewSecurePass456!",
        confirm_password="NewSecurePass456!",
    )

    with pytest.raises(HTTPException) as exc_info:
        await change_password(request=request, current_user=user, db=db_session)

    assert exc_info.value.status_code == 400
    assert "incorrect" in exc_info.value.detail.lower()

    # Verifier que le mot de passe n'a pas change
    assert verify_password("CurrentPass123!", user.password_hash)
    assert not verify_password("NewSecurePass456!", user.password_hash)
