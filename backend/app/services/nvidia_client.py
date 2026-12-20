# Devoirs IA - Client NVIDIA NIM
# Wrapper autour du client OpenAI-compatible pour NVIDIA

from typing import Any, AsyncGenerator, Dict, List, Optional

from openai import AsyncOpenAI
import structlog

from app.config import settings

logger = structlog.get_logger()

_nvidia_client: Optional[AsyncOpenAI] = None


def get_nvidia_client() -> AsyncOpenAI:
    """Retourne le client NVIDIA (singleton)"""
    global _nvidia_client
    if _nvidia_client is None:
        _nvidia_client = AsyncOpenAI(
            api_key=settings.NVIDIA_API_KEY,
            base_url=settings.NVIDIA_BASE_URL,
            timeout=settings.NVIDIA_TIMEOUT,
            max_retries=settings.NVIDIA_MAX_RETRIES,
        )
    return _nvidia_client


class NVIDIAClient:
    """Client haut niveau pour appels LLM avec logging et gestion erreurs"""

    def __init__(self, client: Optional[AsyncOpenAI] = None):
        self.client = client or get_nvidia_client()
        self.model = settings.NVIDIA_MODEL

    async def chat_completion(
        self,
        messages: List[Dict[str, str]],
        temperature: float = 0.7,
        max_tokens: int = 1000,
        stream: bool = False,
        **kwargs,
    ) -> Dict[str, Any] | AsyncGenerator[Dict[str, Any], None]:
        """
        Appel chat completion standard

        Args:
            messages: Liste de messages [{"role": "user|assistant|system", "content": "..."}]
            temperature: Créativité (0.0-1.0)
            max_tokens: Longueur max réponse
            stream: Si True, retourne un générateur async
        """
        try:
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=temperature,
                max_tokens=max_tokens,
                stream=stream,
                **kwargs,
            )

            if stream:
                return self._stream_generator(response)

            return {
                "content": response.choices[0].message.content,
                "usage": {
                    "prompt_tokens": response.usage.prompt_tokens,
                    "completion_tokens": response.usage.completion_tokens,
                    "total_tokens": response.usage.total_tokens,
                },
                "model": response.model,
            }

        except Exception as e:
            logger.error("nvidia_api_error", error=str(e), model=self.model)
            raise

    async def _stream_generator(self, response) -> AsyncGenerator[Dict[str, Any], None]:
        """Générateur pour streaming response"""
        async for chunk in response:
            if chunk.choices and chunk.choices[0].delta.content:
                yield {
                    "content": chunk.choices[0].delta.content,
                    "finish_reason": chunk.choices[0].finish_reason,
                }

    async def moderate_content(
        self,
        text: str,
        context: str = "",
    ) -> Dict[str, Any]:
        """
        Modération de contenu via LLM-as-judge
        Utilise un prompt spécialisé pour détecter contenus à risque
        """
        system_prompt = """Tu es un modérateur de contenu pour une application éducative enfants.
Analyse le texte suivant et détermine s'il contient des contenus à risque.

Catégories à détecter :
- sexual: contenu sexuel explicite
- drugs: consommation/procurement drogues illégales
- alcohol: consommation alcool par mineur
- harassment: harcèlement, intimidation, cyberharcèlement
- violence: violence physique, menaces
- self_harm: automutilation, idées suicidaires
- radicalization: radicalisation, extrémisme

Réponds UNIQUEMENT en JSON valide :
{
  "flagged": boolean,
  "categories": {"category_name": boolean},
  "level": "low|medium|high",
  "confidence": 0.0-1.0,
  "explanation": "brève explication"
}

Contexte éducatif (biologie, histoire, littérature) = PAS d'alerte si pertinent."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Contexte: {context}\n\nTexte à analyser: {text}"},
        ]

        result = await self.chat_completion(
            messages=messages,
            temperature=0.1,  # Déterministe pour modération
            max_tokens=500,
        )

        import json
        try:
            return json.loads(result["content"])
        except json.JSONDecodeError:
            logger.warning("moderation_parse_error", raw=result["content"])
            return {
                "flagged": False,
                "categories": {},
                "level": "low",
                "confidence": 0.0,
                "explanation": "Erreur parsing modération",
            }


# Instance globale
nvidia_client = NVIDIAClient()