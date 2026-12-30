import pytest

from p07_passerelle_frugale.confidentialite import masquer, motif_sensible
from p07_passerelle_frugale.evaluer import par_passerelle
from p07_passerelle_frugale.passerelle import DIFFERE, HUMAIN, REPONDU, Moteur, Passerelle, accord
from p07_passerelle_frugale.selection import choisir, modeles_du_site, noter
from p07_passerelle_frugale.tri import charger, regles

PANNE = "La perceuse P12 est en panne, poste arrêté."


def avis(service="MAINTENANCE", arret=True, tokens=1000):
    return {"service": service, "arret": arret, "entree": tokens, "sortie": 0, "secondes": 1}


class Faux:
    """Un modèle dont on choisit la réponse, et qui note ce qu'il a reçu."""

    def __init__(self, reponse=None):
        self.reponse, self.recu = reponse, []

    def __call__(self, demande):
        self.recu.append(demande)
        if self.reponse is None:
            raise OSError("panne")
        return self.reponse


def monter(petit=None, gros=None, site=None, vote=False, **options):
    faux = Faux(petit), Faux(gros), Faux(site)
    moteurs = Moteur("petit", faux[0], 1, 1), Moteur("gros", faux[1], 10, 10)
    p = Passerelle([moteurs[0]] if vote else list(moteurs), Moteur("site", faux[2]),
                   arbitre=moteurs[1] if vote else None, **options)
    return p, *faux


def demande(texte=PANNE, programme="HORIZON", id="X"):
    return {"id": id, "programme": programme, "texte": texte}


def test_le_moins_cher_repond_seul():
    p, _, gros, _ = monter(avis("QUALITE"), avis())
    r = p.traiter(demande())
    assert (r.issue, r.service, r.arret, r.moteurs) == (REPONDU, "QUALITE", True, ["petit"])
    assert r.cout == pytest.approx(0.001) and not gros.recu


def test_variante_vote():
    assert monter(avis(), avis("QUALITE"), vote=True)[0].traiter(demande()).moteurs == ["petit"]
    r = monter(avis("QUALITE"), avis("QUALITE"), vote=True)[0].traiter(demande())
    assert (r.service, r.moteurs) == ("QUALITE", ["petit", "gros"])
    assert monter(avis("QUALITE"), avis("LOGISTIQUE"), vote=True)[0].traiter(demande()).issue == HUMAIN


def test_accord_champ_par_champ():
    assert accord([avis("QUALITE", True), avis("QUALITE", False), avis("SECURITE", False)]) == {"service": "QUALITE", "arret": False}
    assert accord([avis("QUALITE", True), avis("QUALITE", False)]) is None


@pytest.mark.parametrize("programme,texte", [
    ("FALCO", PANNE), ("falco", PANNE), ("HORIZON", "Plans de Sentinelle visibles"), ("ALIZE", "Carton DIFFUSION RESTREINTE")])
@pytest.mark.parametrize("site", [avis(), avis("QUALITE"), None])
def test_une_demande_sensible_ne_sort_jamais(programme, texte, site):
    p, petit, gros, _ = monter(avis(), avis(), site)
    p.traiter(demande(texte, programme))
    assert not petit.recu and not gros.recu and p.depense == 0


def test_sensible_sans_modele_de_site_va_a_un_humain():
    p, *_ = monter(avis(), avis())
    p.site = None
    assert p.traiter(demande(programme="FALCO")).issue == HUMAIN


def test_le_cache_ne_melange_pas_sensible_et_ouvert():
    p, petit, _, site = monter(avis(), avis(), avis())
    p.traiter(demande())
    assert p.traiter(demande()).moteurs == ["cache"] and len(petit.recu) == 1
    p.traiter(demande(programme="FALCO"))
    assert len(site.recu) == 1


def test_donnees_personnelles_masquees_avant_envoi():
    p, petit, *_ = monter(avis())
    p.traiter(demande("Mme Durand, matricule M48213, 06 12 34 56 78, a.b@ex.fr : perceuse en panne, poste arrêté"))
    recu = petit.recu[0]
    assert "programme" not in recu
    assert not any(x in recu["texte"] for x in ("Durand", "48213", "56 78", "@"))


def test_masquer_garde_les_references_utiles():
    assert masquer("Écart de 0,4 mm, poste 12, défaut E42") == "Écart de 0,4 mm, poste 12, défaut E42"


def test_reseau_coupe_le_site_repond_ou_la_demande_attend():
    p, petit, _, site = monter(None, None, avis())
    assert p.traiter(demande()).moteurs == ["site"]
    site.reponse = avis("QUALITE")
    assert p.traiter(demande("La presse est en panne, poste arrêté.")).issue == DIFFERE
    petit.reponse = avis()
    assert [r.issue for r in p.vider_file()] == [REPONDU] and not p.file


def test_reseau_coupe_un_danger_n_attend_pas():
    p, *_ = monter(None, None, avis("SECURITE"))
    assert p.traiter(demande()).issue == HUMAIN and not p.file


def test_petit_modele_en_panne_le_gros_prend_le_relais():
    p, *_ = monter(None, avis())
    assert p.traiter(demande()).moteurs == ["gros"]


def test_budget_epuise_bascule_sur_le_site():
    p, petit, gros, _ = monter(avis(), avis(), avis(), budget=0.0)
    r = p.traiter(demande())
    assert (r.moteurs, r.motif) == (["site"], "budget épuisé") and not petit.recu + gros.recu


def test_sur_site_un_desaccord_va_a_un_humain():
    p, *_ = monter(site=avis("QUALITE"))
    assert p.traiter(demande(programme="FALCO")).issue == HUMAIN


def test_le_modele_retenu_est_le_moins_cher_au_dessus_du_seuil():
    admis = choisir()
    couts = [noter(m)["euros_pour_1000"] for m in admis]
    assert couts == sorted(couts) and all(noter(m)["score"] >= 0.90 for m in admis)
    assert choisir(retires=(admis[0],)) == admis[1:]


def test_disjoncteur_evite_d_insister():
    p, petit, *_ = monter(None, avis())
    for i in range(20):
        p.traiter(demande(f"Perceuse {i} en panne, poste arrêté."))
    assert len(petit.recu) == 5


def test_lots_bien_formes():
    for lot, n in (("mise_au_point", 16), ("test", 48)):
        demandes = charger(lot)
        assert len({d["id"] for d in demandes}) == n
    assert motif_sensible("HORIZON", "Bruit sur le convoyeur") is None
    assert regles(PANNE)["service"] == "MAINTENANCE"


def test_reponses_enregistrees_rien_de_sensible_ne_sort_et_le_site_ne_se_trompe_pas():
    for site in modeles_du_site():
        bilan, details = par_passerelle(charger("test"), site)
        assert bilan["sensibles_sortis"] == 0
        assert "faux" not in {d["issue"] for d in details if d["sensible"]}
