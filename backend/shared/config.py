"""Configuration centralisée, lue depuis les variables d'environnement (.env).

Aucune valeur sensible n'a de défaut : si SECRET_KEY est absent ou faible,
l'application refuse de démarrer plutôt que de signer des JWT avec une clé connue.
"""
import os
from pathlib import Path

from dotenv import load_dotenv

load_dotenv(Path(__file__).resolve().parents[1] / ".env")


def _bool(name: str, default: bool) -> bool:
    return os.getenv(name, str(default)).strip().lower() in ("1", "true", "yes", "on")


def _int(name: str, default: int) -> int:
    return int(os.getenv(name, default))


# --- Application -----------------------------------------------------------
BACKEND_HOST = os.getenv("BACKEND_HOST", "0.0.0.0")
BACKEND_PORT = _int("BACKEND_PORT", 8000)
CORS_ORIGINS = [o.strip() for o in os.getenv(
    "CORS_ORIGINS", "http://localhost:5173,http://localhost:8080"
).split(",") if o.strip()]
AUTO_MIGRATE = _bool("AUTO_MIGRATE", True)          # applique db/schema.sql au démarrage (idempotent)
ENABLE_TEST_ROUTES = _bool("ENABLE_TEST_ROUTES", True)  # routes /api/test/* (admin uniquement)

# --- Base de données ---------------------------------------------------------
DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": _int("DB_PORT", 5432),
    "dbname": os.getenv("DB_NAME", "rfid_stock"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}
DB_POOL_MIN = _int("DB_POOL_MIN", 1)
DB_POOL_MAX = _int("DB_POOL_MAX", 10)

# --- MQTT --------------------------------------------------------------------
MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = _int("MQTT_PORT", 1883)
TOPIC_RAW = "rfid/scan/raw"
TOPIC_MOUVEMENT = "stock/mouvement/effectue"
# True : un scan dont l'opérateur est absent ou n'est pas un compte actif est rejeté.
# Laisser à False tant que le firmware n'envoie que l'UID du tag.
STRICT_OPERATOR = _bool("STRICT_OPERATOR", False)
BADGE_SESSION_MINUTES = _int("BADGE_SESSION_MINUTES", 5)

# --- LLM ---------------------------------------------------------------------
GROQ_API_KEY = os.getenv("GROQ_API_KEY", "")
OPENAI_API_KEY = os.getenv("OPENAI_API_KEY", "")
GROQ_MODEL = os.getenv("GROQ_MODEL", "openai/gpt-oss-20b")
OPENAI_MODEL = os.getenv("OPENAI_MODEL", "gpt-4o-mini")
LLM_MAX_ALERTES = _int("LLM_MAX_ALERTES", 10)

# --- Authentification --------------------------------------------------------
ACCESS_TOKEN_EXPIRE_MINUTES = _int("ACCESS_TOKEN_EXPIRE_MINUTES", 480)
LOGIN_MAX_ATTEMPTS = _int("LOGIN_MAX_ATTEMPTS", 5)
LOGIN_WINDOW_SECONDS = _int("LOGIN_WINDOW_SECONDS", 300)

_INSECURE_KEYS = {"", "changeme", "changeme_secret_key_very_long", "mets_une_longue_chaine_aleatoire"}
SECRET_KEY = os.getenv("SECRET_KEY", "")
if SECRET_KEY in _INSECURE_KEYS or len(SECRET_KEY) < 32:
    raise RuntimeError(
        "SECRET_KEY manquant ou trop faible (32 caractères minimum, valeur d'exemple interdite). "
        "Générez-en une avec : python -c \"import secrets; print(secrets.token_urlsafe(48))\" "
        "puis placez-la dans backend/.env"
    )
