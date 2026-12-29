from fastapi import APIRouter, Depends, HTTPException, Request
from psycopg2.errors import UniqueViolation

from modules.auth.models import BadgeAssign, Token, TokenData, UserCreate, UserLogin
from modules.auth.ratelimit import LoginRateLimiter
from modules.auth.repository import (
    create_user, deactivate_user, get_all_users, get_user, set_badge, uid_est_un_article,
)
from modules.auth.security import (
    admin_only, create_access_token, get_current_user, hash_password,
    verify_dummy, verify_password,
)
from shared.config import LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW_SECONDS

router = APIRouter(prefix="/api/auth", tags=["Authentification"])
limiter = LoginRateLimiter(LOGIN_MAX_ATTEMPTS, LOGIN_WINDOW_SECONDS)


@router.post("/login", response_model=Token)
def login(user: UserLogin, request: Request):
    key = f"{request.client.host if request.client else 'inconnu'}:{user.username.lower()}"
    limiter.check(key)

    db_user = get_user(user.username)
    if db_user is None:
        verify_dummy(user.password)
        valid = False
    else:
        valid = verify_password(user.password, db_user["hashed_password"])

    if not valid:
        limiter.register_failure(key)
        raise HTTPException(status_code=401, detail="Identifiants incorrects")

    limiter.reset(key)
    token = create_access_token({"sub": db_user["username"], "role": db_user["role"]})
    return Token(
        access_token=token, token_type="bearer",
        username=db_user["username"], role=db_user["role"],
    )


@router.get("/me")
def get_me(current_user: TokenData = Depends(get_current_user)):
    return {"username": current_user.username, "role": current_user.role}


@router.post("/register", status_code=201, dependencies=[Depends(admin_only)])
def register(user: UserCreate):
    """Création d'un compte : réservée aux administrateurs."""
    try:
        created = create_user(user.username, hash_password(user.password), user.role)
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="Nom d'utilisateur déjà pris")
    return created


@router.get("/users", dependencies=[Depends(admin_only)])
def list_users():
    return get_all_users()


@router.delete("/users/{user_id}")
def remove_user(user_id: int, current_user: TokenData = Depends(admin_only)):
    if user_id == current_user.id:
        raise HTTPException(status_code=400, detail="Vous ne pouvez pas désactiver votre propre compte")
    if not deactivate_user(user_id):
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    return {"message": f"Utilisateur {user_id} désactivé"}
@router.put("/users/{user_id}/badge", dependencies=[Depends(admin_only)])
def assigner_badge(user_id: int, body: BadgeAssign):
    """Rattache un badge RFID (8 caractères hexadécimaux) à un compte : le scan du badge identifie l'opérateur."""
    uid = body.badge_uid.upper()
    if uid_est_un_article(uid):
        raise HTTPException(status_code=409, detail="Ce tag est déjà enregistré comme article")
    try:
        user = set_badge(user_id, uid)
    except UniqueViolation:
        raise HTTPException(status_code=409, detail="Ce badge est déjà attribué à un autre compte")
    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    return user


@router.delete("/users/{user_id}/badge", dependencies=[Depends(admin_only)])
def retirer_badge(user_id: int):
    user = set_badge(user_id, None)
    if user is None:
        raise HTTPException(status_code=404, detail="Utilisateur introuvable")
    return user