from shared.database import execute_query


def get_all_zones() -> list:
    return execute_query(
        """
        SELECT emplacement_actuel AS zone, COUNT(*) AS nb_articles,
               SUM(quantite_actuelle) AS quantite_totale
        FROM articles GROUP BY emplacement_actuel ORDER BY zone
        """,
        fetch_all=True,
    )


def get_articles_par_zone(zone: str) -> list:
    return execute_query(
        "SELECT * FROM articles WHERE emplacement_actuel = %s ORDER BY nom", (zone,), fetch_all=True
    )
