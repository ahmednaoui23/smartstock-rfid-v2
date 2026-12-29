from fastapi import APIRouter, HTTPException
from pydantic import BaseModel, Field

from modules.llm_query import repository as repo
from shared.llm_gateway import LLMIndisponible, appel_llm
from shared.logger import get_logger

log = get_logger("llm_query")
router = APIRouter(prefix="/api/llm", tags=["LLM"])

SYSTEM_PROMPT = (
    "Tu es un assistant intelligent spécialisé en gestion de stock industriel textile "
    "(Usine DIVA, Tunisie). Réponds en français, de façon concise et utile, "
    "basé uniquement sur les données fournies."
)

QUESTIONS_SUGGESTIONS = [
    "Quels articles sont en rupture de stock ?",
    "Combien de mouvements ont eu lieu aujourd'hui ?",
    "Quels articles approchent de leur date de péremption ?",
    "Quel est l'article avec le stock le plus bas ?",
    "Donne-moi un résumé de l'état du stock actuel.",
    "Quelles zones de l'entrepôt ont le plus d'articles ?",
]


class QuestionRequest(BaseModel):
    question: str = Field(min_length=1, max_length=1000)


@router.post("/question")
def poser_question(req: QuestionRequest):
    messages = [
        {"role": "system", "content": SYSTEM_PROMPT},
        {"role": "user", "content": f"{repo.get_contexte_stock()}\n\nQuestion : {req.question}"},
    ]
    try:
        reponse = appel_llm(messages, max_tokens=500)
    except LLMIndisponible as e:
        log.error("LLM indisponible : %s", e)
        raise HTTPException(status_code=503, detail="Assistant IA indisponible (vérifiez la clé API).")
    return {"question": req.question, "reponse": reponse}


@router.get("/suggestions")
def get_suggestions():
    return {"suggestions": QUESTIONS_SUGGESTIONS}
