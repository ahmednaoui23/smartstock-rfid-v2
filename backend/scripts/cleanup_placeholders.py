"""Supprime les anciens articles « fantômes » (« Article non identifie ») et leurs traces.

Opération ponctuelle, anciennement exécutée à chaque démarrage du backend.
Usage (depuis backend/) :  python -m scripts.cleanup_placeholders [--yes]
"""
import sys

from modules.articles.repository import PLACEHOLDER
from shared.database import close_pool, transaction

if __name__ == "__main__":
    with transaction() as cur:
        cur.execute("SELECT uid_tag FROM articles WHERE nom = %s", (PLACEHOLDER,))
        uids = [r["uid_tag"] for r in cur.fetchall()]
        print(f"{len(uids)} article(s) fantôme(s) trouvé(s).")
        if uids and ("--yes" in sys.argv or input("Les supprimer avec leur historique ? (OUI) ") == "OUI"):
            cur.execute("DELETE FROM alertes WHERE uid_tag = ANY(%s)", (uids,))
            cur.execute("DELETE FROM mouvements WHERE uid_tag = ANY(%s)", (uids,))
            cur.execute("DELETE FROM articles WHERE uid_tag = ANY(%s)", (uids,))
            print("Supprimés.")
    close_pool()
