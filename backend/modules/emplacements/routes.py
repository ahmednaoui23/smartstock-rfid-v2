from fastapi import APIRouter
from modules.emplacements import repository as repo

router = APIRouter(prefix="/api/emplacements", tags=["Emplacements"])


@router.get("/")
def get_zones():
    return repo.get_all_zones()


@router.get("/{zone}")
def get_articles_zone(zone: str):
    return repo.get_articles_par_zone(zone)
