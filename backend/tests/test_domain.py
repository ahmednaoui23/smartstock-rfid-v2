from datetime import date

from modules.alertes.domain import PEREMPTION_PROCHE, RUPTURE, STOCK_MIN, evaluer_alertes
from modules.mouvements.models import DeterminantMouvement
from tests.fakes import make_article

AUJOURD_HUI = date(2026, 12, 15)


def test_premiere_lecture_est_une_entree():
    assert DeterminantMouvement.determiner(None) == "ENTREE"


def test_alternance_entree_sortie():
    assert DeterminantMouvement.determiner("ENTREE") == "SORTIE"
    assert DeterminantMouvement.determiner("SORTIE") == "ENTREE"


def test_mode_force_prioritaire():
    assert DeterminantMouvement.determiner("ENTREE", "ENTREE") == "ENTREE"
    assert DeterminantMouvement.determiner("SORTIE", "SORTIE") == "SORTIE"


def test_entree_incremente_le_stock():
    a = make_article(quantite_actuelle=0, quantite_par_tag=3, statut="hors_stock")
    a.appliquer_entree()
    assert a.quantite_actuelle == 3 and a.statut == "en_stock"


def test_sortie_ne_descend_jamais_sous_zero():
    a = make_article(quantite_actuelle=1, quantite_par_tag=5)
    a.appliquer_sortie()
    assert a.quantite_actuelle == 0 and a.statut == "hors_stock"


def test_alerte_rupture():
    specs = evaluer_alertes("X", 0, 3, None, AUJOURD_HUI)
    assert [s.type_alerte for s in specs] == [RUPTURE]


def test_alerte_stock_bas_inclut_le_seuil():
    assert [s.type_alerte for s in evaluer_alertes("X", 3, 3, None, AUJOURD_HUI)] == [STOCK_MIN]
    assert evaluer_alertes("X", 4, 3, None, AUJOURD_HUI) == []


def test_alerte_peremption_dans_la_fenetre():
    assert [s.type_alerte for s in evaluer_alertes("X", 50, 3, date(2026, 12, 22), AUJOURD_HUI)] == [PEREMPTION_PROCHE]
    assert evaluer_alertes("X", 50, 3, date(2026, 12, 23), AUJOURD_HUI) == []   # 8 jours : trop tôt
    assert evaluer_alertes("X", 50, 3, date(2026, 12, 14), AUJOURD_HUI) == []   # déjà périmé : hors règle


def test_plusieurs_alertes_cumulees():
    types = {s.type_alerte for s in evaluer_alertes("X", 0, 3, date(2026, 12, 16), AUJOURD_HUI)}
    assert types == {RUPTURE, PEREMPTION_PROCHE}
