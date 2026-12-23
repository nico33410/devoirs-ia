# Devoirs IA - Infrastructure Pédagogique - Adaptateur NVIDIA

from typing import Any, List, Optional

from app.domain.pedagogical.ports import PedagogicalLLMPort
from app.services.nvidia_client import NVIDIAClient, get_nvidia_client


class NVIDIAAdapter(PedagogicalLLMPort):
    """
    Adaptateur entre le port PedagogicalLLMPort et le client NVIDIA existant.

    Responsabilité unique : appeler le LLM NVIDIA NIM et retourner le résultat
    sous forme de dictionnaire avec une clé "content".
    """

    def __init__(self, client: Optional[NVIDIAClient] = None) -> None:
        self._client = client or get_nvidia_client()

    async def chat_completion(
        self,
        messages: List[dict],
        temperature: float = 0.7,
        max_tokens: int = 500,
        stream: bool = False,
    ) -> dict:
        """
        Appel chat completion via NVIDIA NIM.

        Args:
            messages: Liste de messages [{"role": "...", "content": "..."}]
            temperature: Créativité (0.0-1.0)
            max_tokens: Longueur max de la réponse
            stream: Si True, active le streaming (SSE)

        Returns:
            Dict avec au moins une clé "content" contenant la réponse texte.
            Si stream=True, retourne un générateur async (géré par l'appelant).
        """
        result = await self._client.chat_completion(
            messages=messages,
            temperature=temperature,
            max_tokens=max_tokens,
            stream=stream,
        )
        return result
