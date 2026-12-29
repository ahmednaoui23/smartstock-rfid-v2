from typing import Optional

from shared.database import execute_query

# Colonnes modifiables via l'API (liste blanche : jamais de nom de colonne venant du client)
COLONNES_MODIFIABLES = (
    "nom", "type", "seuil_min", "date_peremption", "quantite_par_tag", "emplacement_actuel",
)
# Ancien article « fantôme » créé par d'anciennes versions : toujours masqué
PLACEHOLDER = "Article non identifie"


def get_all(entrepot: Optional[str] = None, statut: Optional[str] = None) -> list:
    conditions, params = ["nom <> %s"], [PLACEHOLDER]
    if entrepot:
        conditions.append("entrepot = %s")
        params.append(entrepot)
    if statut:
        conditions.append("statut = %s")
        params.append(statut)
    return execute_query(
        f"SELECT * FROM articles WHERE {' AND '.join(conditions)} ORDER BY nom",
        params, fetch_all=True,
    )


def get_by_uid(uid_tag: str) -> Optional[dict]:
    return execute_query(
        "SELECT * FROM articles WHERE uid_tag = %s AND nom <> %s",
        (uid_tag, PLACEHOLDER), fetch_one=True,
    )


def update(uid_tag: str, champs: dict) -> None:
    champs = {k: v for k, v in champs.items() if k in COLONNES_MODIFIABLES}
    if not champs:
        return
    set_clause = ", ".join(f"{colonne} = %s" for colonne in champs)
    execute_query(
        f"UPDATE articles SET {set_clause} WHERE uid_tag = %s",
        [*champs.values(), uid_tag],
    )


def get_stock_bas() -> list:
    return execute_query(
        "SELECT * FROM articles WHERE nom <> %s AND quantite_actuelle <= seuil_min "
        "ORDER BY quantite_actuelle ASC", (PLACEHOLDER,), fetch_all=True,
    )


def get_hors_stock() -> list:
    return execute_query(
        "SELECT * FROM articles WHERE nom <> %s AND statut = 'hors_stock' ORDER BY nom",
        (PLACEHOLDER,), fetch_all=True,
    )
