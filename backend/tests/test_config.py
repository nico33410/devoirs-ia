# Devoirs IA - Tests Config (réglages LLM configurables via .env)

import pytest

from app.config import Settings

JWT_64 = "test-secret-key-for-testing-only-64-chars-minimum-length-required"


def _settings(**overrides) -> Settings:
    """Settings minimaux valides (bootstrap admin désactivé pour simplifier)."""
    defaults = dict(
        ENVIRONMENT="test",
        LLM_API_KEY="test-key",
        JWT_SECRET=JWT_64,
        ADMIN_BOOTSTRAP_DISABLED=True,
        DATABASE_URL="sqlite+aiosqlite:///:memory:",
        REDIS_URL="redis://localhost:6379/1",
    )
    defaults.update(overrides)
    return Settings(**defaults)


def test_llm_max_tokens_default():
    """LLM_MAX_TOKENS vaut 3000 par défaut (validé par expérience A/B, G-2-2)."""
    assert _settings().LLM_MAX_TOKENS == 3000


def test_llm_max_tokens_override():
    """LLM_MAX_TOKENS est surchargeable (ex. 2500 pour énoncés très complexes)."""
    assert _settings(LLM_MAX_TOKENS=2500).LLM_MAX_TOKENS == 2500


def test_llm_max_tokens_rejects_too_small():
    """LLM_MAX_TOKENS < 256 → refusé (budget trop étroit pour un usage réel)."""
    with pytest.raises(ValueError):
        _settings(LLM_MAX_TOKENS=100)


def test_llm_temperature_default_and_override():
    """LLM_TEMPERATURE vaut 0.7 par défaut, surchargeable dans [0, 2]."""
    assert _settings().LLM_TEMPERATURE == 0.7
    assert _settings(LLM_TEMPERATURE=0.3).LLM_TEMPERATURE == 0.3


def test_llm_temperature_rejects_out_of_bounds():
    """LLM_TEMPERATURE hors [0, 2] → ValidationError (sous-classe de ValueError)."""
    with pytest.raises(ValueError):
        _settings(LLM_TEMPERATURE=3.0)
