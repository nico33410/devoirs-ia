# Devoirs IA - Infrastructure Pédagogique - Adaptateur LLM (OpenAI-compatible)

from typing import Any, AsyncGenerator, Dict, List, Optional

from app.domain.pedagogical.ports import PedagogicalLLMPort
from app.services.llm_client import LLMClient, get_llm_client


class OpenAICompatibleAdapter(PedagogicalLLMPort):
    """
    Adaptateur entre le port PedagogicalLLMPort et le client LLM
    (tout fournisseur compatible OpenAI : NVIDIA NIM, OpenRouter, Ollama...).

    Responsabilité unique : traduire les appels du port vers LLMClient
    (chat completé ou streaming) et retourner des dictionnaires.
    """

    def __init__(self, client: Optional[LLMClient] = None) -> None:
        # get_llm_client() retourne un LLMClient (haut niveau), singleton.
        self._client = client or get_llm_client()

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500,
    ) -> Dict[str, Any]:
        """Appel chat completion complet via le fournisseur LLM."""
        return await self._client.chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        )

    async def stream_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 500,
    ) -> AsyncGenerator[Dict[str, Any], None]:
        """Appel chat completion streaming via le fournisseur LLM (chunks SSE)."""
        async for chunk in self._client.stream_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
        ):
            yield chunk
