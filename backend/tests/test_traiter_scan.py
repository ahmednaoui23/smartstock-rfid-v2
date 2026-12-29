from datetime import date, datetime, timezone

import pytest

from modules.ingestion.service import (
    OperateurRefuse, PayloadInvalide, Scan, TraiterScan, parse_payload,
)
from tests.fakes import FakeAlerteStore, FakeArticleStore, FakeOperateurs, FakePublisher, make_article


def build(*articles, operateurs=("ahmed",), strict=False):
    store, alertes, publisher = FakeArticleStore(*articles), FakeAlerteStore(), FakePublisher()
    use_case = TraiterScan(
        store, alertes, FakeOperateurs(*operateurs), publisher, strict_operator=strict,
        today=lambda: date(2026, 12, 15), now=lambda: datetime(2026, 12, 15, 10, 0, tzinfo=timezone.utc),
    )
    return use_case, store, alertes, publisher


# ---- parse_payload ----------------------------------------------------------

def test_parse_uid_seul():
    scan = parse_payload("56c8f005\n")
    assert scan == Scan(uid="56C8F005", mode_force=None, operateur="non_identifie", entrepot="Entrepot Principal")


def test_parse_format_complet():
    scan = parse_payload("56C8F005:sortie:ahmed:Entrepot Nord")
    assert (scan.mode_force, scan.operateur, scan.entrepot) == ("SORTIE", "ahmed", "Entrepot Nord")


def test_parse_mode_vide_conserve_operateur():
    scan = parse_payload("56C8F005::ahmed:Entrepot Principal")
    assert scan.mode_force is None and scan.operateur == "ahmed"


@pytest.mark.parametrize("raw", ["", "ZZZZZZZZ", "1234567", "123456789", "56C8F005;DROP TABLE", "x" * 200])
def test_parse_rejette_les_uid_invalides(raw):
    with pytest.raises(PayloadInvalide):
        parse_payload(raw)


def test_parse_rejette_operateur_trop_long():
    with pytest.raises(PayloadInvalide):
        parse_payload("56C8F005::" + "a" * 51)


# ---- cas d'usage ------------------------------------------------------------

def test_tag_inconnu_cree_une_alerte_sans_mouvement():
    uc, store, alertes, pub = build()
    res = uc.executer(Scan(uid="DEADBEEF"))
    assert res.statut == "TAG_INCONNU"
    assert alertes.creees[0][:2] == ("DEADBEEF", "tag_inconnu")
    assert store.mouvements == [] and pub.mouvements == []
    assert pub.alertes[0]["type_alerte"] == "tag_inconnu"


def test_alternance_automatique_entree_sortie():
    uc, store, _, pub = build(make_article(quantite_actuelle=5))
    r1 = uc.executer(Scan(uid="A1B2C3D4"))
    r2 = uc.executer(Scan(uid="A1B2C3D4"))
    assert (r1.event["type_mouvement"], r1.event["quantite_actuelle"]) == ("ENTREE", 6)
    assert (r2.event["type_mouvement"], r2.event["quantite_actuelle"]) == ("SORTIE", 5)
    assert len(pub.mouvements) == 2


def test_mode_force_est_trace():
    uc, store, _, _ = build(make_article())
    res = uc.executer(Scan(uid="A1B2C3D4", mode_force="SORTIE"))
    assert res.event["type_mouvement"] == "SORTIE" and res.event["mode_scan"] == "FORCE"
    assert store.mouvements[0]["mode"] == "FORCE"


def test_sortie_jusqu_a_la_rupture_declenche_alerte_et_statut():
    uc, store, alertes, pub = build(make_article(quantite_actuelle=1, seuil_min=2))
    res = uc.executer(Scan(uid="A1B2C3D4", mode_force="SORTIE"))
    assert store.articles["A1B2C3D4"].statut == "hors_stock"
    assert [a[1] for a in alertes.creees] == ["rupture"]
    assert pub.alertes[0]["type_alerte"] == "rupture"
    assert res.event["quantite_actuelle"] == 0


def test_alerte_non_dupliquee_si_deja_active():
    uc, _, alertes, pub = build(make_article(quantite_actuelle=2, seuil_min=2))
    uc.executer(Scan(uid="A1B2C3D4", mode_force="SORTIE"))   # 1 <= 2 -> stock_min
    uc.executer(Scan(uid="A1B2C3D4", mode_force="SORTIE"))   # 0 -> rupture (nouveau type)
    uc.executer(Scan(uid="A1B2C3D4", mode_force="SORTIE"))   # rupture déjà active
    assert [a[1] for a in alertes.creees] == ["stock_min", "rupture"]
    assert len(pub.alertes) == 2


def test_alerte_peremption():
    uc, _, alertes, _ = build(make_article(quantite_actuelle=50, date_peremption=date(2026, 12, 18)))
    uc.executer(Scan(uid="A1B2C3D4"))
    assert [a[1] for a in alertes.creees] == ["peremption_proche"]


def test_operateur_connu_est_conserve():
    uc, store, _, _ = build(make_article())
    uc.executer(Scan(uid="A1B2C3D4", operateur="ahmed"))
    assert store.mouvements[0]["operateur"] == "ahmed"


def test_operateur_inconnu_devient_non_identifie():
    uc, store, _, _ = build(make_article())
    uc.executer(Scan(uid="A1B2C3D4", operateur="pirate"))
    assert store.mouvements[0]["operateur"] == "non_identifie"


def test_mode_strict_refuse_operateur_inconnu_et_n_ecrit_rien():
    uc, store, _, pub = build(make_article(), strict=True)
    with pytest.raises(OperateurRefuse):
        uc.executer(Scan(uid="A1B2C3D4", operateur="pirate"))
    with pytest.raises(OperateurRefuse):
        uc.executer(Scan(uid="A1B2C3D4"))              # opérateur absent
    assert store.mouvements == [] and pub.mouvements == []


def test_mode_strict_accepte_operateur_actif():
    uc, store, _, _ = build(make_article(), strict=True)
    uc.executer(Scan(uid="A1B2C3D4", operateur="ahmed"))
    assert len(store.mouvements) == 1
