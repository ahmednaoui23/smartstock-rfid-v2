"""Hachage des mots de passe, JWT et contrôle d'accès par rôle."""
from datetime import datetime, timedelta, timezone
from typing import Optional

import bcrypt
import jwt
from fastapi import Depends, HTTPException
from fastapi.security import HTTPAuthorizationCredentials, HTTPBearer
from passlib.context import CryptContext

from modules.auth.models import TokenData
from modules.auth.repository import get_user
from shared.config import ACCESS_TOKEN_EXPIRE_MINUTES, SECRET_KEY

ALGORITHM = "HS256"

pwd_context = CryptContext(schemes=["pbkdf2_sha256"], deprecated="auto")
bearer_scheme = HTTPBearer(auto_error=False)

# Hash factice : permet de faire le même travail si l'utilisateur n'existe pas
# (évite de révéler l'existence d'un compte par le temps de réponse).
_DUMMY_HASH = pwd_context.hash("dummy-password-for-timing")


def hash_password(password: str) -> str:
    return pwd_context.hash(password)


def verify_password(plain: str, hashed: str) -> bool:
    # Compatibilité avec d'anciens hash bcrypt éventuellement présents en base.
    if hashed.startswith("$2"):
        try:
            return bcrypt.checkpw(plain.encode("utf-8"), hashed.encode("utf-8"))
        except ValueError:
            return False
    try:
        return pwd_context.verify(plain, hashed)
    except ValueError:
        return False


def verify_dummy(plain: str) -> None:
    pwd_context.verify(plain, _DUMMY_HASH)


def create_access_token(data: dict, expires_minutes: Optional[int] = None) -> str:
    to_encode = data.copy()
    minutes = ACCESS_TOKEN_EXPIRE_MINUTES if expires_minutes is None else expires_minutes
    to_encode["exp"] = datetime.now(timezone.utc) + timedelta(minutes=minutes)
    return jwt.encode(to_encode, SECRET_KEY, algorithm=ALGORITHM)


def authenticate_token(token: str) -> TokenData:
    """Valide un JWT puis recharge l'utilisateur en base.

    Le rôle fait foi en base (pas dans le token) : un compte désactivé ou dont le
    rôle a changé est pris en compte immédiatement, sans attendre l'expiration du token.
    """
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=[ALGORITHM])
    except jwt.PyJWTError:
        raise HTTPException(status_code=401, detail="Token invalide ou expiré")
    username = payload.get("sub")
    if not username:
        raise HTTPException(status_code=401, detail="Token invalide")
    user = get_user(username)
    if user is None:
        raise HTTPException(status_code=401, detail="Compte inexistant ou désactivé")
    return TokenData(id=user["id"], username=user["username"], role=user["role"])


def get_current_user(
    credentials: Optional[HTTPAuthorizationCredentials] = Depends(bearer_scheme),
) -> TokenData:
    if credentials is None:
        raise HTTPException(status_code=401, detail="Authentification requise")
    return authenticate_token(credentials.credentials)


def require_role(*roles: str):
    def checker(current_user: TokenData = Depends(get_current_user)) -> TokenData:
        if current_user.role not in roles:
            raise HTTPException(
                status_code=403,
                detail=f"Accès refusé. Rôle requis : {', '.join(roles)}",
            )
        return current_user
    return checker


admin_only = require_role("admin")
admin_or_manager = require_role("admin", "manager")
all_roles = require_role("admin", "manager", "operateur")
