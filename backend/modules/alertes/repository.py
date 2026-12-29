from typing import Optional

from shared.database import execute_query


def creer_si_absente(uid_tag: str, type_alerte: str, message: str) -> bool:
    """Crée l'alerte sauf s'il en existe déjà une non résolue du même type pour ce tag.

    Évite d'empiler des doublons à chaque scan d'un article déjà sous le seuil.
    Retourne True si une alerte a été créée.
    """
    row = execute_query(
        """
        INSERT INTO alertes (uid_tag, type_alerte, message)
        SELECT %(uid)s, %(type)s, %(msg)s
        WHERE NOT EXISTS (
            SELECT 1 FROM alertes
            WHERE uid_tag = %(uid)s AND type_alerte = %(type)s AND resolue = FALSE
        )
        RETURNING id
        """,
        {"uid": uid_tag, "type": type_alerte, "msg": message}, fetch_one=True,
    )
    return row is not None


def get_alertes(resolue: Optional[bool] = None):
    base = (
        'SELECT a.*, ar.nom FROM alertes a LEFT JOIN articles ar ON a.uid_tag = ar.uid_tag '
    )
    if resolue is None:
        return execute_query(base + 'ORDER BY a."timestamp" DESC', fetch_all=True)
    return execute_query(
        base + 'WHERE a.resolue = %s ORDER BY a."timestamp" DESC', (resolue,), fetch_all=True
    )


def resoudre_alerte(alerte_id: int) -> bool:
    row = execute_query(
        "UPDATE alertes SET resolue = TRUE WHERE id = %s RETURNING id", (alerte_id,), fetch_one=True
    )
    return row is not None


def delete_alerte(alerte_id: int) -> bool:
    row = execute_query("DELETE FROM alertes WHERE id = %s RETURNING id", (alerte_id,), fetch_one=True)
    return row is not None


def get_alertes_avec_contexte(limit: int = 10):
    return execute_query(
        """
        SELECT al.*, ar.nom, ar.quantite_actuelle, ar.seuil_min, ar.date_peremption,
               (SELECT COUNT(*) FROM mouvements m
                 WHERE m.uid_tag = al.uid_tag AND m."timestamp" >= NOW() - INTERVAL '7 days') AS mouvements_7j
        FROM alertes al LEFT JOIN articles ar ON al.uid_tag = ar.uid_tag
        WHERE al.resolue = FALSE
        ORDER BY al."timestamp" DESC
        LIMIT %s
        """,
        (limit,), fetch_all=True,
    )
