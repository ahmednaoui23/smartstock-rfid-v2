"""Passerelle LLM : Groq en priorité, OpenAI en repli."""
import requests

from shared.config import GROQ_API_KEY, GROQ_MODEL, OPENAI_API_KEY, OPENAI_MODEL
from shared.logger import get_logger

log = get_logger("llm_gateway")

GROQ_URL = "https://api.groq.com/openai/v1/chat/completions"
OPENAI_URL = "https://api.openai.com/v1/chat/completions"
TIMEOUT_SECONDS = 15


class LLMIndisponible(Exception):
    """Aucun fournisseur LLM n'a pu répondre (clé absente, quota, réseau...)."""


def _appel(url: str, api_key: str, model: str, messages: list, max_tokens: int) -> str:
    response = requests.post(
        url,
        headers={"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"},
        json={"model": model, "messages": messages, "max_tokens": max_tokens},
        timeout=TIMEOUT_SECONDS,
    )
    response.raise_for_status()
    return response.json()["choices"][0]["message"]["content"]


def appel_llm(messages: list, max_tokens: int = 1000) -> str:
    erreurs = []
    if GROQ_API_KEY:
        try:
            return _appel(GROQ_URL, GROQ_API_KEY, GROQ_MODEL, messages, max_tokens)
        except Exception as e:
            log.warning("Groq a échoué (%s), tentative OpenAI", e)
            erreurs.append(f"Groq: {e}")
    if OPENAI_API_KEY:
        try:
            return _appel(OPENAI_URL, OPENAI_API_KEY, OPENAI_MODEL, messages, max_tokens)
        except Exception as e:
            log.error("OpenAI a échoué (%s)", e)
            erreurs.append(f"OpenAI: {e}")
    if not erreurs:
        raise LLMIndisponible("Aucune clé API LLM configurée (GROQ_API_KEY / OPENAI_API_KEY)")
    raise LLMIndisponible(" | ".join(erreurs))
