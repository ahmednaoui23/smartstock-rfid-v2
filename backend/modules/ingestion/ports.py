"""Ports (interfaces) du cas d'usage « traiter un scan RFID ».

Le cœur métier ne dépend que de ces contrats ; les adaptateurs (PostgreSQL, MQTT,
WebSocket) les implémentent dans adapters.py. Les tests utilisent de faux adaptateurs.
"""
from typing import Optional, Protocol

from modules.mouvements.models import Article


class ArticleStore(Protocol):
    def get_article(self, uid_tag: str) -> Optional[Article]: ...

    def dernier_type_mouvement(self, uid_tag: str) -> Optional[str]: ...

    def enregistrer_mouvement(
        self, article: Article, type_mouvement: str, operateur: str, mode_scan: str, entrepot: str
    ) -> None: ...


class AlerteStore(Protocol):
    def creer_si_absente(self, uid_tag: str, type_alerte: str, message: str) -> bool:
        """True si une nouvelle alerte a été créée (False si une alerte identique est déjà active)."""
        ...


class OperateurDirectory(Protocol):
    def est_actif(self, username: str) -> bool: ...


class BadgeDirectory(Protocol):
    def utilisateur_du_badge(self, uid_tag: str) -> Optional[str]:
        """Nom du compte actif auquel ce badge est rattaché, sinon None."""
        ...


class EventPublisher(Protocol):
    def mouvement_effectue(self, event: dict) -> None: ...

    def operateur_identifie(self, event: dict) -> None: ...

    def alerte(self, event: dict) -> None: ...