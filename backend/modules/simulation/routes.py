"""Outils de démonstration (sans ESP32). Réservés aux administrateurs et désactivables
en production avec ENABLE_TEST_ROUTES=false."""
from typing import Optional

from fastapi import APIRouter, Depends, HTTPException, Query
from paho.mqtt import publish as mqtt_publish

from modules.auth.models import TokenData
from modules.auth.security import admin_only
from modules.ingestion.service import ENTREPOT_DEFAUT, UID_PATTERN
from modules.simulation import repository as repo
from shared.config import MQTT_BROKER, MQTT_PORT, TOPIC_RAW
from shared.logger import get_logger

log = get_logger("simulation")
router = APIRouter(prefix="/api/test", tags=["Test / Simulation"], dependencies=[Depends(admin_only)])


@router.post("/generer-stock")
def generer_stock():
    articles = repo.generer_stock()
    return {"message": f"{len(articles)} articles créés", "articles": articles}


@router.post("/generer-scan")
def simuler_scan(
    uid_tag: Optional[str] = Query(None, description="UID (8 hex). Vide = article aléatoire"),
    mode: Optional[str] = Query(None, pattern="^(ENTREE|SORTIE)$"),
    current_user: TokenData = Depends(admin_only),
):
    uid = (uid_tag or "").upper() or repo.uid_aleatoire_existant()
    if not uid:
        raise HTTPException(status_code=409, detail="Aucun article en base : générez d'abord le stock")
    if not UID_PATTERN.match(uid):
        raise HTTPException(status_code=422, detail="UID invalide (8 caractères hexadécimaux attendus)")

    # Même format que le lecteur physique : le scan est attribué à l'utilisateur connecté.
    payload = f"{uid}:{mode or ''}:{current_user.username}:{ENTREPOT_DEFAUT}"
    try:
        mqtt_publish.single(TOPIC_RAW, payload, hostname=MQTT_BROKER, port=MQTT_PORT, client_id="simulation-api")
    except OSError as e:
        log.error("Broker MQTT injoignable : %s", e)
        raise HTTPException(status_code=503, detail=f"Broker MQTT injoignable ({MQTT_BROKER}:{MQTT_PORT})")
    return {"message": f"Scan simulé pour UID {uid} par {current_user.username}"}


@router.delete("/reset")
def reset_base():
    repo.reset_base()
    return {"message": "Base de données réinitialisée (articles, mouvements, alertes)"}
