from typing import Optional

from shared.database import execute_query

_BASE = (
    'SELECT m.*, a.nom FROM mouvements m LEFT JOIN articles a ON m.uid_tag = a.uid_tag '
)


def get_mouvements(uid_tag: Optional[str] = None, limit: int = 100) -> list:
    if uid_tag:
        return execute_query(
            _BASE + 'WHERE m.uid_tag = %s ORDER BY m."timestamp" DESC LIMIT %s',
            (uid_tag, limit), fetch_all=True,
        )
    return execute_query(_BASE + 'ORDER BY m."timestamp" DESC LIMIT %s', (limit,), fetch_all=True)


def get_recent(limit: int = 10) -> list:
    return get_mouvements(None, limit)


def get_stats_par_jour(nb_jours: int = 7) -> list:
    return execute_query(
        """
        SELECT DATE("timestamp") AS jour, type_mouvement, COUNT(*) AS total
        FROM mouvements
        WHERE "timestamp" >= NOW() - make_interval(days => %s)
        GROUP BY DATE("timestamp"), type_mouvement
        ORDER BY jour DESC
        """,
        (nb_jours,), fetch_all=True,
    )


def get_stats_par_semaine() -> list:
    return execute_query(
        """
        SELECT DATE_TRUNC('week', "timestamp") AS semaine, type_mouvement, COUNT(*) AS total
        FROM mouvements
        WHERE "timestamp" >= NOW() - INTERVAL '8 weeks'
        GROUP BY DATE_TRUNC('week', "timestamp"), type_mouvement
        ORDER BY semaine DESC
        """,
        fetch_all=True,
    )
