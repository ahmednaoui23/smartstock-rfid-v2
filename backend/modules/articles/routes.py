from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from modules.articles import repository as repo
from modules.articles.models import ArticleUpdate
from modules.auth.security import admin_or_manager

# L'authentification (JWT) est appliquée à tout le routeur dans main.py.
router = APIRouter(prefix="/api/articles", tags=["Articles"])


@router.get("/")
def lister_articles(entrepot: Optional[str] = None, statut: Optional[str] = None):
    return repo.get_all(entrepot, statut)


@router.get("/stock-bas")
def articles_stock_bas():
    return repo.get_stock_bas()


@router.get("/hors-stock")
def articles_hors_stock():
    return repo.get_hors_stock()


@router.get("/{uid_tag}")
def detail_article(uid_tag: str):
    article = repo.get_by_uid(uid_tag)
    if not article:
        raise HTTPException(status_code=404, detail="Article non trouvé")
    return article


@router.put("/{uid_tag}", dependencies=[Depends(admin_or_manager)])
def modifier_article(uid_tag: str, update: ArticleUpdate):
    champs = update.model_dump(exclude_none=True)
    if not champs:
        raise HTTPException(status_code=422, detail="Aucun champ à modifier")
    if not repo.get_by_uid(uid_tag):
        raise HTTPException(status_code=404, detail="Article non trouvé")
    repo.update(uid_tag, champs)
    return repo.get_by_uid(uid_tag)
