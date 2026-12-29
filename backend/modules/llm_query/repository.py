from shared.database import execute_query


def get_contexte_stock() -> str:
    articles = execute_query(
        "SELECT uid_tag, nom, type, quantite_actuelle, seuil_min, emplacement_actuel, statut, "
        "date_peremption FROM articles ORDER BY nom",
        fetch_all=True,
    )
    stats = execute_query(
        """
        SELECT type_mouvement, COUNT(*) AS total FROM mouvements
        WHERE "timestamp" >= NOW() - INTERVAL '7 days' GROUP BY type_mouvement
        """,
        fetch_all=True,
    )
    lignes = ["=== STOCK ACTUEL (Usine DIVA - Textile) ==="]
    for a in articles:
        ligne = (f"- {a['nom']} (UID:{a['uid_tag']}): qte={a['quantite_actuelle']}, "
                 f"seuil={a['seuil_min']}, statut={a['statut']}, zone={a['emplacement_actuel']}")
        if a["date_peremption"]:
            ligne += f", peremption={a['date_peremption']}"
        lignes.append(ligne)
    lignes += ["", "=== ACTIVITÉ 7 DERNIERS JOURS ==="]
    lignes += [f"- {s['type_mouvement']}: {s['total']} opérations" for s in stats]
    return "\n".join(lignes)
