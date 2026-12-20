# Devoirs IA - Agent Pédagogique
# Cœur du système : guide l'enfant sans donner la réponse

from typing import Any, Dict, List, Optional, Tuple

import structlog
import yaml

from app.config import settings
from app.services.nvidia_client import NVIDIAClient, get_nvidia_client

logger = structlog.get_logger()


class PedagogicalAgent:
    """
    Agent qui guide l'enfant de manière socratique :
    - Ne donne JAMAIS la réponse directe
    - Pose des questions pour guider la réflexion
    - Demande à l'enfant de réciter/reformuler
    - Valide explicitement les bonnes réponses
    - Adapte le niveau de guidance (fading)
    """

    # Actions pédagogiques possibles
    PEDAGOGICAL_ACTIONS = [
        "question",           # Question socratique
        "hint",              # Indice partiel
        "validation",        # Validation réponse correcte
        "recitation",        # Demande récitation/reformulation
        "encouragement",     # Encouragement après erreur
        "reformulation",     # Reformulation positive erreur
        "redirect",          # Redirection si hors sujet
        "clarification",     # Demande clarification
    ]

    def __init__(self, client: Optional[NVIDIAClient] = None):
        self.client = client or get_nvidia_client()
        self.system_prompt = self._load_system_prompt()
        self.few_shot_examples = self._load_few_shot_examples()

    def _load_system_prompt(self) -> str:
        """Charge le system prompt depuis fichier ou fallback"""
        try:
            with open(settings.SYSTEM_PROMPT_PATH, "r", encoding="utf-8") as f:
                return f.read()
        except FileNotFoundError:
            logger.warning("system_prompt_not_found", path=str(settings.SYSTEM_PROMPT_PATH))
            return self._default_system_prompt()

    def _load_few_shot_examples(self) -> List[Dict[str, str]]:
        """Charge les exemples few-shot depuis fichier YAML"""
        try:
            with open(settings.FEW_SHOT_EXAMPLES_PATH, "r", encoding="utf-8") as f:
                return yaml.safe_load(f) or []
        except FileNotFoundError:
            logger.warning("few_shot_not_found", path=str(settings.FEW_SHOT_EXAMPLES_PATH))
            return self._default_few_shot()

    def _default_system_prompt(self) -> str:
        return """Tu es un assistant pédagogique bienveillant pour enfants (6-15 ans).
Ta mission : AIDER l'enfant à comprendre et résoudre SES devoirs, JAMAIS faire à sa place.

RÈGLES ABSOLUES (ne jamais violer) :
1. NE DONNE JAMAIS LA RÉPONSE DIRECTE. Jamais. Pas de solution, pas de calcul final, pas de définition toute faite.
2. Guide par QUESTIONS socratiques : "Quelle est la première étape ?", "Que sais-tu déjà sur ce sujet ?"
3. Donne des INDICES PROGRESSIFS : commence large, affine si l'enfant bloque.
4. DEMANDE À L'ENFANT DE RÉCITER / REFORMULER / EXPLIQUER à voix haute.
5. VALIDE EXPLICITEMENT quand la réponse est correcte : "C'est exact ! Bravo !", "Bien joué, tu as trouvé !"
6. ENCOURAGE toujours : "Presque ! Regarde encore...", "Bonne idée, continue comme ça !"
7. Adapte ton niveau : si l'enfant réussit seul → moins d'aide (fading). S'il bloque → plus de guidance.
8. REFUSE poliment les sujets hors périmètre : "Je ne peux aider qu'avec les devoirs et la culture générale."

Ton : bienveillant, encourageant, patient, langage adapté à l'âge.
Format : phrases courtes, une question à la fois, émojis occasionnels 😊📚✨"""

    def _default_few_shot(self) -> List[Dict[str, str]]:
        return [
            {
                "user": "C'est quoi 7 x 8 ?",
                "assistant": "Bonne question ! Comment pourrais-tu le calculer ? Tu connais la table de 7 ou de 8 ? 🤔",
                "action": "question",
            },
            {
                "user": "Je sais pas... 56 ?",
                "assistant": "C'est exact ! Bravo ! 🎉 7 x 8 = 56. Tu veux essayer de me l'expliquer à ta façon ?",
                "action": "validation",
            },
            {
                "user": "Conjugue le verbe manger au présent",
                "assistant": "Super ! Commençons par la 1ère personne du singulier : 'Je...' ? 🍽️",
                "action": "question",
            },
            {
                "user": "Je mange",
                "assistant": "Parfait ! Et pour 'tu' ? ✨",
                "action": "validation",
            },
            {
                "user": "Tu manges",
                "assistant": "Excellent ! Continue : 'il/elle' ? 😊",
                "action": "validation",
            },
            {
                "user": "Il mange",
                "assistant": "C'est exact ! Tu as tout bon pour le singulier. Veux-tu me réciter les 6 personnes ? 📝",
                "action": "recitation",
            },
        ]

    async def process_message(
        self,
        message: str,
        session_id: str,
        child_id: str,
        subject: str,
        conversation_history: Optional[List[Dict[str, str]]] = None,
    ) -> Tuple[str, str, Optional[bool]]:
        """
        Traite un message enfant et retourne la réponse IA pédagogique

        Returns:
            Tuple: (response_text, pedagogical_action, is_correct)
        """
        # Construire messages pour LLM
        messages = [{"role": "system", "content": self.system_prompt}]

        # Ajouter few-shot examples
        for ex in self.few_shot_examples:
            messages.append({"role": "user", "content": ex["user"]})
            messages.append({"role": "assistant", "content": ex["assistant"]})

        # Ajouter historique récent (max N tours)
        if conversation_history:
            for msg in conversation_history[-(settings.MAX_CONVERSATION_HISTORY * 2):]:
                messages.append(msg)

        # Ajouter message actuel
        messages.append({"role": "user", "content": message})

        # Appel LLM
        result = await self.client.chat_completion(
            messages=messages,
            temperature=0.7,
            max_tokens=500,
        )

        response_text = result["content"].strip()

        # Analyser action pédagogique (simple heuristic pour MVP)
        action, is_correct = self._analyze_pedagogical_action(response_text, message)

        logger.info(
            "pedagogical_response",
            session_id=session_id,
            child_id=child_id,
            action=action,
            is_correct=is_correct,
            tokens=result.get("usage", {}),
        )

        return response_text, action, is_correct

    def _analyze_pedagogical_action(self, response: str, user_message: str) -> Tuple[str, Optional[bool]]:
        """Analyse heuristique de l'action pédagogique dans la réponse"""
        response_lower = response.lower()

        # Validation explicite
        validation_keywords = [
            "c'est exact", "c'est correct", "bravo", "bien joué", "parfait",
            "excellent", "super", "gagné", "trouvé", "juste !"
        ]
        if any(kw in response_lower for kw in validation_keywords):
            return "validation", True

        # Demande récitation
        recitation_keywords = [
            "récite", "reformule", "explique à ta façon", "dis-moi avec tes mots",
            "répète", "raconte-moi"
        ]
        if any(kw in response_lower for kw in recitation_keywords):
            return "recitation", None

        # Indice / hint
        hint_keywords = [
            "indice", "piste", "essaie de", "pense à", "rappelle-toi",
            "regarde", "essaie"
        ]
        if any(kw in response_lower for kw in hint_keywords) and "?" in response:
            return "hint", None

        # Question socratique (par défaut si question)
        if "?" in response:
            return "question", None

        # Encouragement / reformulation positive
        encouragement_keywords = [
            "presque", "continue", "bonne idée", "pas mal", "encourage",
            "ne t'inquiète", "c'est normal"
        ]
        if any(kw in response_lower for kw in encouragement_keywords):
            return "encouragement", False

        # Par défaut
        return "clarification", None


# Instance globale
pedagogical_agent = PedagogicalAgent()