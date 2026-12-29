from typing import Optional

from modules.mouvements.models import Article
from shared.database import execute_query, transaction

_CHAMPS_NUMERIQUES = ("quantite_actuelle", "quantite_par_tag", "seuil_min")


def _to_article(row: dict) -> Article:
    champs = Article.__dataclass_fields__.keys()
    data = {k: v for k, v in row.items() if k in champs}
    for nom in _CHAMPS_NUMERIQUES:      # NUMERIC -> Decimal côté psycopg2 : on travaille en float
        data[nom] = float(data[nom])
    return Article(**data)


def get_article_by_uid(uid_tag: str) -> Optional[Article]:
    row = execute_query("SELECT * FROM articles WHERE uid_tag = %s", (uid_tag,), fetch_one=True)
    return _to_article(row) if row else None


def get_dernier_type_mouvement(uid_tag: str) -> Optional[str]:
    row = execute_query(
        'SELECT type_mouvement FROM mouvements WHERE uid_tag = %s ORDER BY "timestamp" DESC LIMIT 1',
        (uid_tag,), fetch_one=True,
    )
    return row["type_mouvement"] if row else None


def enregistrer_mouvement(
    article: Article, type_mouvement: str, operateur: str, mode_scan: str, entrepot: str
) -> None:
    """Met à jour le stock ET trace le mouvement dans une seule transaction (tout ou rien)."""
    with transaction() as cur:
        cur.execute(
            "UPDATE articles SET quantite_actuelle = %s, statut = %s WHERE uid_tag = %s",
            (article.quantite_actuelle, article.statut, article.uid_tag),
        )
        cur.execute(
            """
            INSERT INTO mouvements
                (uid_tag, type_mouvement, quantite, emplacement, operateur, mode_scan, entrepot)
            VALUES (%s, %s, %s, %s, %s, %s, %s)
            """,
            (article.uid_tag, type_mouvement, article.quantite_par_tag,
             article.emplacement_actuel, operateur, mode_scan, entrepot),
        )
