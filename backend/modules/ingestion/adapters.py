"""Adaptateurs : implémentent les ports avec PostgreSQL, MQTT et WebSocket."""
import json
from typing import Callable, Optional

from modules.alertes import repository as alertes_repo
from modules.auth import repository as auth_repo
from modules.mouvements import repository as mouvements_repo
from modules.mouvements.models import Article
from shared.config import TOPIC_MOUVEMENT
from shared.websocket_manager import WebSocketManager


class PostgresArticleStore:
    def get_article(self, uid_tag: str) -> Optional[Article]:
        return mouvements_repo.get_article_by_uid(uid_tag)

    def dernier_type_mouvement(self, uid_tag: str) -> Optional[str]:
        return mouvements_repo.get_dernier_type_mouvement(uid_tag)

    def enregistrer_mouvement(self, article, type_mouvement, operateur, mode_scan, entrepot) -> None:
        mouvements_repo.enregistrer_mouvement(article, type_mouvement, operateur, mode_scan, entrepot)


class PostgresAlerteStore:
    def creer_si_absente(self, uid_tag: str, type_alerte: str, message: str) -> bool:
        return alertes_repo.creer_si_absente(uid_tag, type_alerte, message)


class PostgresOperateurDirectory:
    def est_actif(self, username: str) -> bool:
        return auth_repo.get_user(username) is not None


class PostgresBadgeDirectory:
    def utilisateur_du_badge(self, uid_tag: str) -> Optional[str]:
        user = auth_repo.get_user_by_badge(uid_tag)
        return user["username"] if user else None


class RealtimePublisher:
    """Diffuse les événements au tableau de bord (WebSocket) et aux autres consommateurs (MQTT)."""

    def __init__(self, ws: WebSocketManager, mqtt_publish: Callable[[str, str], None]):
        self.ws = ws
        self.mqtt_publish = mqtt_publish

    def mouvement_effectue(self, event: dict) -> None:
        self.ws.broadcast_threadsafe({"type": "scan", "data": event})
        self.mqtt_publish(TOPIC_MOUVEMENT, json.dumps(event, default=str))

    def operateur_identifie(self, event: dict) -> None:
        self.ws.broadcast_threadsafe({"type": "operateur", "data": event})

    def alerte(self, event: dict) -> None:
        self.ws.broadcast_threadsafe({"type": "alerte", "data": event})