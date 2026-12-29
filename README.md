# SmartStock RFID

**Gestion de stock en temps réel par RFID pour une usine textile.**

[![CI](https://github.com/ahmednaoui23/smartstock-rfid-v2/actions/workflows/ci.yml/badge.svg)](https://github.com/ahmednaoui23/smartstock-rfid-v2/actions/workflows/ci.yml)
![Python](https://img.shields.io/badge/Python-3.12-3776AB?logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.115-009688?logo=fastapi&logoColor=white)
![React](https://img.shields.io/badge/React-18-20232A?logo=react&logoColor=61DAFB)
![PostgreSQL](https://img.shields.io/badge/PostgreSQL-16-4169E1?logo=postgresql&logoColor=white)
![ESP32](https://img.shields.io/badge/ESP32-Arduino-E7352C?logo=espressif&logoColor=white)
![MQTT](https://img.shields.io/badge/MQTT-Mosquitto-660066?logo=mqtt&logoColor=white)

On passe un tag devant le lecteur. Le système comprend si l'article entre ou sort, met à jour le stock, crée les alertes nécessaires et affiche le résultat sur tous les écrans ouverts. Un assistant IA répond aussi aux questions sur le stock, en français.

Projet réalisé seul, du firmware à l'application web, pendant un stage chez DIVA Textile (juin à août 2026).

![Tableau de bord avec les scans en temps réel](docs/images/dashboard.png)

## Sommaire
[Fonctionnalités](#fonctionnalités) · [Aperçu](#aperçu) · [Architecture](#architecture) · [Parcours d'un scan](#parcours-dun-scan) · [Base de données](#base-de-données) · [Câblage](#câblage) · [Démarrage](#démarrage-rapide-docker) · [Tests](#tests) · [Sécurité](#sécurité--à-faire-avant-toute-mise-en-production)

## Fonctionnalités
- **Entrée ou sortie automatique** : chaque scan alterne le mouvement, ou suit le mode demandé. Le stock et l'historique changent dans une seule transaction.
- **Alertes sans doublon** : rupture, stock minimum, péremption dans 7 jours ou moins, tag inconnu.
- **Temps réel** : les scans et les alertes arrivent par WebSocket, sans recharger la page.
- **Identification par badge** : un opérateur scanne son badge, et ses scans suivants lui sont attribués pendant 5 minutes.
- **Trois rôles** : administrateur, manager et opérateur, avec authentification JWT.
- **Assistant IA** (optionnel) : questions en français et explication des alertes. Groq est utilisé en premier, OpenAI en secours.
- **Simulation** : tout le système se teste sans matériel.

## Aperçu
| Articles et seuils | Alertes actives |
|---|---|
| ![Liste des articles avec leur niveau de stock](docs/images/articles.png) | ![Liste des alertes actives](docs/images/alertes.png) |

![Historique des mouvements et tendance sur 14 jours](docs/images/historique.png)

*Captures faites avec les données de démonstration du projet.*

## Architecture
![Architecture du système](docs/images/architecture.svg)

Le traitement des scans suit une **architecture hexagonale**. Les règles métier ne connaissent que des interfaces : elles se testent donc sans broker ni base de données. Les autres modules restent en couches simples (`routes` puis `repository`).

```mermaid
classDiagram
    direction LR
    class TraiterScan {
        +executer(scan) ResultatScan
    }
    class ArticleStore {
        <<interface>>
        +get_article(uid)
        +dernier_type_mouvement(uid)
        +enregistrer_mouvement(...)
    }
    class AlerteStore {
        <<interface>>
        +creer_si_absente(...) bool
    }
    class OperateurDirectory {
        <<interface>>
        +est_actif(username) bool
    }
    class BadgeDirectory {
        <<interface>>
        +utilisateur_du_badge(uid)
    }
    class EventPublisher {
        <<interface>>
        +mouvement_effectue(event)
        +operateur_identifie(event)
        +alerte(event)
    }
    RFIDMQTTListener --> TraiterScan : appelle
    TraiterScan --> ArticleStore
    TraiterScan --> AlerteStore
    TraiterScan --> OperateurDirectory
    TraiterScan --> BadgeDirectory
    TraiterScan --> EventPublisher
    ArticleStore <|.. PostgresArticleStore
    AlerteStore <|.. PostgresAlerteStore
    OperateurDirectory <|.. PostgresOperateurDirectory
    BadgeDirectory <|.. PostgresBadgeDirectory
    EventPublisher <|.. RealtimePublisher
```

Les raisons de chaque choix sont dans [docs/CHOIX-TECHNIQUES.md](docs/CHOIX-TECHNIQUES.md).

## Parcours d'un scan
```mermaid
sequenceDiagram
    autonumber
    actor Op as Opérateur
    participant ESP as ESP32 + RC522
    participant MQ as Mosquitto
    participant API as Backend
    participant DB as PostgreSQL
    participant UI as Application React
    Op->>ESP: Présente un tag
    ESP->>MQ: Publie l'UID (rfid/scan/raw)
    ESP-->>Op: Bip
    MQ->>API: Transmet le scan
    API->>DB: Cherche le badge, puis l'article
    DB-->>API: Article et dernier mouvement
    API->>DB: Stock et mouvement (une transaction)
    opt Seuil atteint ou péremption proche
        API->>DB: Crée l'alerte si elle n'existe pas
        API-->>UI: Alerte (WebSocket)
    end
    API-->>UI: Mouvement (WebSocket)
```

La décision prise pour chaque tag :

```mermaid
flowchart TD
    A([Scan reçu]) --> B{UID valide ?}
    B -- Non --> R1[Scan rejeté]
    B -- Oui --> C{Badge d'un opérateur ?}
    C -- Oui --> D[Ouvre une session de 5 min] --> Z([Fin])
    C -- Non --> S{Mode strict et<br/>opérateur non identifié ?}
    S -- Oui --> R2[Scan refusé]
    S -- Non --> E{Article connu ?}
    E -- Non --> F[Alerte : tag inconnu] --> Z
    E -- Oui --> G{Mode imposé ?}
    G -- Oui --> H[Applique le mode demandé]
    G -- Non --> I[Inverse le dernier mouvement]
    H --> J[(Met à jour stock et historique)]
    I --> J
    J --> K{Rupture, seuil bas<br/>ou péremption proche ?}
    K -- Oui --> L[Crée l'alerte] --> M[Diffuse en temps réel]
    K -- Non --> M
    M --> Z
```

## Base de données
```mermaid
erDiagram
    ARTICLES ||..o{ MOUVEMENTS : "uid_tag"
    ARTICLES |o..o{ ALERTES : "uid_tag"
    UTILISATEURS |o..o{ MOUVEMENTS : "operateur"
    ARTICLES {
        serial id PK
        varchar uid_tag UK
        varchar nom
        numeric quantite_actuelle
        numeric quantite_par_tag
        numeric seuil_min
        date date_peremption
        varchar emplacement_actuel
        varchar entrepot
        varchar statut
    }
    MOUVEMENTS {
        serial id PK
        varchar uid_tag
        varchar type_mouvement "ENTREE ou SORTIE"
        numeric quantite
        varchar operateur
        varchar mode_scan "AUTO ou FORCE"
        varchar entrepot
        timestamptz timestamp
    }
    ALERTES {
        serial id PK
        varchar uid_tag
        varchar type_alerte
        text message
        boolean resolue
        timestamptz timestamp
    }
    UTILISATEURS {
        serial id PK
        varchar username UK
        varchar hashed_password
        varchar role
        boolean actif
        varchar badge_uid UK
    }
```
Les liens en pointillés sont logiques : le schéma n'impose pas de clé étrangère, car un tag inconnu doit pouvoir créer une alerte.

## Câblage
![Câblage du lecteur RC522, de l'ESP32 et du buzzer](docs/images/cablage.svg)

Les GPIO sont ceux du firmware et peuvent changer selon la carte. Le RC522 s'alimente en **3,3 V**, jamais en 5 V. Installation : [firmware/README.md](firmware/README.md).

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
- Avec l'assistant IA, les données de stock sont envoyées à Groq ou OpenAI : à valider avec l'entreprise.

## Auteur
**Ahmed Naoui**, élève ingénieur en informatique à l'ENISo, spécialisation IA. [GitHub](https://github.com/ahmednaoui23) · [LinkedIn](https://www.linkedin.com/in/ahmed-naoui-6b0a54348/)
