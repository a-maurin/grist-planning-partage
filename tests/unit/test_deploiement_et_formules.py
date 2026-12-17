# -*- coding: utf-8 -*-
"""
Tests unitaires hors ligne du Lot 2 : calendrier, formules multi-sites,
Compte_Absent, vues dynamiques, ACL et orchestration idempotente de déploiement.
"""

import datetime
import json
import os
import re
import sys
from types import SimpleNamespace
from unittest.mock import MagicMock

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import config as cfg
import configurer_colonnes as cc
import configurer_droits_planning as cdp
import configurer_vues_agents as cva
import configurer_vues_gestionnaires as cvg
import creer_planning_partage as cpp
import deployer_planning as dp


# ==================== HELPERS D'ÉVALUATION DE FORMULES GRIST ====================

class _FakeTable:
    def __init__(self, rows):
        self.all = list(rows)

    def lookupRecords(self, **kwargs):
        order_by = kwargs.pop("order_by", None)
        kwargs.pop("sort_by", None)
        res = []
        for row in self.all:
            if all(getattr(row, k, None) == v for k, v in kwargs.items()):
                res.append(row)
        if order_by == "-id":
            res.sort(key=lambda r: getattr(r, "id", 0), reverse=True)
        return res

    def lookupOne(self, **kwargs):
        found = self.lookupRecords(**kwargs)
        return found[0] if found else None


def _eval_grist_formula(formula_src, rec_fields, env_tables):
    """Exécute une formule Python Grist (syntaxe $Colonne) dans un environnement simulé."""
    code = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", r"rec.\1", formula_src)
    indented = "\n".join("    " + line for line in code.splitlines())
    wrapped = f"def _grist_fn(rec):\n{indented}\n"
    ns = dict(env_tables)
    exec(wrapped, ns)
    rec = SimpleNamespace(**rec_fields)
    return ns["_grist_fn"](rec)


# ==================== 1. JOURS FÉRIÉS ET VACANCES SCOLAIRES ====================

@pytest.mark.parametrize("annee,paques_attendue,nb_jours", [
    (2026, datetime.date(2026, 4, 5), 365),
    (2027, datetime.date(2027, 3, 28), 365),
    (2028, datetime.date(2028, 4, 16), 366),
    (2030, datetime.date(2030, 4, 21), 365),
])
def test_jours_feries_et_dates_multi_annees(annee, paques_attendue, nb_jours):
    assert cpp.calculer_paques(annee) == paques_attendue
    feries = cpp.calculer_jours_feries(annee)
    assert len(feries) == 11
    dates_feries = [f["date_obj"] for f in feries]
    assert dates_feries == sorted(dates_feries)
    assert (paques_attendue + datetime.timedelta(days=1)) in dates_feries
    assert (paques_attendue + datetime.timedelta(days=39)) in dates_feries
    assert (paques_attendue + datetime.timedelta(days=50)) in dates_feries
    assert len(cpp.generer_dates_annee(annee)) == nb_jours


@pytest.mark.parametrize("annee", [2026, 2027, 2028])
@pytest.mark.parametrize("zone", ["Zone A", "Zone B", "Zone C"])
def test_vacances_scolaires_zones_abc_2026_2028(annee, zone):
    vacances = cpp.obtenir_vacances_scolaires(annee, zone)
    assert len(vacances) == 7
    for plage in vacances:
        assert plage["Zone"] == zone
        assert plage["Annee"] == annee
        assert plage["Date_Debut"] <= plage["Date_Fin"]


def test_vacances_scolaires_repli_hors_plage_et_zone_vide():
    assert cpp.obtenir_vacances_scolaires(2030, "Zone A") == []
    assert cpp.obtenir_vacances_scolaires(2027, "") == []
    assert cpp.obtenir_vacances_scolaires(2027, None) == []


# ==================== 2. FORMULES MULTI-SITES ET COMPTE_ABSENT ====================

def _base_tables_eval(agents, demandes=None, evenements=None, types_ev=None, parametres=None):
    types_ev = types_ev or [
        SimpleNamespace(id=1, Nom="Formation", Compte_Absent=False),
        SimpleNamespace(id=2, Nom="Réunion de service", Compte_Absent=False),
    ]
    ref_codes = []
    for code, lib, cat, col, desc in cpp.REFERENTIEL_CODES_INITIAUX:
        rec_c = {"Code": code, "Libelle": lib, "Categorie": cat, "Couleur": col, "Description": desc}
        ca_val = _eval_grist_formula(
            cc.FORMULE_REFERENTIEL_COMPTE_ABSENT,
            rec_c,
            {"Types_Evenements": _FakeTable(types_ev)},
        )
        ref_codes.append(SimpleNamespace(**rec_c, Compte_Absent=ca_val))

    return {
        "Agents": _FakeTable(agents),
        "Demandes_Periodes": _FakeTable(demandes or []),
        "Evenements_Collectifs": _FakeTable(evenements or []),
        "Types_Evenements": _FakeTable(types_ev),
        "Referentiel_Codes": _FakeTable(ref_codes),
        "Parametres": _FakeTable(parametres or [
            SimpleNamespace(Cle="seuil_encadrants_min", Valeur=1),
            SimpleNamespace(Cle="seuil_agents_hors_encadrants_min", Valeur=2),
            SimpleNamespace(Cle="seuil_permanence_we", Valeur=2),
        ]),
    }


def test_etat_agents_et_preservation_jop_et_tp():
    mercredi = datetime.date(2027, 3, 10)  # Mercredi
    agents = [
        SimpleNamespace(
            Code="A1", Nom="Alice MARTIN", Actif=True, Brigade="Site Nord",
            Rythme_Actif="4 jours (1 repos par semaine)", Jour_JOP_Actif="Mercredi",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
        SimpleNamespace(
            Code="A2", Nom="Bob DUPONT", Actif=True, Brigade="Site Sud",
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="80 %", TP_Jours_Actif='["Mercredi_M"]',
        ),
    ]
    demandes = [
        SimpleNamespace(
            id=1, Code_Agent="A1", Est_Valide=True, Date_Debut=datetime.date(2027, 3, 8),
            Date_Fin=datetime.date(2027, 3, 12), Creneau="Journée entière",
            Motif="CA", Inclure_WE_Feries=False,
        ),
        SimpleNamespace(
            id=2, Code_Agent="A2", Est_Valide=True, Date_Debut=datetime.date(2027, 3, 8),
            Date_Fin=datetime.date(2027, 3, 12), Creneau="Journée entière",
            Motif="CA", Inclure_WE_Feries=False,
        ),
    ]
    env = _base_tables_eval(agents, demandes=demandes)
    etat = json.loads(_eval_grist_formula(
        cc.FORMULE_ETAT_AGENTS,
        {"Date": mercredi, "Est_Ferie": False, "Jour": "Mercredi"},
        env,
    ))
    assert etat["A1"] == ["JOP", "JOP"]
    assert etat["A2"] == ["1/2 TP", "1/2 CA"]


@pytest.mark.parametrize("sites_agents,attendu", [
    (["", ""], {}),
    (["Site Unique", "Site Unique"], {"Site Unique": 2}),
    (["Site Nord", "Site Sud"], {"Site Nord": 1, "Site Sud": 1}),
])
def test_effectifs_par_site_zero_un_et_n_sites(sites_agents, attendu):
    jour = datetime.date(2027, 4, 6)
    agents = [
        SimpleNamespace(
            Code=f"A{i+1}", Nom=f"Agent {i+1}", Actif=True, Brigade=site,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        )
        for i, site in enumerate(sites_agents)
    ]
    env = _base_tables_eval(agents)
    etat_json = _eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": jour, "Est_Ferie": False, "Jour": "Mardi"}, env)
    eff_glob = _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS, {"Date": jour, "Etat_Agents": etat_json}, env)
    eff_sites = json.loads(_eval_grist_formula(cc.FORMULE_EFFECTIFS_PAR_SITE, {"Date": jour, "Etat_Agents": etat_json}, env))

    assert eff_glob == len(agents)
    assert eff_sites == attendu


def test_compte_absent_individuel_demi_journee_et_collectif():
    jour = datetime.date(2027, 4, 7)
    agents = [
        SimpleNamespace(
            Code="A1", Nom="Alice MARTIN", Actif=True, Brigade="Site Nord", Est_Encadrant=True,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
        SimpleNamespace(
            Code="A2", Nom="Bob DUPONT", Actif=True, Brigade="Site Nord", Est_Encadrant=False,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
        SimpleNamespace(
            Code="A3", Nom="Claire BERNARD", Actif=True, Brigade="Site Sud", Est_Encadrant=False,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
    ]
    demandes = [
        SimpleNamespace(
            id=1, Code_Agent="A1", Est_Valide=True, Date_Debut=jour, Date_Fin=jour,
            Creneau="Journée entière", Motif="FORM", Inclure_WE_Feries=False,
        ),
        SimpleNamespace(
            id=2, Code_Agent="A2", Est_Valide=True, Date_Debut=jour, Date_Fin=jour,
            Creneau="Matin uniquement", Motif="1/2 FORM", Inclure_WE_Feries=False,
        ),
    ]
    te_form_off = SimpleNamespace(id=1, Nom="Formation", Compte_Absent=False)
    te_reu_off = SimpleNamespace(id=2, Nom="Réunion de service", Compte_Absent=False)
    ev_collectif = SimpleNamespace(
        id=1, Date_Debut=jour, Date_Fin=jour, Creneau="Après-midi uniquement",
        Type_Evenement=te_reu_off, Intitule="Point équipe", Tout_Le_Service=False,
        Agents_Concernes=["Claire BERNARD"],
    )

    # 1. Compte_Absent décoché partout -> les 3 agents sont comptés présents
    env_off = _base_tables_eval(agents, demandes=demandes, evenements=[ev_collectif], types_ev=[te_form_off, te_reu_off])
    etat_off = _eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": jour, "Est_Ferie": False, "Jour": "Mercredi"}, env_off)
    assert _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS, {"Date": jour, "Etat_Agents": etat_off}, env_off) == 3.0

    # 2. Compte_Absent coché sur Formation et Réunion de service -> A1 (-1.0), A2 (-0.5), A3 (-0.5) => 1.0 présent
    te_form_on = SimpleNamespace(id=1, Nom="Formation", Compte_Absent=True)
    te_reu_on = SimpleNamespace(id=2, Nom="Réunion de service", Compte_Absent=True)
    ev_collectif_on = SimpleNamespace(
        id=1, Date_Debut=jour, Date_Fin=jour, Creneau="Après-midi uniquement",
        Type_Evenement=te_reu_on, Intitule="Point équipe", Tout_Le_Service=False,
        Agents_Concernes=["Claire BERNARD"],
    )
    env_on = _base_tables_eval(agents, demandes=demandes, evenements=[ev_collectif_on], types_ev=[te_form_on, te_reu_on])
    etat_on = _eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": jour, "Est_Ferie": False, "Jour": "Mercredi"}, env_on)
    eff_glob = _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS, {"Date": jour, "Etat_Agents": etat_on}, env_on)
    eff_enc = _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS_ENCADRANTS, {"Date": jour, "Etat_Agents": etat_on}, env_on)
    eff_ag = _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS_HORS_ENCADRANTS, {"Date": jour, "Etat_Agents": etat_on}, env_on)
    eff_sites = json.loads(_eval_grist_formula(cc.FORMULE_EFFECTIFS_PAR_SITE, {"Date": jour, "Etat_Agents": etat_on}, env_on))
    alerte = _eval_grist_formula(
        cc.FORMULE_ALERTE_EFFECTIFS,
        {
            "Date": jour,
            "Est_Ferie": False,
            "Effectifs_Presents": eff_glob,
            "Effectifs_Presents_Encadrants": eff_enc,
            "Effectifs_Presents_Hors_Encadrants": eff_ag,
        },
        env_on,
    )

    assert eff_glob == 1.0
    assert eff_enc == 0
    assert eff_ag == 1
    assert eff_sites == {"Site Nord": 0.5, "Site Sud": 0.5}
    assert "Encadrants < 1" in alerte
    assert "Agents < 2" in alerte


def test_alerte_demi_journee_et_seuil_encadrant_zero():
    """Vérifie le déclenchement sur une seule demi-journée et le support de seuil_encadrants_min = 0."""
    jour = datetime.date(2027, 4, 8)
    agents = [
        SimpleNamespace(
            Code="A1", Nom="Alice MARTIN", Actif=True, Brigade="Site Nord", Est_Encadrant=True,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
        SimpleNamespace(
            Code="A2", Nom="Bob DUPONT", Actif=True, Brigade="Site Nord", Est_Encadrant=False,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
        SimpleNamespace(
            Code="A3", Nom="Claire BERNARD", Actif=True, Brigade="Site Sud", Est_Encadrant=False,
            Rythme_Actif="5 jours (temps plein classique)", Jour_JOP_Actif="",
            Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
            Quotite_Travail="100 %", TP_Jours_Actif="",
        ),
    ]
    # Matin : 1 encadrant + 2 agents ; Après-midi : 0 encadrant (1/2 CA) + 1 agent (1/2 CA)
    demandes = [
        SimpleNamespace(
            id=1, Code_Agent="A1", Est_Valide=True, Date_Debut=jour, Date_Fin=jour,
            Creneau="Après-midi uniquement", Motif="1/2 CA", Inclure_WE_Feries=False,
        ),
        SimpleNamespace(
            id=2, Code_Agent="A2", Est_Valide=True, Date_Debut=jour, Date_Fin=jour,
            Creneau="Après-midi uniquement", Motif="1/2 CA", Inclure_WE_Feries=False,
        ),
    ]
    env = _base_tables_eval(
        agents,
        demandes=demandes,
        parametres=[
            SimpleNamespace(Cle="seuil_encadrants_min", Valeur=1),
            SimpleNamespace(Cle="seuil_agents_hors_encadrants_min", Valeur=2),
            SimpleNamespace(Cle="seuil_permanence_we", Valeur=2),
        ],
    )
    etat = _eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": jour, "Est_Ferie": False, "Jour": "Jeudi"}, env)
    eff_enc = _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS_ENCADRANTS, {"Date": jour, "Etat_Agents": etat}, env)
    eff_ag = _eval_grist_formula(cc.FORMULE_EFFECTIFS_PRESENTS_HORS_ENCADRANTS, {"Date": jour, "Etat_Agents": etat}, env)
    assert eff_enc == 0
    assert eff_ag == 1

    alerte = _eval_grist_formula(
        cc.FORMULE_ALERTE_EFFECTIFS,
        {
            "Date": jour,
            "Est_Ferie": False,
            "Effectifs_Presents": 2.0,
            "Effectifs_Presents_Encadrants": eff_enc,
            "Effectifs_Presents_Hors_Encadrants": eff_ag,
        },
        env,
    )
    assert "Encadrants < 1" in alerte
    assert "Agents < 2" in alerte

    # Avec seuil_encadrants_min = 0 et seuil_agents_hors_encadrants_min = 1 : aucune alerte
    env_zero = _base_tables_eval(
        agents,
        demandes=demandes,
        parametres=[
            SimpleNamespace(Cle="seuil_encadrants_min", Valeur=0),
            SimpleNamespace(Cle="seuil_agents_hors_encadrants_min", Valeur=1),
            SimpleNamespace(Cle="seuil_permanence_we", Valeur=2),
        ],
    )
    alerte_zero = _eval_grist_formula(
        cc.FORMULE_ALERTE_EFFECTIFS,
        {
            "Date": jour,
            "Est_Ferie": False,
            "Effectifs_Presents": 2.0,
            "Effectifs_Presents_Encadrants": eff_enc,
            "Effectifs_Presents_Hors_Encadrants": eff_ag,
        },
        env_zero,
    )
    assert alerte_zero == ""


def test_config_normaliser_sites_service_chaines_et_dicts():
    """Vérifie la rétrocompatibilité de SITES_SERVICE avec chaînes simples et dictionnaires."""
    import config as cfg

    assert cfg._normaliser_sites_service(["Site Nord", {"nom": "Site Sud", "seuil": 2}, ""]) == [
        {"nom": "Site Nord"},
        {"nom": "Site Sud"},
    ]
    assert cfg._normaliser_sites_service([]) == []


def test_formule_helper_compteurs_lit_planning_etat_agents():
    planning_rows = [
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["CA", "CA"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["1/2 FORM", "TT_FLOT"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["1/2 REC", "1/2 RHN"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["CAEX", "CAMA"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["CET", "RTT"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["MO", "CM"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["CPAT", "ADOP"]})),
        SimpleNamespace(Etat_Agents=json.dumps({"AM": ["RJOP", "JSOL"]})),
    ]
    res = json.loads(_eval_grist_formula(
        cc.FORMULE_HELPER_COMPTEURS,
        {"Code_Agent": "AM"},
        {"Planning": _FakeTable(planning_rows)},
    ))
    assert res["CA"] == 1
    assert res["FORM"] == 0.5
    assert res["TT_FLOT"] == 0.5
    assert res["REC"] == 0.5
    assert res["RHN"] == 0.5
    assert res["CAEX"] == 0.5
    assert res["CAMA"] == 0.5
    assert res["CET"] == 0.5
    assert res["RTT"] == 0.5
    assert res["MO"] == 0.5
    assert res["CM"] == 0.5
    assert res["CPAT"] == 0.5
    assert res["ADOP"] == 0.5
    assert res["RJOP"] == 0.5
    assert res["JSOL"] == 0.5


def test_formule_etat_agents_repos_we_demi_rec_rhn_et_couverture_continue_sante():
    """Vérifie Repos le week-end, demi-journées REC/RHN et non-préservation JOP/TP sur motifs santé/parentalité."""
    samedi = datetime.date(2027, 5, 15)
    lundi = datetime.date(2027, 5, 17)
    mardi = datetime.date(2027, 5, 18)
    agent = SimpleNamespace(
        id=1, Nom="Alice DUPONT", Code="ADU", Actif=True, Brigade="Site Nord",
        Rythme_Actif="4 jours (1 repos par semaine)",
        Jour_JOP_Actif="Mardi", Demi_Jour_JOP_Actif="Journée entière",
        Date_Premier_JOP_Actif=None, TP_Jours_Actif="", Quotite_Travail="100 %",
    )
    dems = [
        SimpleNamespace(id=1, Code_Agent="ADU", Date_Debut=lundi, Date_Fin=lundi, Motif="REC", Creneau="Matin uniquement", Inclure_WE_Feries=False, Est_Valide=True),
        SimpleNamespace(id=2, Code_Agent="ADU", Date_Debut=lundi, Date_Fin=lundi, Motif="RHN", Creneau="Après-midi uniquement", Inclure_WE_Feries=False, Est_Valide=True),
        SimpleNamespace(id=3, Code_Agent="ADU", Date_Debut=lundi, Date_Fin=mardi, Motif="MO", Creneau="Journée entière", Inclure_WE_Feries=False, Est_Valide=True),
    ]
    env_we = _base_tables_eval([agent], demandes=dems)
    etat_we = json.loads(_eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": samedi, "Est_Ferie": False, "Jour": "Samedi"}, env_we))
    assert etat_we["ADU"] == ["Repos", "Repos"]

    # En l'absence de MO, REC matin + RHN après-midi donnent 1/2 REC et 1/2 RHN
    env_demi = _base_tables_eval([agent], demandes=dems[:2])
    etat_lundi = json.loads(_eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": lundi, "Est_Ferie": False, "Jour": "Lundi"}, env_demi))
    assert etat_lundi["ADU"] == ["1/2 REC", "1/2 RHN"]

    # Sur plage multi-jours MO, mardi JOP est couvert en MO continu (pas de préservation JOP)
    env_mo = _base_tables_eval([agent], demandes=[dems[2]])
    etat_mardi = json.loads(_eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": mardi, "Est_Ferie": False, "Jour": "Mardi"}, env_mo))
    assert etat_mardi["ADU"] == ["MO", "MO"]


# ==================== 3. SIMULATION COMPLÈTE GRIST (IDEMPOTENCE + ZÉRO ID EN DUR) ====================

class _MockGristServer:
    """Serveur Grist en mémoire minimal simulant un document vierge ne contenant que Table1."""

    def __init__(self, doc_id="DOC_TEST_VIERGE"):
        self.doc_id = doc_id
        self.timeouts = []
        self.tables = {"Table1": {"id": 1, "cols": {"A": 1}, "col_fields": {"A": {}}, "records": []}}
        self.next_table_id = 2
        self.next_col_id = 10
        self.next_rec_id = 100
        self.meta = {
            "_grist_Views": [{"id": 1, "fields": {"name": "Table1", "type": "record", "layoutSpec": ""}}],
            "_grist_Pages": [{"id": 1, "fields": {"viewRef": 1, "pagePos": 1, "indentation": 0}}],
            "_grist_Views_section": [],
            "_grist_Views_section_field": [],
            "_grist_ACLResources": [{"id": 1, "fields": {"tableId": "*", "colIds": "*"}}],
            "_grist_ACLRules": [{"id": 1, "fields": {"resource": 1, "rulePos": 0.1, "userAttributes": ""}}],
        }
        self.next_default_page_pos = 2
        self.actions_log = []
        self.apply_calls = []
        self.col_patch_calls = []

    def _resp(self, payload, status=200):
        m = MagicMock()
        m.status_code = status
        m.json.return_value = payload
        m.raise_for_status.return_value = None
        return m

    def _meta_tables_records(self):
        return [{"id": t["id"], "fields": {"tableId": name}} for name, t in self.tables.items()]

    def _meta_cols_records(self):
        recs = []
        for t in self.tables.values():
            for col_id, col_ref in t["cols"].items():
                recs.append({"id": col_ref, "fields": {"parentId": t["id"], "colId": col_id}})
        return recs

    def get(self, url, headers=None, timeout=None, **kwargs):
        self.timeouts.append(timeout)
        if url.endswith("/tables"):
            return self._resp({"tables": [{"id": name} for name in self.tables]})
        m_cols = re.search(r"/tables/([^/]+)/columns$", url)
        if m_cols:
            tname = m_cols.group(1)
            col_fields = self.tables[tname].setdefault("col_fields", {})
            cols = [
                {"id": cid, "fields": {"colRef": cref, **col_fields.get(cid, {})}}
                for cid, cref in self.tables[tname]["cols"].items()
            ]
            return self._resp({"columns": cols})
        m_cols_post = re.search(r"/tables/([^/]+)/columns$", url)
        if m_cols_post:
            tname = m_cols_post.group(1)
            tbl = self.tables[tname]
            col_fields = tbl.setdefault("col_fields", {})
            created_cols = []
            for c in json.get("columns", []):
                cid = c["id"]
                tbl["cols"].setdefault(cid, self.next_col_id)
                self.next_col_id += 1
                col_fields.setdefault(cid, {}).update(c.get("fields", {}))
                created_cols.append({"id": cid})
            return self._resp({"columns": created_cols})

        m_recs = re.search(r"/tables/([^/]+)/records$", url)
        if m_recs:
            tname = m_recs.group(1)
            if tname == "_grist_Tables":
                return self._resp({"records": self._meta_tables_records()})
            if tname == "_grist_Tables_column":
                return self._resp({"records": self._meta_cols_records()})
            if tname in self.meta:
                return self._resp({"records": list(self.meta[tname])})
            return self._resp({"records": list(self.tables[tname]["records"])})
        raise AssertionError(f"GET non géré : {url}")

    def post(self, url, headers=None, json=None, timeout=None, **kwargs):
        self.timeouts.append(timeout)
        if url.endswith("/tables"):
            for spec in json.get("tables", []):
                tid = self.next_table_id
                self.next_table_id += 1
                cols = {}
                col_fields = {}
                for c in spec.get("columns", []):
                    cols[c["id"]] = self.next_col_id
                    col_fields[c["id"]] = dict(c.get("fields", {}))
                    self.next_col_id += 1
                self.tables[spec["id"]] = {"id": tid, "cols": cols, "col_fields": col_fields, "records": []}
                # Comme Grist réel, la création d'une table crée une vue et une page par défaut
                vid = self.next_rec_id
                self.next_rec_id += 1
                pid = self.next_rec_id
                self.next_rec_id += 1
                pos = self.next_default_page_pos
                self.next_default_page_pos += 1
                self.meta["_grist_Views"].append({"id": vid, "fields": {"name": spec["id"], "type": "record", "layoutSpec": ""}})
                self.meta["_grist_Pages"].append({"id": pid, "fields": {"viewRef": vid, "pagePos": pos, "indentation": 0}})
            return self._resp({"tables": [{"id": s["id"]} for s in json.get("tables", [])]})

        if url.endswith("/apply"):
            self.apply_calls.append(list(json))
            for act in json:
                self.actions_log.append(act)
                if act[0] == "RemoveTable":
                    self.tables.pop(act[1], None)
                elif act[0] == "AddColumn":
                    self.tables[act[1]]["cols"][act[2]] = self.next_col_id
                    self.tables[act[1]].setdefault("col_fields", {})[act[2]] = dict(act[3] if len(act) > 3 else {})
                    self.next_col_id += 1
            return self._resp({"retValues": [None for _ in json]})

        m_del = re.search(r"/tables/([^/]+)/data/delete$", url)
        if m_del:
            tname = m_del.group(1)
            ids_set = set(json or [])
            if tname in self.meta:
                self.meta[tname] = [r for r in self.meta[tname] if r["id"] not in ids_set]
            return self._resp(None)

        m_cols_post = re.search(r"/tables/([^/]+)/columns$", url)
        if m_cols_post:
            tname = m_cols_post.group(1)
            tbl = self.tables[tname]
            col_fields = tbl.setdefault("col_fields", {})
            created_cols = []
            for c in json.get("columns", []):
                cid = c["id"]
                tbl["cols"].setdefault(cid, self.next_col_id)
                self.next_col_id += 1
                col_fields.setdefault(cid, {}).update(c.get("fields", {}))
                created_cols.append({"id": cid})
            return self._resp({"columns": created_cols})

        m_recs = re.search(r"/tables/([^/]+)/records$", url)
        if m_recs:
            tname = m_recs.group(1)
            created = []
            for rec in json.get("records", []):
                rid = self.next_rec_id
                self.next_rec_id += 1
                obj = {"id": rid, "fields": dict(rec.get("fields", {}))}
                if tname in self.meta:
                    self.meta[tname].append(obj)
                else:
                    self.tables[tname]["records"].append(obj)
                created.append({"id": rid})
            return self._resp({"records": created})

        raise AssertionError(f"POST non géré : {url}")

    def patch(self, url, headers=None, json=None, timeout=None, **kwargs):
        self.timeouts.append(timeout)
        m_cols = re.search(r"/tables/([^/]+)/columns$", url)
        if m_cols:
            tname = m_cols.group(1)
            col_fields = self.tables[tname].setdefault("col_fields", {})
            self.col_patch_calls.append((tname, json.get("columns", [])))
            for c in json.get("columns", []):
                col_fields.setdefault(c["id"], {}).update(c.get("fields", {}))
            return self._resp(None)
        m_cols_post = re.search(r"/tables/([^/]+)/columns$", url)
        if m_cols_post:
            tname = m_cols_post.group(1)
            tbl = self.tables[tname]
            col_fields = tbl.setdefault("col_fields", {})
            created_cols = []
            for c in json.get("columns", []):
                cid = c["id"]
                tbl["cols"].setdefault(cid, self.next_col_id)
                self.next_col_id += 1
                col_fields.setdefault(cid, {}).update(c.get("fields", {}))
                created_cols.append({"id": cid})
            return self._resp({"columns": created_cols})

        m_recs = re.search(r"/tables/([^/]+)/records$", url)
        if m_recs:
            tname = m_recs.group(1)
            target = self.meta[tname] if tname in self.meta else self.tables[tname]["records"]
            for upd in json.get("records", []):
                for item in target:
                    if item["id"] == upd["id"]:
                        item["fields"].update(upd.get("fields", {}))
            return self._resp(None)
        raise AssertionError(f"PATCH non géré : {url}")


def test_deployer_planning_complet_idempotent_sans_id_en_dur(monkeypatch, tmp_path):
    server = _MockGristServer("DOC_TEST_VIERGE")
    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", server.patch)
    monkeypatch.setattr(dp, "get_grist_credentials", lambda: ("https://grist.exemple.fr/api", "fake-key"))
    monkeypatch.setattr(cdp, "DOSSIER_SAUVEGARDES", str(tmp_path / "sauvegardes_acl"))

    # Exécution 1 sur document vierge (Table1 présente)
    res1 = dp.deployer_planning(doc_id="DOC_TEST_VIERGE", annee=2027, skip_acl=False)
    assert res1["doc_id"] == "DOC_TEST_VIERGE"
    assert "Table1" not in server.tables
    assert len(cpp.TABLES_METIER) == 16
    assert "Permanences_PAP" in cpp.TABLES_METIER
    assert "Lecteurs_Externes" in cpp.TABLES_METIER
    assert "Vues_Agents_HTML" in cpp.TABLES_METIER
    assert set(cpp.TABLES_METIER).issubset(set(server.tables.keys()))
    assert len(server.tables["Planning"]["records"]) == 365
    assert len(server.tables["Jours_Feries"]["records"]) == 11
    assert len(server.tables["Vacances_Scolaires"]["records"]) == 7
    assert len(server.tables["Parametres_Synthese"]["records"]) == 26
    ps_by_code = {
        r["fields"]["Code"]: r["fields"]["Afficher_Synthese"]
        for r in server.tables["Parametres_Synthese"]["records"]
    }
    for code_conf in ("MO", "CM", "CPAT", "ADOP"):
        assert ps_by_code[code_conf] is False
    for code_vis in ("CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "TT_FLOT", "FORM", "PAP"):
        assert ps_by_code[code_vis] is True
    assert len(server.meta["_grist_Pages"]) == 18
    assert os.path.isfile(res1["acl"]["sauvegarde"])

    # Vérification stricte du menu latéral : aucune page de table brute, ordre et indentation exacts des 18 pages
    expected_menu = [
        (cva.VUE_SITUATION, 0),
        (cva.VUE_PLANNING, 0),
        (cva.VUE_MON_ESPACE, 0),
        (cva.VUE_DECLARER, 1),
        (cva.VUE_RYTHME, 1),
        (cva.VUE_MA_SYNTHESE, 1),
        (cva.VUE_AIDE, 0),
        (cvg.VUE_ESPACE_ENCADRANTS, 0),
        (cvg.VUE_ARBITRAGE, 1),
        (cvg.VUE_HISTORIQUE, 1),
        (cvg.VUE_SAISIE_TIERS, 1),
        (cvg.VUE_EVENEMENTS, 1),
        (cvg.VUE_GESTION_AGENTS, 1),
        (cvg.VUE_SYNTHESE, 1),
        (cvg.VUE_PARAMETRES, 1),
        (cvg.VUE_LEGENDE_CODES, 1),
        (cvg.VUE_JOURS_FERIES, 1),
        (cvg.VUE_VACANCES, 1),
    ]
    view_name_by_id = {v["id"]: v["fields"]["name"] for v in server.meta["_grist_Views"]}
    actual_menu_1 = [
        (view_name_by_id[p["fields"]["viewRef"]], p["fields"]["indentation"])
        for p in sorted(server.meta["_grist_Pages"], key=lambda x: x["fields"]["pagePos"])
    ]
    assert actual_menu_1 == expected_menu
    assert not any(nom in cva.TABLES_BRUTES_A_MASQUER for nom, _ in actual_menu_1)

    # Vérification stricte : tous les appels HTTP ont un timeout explicite et aucune règle ACL n'a de courriel en dur
    assert all(t == 20 for t in server.timeouts)
    for regle in server.meta["_grist_ACLRules"]:
        assert "@" not in str(regle["fields"].get("aclFormula", ""))

    # Vérification stricte : jamais de recalcDeps dans AddColumn/ModifyColumn (rejeté par le sandbox Grist),
    # untieColIdFromLabel=True dès qu'un label est passé, et recalcDeps via UpdateRecord sur _grist_Tables_column
    for act in server.actions_log:
        if act[0] in ("AddColumn", "ModifyColumn") and len(act) >= 4 and isinstance(act[3], dict):
            assert "recalcDeps" not in act[3], f"recalcDeps interdit dans {act[0]} ({act[1]}.{act[2]})"
            if "label" in act[3]:
                assert act[3].get("untieColIdFromLabel") is True, f"untieColIdFromLabel manquant sur {act[1]}.{act[2]}"

    # Vérification stricte : 100 % des tables et colonnes citées dans RESSOURCES_ACL existent dans le schéma déployé
    for res in cdp.RESSOURCES_ACL:
        t_id = res["tableId"]
        c_ids = res["colIds"]
        if t_id == "*":
            continue
        assert t_id in server.tables, f"Table ACL absente du schéma déployé : {t_id}"
        if c_ids != "*":
            cols_table = set(server.tables[t_id]["cols"].keys())
            for col_nom in (c.strip() for c in c_ids.split(",") if c.strip()):
                assert col_nom in cols_table, f"Colonne ACL absente du schéma déployé : {t_id}.{col_nom}"

    recalc_actions = [
        act for act in server.actions_log
        if act[0] == "UpdateRecord" and act[1] == "_grist_Tables_column"
        and len(act) >= 4 and isinstance(act[3], dict) and "recalcDeps" in act[3]
    ]
    assert len(recalc_actions) == 11
    for act in recalc_actions:
        assert isinstance(act[2], int) and act[2] > 0
        deps = act[3]["recalcDeps"]
        assert deps is None or (isinstance(deps, list) and len(deps) >= 2 and deps[0] == "L")

    nb_vues_1 = len(server.meta["_grist_Views"])
    nb_pages_1 = len(server.meta["_grist_Pages"])
    nb_sections_1 = len(server.meta["_grist_Views_section"])
    nb_params_1 = len(server.tables["Parametres"]["records"])
    nb_params_syn_1 = len(server.tables["Parametres_Synthese"]["records"])
    nb_agents_1 = len(server.tables["Agents"]["records"])

    # Vérification de la section Parametres_Synthese dans ⚙️ Paramètres (triée par Ordre, Ordre masquée)
    tref_ps = server.tables["Parametres_Synthese"]["id"]
    ordre_cref_ps = server.tables["Parametres_Synthese"]["cols"]["Ordre"]
    sec_ps = next(s for s in server.meta["_grist_Views_section"] if s["fields"].get("tableRef") == tref_ps)
    assert sec_ps["fields"]["title"] == "📊 Compteurs affichés dans la synthèse"
    assert sec_ps["fields"]["sortColRefs"] == json.dumps([ordre_cref_ps])
    ps_field_colrefs = {
        f["fields"]["colRef"]
        for f in server.meta["_grist_Views_section_field"]
        if f["fields"]["parentId"] == sec_ps["id"]
    }
    assert ordre_cref_ps not in ps_field_colrefs
    assert len(ps_field_colrefs) == 4

    # Vérification ACL sur Parametres_Synthese (+R+U+C+D gestionnaires, +R-U-C-D agents actifs, -R-U-C-D défaut)
    res_ps_id = next(
        r["id"] for r in server.meta["_grist_ACLResources"]
        if r["fields"].get("tableId") == "Parametres_Synthese" and r["fields"].get("colIds") == "*"
    )
    regles_ps = [r["fields"] for r in server.meta["_grist_ACLRules"] if r["fields"].get("resource") == res_ps_id]
    assert [(rg["permissionsText"], rg["aclFormula"]) for rg in regles_ps] == [
        ("+R+U+C+D", cdp.EST_GESTIONNAIRE),
        ("+R-U-C-D", cdp.EST_AGENT_ACTIF),
        ("-R-U-C-D", ""),
    ]

    # Zéro /apply pour les formules HTML des vues (migrées vers PATCH /columns)
    for act in server.actions_log:
        if act[0] == "ModifyColumn":
            assert act[1] not in ("Planning_HTML", "Acces_Gestionnaires")
            assert not (act[1] == "Agents" and act[2] == "Semainier_HTML")
    assert {t for t, _ in server.col_patch_calls} == {"Planning_HTML", "Vues_Agents_HTML", "Agents", "Acces_Gestionnaires"}

    # Simuler un décochage utilisateur sur Parametres_Synthese avant la 2e passe
    rec_form = next(r for r in server.tables["Parametres_Synthese"]["records"] if r["fields"].get("Code") == "FORM")
    rec_form["fields"]["Afficher_Synthese"] = False
    nb_patch_cols_avant = len(server.col_patch_calls)

    # Exécution 2 sur le même document : strictement idempotente (aucun doublon, case décochée préservée)
    dp.deployer_planning(doc_id="DOC_TEST_VIERGE", annee=2027, skip_acl=False)
    assert len(server.meta["_grist_Views"]) == nb_vues_1
    assert len(server.meta["_grist_Pages"]) == nb_pages_1
    assert len(server.meta["_grist_Views_section"]) == nb_sections_1
    assert len(server.tables["Parametres"]["records"]) == nb_params_1
    assert len(server.tables["Parametres_Synthese"]["records"]) == nb_params_syn_1
    assert len(server.tables["Agents"]["records"]) == nb_agents_1
    assert rec_form["fields"]["Afficher_Synthese"] is False
    assert len(server.col_patch_calls) == nb_patch_cols_avant
    actual_menu_2 = [
        (view_name_by_id[p["fields"]["viewRef"]], p["fields"]["indentation"])
        for p in sorted(server.meta["_grist_Pages"], key=lambda x: x["fields"]["pagePos"])
    ]
    assert actual_menu_2 == expected_menu


def test_sauvegarde_et_restauration_acl(monkeypatch, tmp_path):
    server = _MockGristServer("DOC_ACL")
    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", server.patch)

    dossier = str(tmp_path / "acl_backups")
    res = cdp.configurer_droits_planning(
        api_url="https://grist.exemple.fr/api",
        headers={"Authorization": "Bearer fake"},
        doc_id="DOC_ACL",
        annee=2028,
        dossier_sauvegardes=dossier,
    )
    assert res["nb_regles"] > 20
    assert os.path.isfile(res["sauvegarde"])

    # Vérification que les bornes d'année 2028 sont bien calculées dynamiquement
    ts_2028 = str(cpp.date_to_ts(2028, 1, 1))
    ts_2029 = str(cpp.date_to_ts(2029, 1, 1))
    assert any(ts_2028 in str(r["fields"].get("aclFormula", "")) and ts_2029 in str(r["fields"].get("aclFormula", "")) for r in server.meta["_grist_ACLRules"])

    # Sauvegarde après déploiement puis restauration
    chemin_post = cdp.sauvegarder_regles(
        "https://grist.exemple.fr/api", {"Authorization": "Bearer fake"}, doc_id="DOC_ACL", dossier=dossier
    )
    nb_avant = len(server.meta["_grist_ACLRules"])
    cdp.restaurer_regles(
        "https://grist.exemple.fr/api", {"Authorization": "Bearer fake"}, chemin_post, doc_id="DOC_ACL"
    )
    assert len(server.meta["_grist_ACLRules"]) == nb_avant


def test_recalc_deps_ids_encodage_grist():
    cols_meta = {
        "Motif_Conge": {"fields": {"colRef": 12}},
        "Activite_Libre": {"fields": {"colRef": 15}},
        "Sans_Ref": {"fields": {}},
    }
    assert cc._recalc_deps_ids(cols_meta, ("Motif_Conge", "Activite_Libre")) == ["L", 12, 15]
    assert cc._recalc_deps_ids(cols_meta, ("Motif_Conge", "Inconnue", "Sans_Ref")) == ["L", 12]
    assert cc._recalc_deps_ids(cols_meta, ("Inconnue", "Sans_Ref")) is None
    assert cc._recalc_deps_ids(cols_meta, ()) is None


@pytest.mark.parametrize("entree,attendu", [
    ("", ""),
    (None, ""),
    ("   ", ""),
    ("https://grist.numerique.gouv.fr", "https://grist.numerique.gouv.fr/api"),
    ("https://grist.numerique.gouv.fr/", "https://grist.numerique.gouv.fr/api"),
    ("https://grist.numerique.gouv.fr/api", "https://grist.numerique.gouv.fr/api"),
    ("https://grist.numerique.gouv.fr/api/", "https://grist.numerique.gouv.fr/api"),
    ("https://grist.numerique.gouv.fr/o/mon-org", "https://grist.numerique.gouv.fr/o/mon-org/api"),
    ("https://grist.numerique.gouv.fr/o/mon-org/", "https://grist.numerique.gouv.fr/o/mon-org/api"),
    ("https://grist.numerique.gouv.fr/o/mon-org/api/", "https://grist.numerique.gouv.fr/o/mon-org/api"),
])
def test_normaliser_grist_api_url(entree, attendu):
    assert cfg.normaliser_grist_api_url(entree) == attendu


def test_verifier_reponse_grist_affiche_corps_erreur(capsys):
    resp = MagicMock()
    resp.status_code = 500
    resp.text = '{"error":"[Sandbox] AssertionError"}'
    resp.raise_for_status.side_effect = RuntimeError("HTTP 500")

    with pytest.raises(RuntimeError, match="HTTP 500"):
        cfg.verifier_reponse_grist(resp, "apply test")

    out = capsys.readouterr().out
    assert "HTTP 500" in out
    assert "[Sandbox] AssertionError" in out


def test_purge_et_restauration_acl_preservent_ressource_regle_systeme(monkeypatch, tmp_path):
    """Vérifie qu'avec un doc vierge (id=1 sur tableId=''), la purge et le rollback ne cassent jamais ACLRule 1."""
    server = _MockGristServer("DOC_ACL_VIERGE")
    # État exact d'un document Grist neuf : ressource id=1 = ("", ""), règle id=1 -> resource=1
    server.meta["_grist_ACLResources"] = [{"id": 1, "fields": {"tableId": "", "colIds": ""}}]
    server.meta["_grist_ACLRules"] = [{"id": 1, "fields": {"resource": 1, "rulePos": 1, "userAttributes": ""}}]

    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", server.patch)

    dossier = str(tmp_path / "acl_backups")
    headers = {"Authorization": "Bearer fake"}
    api_url = "https://grist.exemple.fr/api"

    res = cdp.configurer_droits_planning(
        api_url=api_url, headers=headers, doc_id="DOC_ACL_VIERGE", annee=2028, dossier_sauvegardes=dossier
    )
    # ACLRule 1 pointe désormais vers la ressource ("*", "*") nouvellement créée (id > 1)
    regle_1 = next(r for r in server.meta["_grist_ACLRules"] if r["id"] == 1)
    res_id_1 = regle_1["fields"]["resource"]
    assert res_id_1 > 1

    # La purge ne doit PAS supprimer la ressource encore référencée par ACLRule 1
    cdp.purger_anciennes_regles(api_url, headers, doc_id="DOC_ACL_VIERGE")
    ids_restants = {r["id"] for r in server.meta["_grist_ACLResources"]}
    assert 1 in ids_restants
    assert res_id_1 in ids_restants

    # La restauration depuis la sauvegarde initiale doit remettre ACLRule 1 sur resource=1 sans référence orpheline
    cdp.restaurer_regles(api_url, headers, res["sauvegarde"], doc_id="DOC_ACL_VIERGE")
    regle_1_apres = next(r for r in server.meta["_grist_ACLRules"] if r["id"] == 1)
    ids_apres = {r["id"] for r in server.meta["_grist_ACLResources"]}
    assert regle_1_apres["fields"]["resource"] in ids_apres
    assert regle_1_apres["fields"]["resource"] == 1


def test_formule_situation_du_jour_unifiee_sans_attribut_planning():
    """Vérifie que FORMULE_SITUATION_JOUR_HTML s'exécute sur Planning_HTML sans $Date/$Operations/$Etat_Agents."""
    from widgets.formule_infobulles import FORMULE_SITUATION_JOUR_HTML

    for interdit in ("$Date", "$Operations", "$Etat_Agents", "Planning_2027", "ORDER_MAP", "Dijon", "2027"):
        assert interdit not in FORMULE_SITUATION_JOUR_HTML, f"Référence interdite dans FORMULE_SITUATION_JOUR_HTML : {interdit}"

    class _Table:
        def __init__(self, rows):
            self._rows = rows

        def lookupRecords(self, **kwargs):
            res = list(self._rows)
            for k, v in kwargs.items():
                if k == "sort_by":
                    res.sort(key=lambda r: getattr(r, v))
                else:
                    res = [r for r in res if getattr(r, k, None) == v]
            return res

    agents_rows = [
        SimpleNamespace(Code="DUP", Nom="Alice DUPONT", Actif=True, Ordre_Affichage=1, Brigade="Antenne A"),
        SimpleNamespace(Code="MAR", Nom="Paul MARTIN", Actif=True, Ordre_Affichage=2, Brigade="Antenne B"),
        SimpleNamespace(Code="TOUS", Nom="Tous les agents", Actif=True, Ordre_Affichage=99, Brigade=""),
    ]
    planning_rows = [
        SimpleNamespace(
            Date=datetime.date(2028, 3, 15),
            Etat_Agents=json.dumps({"DUP": ["", ""], "MAR": ["CA", "CA"]}),
            Operations="Opération terrain",
            Est_Ferie=False,
        ),
        SimpleNamespace(
            Date=datetime.date(2028, 3, 16),
            Etat_Agents=json.dumps({"DUP": ["TT_FLOT", "TT_FLOT"], "MAR": ["", ""]}),
            Operations="",
            Est_Ferie=False,
        ),
    ]
    ns = {
        "Agents": _Table(agents_rows),
        "Planning": _Table(planning_rows),
        "Demandes_Periodes": _Table([]),
        "Referentiel_Codes": _Table([SimpleNamespace(Code="CA", Categorie="Absence", Compte_Absent=True)]),
        "Types_Evenements": _Table([]),
        "Evenements_Collectifs": _Table([]),
        "TODAY": lambda: datetime.date(2028, 3, 15),
    }
    wrapped = "def _eval():\n" + "\n".join("    " + line for line in FORMULE_SITUATION_JOUR_HTML.splitlines()) + "\n"
    exec(compile(wrapped, "<FORMULE_SITUATION_JOUR_HTML>", "exec"), ns)
    html = ns["_eval"]()
    assert isinstance(html, str) and "<!DOCTYPE html>" in html
    assert 'min="2028-03-15" max="2028-03-16" value="2028-03-15"' in html
    assert "Alice DUPONT" in html
    assert "Paul MARTIN" in html
    assert "Tous les agents" not in html
    assert "badge-alerte-eff" in html


def test_planning_collectif_infobulle_encadrants_agents():
    """Vérifie l'infobulle Encadrants / Agents (matin/après-midi) dans FORMULE_PLANNING_COLLECTIF."""
    from widgets.formule_infobulles import FORMULE_PLANNING_COLLECTIF

    class _Table:
        def __init__(self, rows):
            self._rows = rows

        @property
        def all(self):
            return list(self._rows)

        def lookupRecords(self, **kwargs):
            return [
                r for r in self._rows
                if all(getattr(r, k, None) == v for k, v in kwargs.items() if k != "sort_by")
            ]

    planning_rows = [
        SimpleNamespace(
            Date=datetime.date(2028, 3, 15),
            Jour="Mercredi",
            Effectifs_Presents=2.5,
            Alerte_effectifs="⚠️ Agents < 2",
            Est_Ferie=False,
            Operations="",
            Etat_Agents=json.dumps({"E1": ["", ""], "A1": ["", "1/2 CA"], "A2": ["", ""]}),
        )
    ]
    agents_rows = [
        SimpleNamespace(Code="E1", Nom="Bob DUPONT", Actif=True, Brigade="Site Nord", Ordre_Affichage=1, Est_Encadrant=True),
        SimpleNamespace(Code="A1", Nom="Claire BERNARD", Actif=True, Brigade="Site Nord", Ordre_Affichage=2, Est_Encadrant=False),
        SimpleNamespace(Code="A2", Nom="David LEROY", Actif=True, Brigade="Site Sud", Ordre_Affichage=3, Est_Encadrant=False),
    ]
    ns = {
        "Agents": _Table(agents_rows),
        "Planning": _Table(planning_rows),
        "Demandes_Periodes": _Table([]),
        "Referentiel_Codes": _Table([SimpleNamespace(Code="CA", Categorie="Absence", Compte_Absent=True)]),
        "Types_Evenements": _Table([]),
        "Evenements_Collectifs": _Table([]),
        "Vacances_Scolaires": _Table([]),
        "TODAY": lambda: datetime.date(2028, 3, 15),
    }
    wrapped = "def _eval():\n" + "\n".join("    " + line for line in FORMULE_PLANNING_COLLECTIF.splitlines()) + "\n"
    exec(compile(wrapped, "<FORMULE_PLANNING_COLLECTIF>", "exec"), ns)
    html = ns["_eval"]()
    assert "Encadrants : 1 · Agents : 1 (M:2 / AM:1)" in html


def test_configurer_page_aide_legende_patch_retourne_null(monkeypatch):
    """Vérifie que configurer_page_aide_legende tolère un retour JSON null sur PATCH .../columns."""
    from widgets import formule_aide_legende as fal

    server = _MockGristServer("DOC_AIDE_NULL")
    server.tables["Referentiel_Codes"] = {"id": 2, "cols": {}, "col_fields": {}, "records": []}
    server.tables["Planning_HTML"] = {
        "id": 10,
        "cols": {"Aide_Legende_HTML": 101},
        "col_fields": {"Aide_Legende_HTML": {"label": "Aide et légende (HTML)"}},
        "records": [],
    }

    def _patch_null(url, headers=None, json=None, timeout=None, **kwargs):
        if url.endswith("/tables/Planning_HTML/columns"):
            server.col_patch_calls.append(("Planning_HTML", json.get("columns", [])))
            resp = server._resp(None)
            resp.text = "null"
            return resp
        return server.patch(url, headers=headers, json=json, timeout=timeout, **kwargs)

    monkeypatch.setattr(fal, "DOC_ID", "DOC_AIDE_NULL")
    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", _patch_null)

    fal.configurer_page_aide_legende(api_url="https://mock.grist/api", headers={"Authorization": "Bearer test"})
    assert any(t == "Planning_HTML" for t, _ in server.col_patch_calls)
    assert any(v["fields"].get("name") == "❓ Aide et légende" for v in server.meta["_grist_Views"])


def test_lot3b_gouvernance_encadrants_owner_renommage_et_widgets(monkeypatch, tmp_path):
    """Vérifie les 3 profils ACL, 0 référence Est_Gestionnaire, le renommage idempotent et le garde-fou JS."""
    import configurer_droits_planning as cdp
    import configurer_vues_gestionnaires as cvg
    from widgets.arbitrage_conges_html import generer_widget_arbitrage_conges
    from widgets.formulaire_html import (
        generer_widget_formulaire_demande,
        generer_widget_formulaire_evenement,
        generer_widget_formulaire_tiers,
    )
    from widgets.formule_aide_legende import FORMULE_AIDE_LEGENDE_HTML
    from widgets.formule_synthese_html import FORMULE_ACCUEIL_GESTIONNAIRES_HTML, FORMULE_SYNTHESE_HTML
    from widgets.gestion_agents_html import generer_widget_gestion_agents
    from widgets.historique_gestionnaires_html import generer_widget_historique_gestionnaires
    from widgets.ma_synthese_html import generer_widget_ma_synthese
    from widgets.mes_saisies_html import generer_widget_mes_saisies
    from widgets.planning_interactif_html import generer_widget_planning_interactif
    from widgets.rythme_html import generer_widget_rythme_travail

    # 1. Delta /access sur les 3 profils : OWNER technique, encadrant actif (editors), agent standard actif (editors)
    agents_records = [
        {"id": 1, "fields": {"Nom": "Alice MARTIN", "Email": "admin@exemple.fr", "Actif": True, "Est_Encadrant": False}},
        {"id": 2, "fields": {"Nom": "Bob DUPONT", "Email": "bob.dupont@exemple.fr", "Actif": True, "Est_Encadrant": True}},
        {"id": 3, "fields": {"Nom": "Claire BERNARD", "Email": "claire.bernard@exemple.fr", "Actif": True, "Est_Encadrant": False}},
        {"id": 4, "fields": {"Nom": "Ex Agent", "Email": "ex@exemple.fr", "Actif": False, "Est_Encadrant": True}},
    ]
    delta = cdp.construire_delta_acces_document(agents_records, owner_email="admin@exemple.fr")
    assert delta == {
        "users": {
            "everyone@getgrist.com": None,
            "admin@exemple.fr": "owners",
            "bob.dupont@exemple.fr": "editors",
            "claire.bernard@exemple.fr": "editors",
        }
    }

    # 2. Aucune référence Est_Gestionnaire dans les règles ACL générées + évaluation des 3 profils
    res_map = {(r["tableId"], r["colIds"]): idx for idx, r in enumerate(cdp.RESSOURCES_ACL, start=1)}
    regles = cdp.construire_regles_acl(res_map, annee=2027)
    for reg in regles:
        assert "Est_Gestionnaire" not in str(reg.get("aclFormula", ""))
        assert "Est_Gestionnaire" not in str(reg.get("memo", ""))

    def _eval_acl(formula, access, actif, est_enc):
        user = SimpleNamespace(
            Access=access,
            Agent=SimpleNamespace(Actif=actif, Est_Encadrant=est_enc),
        )
        return bool(eval(formula, {"OWNER": "owners"}, {"user": user}))

    # Profil 1 : OWNER technique avec Est_Encadrant=False
    assert _eval_acl(cdp.EST_GESTIONNAIRE, "owners", True, False) is True
    assert _eval_acl(cdp.EST_NON_GESTIONNAIRE, "owners", True, False) is False
    assert _eval_acl("user.Access != OWNER", "owners", True, False) is False
    # Profil 2 : Encadrant actif en editors (-S appliqué)
    assert _eval_acl(cdp.EST_GESTIONNAIRE, "editors", True, True) is True
    assert _eval_acl(cdp.EST_NON_GESTIONNAIRE, "editors", True, True) is False
    assert _eval_acl("user.Access != OWNER", "editors", True, True) is True
    # Profil 3 : Agent standard actif en editors (-S appliqué)
    assert _eval_acl(cdp.EST_GESTIONNAIRE, "editors", True, False) is False
    assert _eval_acl(cdp.EST_NON_GESTIONNAIRE, "editors", True, False) is True
    assert _eval_acl("user.Access != OWNER", "editors", True, False) is True

    # 3. Renommage idempotent en place de '🛡️ Espace Gestionnaires' -> '🛡️ Espace Encadrants' sur 2 passes
    server = _MockGristServer("DOC_RENOMMAGE")
    for tid in (
        "Acces_Gestionnaires", "Evenements_Collectifs", "Parametres",
        "Parametres_Synthese", "Types_Evenements", "Referentiel_Codes",
        "Jours_Feries", "Vacances_Scolaires",
    ):
        server.tables[tid] = {"id": len(server.tables) + 1, "cols": {}, "col_fields": {}, "records": []}
    server.tables["Acces_Gestionnaires"]["cols"] = {"Synthese_Html": 501, "Accueil_Gestionnaires_HTML": 502}
    server.tables["Acces_Gestionnaires"]["col_fields"] = {
        "Synthese_Html": {"label": "Synthese_Html"},
        "Accueil_Gestionnaires_HTML": {"label": "Accueil_Gestionnaires_HTML"},
    }
    server.tables["Parametres_Synthese"]["cols"] = {
        "Ordre": 601, "Code": 602, "Libelle": 603, "Famille": 604, "Afficher_Synthese": 605,
    }
    # Pré-créer une ancienne vue '🛡️ Espace Gestionnaires' + section custom + page
    server.meta["_grist_Views"].append({"id": 18, "fields": {"name": "🛡️ Espace Gestionnaires", "type": "empty", "layoutSpec": ""}})
    server.meta["_grist_Pages"].append({"id": 17, "fields": {"viewRef": 18, "pagePos": 5.0, "indentation": 0}})
    server.meta["_grist_Views_section"].append({
        "id": 44,
        "fields": {
            "parentId": 18,
            "tableRef": server.tables["Acces_Gestionnaires"]["id"],
            "parentKey": "custom",
            "title": "🛡️ Tableau de bord gestionnaires",
        },
    })

    monkeypatch.setattr(cvg, "DOC_ID", "DOC_RENOMMAGE")
    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", server.patch)

    res1 = cvg.configurer_vues_gestionnaires(api_url="https://mock.grist/api", headers={"Authorization": "Bearer test"}, doc_id="DOC_RENOMMAGE", annee=2027)
    nb_vues_1 = len(server.meta["_grist_Views"])
    nb_pages_1 = len(server.meta["_grist_Pages"])
    nb_secs_1 = len(server.meta["_grist_Views_section"])
    assert res1[cvg.VUE_ESPACE_ENCADRANTS]["view_id"] == 18
    vue_18 = next(v for v in server.meta["_grist_Views"] if v["id"] == 18)
    assert vue_18["fields"]["name"] == "🛡️ Espace Encadrants"

    res2 = cvg.configurer_vues_gestionnaires(api_url="https://mock.grist/api", headers={"Authorization": "Bearer test"}, doc_id="DOC_RENOMMAGE", annee=2027)
    assert res2[cvg.VUE_ESPACE_ENCADRANTS]["view_id"] == 18
    assert len(server.meta["_grist_Views"]) == nb_vues_1
    assert len(server.meta["_grist_Pages"]) == nb_pages_1
    assert len(server.meta["_grist_Views_section"]) == nb_secs_1
    assert "Acces_Gestionnaires" in server.tables
    assert "Accueil_Gestionnaires_HTML" in server.tables["Acces_Gestionnaires"]["cols"]

    # 4. Vérification globale des widgets JS et du garde-fou dernier encadrant actif
    for gen in (generer_widget_formulaire_demande, generer_widget_ma_synthese, generer_widget_rythme_travail):
        js = gen()["_js"]
        assert "Est_Gestionnaire" not in js
        assert "Est_Encadrant === true" in js
        assert 'fetchTable("Acces_Gestionnaires")' in js

    for gen in (
        generer_widget_formulaire_tiers,
        generer_widget_formulaire_evenement,
        generer_widget_planning_interactif,
        generer_widget_mes_saisies,
        generer_widget_historique_gestionnaires,
    ):
        assert "Est_Gestionnaire" not in gen()["_js"]

    arb_js = generer_widget_arbitrage_conges()["_js"]
    assert "Est_Gestionnaire" not in arb_js
    assert "Est_Encadrant !== true" in arb_js

    assert "🛡️ Espace Encadrants" in FORMULE_ACCUEIL_GESTIONNAIRES_HTML
    assert "Espace gestionnaires" not in FORMULE_ACCUEIL_GESTIONNAIRES_HTML
    assert "Est_Gestionnaire" not in FORMULE_SYNTHESE_HTML
    assert "Est_Gestionnaire" not in FORMULE_AIDE_LEGENDE_HTML

    ga_spec = generer_widget_gestion_agents()
    assert "gaEstGestionnaire" not in ga_spec["_html"]
    assert "Est_Gestionnaire" not in ga_spec["_js"]
    assert "Impossible de désactiver le dernier encadrant actif." in ga_spec["_js"]
    assert "Impossible de retirer le statut Encadrant au dernier encadrant actif." in ga_spec["_js"]

    # 5. Test DOM headless Chrome/Edge sur le garde-fou dernier encadrant actif (si navigateur disponible)
    from tests.unit.test_widgets_headless import _trouver_navigateur_headless, _run_widget_in_headless_chrome

    if _trouver_navigateur_headless():
        tables_ga = {
            "Acces_Gestionnaires": {"id": [1], "Titre": ["Espace Encadrants"]},
            "Agents": {
                "id": [1, 2],
                "Nom": ["Alice MARTIN", "Bob DUPONT"],
                "Email": ["admin@exemple.fr", "bob.dupont@exemple.fr"],
                "Initiales": ["A.MA", "B.DU"],
                "Code": ["AM", "BD"],
                "Brigade": ["Site Nord", "Site Nord"],
                "Actif": [True, True],
                "Est_Encadrant": [False, True],
                "Est_Connecte": [True, False],
                "Ordre_Affichage": [1, 2],
                "Quotite_Travail": ["100 %", "100 %"],
                "Rythme_Actif": ["5 jours (temps plein classique)", "5 jours (temps plein classique)"],
                "TP_Jours_Actif": ["", ""],
            },
            "Synthese": {"id": [1, 2], "Agent": ["Alice MARTIN", "Bob DUPONT"], "Code_Agent": ["AM", "BD"]},
        }
        mock_ga = f"""
        window.__TABLES = {json.dumps(tables_ga)};
        window.__GA_ACTIONS = [];
        window.grist = {{
          ready: function() {{}},
          onRecords: function() {{}},
          docApi: {{
            fetchTable: function(name) {{ return Promise.resolve(window.__TABLES[name] || {{id: []}}); }},
            applyUserActions: function(acts) {{ window.__GA_ACTIONS.push(acts); return Promise.resolve({{retValues: []}}); }}
          }}
        }};
        """
        test_ga_js = """
        setTimeout(function() {
          var btnAsk = document.querySelector('button[data-act="ask-toggle"][data-id="2"]');
          if (btnAsk) btnAsk.click();
          setTimeout(function() {
            var btnConf = document.querySelector('button[data-act="confirm-toggle"][data-id="2"]');
            if (btnConf) btnConf.click();
            setTimeout(function() {
              var out = document.createElement("pre");
              out.id = "GA_GUARD_RESULT";
              out.textContent = JSON.stringify({
                banner: document.getElementById("gaBanner").textContent,
                actionsCount: window.__GA_ACTIONS.length
              });
              document.body.appendChild(out);
            }, 150);
          }, 100);
        }, 400);
        """
        dom_ga = _run_widget_in_headless_chrome(tmp_path, ga_spec, mock_ga, test_ga_js)
        raw_ga = dom_ga.split('id="GA_GUARD_RESULT">')[1].split("</pre>")[0]
        res_ga = json.loads(raw_ga)
        assert "dernier encadrant actif" in res_ga["banner"]
        assert res_ga["actionsCount"] == 0
