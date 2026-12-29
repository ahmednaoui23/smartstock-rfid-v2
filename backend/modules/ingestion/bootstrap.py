"""Racine de composition : assemble le cas d'usage avec ses adaptateurs concrets."""
from modules.ingestion.adapters import (
    PostgresAlerteStore, PostgresArticleStore, PostgresBadgeDirectory,
    PostgresOperateurDirectory, RealtimePublisher,
)
from modules.ingestion.mqtt_listener import RFIDMQTTListener
from modules.ingestion.service import TraiterScan
from shared.config import BADGE_SESSION_MINUTES, STRICT_OPERATOR
from shared.websocket_manager import ws_manager


def build_ingestion() -> RFIDMQTTListener:
    listener = RFIDMQTTListener()
    use_case = TraiterScan(
        articles=PostgresArticleStore(),
        alertes=PostgresAlerteStore(),
        operateurs=PostgresOperateurDirectory(),
        publisher=RealtimePublisher(ws_manager, listener.publish),
        strict_operator=STRICT_OPERATOR,
        badges=PostgresBadgeDirectory(),
        session_minutes=BADGE_SESSION_MINUTES,
    )
    listener.set_handler(use_case.executer)
    return listener