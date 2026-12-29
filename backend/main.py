"""SmartStock RFID — point d'entrée de l'API (FastAPI)."""
import asyncio
import os
from contextlib import asynccontextmanager

import uvicorn
from fastapi import Depends, FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware

from modules.alertes.routes import router as alertes_router
from modules.articles.routes import router as articles_router
from modules.auth import repository as auth_repo
from modules.auth.routes import router as auth_router
from modules.auth.security import get_current_user, hash_password
from modules.dashboard.routes import router as dashboard_router
from modules.emplacements.routes import router as emplacements_router
from modules.entrepots.routes import router as entrepots_router
from modules.historique.routes import router as historique_router
from modules.ingestion.bootstrap import build_ingestion
from modules.llm_query.routes import router as llm_query_router
from modules.realtime.routes import router as realtime_router
from modules.simulation.routes import router as simulation_router
from shared.config import (
    AUTO_MIGRATE, BACKEND_HOST, BACKEND_PORT, CORS_ORIGINS, ENABLE_TEST_ROUTES,
)
from shared.database import apply_schema, close_pool, ping
from shared.logger import get_logger
from shared.websocket_manager import ws_manager

log = get_logger("main")
COMPTES_DEMO = ("admin", "manager", "operateur1")


def _bootstrap_admin() -> None:
    username = os.getenv("INITIAL_ADMIN_USERNAME", "").strip()
    password = os.getenv("INITIAL_ADMIN_PASSWORD", "").strip()
    if username and password and not auth_repo.get_user(username):
        auth_repo.create_user(username, hash_password(password), "admin")
        log.info("Compte administrateur initial créé : %s", username)

    # Ne désactive rien automatiquement, mais signale les comptes de démonstration.
    for demo in COMPTES_DEMO:
        if demo != username and auth_repo.get_user(demo):
            log.warning("Compte de démonstration actif : %r — désactivez-le (DELETE /api/auth/users/{id})", demo)
    if not auth_repo.get_all_users():
        log.warning("Aucun utilisateur : définissez INITIAL_ADMIN_USERNAME et INITIAL_ADMIN_PASSWORD")


@asynccontextmanager
async def lifespan(app: FastAPI):
    ws_manager.set_loop(asyncio.get_running_loop())
    if AUTO_MIGRATE:
        apply_schema()
    _bootstrap_admin()

    listener = build_ingestion()
    listener.start()
    if not ENABLE_TEST_ROUTES:
        log.info("Routes /api/test/* désactivées")
    log.info("SmartStock RFID prêt — docs : http://localhost:%s/docs", BACKEND_PORT)
    yield
    listener.stop()
    close_pool()


app = FastAPI(
    title="SmartStock RFID — DIVA",
    description="Gestion de stock industriel avec traçabilité RFID et assistant IA",
    version="2.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=CORS_ORIGINS,
    allow_credentials=False,      # authentification par en-tête Bearer, pas de cookies
    allow_methods=["*"],
    allow_headers=["*"],
)

# --- Routes publiques --------------------------------------------------------
app.include_router(auth_router)          # /login public ; le reste est protégé route par route
app.include_router(realtime_router)      # WebSocket : le JWT est vérifié à la connexion


@app.get("/api/health", tags=["Santé"])
def health():
    if not ping():
        raise HTTPException(status_code=503, detail="Base de données injoignable")
    return {"status": "ok", "simulation": ENABLE_TEST_ROUTES}


# --- Routes protégées : JWT obligatoire pour tout le routeur ----------------
protected = [Depends(get_current_user)]
for router in (
    articles_router, alertes_router, entrepots_router, historique_router,
    emplacements_router, llm_query_router, dashboard_router,
):
    app.include_router(router, dependencies=protected)

if ENABLE_TEST_ROUTES:
    app.include_router(simulation_router)    # admin uniquement (dépendance du routeur)


if __name__ == "__main__":
    uvicorn.run("main:app", host=BACKEND_HOST, port=BACKEND_PORT, reload=False)
