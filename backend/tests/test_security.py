import subprocess
import sys
from pathlib import Path

import bcrypt
import jwt
import pytest
from fastapi import HTTPException

from modules.auth import security
from modules.auth.models import TokenData
from modules.auth.ratelimit import LoginRateLimiter

BACKEND = Path(__file__).resolve().parents[1]


def test_hash_et_verification():
    h = security.hash_password("Secret#123")
    assert h != "Secret#123"
    assert security.verify_password("Secret#123", h)
    assert not security.verify_password("autre", h)


def test_verification_hash_bcrypt_historique():
    h = bcrypt.hashpw(b"ancien-mdp", bcrypt.gensalt(rounds=4)).decode()
    assert security.verify_password("ancien-mdp", h)
    assert not security.verify_password("faux", h)


def test_hash_corrompu_ne_leve_pas():
    assert security.verify_password("x", "pas-un-hash") is False


@pytest.fixture
def user_actif(monkeypatch):
    monkeypatch.setattr(security, "get_user", lambda u: {"id": 7, "username": u, "role": "manager"} if u == "bob" else None)


def test_token_valide_recharge_le_role_depuis_la_base(user_actif):
    token = security.create_access_token({"sub": "bob", "role": "admin"})   # rôle du token ignoré
    data = security.authenticate_token(token)
    assert (data.id, data.username, data.role) == (7, "bob", "manager")


def test_token_expire_rejete(user_actif):
    token = security.create_access_token({"sub": "bob"}, expires_minutes=-1)
    with pytest.raises(HTTPException) as e:
        security.authenticate_token(token)
    assert e.value.status_code == 401


def test_token_falsifie_rejete(user_actif):
    token = jwt.encode({"sub": "bob"}, "une-autre-cle-" + "y" * 40, algorithm="HS256")
    with pytest.raises(HTTPException) as e:
        security.authenticate_token(token)
    assert e.value.status_code == 401


def test_token_alg_none_rejete(user_actif):
    token = jwt.encode({"sub": "bob"}, key=None, algorithm="none")
    with pytest.raises(HTTPException):
        security.authenticate_token(token)


def test_compte_desactive_rejete(user_actif):
    token = security.create_access_token({"sub": "ghost"})
    with pytest.raises(HTTPException) as e:
        security.authenticate_token(token)
    assert e.value.status_code == 401


def test_require_role():
    checker = security.require_role("admin", "manager")
    assert checker(current_user=TokenData(username="a", role="manager")).role == "manager"
    with pytest.raises(HTTPException) as e:
        checker(current_user=TokenData(username="a", role="operateur"))
    assert e.value.status_code == 403


def test_limiteur_bloque_puis_libere():
    t = [0.0]
    lim = LoginRateLimiter(max_attempts=3, window_seconds=60, clock=lambda: t[0])
    for _ in range(3):
        lim.check("k")
        lim.register_failure("k")
    with pytest.raises(HTTPException) as e:
        lim.check("k")
    assert e.value.status_code == 429
    t[0] = 61.0
    lim.check("k")             # fenêtre écoulée


def test_limiteur_reset_apres_succes():
    lim = LoginRateLimiter(max_attempts=1, window_seconds=60)
    lim.register_failure("k")
    lim.reset("k")
    lim.check("k")


@pytest.mark.parametrize("cle", ["", "changeme", "court", "changeme_secret_key_very_long"])
def test_config_refuse_une_secret_key_faible(cle):
    r = subprocess.run(
        [sys.executable, "-I", "-c", "import sys; sys.path.insert(0, '.'); import shared.config"],
        cwd=BACKEND, env={"SECRET_KEY": cle, "PATH": ""}, capture_output=True, text=True,
    )
    assert r.returncode != 0 and "SECRET_KEY" in r.stderr
