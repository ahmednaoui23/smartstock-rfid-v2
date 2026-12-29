# SmartStock RFID — gestion de stock industriel

Traçabilité de stock par RFID pour une usine textile : un lecteur **ESP32 + RC522** envoie les scans par **MQTT** ; le backend **FastAPI** met à jour le stock dans **PostgreSQL**, génère les alertes et pousse les événements en temps réel vers un tableau de bord **React**. Un assistant IA (Groq / OpenAI) répond aux questions sur le stock.

## Fonctionnalités
- Scan RFID → mouvement ENTREE/SORTIE automatique (alternance) ou forcé, stock et historique mis à jour **en une transaction**
- Alertes : rupture, stock minimum, péremption proche, tag inconnu (sans doublons)
- Tableau de bord temps réel (WebSocket), historique, emplacements, multi-entrepôts
- Authentification JWT, 3 rôles (`admin`, `manager`, `operateur`), WebSocket authentifié
- Assistant IA et alertes enrichies par LLM (optionnel)
- Page de simulation (admin) pour tester sans matériel

## Architecture
```mermaid
flowchart LR
    ESP[ESP32 + RC522] -- MQTT --> MQ[(Mosquitto)]
    MQ --> L[Listener MQTT]
    subgraph Backend FastAPI
      L --> UC[Cas d'usage TraiterScan]
      UC --> DB[(PostgreSQL)]
      UC --> WS[WebSocket]
      API[API REST + JWT] --> DB
    end
    WS --> UI[React / Vite]
    API --> UI
```
Détails et justification des choix : [docs/CHOIX-TECHNIQUES.md](docs/CHOIX-TECHNIQUES.md).

## Démarrage rapide (Docker)
```bash
cp .env.example .env        # puis renseigner DB_PASSWORD, SECRET_KEY, INITIAL_ADMIN_PASSWORD
docker compose up --build
```
- Application : http://localhost:8080 (connexion avec `INITIAL_ADMIN_USERNAME` / `INITIAL_ADMIN_PASSWORD`)
- API / documentation : http://localhost:8000/docs
- Broker MQTT : port 1883 (c'est l'IP de cette machine qu'il faut mettre dans le firmware)

Le schéma de base (`backend/db/schema.sql`) est appliqué automatiquement.

## Démarrage sans Docker
Prérequis : Python 3.12, Node 20, PostgreSQL, un broker MQTT (Mosquitto).

```bash
# 1. Base de données
createdb -U postgres rfid_stock          # le schéma est appliqué au démarrage du backend

# 2. Backend
cd backend
python -m venv venv && source venv/bin/activate     # Windows : venv\Scripts\activate
pip install -r requirements.txt
cp .env.example .env                                # renseigner SECRET_KEY, DB_PASSWORD, MQTT_BROKER, INITIAL_ADMIN_*
python main.py                                      # http://localhost:8000/docs

# 3. Frontend (autre terminal)
cd frontend
npm install
npm run dev                                         # http://localhost:5173
```
Base déjà existante : `db/schema.sql` est idempotent (`IF NOT EXISTS`), il ne modifie pas vos données.
Sauvegardez quand même avant : `pg_dump -U postgres rfid_stock > backup.sql`.

**Jeu de démonstration** : `cd backend && python -m scripts.seed_demo` (efface articles, mouvements et alertes).
**Créer un compte** : `python -m scripts.create_user <nom> <admin|manager|operateur>` ou `POST /api/auth/register` (admin).

## Format des scans MQTT (topic `rfid/scan/raw`)
| Message | Effet |
|---|---|
| `56C8F005` | UID seul, mode automatique (comportement du firmware actuel) |
| `56C8F005:SORTIE:ahmed:Entrepot Principal` | mode forcé, opérateur, entrepôt |
| `56C8F005::ahmed:Entrepot Principal` | mode automatique avec opérateur |

L'UID fait 8 caractères hexadécimaux. L'opérateur est vérifié contre les comptes actifs (voir `STRICT_OPERATOR`).

## Rôles
| Action | operateur | manager | admin |
|---|:-:|:-:|:-:|
| Consulter stock, historique, alertes, assistant IA | ✅ | ✅ | ✅ |
| Résoudre une alerte | ✅ | ✅ | ✅ |
| Modifier un article, supprimer une alerte | ❌ | ✅ | ✅ |
| Créer / désactiver des comptes, simulation, réinitialiser la base | ❌ | ❌ | ✅ |

## Tests
```bash
cd backend
pip install -r requirements-dev.txt
pytest                                   # tests unitaires (aucun service requis)

# + tests d'intégration (PostgreSQL ; la base DOIT contenir « test » dans son nom)
createdb -U postgres rfid_test
TEST_DB_NAME=rfid_test TEST_DB_USER=postgres TEST_DB_PASSWORD=... pytest
```
Les tests d'intégration ne lisent jamais votre `.env` : ils ne touchent pas à vos données.

## Structure
```
backend/
  main.py                 point d'entrée, assemblage des routeurs
  db/schema.sql           schéma PostgreSQL (idempotent)
  shared/                 config, pool de connexions, WebSocket, passerelle LLM
  modules/
    ingestion/            cas d'usage « scan RFID » (hexagonal) : ports, service, adaptateurs, listener MQTT
    mouvements/ alertes/  règles métier (domain) + repositories
    auth/ articles/ historique/ entrepots/ emplacements/ dashboard/ llm_query/ llm_alertes/ simulation/ realtime/
  scripts/                seed_demo, create_user, cleanup_placeholders
  tests/                  unitaires + intégration
frontend/                 React 18 + Vite + Tailwind (contexts/ Auth et WebSocket, pages/, components/)
firmware/                 sketch Arduino ESP32 (secrets.h non versionné)
tools/demo-temps-reel/    démo autonome sans base de données
mosquitto/                configuration du broker (développement)
```

## Sécurité — à faire avant toute mise en production
- Générer une `SECRET_KEY` aléatoire ; `ENABLE_TEST_ROUTES=false`.
- Désactiver les comptes de démonstration éventuels (`admin`, `manager`, `operateur1`) : le backend les signale dans ses logs.
- Mosquitto : authentification + TLS ; HTTPS devant nginx.
- Ne jamais versionner `.env` ni `firmware/code_stage/secrets.h`.
