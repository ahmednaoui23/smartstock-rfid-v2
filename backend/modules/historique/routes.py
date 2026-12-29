from typing import Optional

from fastapi import APIRouter, Query

from modules.historique import repository as repo

router = APIRouter(prefix="/api/mouvements", tags=["Historique"])


@router.get("/")
def lister_mouvements(uid_tag: Optional[str] = None, limit: int = Query(100, ge=1, le=1000)):
    return repo.get_mouvements(uid_tag, limit)


@router.get("/recent")
def mouvements_recents(limit: int = Query(10, ge=1, le=100)):
    return repo.get_recent(limit)


@router.get("/stats/jour")
def stats_par_jour(nb_jours: int = Query(7, ge=1, le=365)):
    return repo.get_stats_par_jour(nb_jours)


@router.get("/stats/semaine")
def stats_par_semaine():
    return repo.get_stats_par_semaine()
