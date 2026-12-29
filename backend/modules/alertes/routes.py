from typing import Optional

from fastapi import APIRouter, Depends, HTTPException

from modules.alertes import repository as repo
from modules.auth.security import admin_or_manager
from modules.llm_alertes.service import enrichir_alertes

# L'authentification (JWT) est appliquée à tout le routeur dans main.py.
router = APIRouter(prefix="/api/alertes", tags=["Alertes"])


@router.get("/")
def get_alertes(resolue: Optional[bool] = None):
    return repo.get_alertes(resolue)


@router.get("/actives")
def get_alertes_actives():
    return repo.get_alertes(resolue=False)


@router.get("/enrichies")
def get_alertes_enrichies():
    return enrichir_alertes()


@router.put("/{alerte_id}/resoudre")
def resoudre_alerte(alerte_id: int):
    if not repo.resoudre_alerte(alerte_id):
        raise HTTPException(status_code=404, detail="Alerte introuvable")
    return {"message": f"Alerte {alerte_id} résolue"}


@router.delete("/{alerte_id}", dependencies=[Depends(admin_or_manager)])
def delete_alerte(alerte_id: int):
    if not repo.delete_alerte(alerte_id):
        raise HTTPException(status_code=404, detail="Alerte introuvable")
    return {"message": f"Alerte {alerte_id} supprimée"}
