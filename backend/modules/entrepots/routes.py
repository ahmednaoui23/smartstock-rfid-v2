from fastapi import APIRouter, Query

from modules.entrepots import repository as repo

router = APIRouter(prefix="/api/entrepots", tags=["Entrepots"])


@router.get("/")
def get_entrepots():
    return repo.get_entrepots()


@router.get("/{nom_entrepot}/articles")
def get_articles_entrepot(nom_entrepot: str):
    return repo.get_articles(nom_entrepot)


@router.get("/{nom_entrepot}/mouvements")
def get_mouvements_entrepot(nom_entrepot: str, limit: int = Query(50, ge=1, le=1000)):
    return repo.get_mouvements(nom_entrepot, limit)


@router.get("/{nom_entrepot}/stats")
def get_stats_entrepot(nom_entrepot: str):
    return repo.get_stats(nom_entrepot)
