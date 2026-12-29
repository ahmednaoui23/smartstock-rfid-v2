"""Associe un badge RFID à un compte opérateur.

Usage (depuis backend/) :  python -m scripts.assign_badge <username> <UID_DU_BADGE>
Exemple :                  python -m scripts.assign_badge ahmed 612D5A17
"""
import re
import sys

from psycopg2.errors import UniqueViolation

from modules.auth.repository import get_user, set_badge, uid_est_un_article
from shared.database import close_pool

if __name__ == "__main__":
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    username, uid = sys.argv[1], sys.argv[2].upper()
    if not re.fullmatch(r"[0-9A-F]{8}", uid):
        raise SystemExit("UID invalide : 8 caractères hexadécimaux attendus (ex. 612D5A17)")
    user = get_user(username)
    if user is None:
        raise SystemExit(f"Compte actif introuvable : {username!r}")
    if uid_est_un_article(uid):
        raise SystemExit("Ce tag est déjà enregistré comme article : utilisez un autre tag comme badge")
    try:
        set_badge(user["id"], uid)
    except UniqueViolation:
        raise SystemExit("Ce badge est déjà attribué à un autre compte")
    print(f"Badge {uid} associé au compte {username}")
    close_pool()