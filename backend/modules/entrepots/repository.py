from shared.database import execute_query


def get_entrepots() -> list:
    return execute_query(
        """
        SELECT entrepot,
               COUNT(*) AS nb_articles,
               SUM(quantite_actuelle) AS quantite_totale,
               COUNT(*) FILTER (WHERE statut = 'hors_stock') AS nb_hors_stock,
               COUNT(*) FILTER (WHERE quantite_actuelle <= seuil_min) AS nb_critiques
        FROM articles GROUP BY entrepot ORDER BY entrepot
        """,
        fetch_all=True,
    )


def get_articles(entrepot: str) -> list:
    return execute_query(
        "SELECT * FROM articles WHERE entrepot = %s ORDER BY nom", (entrepot,), fetch_all=True
    )


def get_mouvements(entrepot: str, limit: int) -> list:
    return execute_query(
        'SELECT m.*, a.nom FROM mouvements m LEFT JOIN articles a ON m.uid_tag = a.uid_tag '
        'WHERE m.entrepot = %s ORDER BY m."timestamp" DESC LIMIT %s',
        (entrepot, limit), fetch_all=True,
    )


def get_stats(entrepot: str) -> list:
    return execute_query(
        """
        SELECT type_mouvement, COUNT(*) AS total, DATE("timestamp") AS jour
        FROM mouvements
        WHERE entrepot = %s AND "timestamp" >= NOW() - INTERVAL '7 days'
        GROUP BY type_mouvement, DATE("timestamp")
        ORDER BY jour DESC
        """,
        (entrepot,), fetch_all=True,
    )
