# Devoirs IA - Infrastructure Pédagogique - Analyseur d'action

from typing import List, Optional, Tuple

from app.domain.pedagogical.ports import PedagogicalActionAnalyzerPort
from app.domain.pedagogical.types import PedagogicalAction


class PedagogicalActionAnalyzer(PedagogicalActionAnalyzerPort):
    """
    Analyse une réponse LLM pour en extraire l'action pédagogique et
    déterminer si la réponse de l'enfant est correcte.

    Heuristiques basées sur des mots-clés et motifs dans le texte de réponse.
    """

    # Mots-clés indiquant une validation explicite de bonne réponse
    _VALIDATION_KEYWORDS: List[str] = [
        "c'est exact",
        "c'est correct",
        "bravo",
        "bien joué",
        "parfait",
        "excellent",
        "gagné",
        "trouvé",
        "juste !",
        "tu as trouvé",
        "c'est ça",
        "c'est bien",
    ]

    # Mots-clés indiquant une demande de récitation / reformulation
    _RECITATION_KEYWORDS: List[str] = [
        "récite",
        "reformule",
        "explique à ta façon",
        "dis-moi avec tes mots",
        "répète",
        "raconte-moi",
        "avec tes propres mots",
    ]

    # Mots-clés indiquant un indice / hint
    _HINT_KEYWORDS: List[str] = [
        "indice",
        "piste",
        "essaie de",
        "pense à",
        "rappelle-toi",
        "regarde",
        "essaie",
        "commence par",
        "quelle est la première",
    ]

    # Mots-clés indiquant un encouragement / reformulation positive
    _ENCOURAGEMENT_KEYWORDS: List[str] = [
        "presque",
        "continue",
        "bonne idée",
        "pas mal",
        "ne t'inquiète",
        "c'est normal",
        "tu y es presque",
        "bonne tentative",
    ]

    # Mots-clés indiquant un refus / redirection hors périmètre
    _REDIRECT_KEYWORDS: List[str] = [
        "je ne peux pas aider",
        "hors périmètre",
        "ce n'est pas mon rôle",
        "je ne fais pas",
        "pas un devoir",
        "je ne peux pas répondre",
        "ce n'est pas de mon ressort",
    ]

    # Mots-clés indiquant une question socratique (guidage)
    _SOCRATIC_KEYWORDS: List[str] = [
        "quelle est",
        "comment",
        "pourquoi",
        "quel",
        "quelle",
        "quels",
        "quelles",
        "où",
        "quand",
        "qui",
        "que",
        "qu'",
        "?",
    ]

    def analyze(
        self, response_text: str, user_message: str
    ) -> Tuple[PedagogicalAction, Optional[bool]]:
        """
        Analyse une réponse LLM pour en extraire l'action pédagogique.

        Args:
            response_text: Texte de la réponse générée par le LLM
            user_message: Message de l'enfant qui a déclenché la réponse

        Returns:
            Tuple: (action, is_correct)
                - action: PédagogicalAction identifiée
                - is_correct: True si validation explicite, False si encouragement
                  après erreur, None sinon (indéterminé)
        """
        response_lower = response_text.lower()

        # 1. Validation explicite (priorité haute)
        if any(kw in response_lower for kw in self._VALIDATION_KEYWORDS):
            return PedagogicalAction.VALIDATION, True

        # 2. Demande de récitation / reformulation
        if any(kw in response_lower for kw in self._RECITATION_KEYWORDS):
            return PedagogicalAction.RECITATION, None

        # 3. Refus / redirection hors périmètre
        if any(kw in response_lower for kw in self._REDIRECT_KEYWORDS):
            return PedagogicalAction.REDIRECT, None

        # 4. Question socratique (point d'interrogation + mots-clés de questionnement)
        if "?" in response_text and any(
            kw in response_lower for kw in self._SOCRATIC_KEYWORDS
        ):
            return PedagogicalAction.QUESTION, None

        # 5. Indice / hint (mots-clés d'indice + point d'interrogation)
        if (
            any(kw in response_lower for kw in self._HINT_KEYWORDS)
            and "?" in response_text
        ):
            return PedagogicalAction.HINT, None

        # 6. Encouragement / reformulation positive après erreur
        if any(kw in response_lower for kw in self._ENCOURAGEMENT_KEYWORDS):
            return PedagogicalAction.ENCOURAGEMENT, False

        # 7. Par défaut : clarification
        return PedagogicalAction.CLARIFICATION, None
