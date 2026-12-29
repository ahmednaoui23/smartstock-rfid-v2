"""Jeu de données de démonstration (articles, historique, alertes).

Usage (depuis backend/) :  python -m scripts.seed_demo [--yes] [--loop]
  --yes   ne pas demander de confirmation
  --loop  continue à publier des scans MQTT automatiques (broker requis)
ATTENTION : nettoie les tables articles/mouvements/alertes avant d'insérer.
"""
import psycopg2
from psycopg2.extras import RealDictCursor
from datetime import date, timedelta
import random
import os
import time
import paho.mqtt.client as mqtt
from dotenv import load_dotenv

load_dotenv(os.path.join(os.path.dirname(__file__), "..", ".env"))

DB_CONFIG = {
    "host": os.getenv("DB_HOST", "localhost"),
    "port": int(os.getenv("DB_PORT", 5432)),
    "dbname": os.getenv("DB_NAME", "rfid_stock"),
    "user": os.getenv("DB_USER", "postgres"),
    "password": os.getenv("DB_PASSWORD", ""),
}

MQTT_BROKER = os.getenv("MQTT_BROKER", "localhost")
MQTT_PORT = int(os.getenv("MQTT_PORT", 1883))

ARTICLES = [
    ("A1B2C3D4", "Bobine coton bleu",      "matiere_premiere", 15, 1, 3,  "Zone reception",  date.today() + timedelta(days=90)),
    ("B2C3D4E5", "Carton boutons PVC",     "composant",         8,  1, 2,  "Zone reception",  None),
    ("C3D4E5F6", "Rouleau tissu polyester","matiere_premiere", 20, 2, 5,  "Zone production", date.today() + timedelta(days=5)),
    ("D4E5F6A7", "Fil synthetique rouge",  "matiere_premiere",  3,  1, 4,  "Zone reception",  None),
    ("E5F6A7B8", "Etiquettes thermiques",   "consommable",      100, 10, 20, "Zone expedition", date.today() + timedelta(days=180)),
    ("F6A7B8C9", "Bobine fil blanc",        "matiere_premiere",  0,  1, 3,  "Zone production", None),
    ("A7B8C9D0", "Colle textile",           "consommable",       2,  1, 5,  "Zone reception",  date.today() + timedelta(days=3)),
]


def nettoyer_base():
    """Supprime les articles non identifiés et les doublons."""
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    cur = conn.cursor()

    cur.execute("""
        DELETE FROM alertes WHERE uid_tag IN (
            SELECT uid_tag FROM articles WHERE nom = 'Article non identifie'
        )
    """)

    cur.execute("""
        DELETE FROM mouvements WHERE uid_tag IN (
            SELECT uid_tag FROM articles WHERE nom = 'Article non identifie'
        )
    """)

    cur.execute("DELETE FROM articles WHERE nom = 'Article non identifie'")

    cur.execute("""
        DELETE FROM articles WHERE id NOT IN (
            SELECT MAX(id) FROM articles GROUP BY nom
        )
    """)

    conn.commit()
    cur.close()
    conn.close()
    print("  ✓ Nettoyage terminé")


def upsert_articles():
    """Crée ou met à jour les articles avec UIDs fixes."""
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    cur = conn.cursor()

    print("\n📦 Initialisation des articles (UIDs fixes)...")
    uids = []

    for uid, nom, type_art, qte, qte_par_tag, seuil, zone, peremption in ARTICLES:
        statut = "en_stock" if qte > 0 else "hors_stock"

        cur.execute("""
            INSERT INTO articles
            (uid_tag, nom, type, quantite_actuelle, quantite_par_tag, seuil_min, emplacement_actuel, statut, date_peremption)
            VALUES (%s, %s, %s, %s, %s, %s, %s, %s, %s)
            ON CONFLICT (uid_tag) DO UPDATE SET
                nom = EXCLUDED.nom,
                type = EXCLUDED.type,
                quantite_actuelle = EXCLUDED.quantite_actuelle,
                quantite_par_tag = EXCLUDED.quantite_par_tag,
                seuil_min = EXCLUDED.seuil_min,
                emplacement_actuel = EXCLUDED.emplacement_actuel,
                statut = EXCLUDED.statut,
                date_peremption = EXCLUDED.date_peremption
        """, (uid, nom, type_art, qte, qte_par_tag, seuil, zone, statut, peremption))

        uids.append((uid, nom, qte, seuil, zone))
        print(f"  ✓ {nom} (UID: {uid})")

    conn.commit()
    cur.close()
    conn.close()
    return uids


def generer_historique(uids):
    """Génère l'historique des mouvements seulement si la table est vide."""
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) as total FROM mouvements")
    total = cur.fetchone()["total"]

    if total > 0:
        print(f"\n📊 Historique déjà présent ({total} mouvements) — pas de régénération")
        cur.close()
        conn.close()
        return

    print("\n📊 Génération de l'historique des mouvements (30 jours)...")
    for uid, nom, qte, seuil, zone in uids:
        nb_mvts = random.randint(4, 12)

        for i in range(nb_mvts):
            type_mvt = "ENTREE" if i % 2 == 0 else "SORTIE"
            jours_ago = random.randint(0, 30)

            cur.execute("""
                INSERT INTO mouvements (uid_tag, type_mouvement, quantite, emplacement, operateur, "timestamp")
                VALUES (%s, %s, %s, %s, %s, NOW() - (%s * INTERVAL '1 day'))
            """, (uid, type_mvt, 1, zone, "operateur_test", jours_ago))

    conn.commit()
    cur.close()
    conn.close()
    print("  ✓ Historique généré")


def generer_alertes(uids):
    """Génère les alertes initiales seulement si la table est vide."""
    conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
    cur = conn.cursor()

    cur.execute("SELECT COUNT(*) as total FROM alertes")
    total = cur.fetchone()["total"]

    if total > 0:
        print(f"\n🔔 Alertes déjà présentes ({total}) — pas de régénération")
        cur.close()
        conn.close()
        return

    print("\n🔔 Génération des alertes initiales...")
    for uid, nom, qte, seuil, zone in uids:
        if qte == 0:
            cur.execute("""
                INSERT INTO alertes (uid_tag, type_alerte, message)
                VALUES (%s, %s, %s)
            """, (uid, "rupture", f"RUPTURE : {nom} — stock épuisé"))
        elif qte <= seuil:
            cur.execute("""
                INSERT INTO alertes (uid_tag, type_alerte, message)
                VALUES (%s, %s, %s)
            """, (uid, "stock_min", f"Stock bas : {nom} — quantité={qte}, seuil={seuil}"))

    conn.commit()
    cur.close()
    conn.close()
    print("  ✓ Alertes générées")


def publier_scan_mqtt(uid_tag: str, nom: str, operateur: str = "auto_generator"):
    try:
        client = mqtt.Client(mqtt.CallbackAPIVersion.VERSION2, client_id="data-generator")
        client.connect(MQTT_BROKER, MQTT_PORT, 60)
        payload = f"{uid_tag}::{operateur}:Entrepot Principal"
        client.publish("rfid/scan/raw", payload)
        client.disconnect()
        print(f"  📡 Scan publié : {nom} ({uid_tag})")
        return True
    except Exception as e:
        print(f"  ✗ Erreur MQTT : {e}")
        return False


def get_articles_aleatoires(n: int = 1):
    try:
        conn = psycopg2.connect(**DB_CONFIG, cursor_factory=RealDictCursor)
        cur = conn.cursor()
        cur.execute("""
            SELECT uid_tag, nom FROM articles
            WHERE nom <> 'Article non identifie'
            ORDER BY RANDOM() LIMIT %s
        """, (n,))
        rows = cur.fetchall()
        cur.close()
        conn.close()
        return rows
    except Exception as e:
        print(f"  ✗ Erreur DB : {e}")
        return []


def boucle_auto_scan(intervalle: int = 10):
    print(f"\n🔄 Auto-scan démarré — 1 scan toutes les {intervalle} secondes")
    print("   Appuyez sur Ctrl+C pour arrêter\n")
    cycle = 0

    while True:
        cycle += 1
        print(f"--- Cycle #{cycle} [{time.strftime('%H:%M:%S')}] ---")
        articles = get_articles_aleatoires(1)

        if not articles:
            print("  ⚠ Aucun article en base")
        else:
            article = articles[0]
            publier_scan_mqtt(article["uid_tag"], article["nom"])

        print(f"  ⏳ Prochain scan dans {intervalle}s...")
        time.sleep(intervalle)


if __name__ == "__main__":
    print("=" * 50)
    print("  RFID Data Generator — DIVA v2.0")
    print("=" * 50)

    if "--yes" not in __import__("sys").argv and input(
        "Cette opération EFFACE articles, mouvements et alertes. Tapez OUI pour continuer : "
    ) != "OUI":
        raise SystemExit("Annulé.")

    print("\n🧹 Nettoyage des articles non identifiés et doublons...")
    nettoyer_base()

    uids = upsert_articles()
    generer_historique(uids)
    generer_alertes(uids)

    print("\n✅ Base de données prête et propre !")
    print("\n⚠️  IMPORTANT : Si tu as des tags RFID physiques,")
    print("   remplace les UIDs fixes dans ARTICLES[] par leurs vrais UIDs.")
    print("   UIDs actuels de tes tags physiques :")
    print("   - Tag 1 : 56C8F005")
    print("   - Tag 2 : 9330D206")
    print("   - Tag 3 : 36F9CD06")

    if "--loop" in __import__("sys").argv:      # envoie un scan MQTT toutes les 10 s (Ctrl+C pour arrêter)
        boucle_auto_scan(intervalle=10)