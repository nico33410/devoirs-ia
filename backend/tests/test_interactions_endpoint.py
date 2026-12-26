# Devoirs IA - Tests d'intégration endpoint Interactions (SSE streaming)
# Tâche 2.22 : POST /api/v1/interactions/text/stream doit répondre en
# text/event-stream avec les tokens, persister l'interaction IA, mettre à
# jour les compteurs de session, et JAMAIS fuiter les détails internes
# en cas de panne du fournisseur LLM.

import uuid

import pytest
from httpx import ASGITransport, AsyncClient
from sqlalchemy import select

from app.api.v1.auth import get_current_user
from app.api.v1.interactions import get_llm_adapter, get_pedagogical_agent
from app.main import app
from app.models.child import Child
from app.models.interaction import Interaction, InteractionSource
from app.models.session import Session, SessionStatus, Subject
from app.models.user import User

# Tokens simulés du fournisseur LLM (streaming)
MOCK_TOKENS = ["Bonjour", " !", " Quelle", " est", " ta", " question", " ?"]
FULL_RESPONSE = "".join(MOCK_TOKENS)


class MockStreamAdapter:
    """Adaptateur LLM mocké : émet des tokens comme le vrai fournisseur."""

    async def stream_completion(self, messages, temperature=0.7, max_tokens=500):
        for token in MOCK_TOKENS:
            yield {"content": token}


class MockFailingAdapter:
    """Adaptateur qui casse en milieu de flux (panne fournisseur simulée)."""

    async def stream_completion(self, messages, temperature=0.7, max_tokens=500):
        yield {"content": "Bonjour"}
        raise RuntimeError("interne: clé API invalide DETAIL-PRIVE")


class MockAgent:
    """Agent pédagogique mocké (mode streaming : build + finalize)."""

    def build_messages(self, message, session_id, child_id, subject):
        return [
            {"role": "system", "content": "system de test"},
            {"role": "user", "content": message},
        ]

    def finalize_stream(self, message, session_id, child_id, subject, full_response):
        return ("question", None)


async def _create_active_session(db_session, email: str) -> tuple:
    """Crée user + enfant + session ACTIVE en base ; retourne (user, session_id)."""
    session = db_session()
    user = User(
        email=email,
        password_hash="hash-inutile-pour-test",
        full_name="Test SSE",
        is_active=True,
        is_verified=True,
    )
    session.add(user)
    await session.commit()
    await session.refresh(user)

    child = Child(parent_id=user.id, first_name="EnfantTest", age=8)
    session.add(child)
    await session.commit()
    await session.refresh(child)

    study_session = Session(
        child_id=child.id,
        subject=Subject.MATHEMATIQUES,
        status=SessionStatus.ACTIVE,
    )
    session.add(study_session)
    await session.commit()
    await session.refresh(study_session)
    return user, str(study_session.id)


def _override_deps(user, adapter) -> None:
    """Surcharge auth + agent + adaptateur LLM du endpoint SSE."""
    app.dependency_overrides[get_current_user] = lambda: user
    app.dependency_overrides[get_pedagogical_agent] = lambda: MockAgent()
    app.dependency_overrides[get_llm_adapter] = lambda: adapter


def _clear_overrides() -> None:
    for dep in (get_current_user, get_pedagogical_agent, get_llm_adapter):
        app.dependency_overrides.pop(dep, None)


async def _post_stream(session_id: str, message: str) -> str:
    """POST sur /interactions/text/stream ; retourne le corps complet du flux."""
    transport = ASGITransport(app=app)
    async with AsyncClient(transport=transport, base_url="http://test") as client:
        async with client.stream(
            "POST",
            "/api/v1/interactions/text/stream",
            json={"session_id": session_id, "message": message},
        ) as response:
            assert response.status_code == 200
            assert response.headers["content-type"].startswith("text/event-stream")
            body = ""
            async for chunk in response.aiter_text():
                body += chunk
            return body


@pytest.mark.asyncio
async def test_sse_stream_returns_tokens_and_done(db_session):
    """2.22 : le endpoint répond text/event-stream avec les tokens + [DONE]."""
    user, study_session_id = await _create_active_session(
        db_session, "sse-ok@example.com"
    )
    _override_deps(user, MockStreamAdapter())
    try:
        body = await _post_stream(study_session_id, "Combien font 7 x 8 ?")
    finally:
        _clear_overrides()

    # Chaque token émis dans un événement SSE
    for token in MOCK_TOKENS:
        assert f"data: {token}" in body, f"token manquant dans le flux : {token!r}"
    # Fin propre du flux
    assert "data: [DONE]" in body


@pytest.mark.asyncio
async def test_sse_stream_persists_interaction_and_counters(db_session):
    """L'interaction IA est persistée (réponse complète + action) et compteurs MAJ."""
    user, study_session_id = await _create_active_session(
        db_session, "sse-persist@example.com"
    )
    _override_deps(user, MockStreamAdapter())
    try:
        await _post_stream(study_session_id, "Combien font 7 x 8 ?")
    finally:
        _clear_overrides()

    session = db_session()
    sid = uuid.UUID(study_session_id)
    result = await session.execute(
        select(Interaction).where(Interaction.session_id == sid)
    )
    interactions = list(result.scalars().all())
    child_inputs = [i for i in interactions if i.source == InteractionSource.CHILD]
    ai_outputs = [i for i in interactions if i.source == InteractionSource.AI]
    assert len(child_inputs) == 1
    assert child_inputs[0].input_text == "Combien font 7 x 8 ?"
    assert len(ai_outputs) == 1
    assert ai_outputs[0].output_text == FULL_RESPONSE
    assert ai_outputs[0].pedagogical_action == "question"

    result = await session.execute(select(Session).where(Session.id == sid))
    study = result.scalar_one()
    assert study.total_interactions == 2


@pytest.mark.asyncio
async def test_sse_stream_error_does_not_leak_internals(db_session):
    """Panne fournisseur en milieu de flux : [ERROR] générique, pas de détails internes."""
    user, study_session_id = await _create_active_session(
        db_session, "sse-err@example.com"
    )
    _override_deps(user, MockFailingAdapter())
    try:
        body = await _post_stream(study_session_id, "Combien font 7 x 8 ?")
    finally:
        _clear_overrides()

    assert "data: [ERROR]" in body
    assert "DETAIL-PRIVE" not in body
    assert "clé API invalide" not in body
