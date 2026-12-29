"""Domaine : règles de déclenchement des alertes de stock. Fonctions pures, sans I/O."""
from dataclasses import dataclass
from datetime import date
from typing import List, Optional

RUPTURE = "rupture"
STOCK_MIN = "stock_min"
PEREMPTION_PROCHE = "peremption_proche"
TAG_INCONNU = "tag_inconnu"

JOURS_ALERTE_PEREMPTION = 7


@dataclass(frozen=True)
class AlerteSpec:
    type_alerte: str
    message: str


def evaluer_alertes(
    nom: str,
    quantite: float,
    seuil: float,
    date_peremption: Optional[date],
    aujourd_hui: date,
) -> List[AlerteSpec]:
    alertes: List[AlerteSpec] = []
    if quantite <= 0:
        alertes.append(AlerteSpec(RUPTURE, f"RUPTURE : {nom} — stock épuisé"))
    elif quantite <= seuil:
        alertes.append(AlerteSpec(STOCK_MIN, f"Stock bas : {nom} — quantité={quantite:g}, seuil={seuil:g}"))

    if date_peremption is not None:
        jours = (date_peremption - aujourd_hui).days
        if 0 <= jours <= JOURS_ALERTE_PEREMPTION:
            alertes.append(AlerteSpec(PEREMPTION_PROCHE, f"{nom} périme dans {jours} jour(s)"))
    return alertes
