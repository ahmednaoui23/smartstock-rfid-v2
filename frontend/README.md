# Frontend — SmartStock RFID

React 18 + Vite + Tailwind. Voir le [README principal](../README.md) pour l'ensemble du projet.

```bash
npm install
npm run dev      # http://localhost:5173 — proxy /api et /ws vers http://localhost:8000
npm run build    # production (servi par nginx dans le conteneur Docker)
```
Autre adresse de backend en développement : `VITE_BACKEND_URL=http://192.168.1.20:8000 npm run dev`.

- `src/contexts/AuthContext.jsx` : session, login/logout, déconnexion automatique sur 401
- `src/contexts/WebSocketContext.jsx` : **une seule** connexion WebSocket authentifiée, reconnexion progressive
- `src/components/ProtectedRoute.jsx` : routes protégées, avec restriction par rôle
- `src/services/api.js` : client axios, erreurs affichées via `Toaster`
