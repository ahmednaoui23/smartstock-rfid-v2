"""Domaine : article et règles de mouvement de stock. Aucune dépendance technique ici."""
from dataclasses import dataclass
from datetime import date
from typing import Optional

ENTREE = "ENTREE"
SORTIE = "SORTIE"


@dataclass
class Article:
    id: int
    uid_tag: str
    nom: str
    type: str
    quantite_actuelle: float
    quantite_par_tag: float
    seuil_min: float
    date_peremption: Optional[date]
    emplacement_actuel: str
    statut: str
    date_creation: Optional[object] = None

    def appliquer_entree(self) -> None:
        self.quantite_actuelle += self.quantite_par_tag
        self.statut = "en_stock"

    def appliquer_sortie(self) -> None:
        self.quantite_actuelle = max(0, self.quantite_actuelle - self.quantite_par_tag)
        self.statut = "hors_stock" if self.quantite_actuelle == 0 else "en_stock"


class DeterminantMouvement:
    @staticmethod
    def determiner(dernier_mouvement: Optional[str], mode_force: Optional[str] = None) -> str:
        """Mode forcé si fourni ; sinon alternance ENTREE/SORTIE (première lecture = ENTREE)."""
        if mode_force in (ENTREE, SORTIE):
            return mode_force
        if dernier_mouvement is None or dernier_mouvement == SORTIE:
            return ENTREE
        return SORTIE
