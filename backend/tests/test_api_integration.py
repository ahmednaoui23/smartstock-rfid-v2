"""Tests d'intégration : API complète + PostgreSQL réel (voir conftest.py)."""
from datetime import date

import pytest
from fastapi.testclient import TestClient
from starlette.websockets import WebSocketDisconnect

pytestmark = pytest.mark.integration

ADMIN = {"username": "admin_test", "password": "AdminTest#2026"}


@pytest.fixture(scope="module")
def client():
    from main import app
    from shared.database import apply_schema, execute_query

    apply_schema()
    for table in ("alertes", "mouvements", "articles", "utilisateurs"):
        execute_query(f"DELETE FROM {table}")
    with TestClient(app) as c:         # déclenche le lifespan (création de l'admin initial)
        yield c


def login(client, username, password) -> dict:
    r = client.post("/api/auth/login", json={"username": username, "password": password})
    assert r.status_code == 200, r.text
    return {"Authorization": f"Bearer {r.json()['access_token']}"}


@pytest.fixture(scope="module")
def admin(client):
    return login(client, **ADMIN)


@pytest.fixture(scope="module")
def users(client, admin):
    """Un manager et un opérateur, créés par l'admin."""
    out = {}
    for name, role in (("manager1", "manager"), ("oper1", "operateur")):
        r = client.post("/api/auth/register", headers=admin,
                        json={"username": name, "password": "Password#2026", "role": role})
        assert r.status_code == 201, r.text
        out[name] = {"id": r.json()["id"], "headers": login(client, name, "Password#2026")}
    return out


def test_health(client):
    r = client.get("/api/health")
    assert r.status_code == 200 and r.json()["status"] == "ok"


# ---- authentification --------------------------------------------------------

def test_login_mauvais_mot_de_passe(client):
    r = client.post("/api/auth/login", json={"username": "admin_test", "password": "faux"})
    assert r.status_code == 401


def test_login_utilisateur_inconnu(client):
    r = client.post("/api/auth/login", json={"username": "nobody", "password": "x"})
    assert r.status_code == 401


@pytest.mark.parametrize("path", [
    "/api/articles/", "/api/alertes/", "/api/alertes/actives", "/api/dashboard/",
    "/api/entrepots/", "/api/mouvements/", "/api/emplacements/", "/api/llm/suggestions", "/api/auth/me",
])
def test_routes_protegees_sans_token(client, path):
    assert client.get(path).status_code == 401


def test_token_invalide_rejete(client):
    r = client.get("/api/articles/", headers={"Authorization": "Bearer n.importe.quoi"})
    assert r.status_code == 401


def test_register_sans_token_refuse(client):
    r = client.post("/api/auth/register", json={"username": "hacker", "password": "Password#2026", "role": "admin"})
    assert r.status_code == 401


def test_register_par_operateur_refuse(client, users):
    r = client.post("/api/auth/register", headers=users["oper1"]["headers"],
                    json={"username": "hacker", "password": "Password#2026", "role": "admin"})
    assert r.status_code == 403


def test_register_validation(client, admin):
    bad = [
        {"username": "ab", "password": "Password#2026"},                       # nom trop court
        {"username": "valide", "password": "court"},                           # mot de passe faible
        {"username": "valide", "password": "Password#2026", "role": "root"},   # rôle inconnu
    ]
    for body in bad:
        assert client.post("/api/auth/register", headers=admin, json=body).status_code == 422


def test_register_doublon(client, admin, users):
    r = client.post("/api/auth/register", headers=admin, json={"username": "oper1", "password": "Password#2026"})
    assert r.status_code == 409


# ---- autorisations par rôle -------------------------------------------------

def seed_article(uid="A1B2C3D4", qte=5, seuil=2, peremption=None):
    from shared.database import execute_query
    execute_query(
        "INSERT INTO articles (uid_tag, nom, type, quantite_actuelle, quantite_par_tag, seuil_min, date_peremption)"
        " VALUES (%s, 'Bobine test', 'matiere_premiere', %s, 1, %s, %s)"
        " ON CONFLICT (uid_tag) DO UPDATE SET quantite_actuelle = EXCLUDED.quantite_actuelle",
        (uid, qte, seuil, peremption),
    )


def test_modification_article_reservee_manager_admin(client, users, admin):
    seed_article()
    body = {"nom": "Bobine renommée"}
    assert client.put("/api/articles/A1B2C3D4", json=body, headers=users["oper1"]["headers"]).status_code == 403
    r = client.put("/api/articles/A1B2C3D4", json=body, headers=users["manager1"]["headers"])
    assert r.status_code == 200 and r.json()["nom"] == "Bobine renommée"
    assert client.put("/api/articles/A1B2C3D4", json={}, headers=admin).status_code == 422
    assert client.put("/api/articles/A1B2C3D4", json={"seuil_min": -1}, headers=admin).status_code == 422
    assert client.put("/api/articles/FFFFFFFF", json=body, headers=admin).status_code == 404


def test_routes_test_reservees_admin(client, users, admin):
    for who in ("oper1", "manager1"):
        h = users[who]["headers"]
        assert client.delete("/api/test/reset", headers=h).status_code == 403
        assert client.post("/api/test/generer-stock", headers=h).status_code == 403
    assert client.post("/api/test/generer-stock", headers=admin).status_code == 200


def test_suppression_alerte_reservee_manager_admin(client, users, admin):
    from shared.database import execute_query
    aid = execute_query(
        "INSERT INTO alertes (uid_tag, type_alerte, message) VALUES ('A1B2C3D4', 'stock_min', 'test') RETURNING id",
        fetch_one=True)["id"]
    assert client.put(f"/api/alertes/{aid}/resoudre", headers=users["oper1"]["headers"]).status_code == 200
    assert client.delete(f"/api/alertes/{aid}", headers=users["oper1"]["headers"]).status_code == 403
    assert client.delete(f"/api/alertes/{aid}", headers=users["manager1"]["headers"]).status_code == 200
    assert client.delete(f"/api/alertes/{aid}", headers=admin).status_code == 404


def test_validation_parametres_requete(client, admin):
    assert client.get("/api/mouvements/stats/jour?nb_jours=0", headers=admin).status_code == 422
    assert client.get("/api/mouvements/stats/jour?nb_jours=1;DROP", headers=admin).status_code == 422
    assert client.get("/api/mouvements/?limit=999999", headers=admin).status_code == 422
    assert client.get("/api/mouvements/stats/jour?nb_jours=30", headers=admin).status_code == 200


def test_endpoints_de_lecture(client, admin):
    seed_article()
    for path in ("/api/articles/", "/api/articles/stock-bas", "/api/articles/hors-stock", "/api/alertes/",
                 "/api/dashboard/", "/api/entrepots/", "/api/entrepots/Entrepot%20Principal/stats",
                 "/api/emplacements/", "/api/mouvements/recent", "/api/mouvements/stats/semaine"):
        r = client.get(path, headers=admin)
        assert r.status_code == 200, (path, r.text)
    kpis = client.get("/api/dashboard/", headers=admin).json()
    assert {"total_articles", "alertes_actives", "mouvements_aujourd_hui"} <= kpis.keys()
    assert client.get("/api/articles/FFFFFFFF", headers=admin).status_code == 404


def test_assistant_ia_sans_cle_renvoie_503(client, admin):
    r = client.post("/api/llm/question", json={"question": "Résumé du stock ?"}, headers=admin)
    assert r.status_code == 503


# ---- WebSocket --------------------------------------------------------------

def test_websocket_sans_token_refuse(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/scans"):
            pass


def test_websocket_token_invalide_refuse(client):
    with pytest.raises(WebSocketDisconnect):
        with client.websocket_connect("/ws/scans?token=bidon"):
            pass


def test_websocket_avec_token_valide(client, admin):
    token = admin["Authorization"].split()[1]
    with client.websocket_connect(f"/ws/scans?token={token}") as ws:
        ws.send_text("ping")
        from shared.websocket_manager import ws_manager
        assert len(ws_manager.active_connections) == 1


# ---- pipeline de scan avec les vrais adaptateurs PostgreSQL ----------------

def test_pipeline_scan_postgres(client):
    from modules.ingestion.adapters import (
        PostgresAlerteStore, PostgresArticleStore, PostgresOperateurDirectory,
    )
    from modules.ingestion.service import Scan, TraiterScan
    from shared.database import execute_query
    from tests.fakes import FakePublisher

    seed_article(uid="CAFE0001", qte=2, seuil=2)
    pub = FakePublisher()
    uc = TraiterScan(PostgresArticleStore(), PostgresAlerteStore(), PostgresOperateurDirectory(), pub)

    r1 = uc.executer(Scan(uid="CAFE0001", mode_force="SORTIE", operateur="manager1"))
    r2 = uc.executer(Scan(uid="CAFE0001", mode_force="SORTIE", operateur="manager1"))
    assert r1.event["quantite_actuelle"] == 1 and r2.event["quantite_actuelle"] == 0

    art = execute_query("SELECT * FROM articles WHERE uid_tag = 'CAFE0001'", fetch_one=True)
    assert float(art["quantite_actuelle"]) == 0 and art["statut"] == "hors_stock"
    mvts = execute_query("SELECT * FROM mouvements WHERE uid_tag = 'CAFE0001'", fetch_all=True)
    assert len(mvts) == 2 and {m["operateur"] for m in mvts} == {"manager1"}

    alertes = execute_query("SELECT type_alerte FROM alertes WHERE uid_tag = 'CAFE0001' ORDER BY id", fetch_all=True)
    assert [a["type_alerte"] for a in alertes] == ["stock_min", "rupture"]       # pas de doublon

    inconnu = uc.executer(Scan(uid="0BADC0DE"))
    assert inconnu.statut == "TAG_INCONNU"
    uc.executer(Scan(uid="0BADC0DE"))
    n = execute_query("SELECT COUNT(*) AS n FROM alertes WHERE uid_tag = '0BADC0DE'", fetch_one=True)["n"]
    assert n == 1


def test_operateur_inconnu_trace_non_identifie(client):
    from modules.ingestion.adapters import (
        PostgresAlerteStore, PostgresArticleStore, PostgresOperateurDirectory,
    )
    from modules.ingestion.service import Scan, TraiterScan
    from shared.database import execute_query
    from tests.fakes import FakePublisher

    seed_article(uid="CAFE0002", qte=10, seuil=1)
    uc = TraiterScan(PostgresArticleStore(), PostgresAlerteStore(), PostgresOperateurDirectory(), FakePublisher())
    uc.executer(Scan(uid="CAFE0002", operateur="intrus"))
    row = execute_query("SELECT operateur FROM mouvements WHERE uid_tag = 'CAFE0002'", fetch_one=True)
    assert row["operateur"] == "non_identifie"


# ---- cycle de vie des comptes (en dernier : désactive des comptes) ---------

def test_admin_ne_peut_pas_se_desactiver(client, admin):
    me_id = next(u["id"] for u in client.get("/api/auth/users", headers=admin).json() if u["username"] == "admin_test")
    assert client.delete(f"/api/auth/users/{me_id}", headers=admin).status_code == 400


def test_compte_desactive_perd_immediatement_l_acces(client, admin, users):
    headers = users["oper1"]["headers"]
    assert client.get("/api/articles/", headers=headers).status_code == 200
    assert client.delete(f"/api/auth/users/{users['oper1']['id']}", headers=admin).status_code == 200
    assert client.get("/api/articles/", headers=headers).status_code == 401      # même token, plus valide
    r = client.post("/api/auth/login", json={"username": "oper1", "password": "Password#2026"})
    assert r.status_code == 401
    assert client.delete("/api/auth/users/999999", headers=admin).status_code == 404
