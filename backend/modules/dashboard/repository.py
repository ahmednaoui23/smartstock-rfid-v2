from modules.articles.repository import PLACEHOLDER
from shared.database import execute_query


def get_kpis() -> dict:
    """Tous les indicateurs en une seule requête."""
    row = execute_query(
        """
        SELECT
          (SELECT COUNT(*) FROM articles WHERE nom <> %(ph)s)                                   AS total_articles,
          (SELECT COUNT(*) FROM articles WHERE nom <> %(ph)s AND statut = 'en_stock')           AS articles_en_stock,
          (SELECT COUNT(*) FROM alertes  WHERE resolue = FALSE)                                 AS alertes_actives,
          (SELECT COUNT(*) FROM articles WHERE nom <> %(ph)s AND quantite_actuelle <= seuil_min) AS articles_critiques,
          (SELECT COUNT(*) FROM mouvements WHERE "timestamp" >= CURRENT_DATE)                   AS mouvements_aujourd_hui,
          (SELECT COUNT(*) FROM mouvements WHERE "timestamp" >= CURRENT_DATE
                                             AND type_mouvement = 'ENTREE')                     AS entrees_aujourd_hui,
          (SELECT COUNT(*) FROM mouvements WHERE "timestamp" >= CURRENT_DATE
                                             AND type_mouvement = 'SORTIE')                     AS sorties_aujourd_hui
        """,
        {"ph": PLACEHOLDER}, fetch_one=True,
    )
    return dict(row)
