"""Enrichissement des alertes actives par le LLM (explication + recommandation)."""
import json
import re

from modules.alertes import repository as repo
from shared.config import LLM_MAX_ALERTES
from shared.llm_gateway import LLMIndisponible, appel_llm
from shared.logger import get_logger

log = get_logger("llm_alertes")

SYSTEM_PROMPT = (
    "Tu es expert en gestion de stock textile industriel. Pour chaque alerte, génère en JSON "
    "avec 'explication' et 'recommandation' (max 2 phrases chacun). Réponds UNIQUEMENT en JSON valide."
)


def _extraire_json(texte: str) -> dict:
    """Tolère une réponse entourée de ```json ... ```."""
    propre = re.sub(r"^```(?:json)?\s*|\s*```$", "", texte.strip())
    return json.loads(propre)


def enrichir_alertes() -> list:
    resultat = []
    for alerte in repo.get_alertes_avec_contexte(LLM_MAX_ALERTES):
        user_msg = (
            f"Article: {alerte['nom']}\nAlerte: {alerte['type_alerte']}\nMessage: {alerte['message']}\n"
            f"Quantité: {alerte['quantite_actuelle']}\nSeuil: {alerte['seuil_min']}\n"
            f"Mouvements 7j: {alerte['mouvements_7j']}"
        )
        messages = [{"role": "system", "content": SYSTEM_PROMPT}, {"role": "user", "content": user_msg}]
        try:
            brut = appel_llm(messages, max_tokens=200)
            try:
                enrichissement = _extraire_json(brut)
            except (ValueError, TypeError):
                enrichissement = {"explication": brut, "recommandation": ""}
        except LLMIndisponible as e:
            log.warning("LLM indisponible pour l'alerte %s : %s", alerte["id"], e)
            enrichissement = {"explication": alerte["message"], "recommandation": "Analyse IA indisponible."}

        resultat.append({
            **dict(alerte),
            "explication_llm": enrichissement.get("explication", ""),
            "recommandation_llm": enrichissement.get("recommandation", ""),
        })
    return resultat
