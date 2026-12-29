"""Cas d'usage : traiter un scan RFID.

    payload MQTT  ->  parse_payload()  ->  TraiterScan.executer()  ->  stock + historique + alertes + événements

Aucune dépendance à MQTT, PostgreSQL ou FastAPI : tout passe par les ports.

Identification de l'opérateur :
  1. un scan de BADGE (tag rattaché à un compte) ouvre une session opérateur ;
  2. les scans d'articles suivants sont attribués à cet opérateur tant que la session est active ;
  3. un opérateur indiqué explicitement dans le message MQTT reste prioritaire.
"""
import re
import threading
from dataclasses import dataclass
from datetime import date, datetime, timedelta, timezone
from typing import Callable, Dict, Optional, Tuple

from modules.alertes.domain import TAG_INCONNU, evaluer_alertes
from modules.ingestion.ports import (
    AlerteStore, ArticleStore, BadgeDirectory, EventPublisher, OperateurDirectory,
)
from modules.mouvements.models import DeterminantMouvement
from shared.logger import get_logger

log = get_logger("ingestion")

UID_PATTERN = re.compile(r"^[0-9A-F]{8}$")
MODES = ("ENTREE", "SORTIE")
OPERATEUR_INCONNU = "non_identifie"
ENTREPOT_DEFAUT = "Entrepot Principal"
MAX_OPERATEUR = 50
MAX_ENTREPOT = 100


class PayloadInvalide(ValueError):
    """Le message MQTT reçu n'est pas un scan valide."""


class OperateurRefuse(Exception):
    """Mode strict : l'opérateur du scan n'est pas un compte actif."""


@dataclass(frozen=True)
class Scan:
    uid: str
    mode_force: Optional[str] = None
    operateur: str = OPERATEUR_INCONNU
    entrepot: str = ENTREPOT_DEFAUT


@dataclass(frozen=True)
class ResultatScan:
    statut: str          # "MOUVEMENT", "TAG_INCONNU" ou "BADGE"
    event: dict


def parse_payload(raw: str) -> Scan:
    """Formats acceptés :
         "56C8F005"                                  (UID seul, comme le firmware actuel)
         "56C8F005:ENTREE:ahmed:Entrepot Principal"  (mode, opérateur et entrepôt optionnels)
         "56C8F005::ahmed:Entrepot Principal"        (mode automatique)
    """
    parts = raw.strip().split(":")
    uid = parts[0].strip().upper()
    if not UID_PATTERN.match(uid):
        raise PayloadInvalide(f"UID invalide : {uid!r}")

    mode = parts[1].strip().upper() if len(parts) > 1 and parts[1].strip() else None
    if mode is not None and mode not in MODES:
        mode = None
    operateur = parts[2].strip() if len(parts) > 2 and parts[2].strip() else OPERATEUR_INCONNU
    entrepot = parts[3].strip() if len(parts) > 3 and parts[3].strip() else ENTREPOT_DEFAUT

    if len(operateur) > MAX_OPERATEUR or len(entrepot) > MAX_ENTREPOT:
        raise PayloadInvalide("Opérateur ou entrepôt trop long")
    return Scan(uid=uid, mode_force=mode, operateur=operateur, entrepot=entrepot)


class SessionsOperateur:
    """Opérateur actuellement identifié par badge, par entrepôt (en mémoire, avec expiration)."""

    def __init__(self, duree: timedelta, now: Callable[[], datetime]):
        self._duree = duree
        self._now = now
        self._sessions: Dict[str, Tuple[str, datetime]] = {}
        self._lock = threading.Lock()

    def ouvrir(self, entrepot: str, username: str) -> datetime:
        expire = self._now() + self._duree
        with self._lock:
            self._sessions[entrepot] = (username, expire)
        return expire

    def courant(self, entrepot: str) -> Optional[str]:
        with self._lock:
            entree = self._sessions.get(entrepot)
            if entree is None:
                return None
            username, expire = entree
            if self._now() >= expire:
                del self._sessions[entrepot]
                return None
            return username


class TraiterScan:
    def __init__(
        self,
        articles: ArticleStore,
        alertes: AlerteStore,
        operateurs: OperateurDirectory,
        publisher: EventPublisher,
        strict_operator: bool = False,
        badges: Optional[BadgeDirectory] = None,
        session_minutes: int = 5,
        today: Callable[[], date] = date.today,
        now: Callable[[], datetime] = lambda: datetime.now(timezone.utc),
    ):
        self.articles = articles
        self.alertes = alertes
        self.operateurs = operateurs
        self.publisher = publisher
        self.strict_operator = strict_operator
        self.badges = badges
        self._today = today
        self._now = now
        self.sessions = SessionsOperateur(timedelta(minutes=session_minutes), now)

    def _resoudre_operateur(self, scan: Scan) -> str:
        """Détermine l'opérateur : session badge, sinon opérateur du message, sinon « non_identifie »."""
        operateur = scan.operateur
        if operateur == OPERATEUR_INCONNU:
            en_session = self.sessions.courant(scan.entrepot)
            if en_session:
                return en_session
        elif self.operateurs.est_actif(operateur):
            return operateur

        if self.strict_operator:
            raise OperateurRefuse(f"Opérateur non identifié : {operateur!r} (badge requis)")
        if operateur != OPERATEUR_INCONNU:
            log.warning("Opérateur %r inconnu ou désactivé : scan attribué à %r", operateur, OPERATEUR_INCONNU)
        return OPERATEUR_INCONNU

    def _traiter_badge(self, scan: Scan, username: str) -> ResultatScan:
        expire = self.sessions.ouvrir(scan.entrepot, username)
        event = {
            "operateur": username, "entrepot": scan.entrepot,
            "expire_a": expire.isoformat(), "timestamp": self._now().isoformat(),
        }
        self.publisher.operateur_identifie(event)
        log.info("Badge reconnu : session ouverte pour %s (jusqu'à %s)", username, expire.strftime("%H:%M:%S"))
        return ResultatScan("BADGE", event)

    def executer(self, scan: Scan) -> ResultatScan:
        # Un badge n'est pas un article : il identifie l'opérateur, sans mouvement ni alerte.
        if self.badges is not None:
            username = self.badges.utilisateur_du_badge(scan.uid)
            if username:
                return self._traiter_badge(scan, username)

        operateur = self._resoudre_operateur(scan)
        horodatage = self._now().isoformat()

        article = self.articles.get_article(scan.uid)
        if article is None:
            message = f"Tag RFID inconnu détecté à {scan.entrepot}"
            self.alertes.creer_si_absente(scan.uid, TAG_INCONNU, message)
            event = {
                "uid_tag": scan.uid, "type_alerte": TAG_INCONNU, "message": message,
                "operateur": operateur, "entrepot": scan.entrepot, "timestamp": horodatage,
            }
            self.publisher.alerte(event)
            log.warning("Tag inconnu : %s (%s)", scan.uid, scan.entrepot)
            return ResultatScan("TAG_INCONNU", event)

        dernier = self.articles.dernier_type_mouvement(scan.uid)
        type_mouvement = DeterminantMouvement.determiner(dernier, scan.mode_force)
        if type_mouvement == "ENTREE":
            article.appliquer_entree()
        else:
            article.appliquer_sortie()
        mode_scan = "FORCE" if scan.mode_force else "AUTO"

        self.articles.enregistrer_mouvement(article, type_mouvement, operateur, mode_scan, scan.entrepot)

        for spec in evaluer_alertes(
            article.nom, article.quantite_actuelle, article.seuil_min,
            article.date_peremption, self._today(),
        ):
            if self.alertes.creer_si_absente(scan.uid, spec.type_alerte, spec.message):
                self.publisher.alerte({
                    "uid_tag": scan.uid, "nom": article.nom, "type_alerte": spec.type_alerte,
                    "message": spec.message, "entrepot": scan.entrepot, "timestamp": horodatage,
                })

        event = {
            "uid_tag": scan.uid,
            "nom": article.nom,
            "type_mouvement": type_mouvement,
            "quantite_actuelle": article.quantite_actuelle,
            "seuil_min": article.seuil_min,
            "emplacement": article.emplacement_actuel,
            "operateur": operateur,
            "entrepot": scan.entrepot,
            "mode_scan": mode_scan,
            "date_peremption": str(article.date_peremption) if article.date_peremption else None,
            "timestamp": horodatage,
        }
        self.publisher.mouvement_effectue(event)
        log.info("%s [%s] %s — qté=%g — op=%s", type_mouvement, mode_scan, article.nom,
                 article.quantite_actuelle, operateur)
        return ResultatScan("MOUVEMENT", event)