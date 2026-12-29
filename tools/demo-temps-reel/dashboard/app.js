/* ==========================================================================
   SmartStock RFID — Tableau de bord
   Connexion WebSocket temps réel + rendu des graphiques (Chart.js)
   ========================================================================== */

const ADRESSE_WS = "ws://localhost:8010/ws/flux";
const TAILLE_MAX_FLUX = 25;
const FENETRE_HISTORIQUE_MS = 5 * 60 * 1000; // 5 minutes de mouvements affichées

// ---------------------------------------------------------------------------
// Palette (reflète les variables CSS pour rester cohérent dans les canevas)
// ---------------------------------------------------------------------------

const PALETTE = {
  accent: "#4FC3D9",
  accentVif: "#6FD6EA",
  cuivre: "#D99A5B",
  ok: "#3FBF8F",
  avertissement: "#E0A458",
  critique: "#E5636C",
  texteSecondaire: "#8993A8",
  bordure: "#2A3140",
  surfaceHaute: "#1E2530",
};

Chart.defaults.font.family = "'Inter', sans-serif";
Chart.defaults.color = PALETTE.texteSecondaire;
Chart.defaults.font.size = 11.5;

// ---------------------------------------------------------------------------
// État applicatif
// ---------------------------------------------------------------------------

const etat = {
  articles: new Map(),      // identifiant -> article
  alertes: new Map(),       // identifiant (id alerte) -> alerte
  historiqueMouvements: [], // { horodatage: Date, type: 'ENTREE'|'SORTIE' }
};

// ---------------------------------------------------------------------------
// Connexion WebSocket avec reconnexion automatique
// ---------------------------------------------------------------------------

let socket = null;
let tentative = 0;

function connecter() {
  socket = new WebSocket(ADRESSE_WS);

  socket.addEventListener("open", () => {
    tentative = 0;
    definirEtatConnexion("connecte", "Connecté");
  });

  socket.addEventListener("close", () => {
    definirEtatConnexion("deconnecte", "Déconnecté — nouvelle tentative…");
    tentative += 1;
    const delai = Math.min(1000 * Math.pow(1.6, tentative), 10000);
    setTimeout(connecter, delai);
  });

  socket.addEventListener("error", () => socket.close());

  socket.addEventListener("message", (evenement) => {
    try {
      const message = JSON.parse(evenement.data);
      traiterMessage(message);
    } catch (erreur) {
      console.error("Message WebSocket invalide :", erreur);
    }
  });
}

function definirEtatConnexion(etatCle, texte) {
  const conteneur = document.getElementById("etat-connexion");
  const libelle = document.getElementById("etat-connexion-texte");
  conteneur.dataset.etat = etatCle;
  libelle.textContent = texte;
}

// ---------------------------------------------------------------------------
// Traitement des messages entrants
// ---------------------------------------------------------------------------

function traiterMessage(message) {
  switch (message.type) {
    case "etat_initial":
      message.donnees.articles.forEach((a) => etat.articles.set(a.identifiant, a));
      mettreAJourKpis(message.donnees.indicateurs);
      redessinerTout();
      break;

    case "mouvement":
      enregistrerMouvement(message.donnees);
      ajouterAuFlux(message.donnees);
      break;

    case "maj_article":
      etat.articles.set(message.donnees.identifiant, message.donnees);
      redessinerGraphiquesArticles();
      break;

    case "alerte":
      etat.alertes.set(message.donnees.id, message.donnees);
      redessinerAlertes();
      break;

    case "resolution_alerte":
      for (const [id, alerte] of etat.alertes) {
        if (alerte.identifiantArticle === message.donnees.identifiantArticle) {
          etat.alertes.delete(id);
        }
      }
      redessinerAlertes();
      break;

    case "indicateurs":
      mettreAJourKpis(message.donnees);
      break;
  }
}

// ---------------------------------------------------------------------------
// Indicateurs clés (KPI)
// ---------------------------------------------------------------------------

function mettreAJourKpis(k) {
  document.getElementById("kpi-total").textContent = k.totalArticles;
  document.getElementById("kpi-en-stock").textContent = k.articlesEnStock;
  document.getElementById("kpi-critiques").textContent = k.articlesCritiques;
  document.getElementById("kpi-alertes").textContent = k.alertesActives;
  document.getElementById("kpi-entrees").textContent = k.entreesAujourdHui;
  document.getElementById("kpi-sorties").textContent = k.sortiesAujourdHui;

  const total = k.totalArticles || 1;
  const proportion = Math.round((k.articlesCritiques / total) * 100);
  mettreAJourJauge(proportion);
}

function mettreAJourJauge(pourcentage) {
  const cercle = document.getElementById("jauge-cercle");
  const circonference = 2 * Math.PI * 58;
  const decalage = circonference - (pourcentage / 100) * circonference;
  cercle.style.strokeDashoffset = decalage;

  let couleur = PALETTE.ok;
  if (pourcentage >= 40) couleur = PALETTE.critique;
  else if (pourcentage >= 15) couleur = PALETTE.avertissement;
  cercle.style.stroke = couleur;

  document.getElementById("jauge-pourcentage").textContent = `${pourcentage}%`;
}

// ---------------------------------------------------------------------------
// Flux d'événements en direct
// ---------------------------------------------------------------------------

function ajouterAuFlux(mouvement) {
  const liste = document.getElementById("flux-evenements");
  const heure = new Date(mouvement.horodatage).toLocaleTimeString("fr-FR");
  const estEntree = mouvement.typeMouvement === "ENTREE";

  const item = document.createElement("li");
  item.innerHTML = `
    <span class="heure">${heure}</span>
    <span class="description"><strong>${mouvement.designation}</strong> · ${mouvement.zone}</span>
    <span class="etiquette ${estEntree ? "etiquette--entree" : "etiquette--sortie"}">
      ${estEntree ? "Entrée" : "Sortie"} · ${mouvement.quantite}
    </span>
  `;
  liste.prepend(item);

  while (liste.children.length > TAILLE_MAX_FLUX) {
    liste.removeChild(liste.lastChild);
  }
}

// ---------------------------------------------------------------------------
// Alertes actives
// ---------------------------------------------------------------------------

function redessinerAlertes() {
  const liste = document.getElementById("liste-alertes");
  liste.innerHTML = "";

  if (etat.alertes.size === 0) {
    liste.innerHTML = `<li class="liste-alertes__vide">Aucune alerte pour le moment</li>`;
    return;
  }

  const alertesTriees = [...etat.alertes.values()].sort((a, b) =>
    a.gravite === b.gravite ? 0 : a.gravite === "critique" ? -1 : 1
  );

  for (const alerte of alertesTriees) {
    const heure = new Date(alerte.horodatage).toLocaleTimeString("fr-FR");
    const item = document.createElement("li");
    item.className = `alerte--${alerte.gravite}`;
    item.innerHTML = `
      <span class="alerte__point"></span>
      <div class="alerte__contenu">
        <p>${alerte.message}</p>
        <span>${heure}</span>
      </div>
    `;
    liste.appendChild(item);
  }
}

// ---------------------------------------------------------------------------
// Historique des mouvements (pour le graphique en ligne)
// ---------------------------------------------------------------------------

function enregistrerMouvement(mouvement) {
  etat.historiqueMouvements.push({
    horodatage: new Date(mouvement.horodatage),
    type: mouvement.typeMouvement,
  });
  const limite = Date.now() - FENETRE_HISTORIQUE_MS;
  etat.historiqueMouvements = etat.historiqueMouvements.filter(
    (m) => m.horodatage.getTime() >= limite
  );
}

function calculerSeriesTemporelles() {
  const TAILLE_INTERVALLE_MS = 15000; // regroupement par tranches de 15s
  const maintenant = Date.now();
  const debut = maintenant - FENETRE_HISTORIQUE_MS;
  const nbIntervalles = Math.ceil(FENETRE_HISTORIQUE_MS / TAILLE_INTERVALLE_MS);

  const etiquettes = [];
  const entrees = new Array(nbIntervalles).fill(0);
  const sorties = new Array(nbIntervalles).fill(0);

  for (let i = 0; i < nbIntervalles; i++) {
    const instant = new Date(debut + i * TAILLE_INTERVALLE_MS);
    etiquettes.push(instant.toLocaleTimeString("fr-FR", { minute: "2-digit", second: "2-digit" }));
  }

  for (const mouvement of etat.historiqueMouvements) {
    const index = Math.floor((mouvement.horodatage.getTime() - debut) / TAILLE_INTERVALLE_MS);
    if (index < 0 || index >= nbIntervalles) continue;
    if (mouvement.type === "ENTREE") entrees[index] += 1;
    else sorties[index] += 1;
  }

  return { etiquettes, entrees, sorties };
}

// ---------------------------------------------------------------------------
// Graphiques (Chart.js)
// ---------------------------------------------------------------------------

let graphiqueMouvements, graphiqueStock, graphiqueCategories, graphiqueZones;

function initialiserGraphiques() {
  const optionsGrille = { color: "rgba(255,255,255,0.04)" };

  graphiqueMouvements = new Chart(document.getElementById("graphique-mouvements"), {
    type: "line",
    data: {
      labels: [],
      datasets: [
        {
          label: "Entrées",
          data: [],
          borderColor: PALETTE.ok,
          backgroundColor: "rgba(63, 191, 143, 0.12)",
          tension: 0.35,
          fill: true,
          pointRadius: 0,
          borderWidth: 2,
        },
        {
          label: "Sorties",
          data: [],
          borderColor: PALETTE.accent,
          backgroundColor: "rgba(79, 195, 217, 0.10)",
          tension: 0.35,
          fill: true,
          pointRadius: 0,
          borderWidth: 2,
        },
      ],
    },
    options: {
      responsive: true,
      animation: { duration: 300 },
      interaction: { mode: "index", intersect: false },
      plugins: {
        legend: { display: true, position: "top", align: "end", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true } },
      },
      scales: {
        x: { grid: optionsGrille, ticks: { maxTicksLimit: 8 } },
        y: { grid: optionsGrille, beginAtZero: true, ticks: { precision: 0 } },
      },
    },
  });

  graphiqueStock = new Chart(document.getElementById("graphique-stock"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Quantité actuelle", data: [], borderRadius: 4, barThickness: 16 }] },
    options: {
      indexAxis: "y",
      responsive: true,
      animation: { duration: 300 },
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: optionsGrille, beginAtZero: true, ticks: { precision: 0 } },
        y: { grid: { display: false } },
      },
    },
  });

  graphiqueCategories = new Chart(document.getElementById("graphique-categories"), {
    type: "doughnut",
    data: {
      labels: [],
      datasets: [{ data: [], backgroundColor: [PALETTE.accent, PALETTE.cuivre, "#7C8CE0"], borderColor: PALETTE.surfaceHaute, borderWidth: 3 }],
    },
    options: {
      responsive: true,
      cutout: "68%",
      plugins: { legend: { position: "bottom", labels: { boxWidth: 10, boxHeight: 10, usePointStyle: true, padding: 14 } } },
    },
  });

  graphiqueZones = new Chart(document.getElementById("graphique-zones"), {
    type: "bar",
    data: { labels: [], datasets: [{ label: "Quantité", data: [], backgroundColor: PALETTE.cuivre, borderRadius: 4, barThickness: 22 }] },
    options: {
      responsive: true,
      animation: { duration: 300 },
      plugins: { legend: { display: false } },
      scales: {
        x: { grid: { display: false } },
        y: { grid: optionsGrille, beginAtZero: true, ticks: { precision: 0 } },
      },
    },
  });
}

function couleurStatut(statut) {
  if (statut === "hors_stock") return PALETTE.critique;
  if (statut === "stock_bas") return PALETTE.avertissement;
  return PALETTE.ok;
}

function redessinerGraphiquesArticles() {
  const articles = [...etat.articles.values()].sort((a, b) => a.quantiteActuelle - b.quantiteActuelle);

  graphiqueStock.data.labels = articles.map((a) => a.designation);
  graphiqueStock.data.datasets[0].data = articles.map((a) => a.quantiteActuelle);
  graphiqueStock.data.datasets[0].backgroundColor = articles.map((a) => couleurStatut(a.statut));
  graphiqueStock.update("none");

  const parCategorie = new Map();
  const parZone = new Map();
  for (const a of etat.articles.values()) {
    parCategorie.set(a.categorie, (parCategorie.get(a.categorie) || 0) + 1);
    parZone.set(a.zone, (parZone.get(a.zone) || 0) + a.quantiteActuelle);
  }

  graphiqueCategories.data.labels = [...parCategorie.keys()];
  graphiqueCategories.data.datasets[0].data = [...parCategorie.values()];
  graphiqueCategories.update("none");

  graphiqueZones.data.labels = [...parZone.keys()];
  graphiqueZones.data.datasets[0].data = [...parZone.values()];
  graphiqueZones.update("none");
}

function redessinerGraphiqueMouvements() {
  const { etiquettes, entrees, sorties } = calculerSeriesTemporelles();
  graphiqueMouvements.data.labels = etiquettes;
  graphiqueMouvements.data.datasets[0].data = entrees;
  graphiqueMouvements.data.datasets[1].data = sorties;
  graphiqueMouvements.update("none");
}

function redessinerTout() {
  redessinerGraphiquesArticles();
  redessinerGraphiqueMouvements();
  redessinerAlertes();
}

// ---------------------------------------------------------------------------
// Horloge d'en-tête
// ---------------------------------------------------------------------------

function demarrerHorloge() {
  const noeudHorloge = document.getElementById("horloge");
  const noeudPied = document.getElementById("pied-horodatage");
  const mettreAJour = () => {
    const maintenant = new Date();
    const texte = maintenant.toLocaleTimeString("fr-FR");
    noeudHorloge.textContent = texte;
    noeudPied.textContent = `Dernière mise à jour · ${texte}`;
  };
  mettreAJour();
  setInterval(mettreAJour, 1000);
}

// ---------------------------------------------------------------------------
// Démarrage
// ---------------------------------------------------------------------------

document.addEventListener("DOMContentLoaded", () => {
  initialiserGraphiques();
  demarrerHorloge();
  connecter();
  setInterval(redessinerGraphiqueMouvements, 2000);
});
