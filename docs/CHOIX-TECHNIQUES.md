# Choix techniques

## Architecture
```mermaid
flowchart LR
    ESP[ESP32 + RC522] -- "MQTT rfid/scan/raw" --> MQ[(Mosquitto)]
    MQ --> L[Listener MQTT]
    subgraph Backend FastAPI
      L --> UC[TraiterScan<br/>cas d'usage]
      UC --> DB[(PostgreSQL)]
      UC --> WS[WebSocket /ws/scans]
      API[API REST + JWT] --> DB
    end
    WS --> UI[React]
    API --> UI
```

## Pourquoi ces choix ?
| Question | Réponse |
|---|---|
| MQTT plutôt que HTTP pour l'ESP32 ? | Protocole léger et asynchrone, adapté aux microcontrôleurs : reconnexion simple, faible consommation, le lecteur n'a pas besoin de connaître le backend (découplage via le broker), et plusieurs consommateurs peuvent s'abonner aux mêmes scans. |
| WebSocket en plus du REST ? | Le REST sert aux données à la demande (listes, filtres, historique). Le WebSocket pousse les scans et alertes au moment où ils arrivent, sans polling. |
| Pourquoi PostgreSQL ? | Données relationnelles (articles, mouvements, alertes), transactions ACID : la mise à jour du stock et la trace du mouvement sont écrites dans **une seule transaction**. |
| Pourquoi une architecture hexagonale ? | Appliquée **uniquement** à l'ingestion des scans, là où se trouve la logique métier et où il y a plusieurs dépendances externes (MQTT, base, WebSocket). Le cas d'usage `TraiterScan` ne dépend que de ports ; il est testé avec de faux adaptateurs, sans broker ni base. Le reste (CRUD) reste en couches simples `routes → repository` : une hexagonale complète n'y apporterait que du code. |
| Comment est gérée la sécurité ? | JWT (HS256) signé avec une clé obligatoire (le serveur refuse de démarrer sans). Le rôle est relu en base à chaque requête : un compte désactivé perd l'accès immédiatement. Mots de passe hachés (PBKDF2-SHA256). Création de comptes réservée à l'admin. Limiteur d'essais de connexion. WebSocket authentifié par token. Requêtes SQL paramétrées, entrées validées par Pydantic. |
| Pourquoi le token est-il dans l'URL du WebSocket ? | L'API WebSocket du navigateur ne permet pas d'envoyer un en-tête `Authorization`. Limite connue : l'URL peut apparaître dans des journaux de proxy. Amélioration possible : ticket à usage unique et courte durée. |
| Où est stocké le JWT côté client ? | `localStorage` : simple, mais exposé en cas de faille XSS. Alternative : cookie `HttpOnly` + `SameSite` (nécessite une protection CSRF). |

## Gestion des opérateurs
Trois rôles : `admin` (tout), `manager` (modifier articles, supprimer alertes), `operateur` (consultation, résoudre les alertes).

L'opérateur d'un **scan** (champ du message MQTT `UID:MODE:operateur:entrepot`) est vérifié contre les comptes actifs :
- compte actif → le mouvement lui est attribué ;
- sinon → `non_identifie` (et un avertissement dans les logs) ;
- avec `STRICT_OPERATOR=true` → le scan est rejeté.

Le firmware n'envoie que l'UID du tag. L'opérateur scanne d'abord son badge, rattaché à son compte par un admin (`PUT /api/auth/users/{id}/badge`) : ses scans suivants lui sont attribués pendant 5 minutes. Sans badge, le mouvement est `non_identifie`. Les scans simulés depuis l'interface sont attribués à l'administrateur connecté.

## Limites connues et évolutions
- Sessions des badges en mémoire : elles se ferment si le backend redémarre.
- Broker MQTT ouvert en développement : en production, authentification + TLS.
- Limiteur de connexion en mémoire : suffisant pour une instance, à remplacer par Redis avec plusieurs workers.
- Pas de migrations versionnées (Alembic) : `db/schema.sql` est idempotent mais ne gère pas les évolutions complexes.
- Pas de tests front (Vitest / Playwright) : le parcours principal a été vérifié manuellement et par script de bout en bout.
