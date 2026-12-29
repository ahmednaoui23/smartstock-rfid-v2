import random

from shared.database import execute_query, transaction

ARTICLES_TEST = [
    ("Bobine coton bleu", "matiere_premiere", 10, 1, 3, "Zone reception"),
    ("Carton boutons PVC", "composant", 8, 1, 2, "Zone reception"),
    ("Rouleau tissu polyester", "matiere_premiere", 15, 2, 5, "Zone production"),
    ("Fil synthétique rouge", "matiere_premiere", 20, 1, 4, "Zone reception"),
    ("Étiquettes thermiques", "consommable", 100, 10, 20, "Zone expedition"),
]


def _generer_uid() -> str:
    return "".join(random.choices("0123456789ABCDEF", k=8))


def generer_stock() -> list:
    crees = []
    with transaction() as cur:
        for nom, type_art, qte, qte_par_tag, seuil, zone in ARTICLES_TEST:
            uid = _generer_uid()
            cur.execute(
                """
                INSERT INTO articles (uid_tag, nom, type, quantite_actuelle, quantite_par_tag,
                                      seuil_min, emplacement_actuel, statut)
                VALUES (%s, %s, %s, %s, %s, %s, %s, 'en_stock')
                ON CONFLICT (uid_tag) DO NOTHING
                """,
                (uid, nom, type_art, qte, qte_par_tag, seuil, zone),
            )
            crees.append({"uid_tag": uid, "nom": nom})
    return crees


def uid_aleatoire_existant():
    row = execute_query(
        "SELECT uid_tag FROM articles ORDER BY RANDOM() LIMIT 1", fetch_one=True
    )
    return row["uid_tag"] if row else None


def reset_base() -> None:
    with transaction() as cur:
        cur.execute("DELETE FROM alertes")
        cur.execute("DELETE FROM mouvements")
        cur.execute("DELETE FROM articles")
