from typing import Optional

from shared.database import execute_query


def get_user(username: str) -> Optional[dict]:
    """Utilisateur actif par nom, ou None."""
    return execute_query(
        "SELECT * FROM utilisateurs WHERE username = %s AND actif = TRUE",
        (username,), fetch_one=True,
    )


def get_user_by_badge(badge_uid: str) -> Optional[dict]:
    """Compte actif rattaché à ce badge, ou None."""
    return execute_query(
        "SELECT * FROM utilisateurs WHERE badge_uid = %s AND actif = TRUE",
        (badge_uid,), fetch_one=True,
    )


def set_badge(user_id: int, badge_uid: Optional[str]) -> Optional[dict]:
    """Associe (ou retire avec None) un badge à un compte. Lève UniqueViolation si déjà pris."""
    return execute_query(
        "UPDATE utilisateurs SET badge_uid = %s WHERE id = %s RETURNING id, username, role, badge_uid",
        (badge_uid, user_id), fetch_one=True,
    )


def uid_est_un_article(uid_tag: str) -> bool:
    return execute_query("SELECT 1 FROM articles WHERE uid_tag = %s", (uid_tag,), fetch_one=True) is not None


def create_user(username: str, hashed_password: str, role: str) -> dict:
    return execute_query(
        """
        INSERT INTO utilisateurs (username, hashed_password, role)
        VALUES (%s, %s, %s)
        RETURNING id, username, role, actif, date_creation
        """,
        (username, hashed_password, role), fetch_one=True,
    )


def get_all_users() -> list:
    return execute_query(
        "SELECT id, username, role, actif, badge_uid, date_creation FROM utilisateurs ORDER BY date_creation DESC",
        fetch_all=True,
    )


def deactivate_user(user_id: int) -> bool:
    row = execute_query(
        "UPDATE utilisateurs SET actif = FALSE WHERE id = %s RETURNING id",
        (user_id,), fetch_one=True,
    )
    return row is not None