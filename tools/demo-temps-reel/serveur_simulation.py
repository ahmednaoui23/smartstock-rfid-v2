# -*- coding: utf-8 -*-
"""
Serveur de simulation temps réel — SmartStock RFID
-----------------------------------------------------
Génère un flux continu d'événements (mouvements de stock, alertes,
mises à jour de quantités) et les diffuse à tous les clients connectés
via WebSocket. Aucune base de données requise : les données sont
générées en mémoire, ce qui permet de lancer le tableau de bord de
façon totalement autonome, sans dépendre du backend PostgreSQL/MQTT.

Lancement :
    pip install -r requirements.txt
    uvicorn serveur_simulation:app --reload --port 8010

Le tableau de bord se connecte ensuite sur ws://localhost:8010/ws/flux
"""

import asyncio
import json
import random
from datetime import datetime, date, timedelta
from typing import List

from fastapi import FastAPI, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware

app = FastAPI(title="SmartStock RFID — Simulateur temps réel")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

# ---------------------------------------------------------------------------
# Référentiel des articles (repris et enrichi depuis le générateur du backend)
# ---------------------------------------------------------------------------

LIBELLES_TYPE = {
    "matiere_premiere": "Matière première",
    "composant": "Composant",
    "consommable": "Consommable",
}

articles: List[dict] = [
    {
        "uid_tag": "A1B2C3D4", "nom": "Bobine coton bleu", "type": "matiere_premiere",
        "quantite_actuelle": 15, "quantite_par_tag": 1, "seuil_min": 3,
        "zone": "Zone réception", "date_peremption": date.today() + timedelta(days=90),
    },
    {
        "uid_tag": "B2C3D4E5", "nom": "Carton boutons PVC", "type": "composant",
        "quantite_actuelle": 8, "quantite_par_tag": 1, "seuil_min": 2,
        "zone": "Zone réception", "date_peremption": None,
    },
    {
        "uid_tag": "C3D4E5F6", "nom": "Rouleau tissu polyester", "type": "matiere_premiere",
        "quantite_actuelle": 20, "quantite_par_tag": 2, "seuil_min": 5,
        "zone": "Zone production", "date_peremption": date.today() + timedelta(days=5),
    },
    {
        "uid_tag": "D4E5F6A7", "nom": "Fil synthétique rouge", "type": "matiere_premiere",
        "quantite_actuelle": 6, "quantite_par_tag": 1, "seuil_min": 4,
        "zone": "Zone réception", "date_peremption": None,
    },
    {
        "uid_tag": "E5F6A7B8", "nom": "Étiquettes thermiques", "type": "consommable",
        "quantite_actuelle": 100, "quantite_par_tag": 10, "seuil_min": 20,
        "zone": "Zone expédition", "date_peremption": date.today() + timedelta(days=180),
    },
    {
        "uid_tag": "F6A7B8C9", "nom": "Bobine fil blanc", "type": "matiere_premiere",
        "quantite_actuelle": 12, "quantite_par_tag": 1, "seuil_min": 3,
        "zone": "Zone production", "date_peremption": None,
    },
    {
        "uid_tag": "A7B8C9D0", "nom": "Colle textile", "type": "consommable",
        "quantite_actuelle": 9, "quantite_par_tag": 1, "seuil_min": 5,
        "zone": "Zone réception", "date_peremption": date.today() + timedelta(days=3),
    },
    {
        "uid_tag": "B8C9D0E1", "nom": "Fermetures éclair 20cm", "type": "composant",
        "quantite_actuelle": 34, "quantite_par_tag": 2, "seuil_min": 10,
        "zone": "Zone production", "date_peremption": None,
    },
    {
        "uid_tag": "C9D0E1F2", "nom": "Cartons d'expédition", "type": "consommable",
        "quantite_actuelle": 47, "quantite_par_tag": 5, "seuil_min": 15,
        "zone": "Zone expédition", "date_peremption": None,
    },
]


def calculer_statut(article: dict) -> str:
    if article["quantite_actuelle"] <= 0:
        return "hors_stock"
    if article["quantite_actuelle"] <= article["seuil_min"]:
        return "stock_bas"
    return "en_stock"


for a in articles:
    a["statut"] = calculer_statut(a)

compteurs_jour = {"entrees": 0, "sorties": 0, "mouvements": 0}
alertes_actives: List[dict] = []
_id_mouvement = 0
_id_alerte = 0


def article_public(a: dict) -> dict:
    """Représentation d'un article avec libellés en français, sans les
    noms de colonnes bruts de la base de données."""
    return {
        "identifiant": a["uid_tag"],
        "designation": a["nom"],
        "categorie": LIBELLES_TYPE.get(a["type"], a["type"]),
        "quantiteActuelle": a["quantite_actuelle"],
        "seuilAlerte": a["seuil_min"],
        "zone": a["zone"],
        "statut": a["statut"],
        "datePeremption": a["date_peremption"].isoformat() if a["date_peremption"] else None,
    }


def calculer_kpis() -> dict:
    total = len(articles)
    en_stock = sum(1 for a in articles if a["statut"] != "hors_stock")
    critiques = sum(1 for a in articles if a["statut"] in ("stock_bas", "hors_stock"))
    return {
        "totalArticles": total,
        "articlesEnStock": en_stock,
        "articlesCritiques": critiques,
        "alertesActives": len(alertes_actives),
        "mouvementsAujourdHui": compteurs_jour["mouvements"],
        "entreesAujourdHui": compteurs_jour["entrees"],
        "sortiesAujourdHui": compteurs_jour["sorties"],
    }


# ---------------------------------------------------------------------------
# Gestion des connexions WebSocket
# ---------------------------------------------------------------------------

class GestionnaireConnexions:
    def __init__(self):
        self.connexions: List[WebSocket] = []

    async def connecter(self, ws: WebSocket):
        await ws.accept()
        self.connexions.append(ws)

    def deconnecter(self, ws: WebSocket):
        if ws in self.connexions:
            self.connexions.remove(ws)

    async def diffuser(self, message: dict):
        data = json.dumps(message, default=str, ensure_ascii=False)
        morts = []
        for ws in self.connexions:
            try:
                await ws.send_text(data)
            except Exception:
                morts.append(ws)
        for ws in morts:
            self.deconnecter(ws)


gestionnaire = GestionnaireConnexions()


# ---------------------------------------------------------------------------
# Boucle de simulation
# ---------------------------------------------------------------------------

async def generer_evenement():
    """Produit un mouvement de stock réaliste et les alertes associées."""
    global _id_mouvement, _id_alerte

    article = random.choice(articles)
    en_stock = article["quantite_actuelle"] > 0

    # Une sortie n'est possible que si l'article a du stock.
    type_mouvement = random.choices(
        ["ENTREE", "SORTIE"],
        weights=[0.45, 0.55] if en_stock else [1.0, 0.0],
    )[0]

    quantite = article["quantite_par_tag"] * random.choice([1, 1, 1, 2])

    if type_mouvement == "SORTIE":
        quantite = min(quantite, article["quantite_actuelle"])
        article["quantite_actuelle"] -= quantite
        compteurs_jour["sorties"] += 1
    else:
        article["quantite_actuelle"] += quantite
        compteurs_jour["entrees"] += 1

    compteurs_jour["mouvements"] += 1
    ancien_statut = article["statut"]
    article["statut"] = calculer_statut(article)

    _id_mouvement += 1
    mouvement = {
        "type": "mouvement",
        "donnees": {
            "id": _id_mouvement,
            "identifiantArticle": article["uid_tag"],
            "designation": article["nom"],
            "typeMouvement": type_mouvement,
            "quantite": quantite,
            "zone": article["zone"],
            "horodatage": datetime.now().isoformat(timespec="seconds"),
        },
    }
    await gestionnaire.diffuser(mouvement)

    # Génère une alerte quand un article franchit un seuil à la baisse.
    if article["statut"] in ("stock_bas", "hors_stock") and ancien_statut == "en_stock":
        _id_alerte += 1
        gravite = "critique" if article["statut"] == "hors_stock" else "avertissement"
        message = (
            f"Rupture de stock : {article['nom']}"
            if article["statut"] == "hors_stock"
            else f"Seuil minimal atteint : {article['nom']} ({article['quantite_actuelle']} restants)"
        )
        alerte = {
            "id": _id_alerte,
            "identifiantArticle": article["uid_tag"],
            "designation": article["nom"],
            "gravite": gravite,
            "message": message,
            "horodatage": datetime.now().isoformat(timespec="seconds"),
        }
        alertes_actives.append(alerte)
        await gestionnaire.diffuser({"type": "alerte", "donnees": alerte})

    # Résout automatiquement une alerte si l'article repasse au-dessus du seuil.
    if article["statut"] == "en_stock":
        avant = len(alertes_actives)
        alertes_actives[:] = [al for al in alertes_actives if al["identifiantArticle"] != article["uid_tag"]]
        if len(alertes_actives) != avant:
            await gestionnaire.diffuser({"type": "resolution_alerte", "donnees": {"identifiantArticle": article["uid_tag"]}})

    await gestionnaire.diffuser({
        "type": "maj_article",
        "donnees": article_public(article),
    })


async def boucle_simulation():
    while True:
        await asyncio.sleep(random.uniform(0.8, 2.5))
        if gestionnaire.connexions:
            await generer_evenement()


async def boucle_kpis():
    while True:
        await asyncio.sleep(4)
        if gestionnaire.connexions:
            await gestionnaire.diffuser({"type": "indicateurs", "donnees": calculer_kpis()})


@app.on_event("startup")
async def demarrage():
    asyncio.create_task(boucle_simulation())
    asyncio.create_task(boucle_kpis())


@app.get("/")
def racine():
    return {
        "message": "SmartStock RFID — Simulateur temps réel",
        "websocket": "ws://localhost:8010/ws/flux",
    }


@app.websocket("/ws/flux")
async def flux_temps_reel(websocket: WebSocket):
    await gestionnaire.connecter(websocket)
    try:
        # État initial : liste des articles + indicateurs courants.
        await websocket.send_text(json.dumps({
            "type": "etat_initial",
            "donnees": {
                "articles": [article_public(a) for a in articles],
                "indicateurs": calculer_kpis(),
            },
        }, ensure_ascii=False))

        while True:
            await websocket.receive_text()
    except WebSocketDisconnect:
        gestionnaire.deconnecter(websocket)


if __name__ == "__main__":
    import uvicorn
    uvicorn.run("serveur_simulation:app", host="0.0.0.0", port=8010, reload=False)
