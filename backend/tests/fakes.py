"""Faux adaptateurs en mémoire pour tester le cas d'usage sans MQTT ni PostgreSQL."""
from dataclasses import replace
from typing import Dict, List, Optional

from modules.mouvements.models import Article


def make_article(**kw) -> Article:
    base = dict(
        id=1, uid_tag="A1B2C3D4", nom="Bobine coton", type="matiere_premiere",
        quantite_actuelle=5.0, quantite_par_tag=1.0, seuil_min=2.0, date_peremption=None,
        emplacement_actuel="Zone reception", statut="en_stock",
    )
    base.update(kw)
    return Article(**base)


class FakeArticleStore:
    def __init__(self, *articles: Article):
        self.articles: Dict[str, Article] = {a.uid_tag: a for a in articles}
        self.mouvements: List[dict] = []

    def get_article(self, uid_tag: str) -> Optional[Article]:
        a = self.articles.get(uid_tag)
        return replace(a) if a else None     # copie : comme une lecture en base

    def dernier_type_mouvement(self, uid_tag: str) -> Optional[str]:
        types = [m["type"] for m in self.mouvements if m["uid"] == uid_tag]
        return types[-1] if types else None

    def enregistrer_mouvement(self, article, type_mouvement, operateur, mode_scan, entrepot) -> None:
        self.articles[article.uid_tag] = replace(article)
        self.mouvements.append({
            "uid": article.uid_tag, "type": type_mouvement, "operateur": operateur,
            "mode": mode_scan, "entrepot": entrepot,
        })


class FakeAlerteStore:
    def __init__(self):
        self.actives = set()
        self.creees: List[tuple] = []

    def creer_si_absente(self, uid_tag: str, type_alerte: str, message: str) -> bool:
        if (uid_tag, type_alerte) in self.actives:
            return False
        self.actives.add((uid_tag, type_alerte))
        self.creees.append((uid_tag, type_alerte, message))
        return True


class FakeOperateurs:
    def __init__(self, *actifs: str):
        self.actifs = set(actifs)

    def est_actif(self, username: str) -> bool:
        return username in self.actifs


class FakePublisher:
    def __init__(self):
        self.mouvements: List[dict] = []
        self.alertes: List[dict] = []

    def mouvement_effectue(self, event: dict) -> None:
        self.mouvements.append(event)

    def alerte(self, event: dict) -> None:
        self.alertes.append(event)
