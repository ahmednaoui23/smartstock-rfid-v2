"""Crée un compte depuis la ligne de commande.

Usage (depuis backend/) :  python -m scripts.create_user <username> <role> [password]
Rôles : admin | manager | operateur. Sans mot de passe en argument, il est demandé de façon masquée.
"""
import getpass
import sys

from modules.auth.models import UserCreate
from modules.auth.repository import create_user
from modules.auth.security import hash_password
from shared.database import close_pool

if __name__ == "__main__":
    if len(sys.argv) < 3:
        raise SystemExit(__doc__)
    username, role = sys.argv[1], sys.argv[2]
    password = sys.argv[3] if len(sys.argv) > 3 else getpass.getpass("Mot de passe : ")
    data = UserCreate(username=username, password=password, role=role)   # valide les contraintes
    created = create_user(data.username, hash_password(data.password), data.role)
    print(f"Compte créé : {created['username']} ({created['role']})")
    close_pool()
