-- SmartStock RFID — schéma PostgreSQL.
-- Idempotent : peut être rejoué sans risque sur une base existante
-- (CREATE ... IF NOT EXISTS + ALTER ... ADD COLUMN IF NOT EXISTS).

CREATE TABLE IF NOT EXISTS articles (
    id                  SERIAL PRIMARY KEY,
    uid_tag             VARCHAR(16)   UNIQUE NOT NULL,
    nom                 VARCHAR(255)  NOT NULL,
    type                VARCHAR(50)   NOT NULL DEFAULT 'non_defini',
    quantite_actuelle   NUMERIC(12,2) NOT NULL DEFAULT 0,
    quantite_par_tag    NUMERIC(12,2) NOT NULL DEFAULT 1,
    seuil_min           NUMERIC(12,2) NOT NULL DEFAULT 0,
    date_peremption     DATE,
    emplacement_actuel  VARCHAR(100)  NOT NULL DEFAULT 'Zone reception',
    statut              VARCHAR(20)   NOT NULL DEFAULT 'en_stock',
    entrepot            VARCHAR(100)  NOT NULL DEFAULT 'Entrepot Principal',
    date_creation       TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS mouvements (
    id              SERIAL PRIMARY KEY,
    uid_tag         VARCHAR(16)   NOT NULL,
    type_mouvement  VARCHAR(10)   NOT NULL CHECK (type_mouvement IN ('ENTREE', 'SORTIE')),
    quantite        NUMERIC(12,2) NOT NULL DEFAULT 1,
    emplacement     VARCHAR(100),
    operateur       VARCHAR(50)   NOT NULL DEFAULT 'non_identifie',
    mode_scan       VARCHAR(10)   NOT NULL DEFAULT 'AUTO',
    entrepot        VARCHAR(100)  NOT NULL DEFAULT 'Entrepot Principal',
    "timestamp"     TIMESTAMPTZ   NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS alertes (
    id           SERIAL PRIMARY KEY,
    uid_tag      VARCHAR(16),
    type_alerte  VARCHAR(30) NOT NULL,
    message      TEXT        NOT NULL,
    resolue      BOOLEAN     NOT NULL DEFAULT FALSE,
    "timestamp"  TIMESTAMPTZ NOT NULL DEFAULT NOW()
);

CREATE TABLE IF NOT EXISTS utilisateurs (
    id               SERIAL PRIMARY KEY,
    username         VARCHAR(50)  UNIQUE NOT NULL,
    hashed_password  VARCHAR(255) NOT NULL,
    role             VARCHAR(20)  DEFAULT 'operateur',
    actif            BOOLEAN      DEFAULT TRUE,
    date_creation    TIMESTAMPTZ  DEFAULT NOW()
);

-- Compatibilité avec les bases créées avant l'introduction de ces colonnes
ALTER TABLE articles   ADD COLUMN IF NOT EXISTS entrepot        VARCHAR(100) NOT NULL DEFAULT 'Entrepot Principal';
ALTER TABLE articles   ADD COLUMN IF NOT EXISTS date_peremption DATE;
ALTER TABLE mouvements ADD COLUMN IF NOT EXISTS operateur       VARCHAR(50)  NOT NULL DEFAULT 'non_identifie';
ALTER TABLE mouvements ADD COLUMN IF NOT EXISTS mode_scan       VARCHAR(10)  NOT NULL DEFAULT 'AUTO';
ALTER TABLE mouvements ADD COLUMN IF NOT EXISTS entrepot        VARCHAR(100) NOT NULL DEFAULT 'Entrepot Principal';
ALTER TABLE alertes    ADD COLUMN IF NOT EXISTS resolue         BOOLEAN      NOT NULL DEFAULT FALSE;
ALTER TABLE utilisateurs ADD COLUMN IF NOT EXISTS badge_uid     VARCHAR(16);

-- Index des requêtes fréquentes (historique, dernier mouvement d'un tag, alertes actives)
CREATE INDEX IF NOT EXISTS idx_mouvements_uid_ts ON mouvements (uid_tag, "timestamp" DESC);
CREATE INDEX IF NOT EXISTS idx_mouvements_ts     ON mouvements ("timestamp" DESC);
CREATE INDEX IF NOT EXISTS idx_alertes_actives   ON alertes (uid_tag, type_alerte) WHERE resolue = FALSE;
CREATE INDEX IF NOT EXISTS idx_articles_entrepot ON articles (entrepot);
CREATE UNIQUE INDEX IF NOT EXISTS idx_utilisateurs_badge ON utilisateurs (badge_uid) WHERE badge_uid IS NOT NULL;
