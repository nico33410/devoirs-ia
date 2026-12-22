# Devoirs IA - Client NVIDIA NIM
# Wrapper autour du client OpenAI-compatible pour NVIDIA

from typing import Any, AsyncGenerator, Dict, List, Optional
import json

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

    # JSON Schema for moderation response - enforces structured output
    MODERATION_SCHEMA = {
        "type": "object",
        "properties": {
            "flagged": {"type": "boolean"},
            "categories": {
                "type": "object",
                "properties": {
                    "sexual": {"type": "boolean"},
                    "drugs": {"type": "boolean"},
                    "alcohol": {"type": "boolean"},
                    "harassment": {"type": "boolean"},
                    "violence": {"type": "boolean"},
                    "self_harm": {"type": "boolean"},
                    "radicalization": {"type": "boolean"},
                    "other": {"type": "boolean"},
                },
                "required": ["sexual", "drugs", "alcohol", "harassment", "violence", "self_harm", "radicalization", "other"],
                "additionalProperties": False,
            },
            "level": {"type": "string", "enum": ["low", "medium", "high"]},
            "confidence": {"type": "number", "minimum": 0.0, "maximum": 1.0},
            "explanation": {"type": "string", "maxLength": 500},
        },
        "required": ["flagged", "categories", "level", "confidence", "explanation"],
        "additionalProperties": False,
    }

    async def moderate_content(
        self,
        text: str,
        context: str = "",
    ) -> Dict[str, Any]:
        """
        Modération de contenu via LLM-as-judge
        Utilise un prompt spécialisé pour détecter contenus à risque
        FAIL-CLOSED: retourne flagged=True en cas d'erreur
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
- other: autre contenu inapproprié

Réponds UNIQUEMENT en JSON valide selon le schema fourni.

Contexte éducatif (biologie, histoire, littérature) = PAS d'alerte si pertinent."""

        messages = [
            {"role": "system", "content": system_prompt},
            {"role": "user", "content": f"Contexte: {context}\n\nTexte à analyser: {text}"},
        ]

        try:
            # Try structured output first (function calling / JSON schema)
            response = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                temperature=0.1,  # Déterministe pour modération
                max_tokens=500,
                response_format={
                    "type": "json_schema",
                    "json_schema": {
                        "name": "moderation_result",
                        "strict": True,
                        "schema": self.MODERATION_SCHEMA,
                    },
                },
            )

            # Parse structured output
            content = response.choices[0].message.content
            return json.loads(content)

        except Exception as e:
            # Check if the error is due to unsupported structured output
            # Fall back to standard completion with strict prompt
            logger.warning("moderation_structured_output_failed", error=str(e), model=self.model)
            
            try:
                response = await self.client.chat.completions.create(
                    model=self.model,
                    messages=messages,
                    temperature=0.1,
                    max_tokens=500,
                )

                result = response.choices[0].message.content
                
                # Parse and validate JSON manually
                parsed = json.loads(result)
                
                # Validate required fields
                required_fields = ["flagged", "categories", "level", "confidence", "explanation"]
                for field in required_fields:
                    if field not in parsed:
                        raise ValueError(f"Missing required field: {field}")
                
                # Validate categories
                required_categories = ["sexual", "drugs", "alcohol", "harassment", "violence", "self_harm", "radicalization", "other"]
                for cat in required_categories:
                    if cat not in parsed.get("categories", {}):
                        parsed.setdefault("categories", {})[cat] = False
                
                # Validate level
                if parsed.get("level") not in ("low", "medium", "high"):
                    parsed["level"] = "medium"
                
                # Validate confidence
                conf = parsed.get("confidence", 0.5)
                if not isinstance(conf, (int, float)) or not (0.0 <= conf <= 1.0):
                    parsed["confidence"] = 0.5
                
                return parsed

            except json.JSONDecodeError as e:
                logger.error("moderation_json_parse_error", raw=result.get("content", "") if 'result' in locals() else "", error=str(e))
                # FAIL-CLOSED: return flagged=True on parse error
                return self._fail_closed_moderation("Erreur parsing JSON modération")
            except Exception as e:
                logger.error("moderation_validation_error", error=str(e))
                # FAIL-CLOSED: return flagged=True on any validation error
                return self._fail_closed_moderation("Erreur validation modération")

    def _fail_closed_moderation(self, reason: str) -> Dict[str, Any]:
        """Retourne un résultat de modération FAIL-CLOSED (flagged=True)"""
        return {
            "flagged": True,
            "categories": {
                "sexual": False,
                "drugs": False,
                "alcohol": False,
                "harassment": False,
                "violence": False,
                "self_harm": False,
                "radicalization": False,
                "other": True,
            },
            "level": "high",
            "confidence": 1.0,
            "explanation": f"Modération échouée (fail-closed): {reason}",
        }


# Instance globale
nvidia_client = NVIDIAClient()