# Démo temps réel autonome (sans base de données)

Simulateur FastAPI + dashboard HTML/JS pur, utile pour présenter l'interface sans PostgreSQL ni ESP32.
Les données sont générées en mémoire. **Outil de démonstration uniquement** (CORS ouvert, aucune authentification).

```bash
cd tools/demo-temps-reel
python -m venv venv && source venv/bin/activate      # Windows : venv\Scripts\activate
pip install -r requirements.txt
uvicorn serveur_simulation:app --port 8010
```
Ouvrir ensuite `dashboard/index.html` dans le navigateur (WebSocket `ws://localhost:8010/ws/flux`).
