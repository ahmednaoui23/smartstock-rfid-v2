"""Configuration des tests.

- Les tests unitaires n'ont besoin d'aucun service externe.
- Les tests d'intégration (marqueur « integration ») utilisent PostgreSQL, uniquement si
  TEST_DB_NAME est défini. Ils ne lisent JAMAIS DB_* / .env afin de ne pas toucher à vos données,
  et refusent de tourner sur une base dont le nom ne contient pas « test ».
"""
import os

os.environ["SECRET_KEY"] = "cle-de-test-" + "x" * 40
os.environ.setdefault("MQTT_BROKER", "127.0.0.1")
os.environ["INITIAL_ADMIN_USERNAME"] = "admin_test"
os.environ["INITIAL_ADMIN_PASSWORD"] = "AdminTest#2026"
os.environ["LOGIN_MAX_ATTEMPTS"] = "1000"      # n'interfère pas avec les tests (le limiteur a ses tests)

TEST_DB = os.getenv("TEST_DB_NAME")
if TEST_DB:
    os.environ["DB_NAME"] = TEST_DB
    for suffix in ("HOST", "PORT", "USER", "PASSWORD"):
        value = os.getenv(f"TEST_DB_{suffix}")
        if value is not None:
            os.environ[f"DB_{suffix}"] = value

import pytest  # noqa: E402


def pytest_collection_modifyitems(config, items):
    if TEST_DB and "test" in TEST_DB.lower():
        return
    reason = "TEST_DB_NAME non défini (ou nom sans « test ») : tests d'intégration ignorés"
    for item in items:
        if "integration" in item.keywords:
            item.add_marker(pytest.mark.skip(reason=reason))
