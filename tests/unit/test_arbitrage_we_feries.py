# -*- coding: utf-8 -*-
"""
Tests hors ligne du circuit d'arbitrage permanent des week-ends et jours fériés
travaillés (ST, DT, JFT), du renommage en '⚖️ Arbitrages' et du widget multi-sites
(y compris scénario Chrome headless en multi-sites et mono-site).

Toutes les données utilisées sont strictement fictives (@exemple.fr, Site Nord / Site Sud).
"""

import datetime
import json
import os
import re
import sys
from types import SimpleNamespace
from unittest.mock import patch

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import configurer_colonnes as cc
import configurer_droits_planning as cdp
import configurer_vues_agents as cva
import configurer_vues_gestionnaires as cvg
from tests.unit.test_deploiement_et_formules import _FakeTable, _MockGristServer, _eval_grist_formula
from tests.unit.test_widgets_headless import _run_widget_in_headless_chrome
from widgets.arbitrage_conges_html import generer_widget_arbitrage_conges
from widgets.formulaire_html import (
    WE_FERIES_NECESSITANT_VALIDATION,
    generer_widget_formulaire_demande,
)
from widgets.formule_aide_legende import FORMULE_AIDE_LEGENDE_HTML
from widgets.formule_synthese_html import FORMULE_ACCUEIL_GESTIONNAIRES_HTML
from widgets.mes_saisies_html import generer_widget_mes_saisies
from widgets.planning_interactif_html import generer_widget_planning_interactif


# ==================== 1. ÉVALUATION DES FORMULES GRIST ====================

def _eval_demande_formules(
    *,
    motif_conge="",
    activite_libre="",
    validation_active=True,
    user_email="alice.martin@exemple.fr",
    user_access="editors",
    agents_rows=None,
    statut_override=None,
    courriel_agent="alice.martin@exemple.fr",
    agent_nom="Alice MARTIN",
):
    """Évalue Type_Demande, Statut_Validation et Decide_par sur une ligne Demandes_Periodes."""
    agents_tbl = _FakeTable([
        SimpleNamespace(**row)
        for row in (
            agents_rows
            or [
                {"id": 1, "Nom": "Alice MARTIN", "Email": "alice.martin@exemple.fr", "Est_Gestionnaire": False, "Est_Encadrant": False, "Actif": True},
                {"id": 2, "Nom": "Bob DUPONT", "Email": "bob.dupont@exemple.fr", "Est_Gestionnaire": True, "Est_Encadrant": True, "Actif": True},
            ]
        )
    ])
    params_tbl = _FakeTable([SimpleNamespace(id=1, Cle="validation_conges_active", Valeur=1 if validation_active else 0)])
    user_obj = SimpleNamespace(Email=user_email, Access=user_access)
    env = {"Agents": agents_tbl, "Parametres": params_tbl, "user": user_obj, "value": ""}

    rec_fields = {
        "Motif_Conge": motif_conge,
        "Activite_Libre": activite_libre,
        "Courriel_agent": courriel_agent,
        "Agent": agent_nom,
    }
    type_dem = _eval_grist_formula(cc.FORMULE_TYPE_DEMANDE, rec_fields, env)
    statut = statut_override if statut_override is not None else _eval_grist_formula(cc.FORMULE_STATUT_VALIDATION, rec_fields, env)
    rec_fields["Type_Demande"] = type_dem
    rec_fields["Statut_Validation"] = statut
    decide_par = _eval_grist_formula(cc.FORMULE_DECIDE_PAR, rec_fields, env)
    return type_dem, statut, decide_par


@pytest.mark.parametrize("code_we", ["ST", "DT", "JFT"])
@pytest.mark.parametrize("validation_active", [False, True])
def test_we_feries_agent_toujours_en_attente_meme_en_previsionnel(code_we, validation_active):
    """Un agent saisissant ST, DT ou JFT arrive toujours 'En attente', même en mode prévisionnel."""
    tp, st, dec = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="alice.martin@exemple.fr",
        user_access="editors",
    )
    assert tp == "WE / Férié"
    assert st == "En attente"
    assert dec == ""


@pytest.mark.parametrize("code_we", ["ST", "DT", "JFT"])
@pytest.mark.parametrize("validation_active", [False, True])
def test_we_feries_gestionnaire_valide_doffice_sans_saisie_previsionnelle(code_we, validation_active):
    """Un gestionnaire ou owner saisissant ST/DT/JFT pour un tiers obtient 'Validée' sans mention prévisionnelle."""
    # Gestionnaire saisissant pour un tiers (Courriel_agent renseigné) -> Validée
    tp, st, dec = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="bob.dupont@exemple.fr",
        user_access="editors",
        agent_nom="Alice MARTIN",
        courriel_agent="alice.martin@exemple.fr",
    )
    assert tp == "WE / Férié"
    assert st == "Validée"
    assert dec != "Saisie prévisionnelle"
    assert dec == "bob.dupont@exemple.fr"

    # Repli via Agents.lookupOne(Nom=$Agent) lorsque Courriel_agent est encore vide
    tp_fb, st_fb, dec_fb = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="bob.dupont@exemple.fr",
        user_access="editors",
        agent_nom="Alice MARTIN",
        courriel_agent="",
    )
    assert (tp_fb, st_fb, dec_fb) == ("WE / Férié", "Validée", "bob.dupont@exemple.fr")

    # Owner non marqué Est_Encadrant saisissant pour un tiers -> Validée
    tp_ow, st_ow, dec_ow = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="owner@exemple.fr",
        user_access="owners",
        agent_nom="Alice MARTIN",
        courriel_agent="alice.martin@exemple.fr",
    )
    assert (tp_ow, st_ow, dec_ow) == ("WE / Férié", "Validée", "owner@exemple.fr")

    # Agent ayant Est_Gestionnaire=True mais Est_Encadrant=False (ou Est_Encadrant=True et Actif=False) -> En attente
    tp_ne, st_ne, dec_ne = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="legacy@exemple.fr",
        user_access="editors",
        agent_nom="Alice MARTIN",
        courriel_agent="alice.martin@exemple.fr",
        agents_rows=[
            {"id": 1, "Nom": "Alice MARTIN", "Email": "alice.martin@exemple.fr", "Est_Gestionnaire": False, "Est_Encadrant": False, "Actif": True},
            {"id": 2, "Nom": "Legacy", "Email": "legacy@exemple.fr", "Est_Gestionnaire": True, "Est_Encadrant": False, "Actif": True},
        ],
    )
    assert (tp_ne, st_ne, dec_ne) == ("WE / Férié", "En attente", "")

    tp_inact, st_inact, dec_inact = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="ex.enc@exemple.fr",
        user_access="editors",
        agent_nom="Alice MARTIN",
        courriel_agent="alice.martin@exemple.fr",
        agents_rows=[
            {"id": 1, "Nom": "Alice MARTIN", "Email": "alice.martin@exemple.fr", "Est_Gestionnaire": False, "Est_Encadrant": False, "Actif": True},
            {"id": 2, "Nom": "Ex Enc", "Email": "ex.enc@exemple.fr", "Est_Gestionnaire": True, "Est_Encadrant": True, "Actif": False},
        ],
    )
    assert (tp_inact, st_inact, dec_inact) == ("WE / Férié", "En attente", "")


@pytest.mark.parametrize("code_we", ["ST", "DT", "JFT"])
@pytest.mark.parametrize("validation_active", [False, True])
def test_we_feries_gestionnaire_pour_lui_meme_et_cas_limites_en_attente(code_we, validation_active):
    """Un gestionnaire ou owner saisissant ST/DT/JFT pour lui-même (ou contexte incomplet) reste 'En attente'."""
    # Gestionnaire pour lui-même (y compris casse et espaces différents)
    tp, st, dec = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="bob.dupont@exemple.fr",
        user_access="editors",
        agent_nom="Bob DUPONT",
        courriel_agent="  BOB.DUPONT@exemple.fr ",
    )
    assert (tp, st, dec) == ("WE / Férié", "En attente", "")

    # Owner pour lui-même
    tp_ow, st_ow, dec_ow = _eval_demande_formules(
        activite_libre=code_we,
        validation_active=validation_active,
        user_email="owner@exemple.fr",
        user_access="owners",
        agent_nom="Propriétaire",
        courriel_agent="owner@exemple.fr",
    )
    assert (tp_ow, st_ow, dec_ow) == ("WE / Férié", "En attente", "")

    # Cas limites sans exception : user_email vide, Agent vide, Agent inconnu, ou Agent sans Email
    cas_limites = [
        {"user_email": "", "user_access": "owners", "agent_nom": "Alice MARTIN", "courriel_agent": "alice.martin@exemple.fr"},
        {"user_email": "bob.dupont@exemple.fr", "user_access": "editors", "agent_nom": "", "courriel_agent": ""},
        {"user_email": "bob.dupont@exemple.fr", "user_access": "editors", "agent_nom": "Agent Inconnu", "courriel_agent": ""},
        {
            "user_email": "bob.dupont@exemple.fr",
            "user_access": "editors",
            "agent_nom": "Sans Mail",
            "courriel_agent": "",
            "agents_rows": [
                {"id": 1, "Nom": "Sans Mail", "Email": None, "Est_Gestionnaire": False, "Est_Encadrant": False, "Actif": True},
                {"id": 2, "Nom": "Bob DUPONT", "Email": "bob.dupont@exemple.fr", "Est_Gestionnaire": True, "Est_Encadrant": True, "Actif": True},
            ],
        },
    ]
    for cas in cas_limites:
        tp_c, st_c, dec_c = _eval_demande_formules(
            activite_libre=code_we,
            validation_active=validation_active,
            **cas,
        )
        assert (tp_c, st_c, dec_c) == ("WE / Férié", "En attente", "")


def test_conges_et_astreintes_conservent_leur_circuit_respectif():
    """Les congés suivent validation_conges_active et les astreintes ASEN/ASIE restent hors arbitrage."""
    # Congé en mode normal -> En attente
    tp_n, st_n, _ = _eval_demande_formules(motif_conge="CA", validation_active=True)
    assert (tp_n, st_n) == ("Congé", "En attente")

    # Congé en mode prévisionnel -> Validée + Saisie prévisionnelle
    tp_p, st_p, dec_p = _eval_demande_formules(motif_conge="CA", validation_active=False)
    assert (tp_p, st_p, dec_p) == ("Congé", "Validée", "Saisie prévisionnelle")

    # Astreintes ASEN / ASIE -> Activité + Validée d'office
    for ast in ("ASEN", "ASIE"):
        tp_a, st_a, _ = _eval_demande_formules(activite_libre=ast, validation_active=True)
        assert (tp_a, st_a) == ("Activité", "Validée")


def test_etat_agents_exclut_st_dt_jft_en_attente_ou_refuses():
    """Les vœux ST/DT/JFT en attente ou refusés n'entrent pas dans Planning.Etat_Agents."""
    samedi = datetime.date(2027, 5, 15)
    agents_tbl = _FakeTable([
        SimpleNamespace(id=1, Nom="Alice MARTIN", Code="AM", Actif=True, Brigade="Site Nord", Rythme_Actif="5 jours (temps plein classique)", Quotite_Travail="100 %"),
        SimpleNamespace(id=2, Nom="Bob DUPONT", Code="BD", Actif=True, Brigade="Site Sud", Rythme_Actif="5 jours (temps plein classique)", Quotite_Travail="100 %"),
    ])
    dems_tbl = _FakeTable([
        SimpleNamespace(id=10, Code_Agent="AM", Date_Debut=samedi, Date_Fin=samedi, Motif="ST", Creneau="Journée entière", Inclure_WE_Feries=True, Est_Valide=False),
        SimpleNamespace(id=11, Code_Agent="BD", Date_Debut=samedi, Date_Fin=samedi, Motif="ST", Creneau="Journée entière", Inclure_WE_Feries=True, Est_Valide=True),
    ])
    env = {
        "Agents": agents_tbl,
        "Demandes_Periodes": dems_tbl,
        "Evenements_Collectifs": _FakeTable([]),
    }
    raw = _eval_grist_formula(cc.FORMULE_ETAT_AGENTS, {"Date": samedi, "Est_Ferie": False, "Jour": "Samedi"}, env)
    etat = json.loads(raw)
    assert etat["AM"] == ["Repos", "Repos"]
    assert etat["BD"] == ["ST", "ST"]


# ==================== 2. RENOMMAGE IDEMPOTENT, ACL ET WIDGETS ====================

def test_renommage_arbitrages_sans_doublon_et_acl_we_ferie():
    """Vérifie le renommage sans doublon vers '⚖️ Arbitrages' et les règles ACL WE / Férié."""
    assert cvg.VUE_ARBITRAGE == "\u2696\ufe0f Arbitrages"

    # Vérification des règles ACL
    res_ids = {(r["tableId"], r["colIds"]): idx + 1 for idx, r in enumerate(cdp.RESSOURCES_ACL)}
    regles = cdp.construire_regles_acl(res_ids, annee=2027)
    dem_rules = [r for r in regles if r["resource"] == res_ids[("Demandes_Periodes", "*")]]
    formules_neg_c = [r["aclFormula"] for r in dem_rules if r["permissionsText"] == "-C"]
    formules_neg_u = [r["aclFormula"] for r in dem_rules if r["permissionsText"] == "-U"]
    formules_own = [r["aclFormula"] for r in dem_rules if r["permissionsText"] == "+R+U+D" and "PROPRE_DEMANDE" not in r["aclFormula"]]

    assert any('newRec.Type_Demande == "WE / Férié"' in f for f in formules_neg_c)
    assert any('newRec.Type_Demande == "WE / Férié"' in f for f in formules_neg_u)
    assert any('rec.Type_Demande != "WE / Férié"' in f for f in formules_own)

    # Simulation d'un document déjà déployé avec l'ancien nom '⚖️ Arbitrage des congés'
    server = _MockGristServer("DOC_MIGRATION")
    server.meta["_grist_Views"].append({"id": 42, "fields": {"name": "\u2696\ufe0f Arbitrage des congés", "type": "empty", "layoutSpec": ""}})
    server.meta["_grist_Pages"].append({"id": 7, "fields": {"viewRef": 42, "pagePos": 5.1, "indentation": 1}})

    headers = {"Authorization": "Bearer TEST", "Content-Type": "application/json"}
    with (
        patch.object(cva.requests, "get", side_effect=server.get),
        patch.object(cva.requests, "post", side_effect=server.post),
        patch.object(cva.requests, "patch", side_effect=server.patch),
    ):
        vid = cva.assurer_vue_et_page(
            "https://mock/api", headers, "DOC_MIGRATION",
            cvg.VUE_ARBITRAGE, page_pos=5.1, indentation=1,
            anciens_noms=cvg.ANCIENS_NOMS_ARBITRAGE,
        )
        assert vid == 42
        vues_arb = [v for v in server.meta["_grist_Views"] if "Arbitrage" in v["fields"].get("name", "")]
        pages_arb = [p for p in server.meta["_grist_Pages"] if p["fields"].get("viewRef") == 42]
        assert len(vues_arb) == 1
        assert vues_arb[0]["fields"]["name"] == "\u2696\ufe0f Arbitrages"
        assert len(pages_arb) == 1


def test_synthese_aide_et_widgets_coherents():
    """Vérifie le KPI WE/fériés, le nom '⚖️ Arbitrages' et la ligne GPL v3 unique."""
    assert WE_FERIES_NECESSITANT_VALIDATION == ["ST", "DT", "JFT"]
    assert "\u2696\ufe0f Arbitrages" in FORMULE_ACCUEIL_GESTIONNAIRES_HTML
    assert "Arbitrage des congés" not in FORMULE_ACCUEIL_GESTIONNAIRES_HTML
    assert "WE et fériés (ST/DT/JFT) en attente" in FORMULE_ACCUEIL_GESTIONNAIRES_HTML
    assert "ST/DT/JFT arbitrés" in FORMULE_ACCUEIL_GESTIONNAIRES_HTML

    assert 'class="project-note"' in FORMULE_AIDE_LEGENDE_HTML
    assert "Licence GNU GPL v3" in FORMULE_AIDE_LEGENDE_HTML
    assert "ST ?" in FORMULE_AIDE_LEGENDE_HTML

    # Évaluation réelle de FORMULE_ACCUEIL_GESTIONNAIRES_HTML en mode prévisionnel
    env_acc = {
        "Parametres": _FakeTable([SimpleNamespace(id=1, Cle="validation_conges_active", Valeur=0)]),
        "Demandes_Periodes": _FakeTable([
            SimpleNamespace(id=1, Agent="Alice MARTIN", Motif="ST", Type_Demande="WE / Férié", Statut_Validation="En attente", Date_Debut=datetime.date(2027, 5, 15), Date_Fin=datetime.date(2027, 5, 15)),
            SimpleNamespace(id=2, Agent="Bob DUPONT", Motif="DT", Type_Demande="WE / Férié", Statut_Validation="En attente", Date_Debut=datetime.date(2027, 5, 16), Date_Fin=datetime.date(2027, 5, 16)),
        ]),
        "Agents": _FakeTable([
            SimpleNamespace(id=1, Nom="Alice MARTIN", Code="AM", Actif=True, Brigade="Site Nord", Statut_Validation_Rythme="Validé"),
            SimpleNamespace(id=2, Nom="Bob DUPONT", Code="BD", Actif=True, Brigade="Site Sud", Statut_Validation_Rythme="Validé"),
        ]),
    }
    html_acc = _eval_grist_formula(FORMULE_ACCUEIL_GESTIONNAIRES_HTML, {}, env_acc)
    assert "Mode prévisionnel (congés libres · ST/DT/JFT arbitrés)" in html_acc
    assert "(1 WE/fériés)" in html_acc

    # Widgets formulaire / planning / mes saisies exposent weFeriesValidation
    # et les widgets de saisie distinguent la saisie pour soi vs pour un tiers
    spec_form = generer_widget_formulaire_demande(mode="agent")
    spec_form_tiers = generer_widget_formulaire_demande(mode="tiers")
    spec_pi = generer_widget_planning_interactif()
    spec_ms = generer_widget_mes_saisies()

    for spec in (spec_form, spec_form_tiers, spec_ms, spec_pi):
        assert '"weFeriesValidation": ["ST", "DT", "JFT"]' in spec["_js"]

    for spec in (spec_form, spec_form_tiers, spec_pi):
        assert "isThirdPartyTarget" in spec["_js"]
        assert "agentCtx.isManager && isThirdPartyTarget(targetAgent)" in spec["_js"]


# ==================== 3. SCÉNARIOS CHROME HEADLESS (MULTI-SITES & MONO-SITE) ====================

def _build_mock_grist_for_we(sites_mode="multi"):
    """Construit le stub JS Grist pour tester l'onglet WE et fériés en multi-sites ou mono-site."""
    ts_sat1 = int(datetime.datetime(2027, 5, 15, tzinfo=datetime.timezone.utc).timestamp())  # Sans conflit (2 <= 2)
    ts_sun1 = int(datetime.datetime(2027, 5, 16, tzinfo=datetime.timezone.utc).timestamp())
    ts_sat2 = int(datetime.datetime(2027, 5, 22, tzinfo=datetime.timezone.utc).timestamp())  # Conflit (3 > 2)
    ts_sat3 = int(datetime.datetime(2027, 5, 29, tzinfo=datetime.timezone.utc).timestamp())  # Déjà validé

    b_a = "Site Nord" if sites_mode == "multi" else ""
    b_b = "Site Sud" if sites_mode == "multi" else ""
    b_c = "Site Nord" if sites_mode == "multi" else ""

    tables = {
        "Acces_Gestionnaires": {"id": [1], "Nom": ["Gestionnaire"]},
        "Agents": {
            "id": [1, 2, 3],
            "Nom": ["Alice MARTIN", "Bob DUPONT", "Claire BERNARD"],
            "Code": ["AM", "BD", "CB"],
            "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr", "claire.bernard@exemple.fr"],
            "Brigade": [b_a, b_b, b_c],
            "Actif": [True, True, True],
            "Est_Gestionnaire": [False, False, False],
            "Est_Encadrant": [True, False, False],
            "Ordre_Affichage": [1, 2, 3],
            "Quotite_Travail": ["100 %", "100 %", "100 %"],
            "Statut_Validation_Rythme": ["Validé", "Validé", "Validé"],
        },
        "Demandes_Periodes": {
            "id": [101, 102, 103, 104, 105, 106],
            "Agent": ["Alice MARTIN", "Bob DUPONT", "Alice MARTIN", "Bob DUPONT", "Claire BERNARD", "Claire BERNARD"],
            "Code_Agent": ["AM", "BD", "AM", "BD", "CB", "CB"],
            "Date_Debut": [ts_sat1, ts_sun1, ts_sat2, ts_sat2, ts_sat2, ts_sat3],
            "Date_Fin": [ts_sat1, ts_sun1, ts_sat2, ts_sat2, ts_sat2, ts_sat3],
            "Creneau": ["Journée entière"] * 6,
            "Motif_Conge": [""] * 6,
            "Activite_Libre": ["ST", "DT", "ST", "ST", "ST", "ST"],
            "Motif": ["ST", "DT", "ST", "ST", "ST", "ST"],
            "Type_Demande": ["WE / Férié"] * 6,
            "Statut_Validation": ["En attente", "En attente", "En attente", "En attente", "En attente", "Validée"],
            "Annulation_Demandee": [False] * 6,
            "Inclure_WE_Feries": [True] * 6,
            "Commentaire": ["Vœu samedi", "Vœu dimanche", "", "", "", "Déjà arbitré"],
            "Motif_Refus": [""] * 6,
            "Date_de_saisie": [1700000100, 1700000200, 1700000300, 1700000400, 1700000500, 1700000050],
        },
        "Planning": {
            "id": [1, 2, 3, 4],
            "Date": [ts_sat1, ts_sun1, ts_sat2, ts_sat3],
            "Est_Ferie": [False, False, False, False],
            "Etat_Agents": [
                json.dumps({"AM": ["", ""], "BD": ["", ""], "CB": ["", ""]}),
                json.dumps({"AM": ["", ""], "BD": ["", ""], "CB": ["", ""]}),
                json.dumps({"AM": ["", ""], "BD": ["", ""], "CB": ["", ""]}),
                json.dumps({"AM": ["", ""], "BD": ["", ""], "CB": ["ST", "ST"]}),
            ],
        },
        "Parametres": {
            "id": [1, 2, 3, 4],
            "Cle": ["validation_conges_active", "seuil_encadrants_min", "seuil_agents_hors_encadrants_min", "seuil_permanence_we"],
            "Valeur": [0, 1, 2, 2],
        },
        "Referentiel_Codes": {"id": [1], "Code": ["ST"], "Compte_Absent": [False]},
        "Vacances_Scolaires": {"id": []},
        "Evenements_Collectifs": {"id": []},
        "Types_Evenements": {"id": []},
        "Synthese": {
            "id": [1, 2, 3],
            "Agent": ["Alice MARTIN", "Bob DUPONT", "Claire BERNARD"],
            "Code_Agent": ["AM", "BD", "CB"],
            "ST": [3, 1, 2],
            "DT": [1, 0, 1],
            "JFT": [0, 0, 0],
            "ASEN": [1, 0, 0],
            "ASIE": [0, 2, 1],
        },
    }

    return f"""
    window.__ACTIONS__ = [];
    const __TABLES__ = {json.dumps(tables, ensure_ascii=False)};
    window.grist = {{
      ready: () => {{}},
      onRecords: () => {{}},
      docApi: {{
        fetchTable: async (name) => JSON.parse(JSON.stringify(__TABLES__[name] || {{ id: [] }})),
        applyUserActions: async (actions) => {{
          window.__ACTIONS__.push(actions);
          for (const act of actions) {{
            if (act[0] === "UpdateRecord" && act[1] === "Demandes_Periodes") {{
              const id = act[2];
              const fields = act[3] || {{}};
              const tbl = __TABLES__.Demandes_Periodes;
              const idx = tbl.id.indexOf(id);
              if (idx >= 0) {{
                for (const [k, v] of Object.entries(fields)) {{
                  if (tbl[k]) tbl[k][idx] = v;
                }}
              }}
            }}
          }}
          return {{ retValues: [] }};
        }},
      }},
    }};
    """


def test_arbitrage_we_feries_multi_sites_chrome_headless(tmp_path):
    """Scénario Chrome headless multi-sites : ouverture directe, 2 modes, conflits, validation rapide, refus + undo."""
    spec = generer_widget_arbitrage_conges(
        agents_choices=["Alice MARTIN", "Bob DUPONT", "Claire BERNARD"],
        sites_service=[{"nom": "Site Nord", "seuil": 1}, {"nom": "Site Sud", "seuil": 1}],
        annee=2027,
    )
    mock_js = _build_mock_grist_for_we(sites_mode="multi")
    test_js = """
    (async () => {
      await new Promise(r => setTimeout(r, 350));
      const res = {};
      res.title = document.querySelector(".page-title").textContent.trim();
      res.weTabActive = document.getElementById("btnViewWeFeries").classList.contains("active");
      res.weTabText = document.getElementById("btnViewWeFeries").textContent.trim();
      res.filterArbText = document.getElementById("btnWeFilterArbitrate").textContent.trim();
      res.filterAllText = document.getElementById("btnWeFilterAll").textContent.trim();
      res.shortcutsArbHtml = document.getElementById("shortcutsList").innerHTML;

      // Cliquer sur le raccourci WE sans conflit (15-16/05) et ouvrir la fiche
      const scOk = document.querySelector('#shortcutsList button[data-scid="we-2027-05-15"]');
      res.hasSansConflitPill = Boolean(scOk && scOk.textContent.includes("Sans conflit"));
      const scConf = document.querySelector('#shortcutsList button[data-scid="we-2027-05-22"]');
      res.hasConflitPill = Boolean(scConf && scConf.textContent.includes("Conflit"));
      res.shortcutHasSite = Boolean(scOk && scOk.textContent.includes("Site Nord"));

      // Ouvrir le WE en conflit (22/05) : pas de bouton batch + tri équité (Bob 1j avant Claire 3j avant Alice 4j)
      scConf.click();
      await new Promise(r => setTimeout(r, 80));
      document.querySelector('button[data-reqid="103"]').click();
      await new Promise(r => setTimeout(r, 80));
      res.conflictHasBatchBtn = Boolean(document.querySelector('[data-action="validate-we-batch"]'));
      res.conflictPanelOrder = Array.from(document.querySelectorAll("#panelBody .req-card .req-agent-title > span:first-child")).map(e => e.textContent.trim());
      res.conflictSummaryText = document.querySelector(".we-summary-title") ? document.querySelector(".we-summary-title").textContent.trim() : "";

      // Ouvrir le WE sans conflit (15-16/05) et cliquer sur "Valider tout le week-end"
      document.querySelector('#shortcutsList button[data-scid="we-2027-05-15"]').click();
      await new Promise(r => setTimeout(r, 80));
      document.querySelector('button[data-reqid="101"]').click();
      await new Promise(r => setTimeout(r, 80));
      const batchBtn = document.querySelector('[data-action="validate-we-batch"]');
      res.okBatchLabel = batchBtn ? batchBtn.textContent.trim() : "";
      batchBtn.click();
      await new Promise(r => setTimeout(r, 150));

      // Basculer sur "Tous les WE et fériés" et refuser la date déjà validée (29/05, id 106) avec motif
      document.getElementById("btnWeFilterAll").click();
      await new Promise(r => setTimeout(r, 80));
      const scVal = document.querySelector('#shortcutsList button[data-scid="we-2027-05-29"]');
      res.hasValidatedClusterInAll = Boolean(scVal);
      scVal.click();
      await new Promise(r => setTimeout(r, 80));
      document.querySelector('button[data-reqid="106"]').click();
      await new Promise(r => setTimeout(r, 80));
      res.hasSetPendingBtn = Boolean(document.querySelector('[data-action="set-pending"][data-reqid="106"]'));
      document.getElementById("motifInput-106").value = "Rééquilibrage équipe";
      document.querySelector('[data-action="refuse"][data-reqid="106"]').click();
      await new Promise(r => setTimeout(r, 150));

      // Retour arrière via "Annuler cette décision"
      document.getElementById("btnToastUndo").click();
      await new Promise(r => setTimeout(r, 150));

      res.actionsCount = window.__ACTIONS__.length;
      res.actions = window.__ACTIONS__;
      const pre = document.createElement("pre");
      pre.id = "TEST_RESULT";
      pre.textContent = JSON.stringify(res);
      document.body.appendChild(pre);
    })();
    """
    dom = _run_widget_in_headless_chrome(tmp_path, spec, mock_js, test_js)
    assert 'id="TEST_RESULT"' in dom
    res = json.loads(dom.split('id="TEST_RESULT">')[1].split("</pre>")[0])

    assert res["title"] == "Arbitrages"
    assert res["weTabActive"] is True
    assert res["weTabText"] == "WE et fériés (5)"
    assert res["filterArbText"] == "À arbitrer (2)"
    assert res["filterAllText"] == "Tous les WE et fériés (3)"
    assert res["hasSansConflitPill"] is True
    assert res["hasConflitPill"] is True
    assert res["shortcutHasSite"] is True
    assert res["conflictHasBatchBtn"] is False
    # Alice est la carte primaire cliquée (103), suivie des concurrents triés par équité (Bob 1j < Claire 3j)
    assert res["conflictPanelOrder"] == ["Alice MARTIN", "Bob DUPONT", "Claire BERNARD"]
    assert "Site Nord" in res["conflictSummaryText"] and "Site Sud" in res["conflictSummaryText"]
    assert res["okBatchLabel"] == "Valider tout le week-end (2 vœux)"
    assert res["hasValidatedClusterInAll"] is True
    assert res["hasSetPendingBtn"] is True
    # 3 appels applyUserActions : batch validate (101, 102), refuse (106 + motif), undo (106 -> Validée)
    assert res["actionsCount"] == 3
    assert len(res["actions"][0]) == 2
    assert res["actions"][1][0][3]["Statut_Validation"] == "Refusée"
    assert res["actions"][1][0][3]["Motif_Refus"] == "Rééquilibrage équipe"
    assert res["actions"][2][0][3]["Statut_Validation"] == "Validée"


def test_arbitrage_we_feries_mono_site_masque_ventilation_sites(tmp_path):
    """En configuration mono-site (0 site), toute répartition par site est masquée dans l'onglet WE et fériés."""
    spec = generer_widget_arbitrage_conges(
        agents_choices=["Alice MARTIN", "Bob DUPONT", "Claire BERNARD"],
        sites_service=[],
        annee=2027,
    )
    mock_js = _build_mock_grist_for_we(sites_mode="mono")
    test_js = """
    (async () => {
      await new Promise(r => setTimeout(r, 350));
      const scOk = document.querySelector('#shortcutsList button[data-scid="we-2027-05-15"]');
      scOk.click();
      await new Promise(r => setTimeout(r, 80));
      document.querySelector('button[data-reqid="101"]').click();
      await new Promise(r => setTimeout(r, 80));
      const res = {
        shortcutText: scOk.textContent.trim(),
        summaryTitle: document.querySelector(".we-summary-title").textContent.trim(),
        cardSiteBadges: document.querySelectorAll("#panelBody .req-card .brig-tag").length,
      };
      const pre = document.createElement("pre");
      pre.id = "TEST_RESULT";
      pre.textContent = JSON.stringify(res);
      document.body.appendChild(pre);
    })();
    """
    dom = _run_widget_in_headless_chrome(tmp_path, spec, mock_js, test_js)
    assert 'id="TEST_RESULT"' in dom
    res = json.loads(dom.split('id="TEST_RESULT">')[1].split("</pre>")[0])
    assert "Site Nord" not in res["shortcutText"]
    assert "Site Sud" not in res["shortcutText"]
    assert res["summaryTitle"].endswith("validé(s)")
    assert res["cardSiteBadges"] == 0


def test_arbitrage_we_pastille_deduplique_candidats_par_agent_chrome_headless(tmp_path):
    """Vérifie que les pastilles WE/JF comptent les agents distincts (1 cand.) même avec plusieurs lignes ST/DT/JFT."""
    from config import PLANNING_ANNEE

    spec = generer_widget_arbitrage_conges(
        agents_choices=["Alice MARTIN", "Bob DUPONT"],
        sites_service=[],
        annee=PLANNING_ANNEE,
    )

    def _ts(year, month, day):
        return int(datetime.datetime(year, month, day, tzinfo=datetime.timezone.utc).timestamp())

    ts_01 = _ts(PLANNING_ANNEE, 1, 1)  # Jour férié (JFT)
    ts_02 = _ts(PLANNING_ANNEE, 1, 2)  # Samedi (ST)
    ts_03 = _ts(PLANNING_ANNEE, 1, 3)  # Dimanche (DT)
    ts_09 = _ts(PLANNING_ANNEE, 1, 9)  # Samedi (ST)
    ts_10 = _ts(PLANNING_ANNEE, 1, 10)  # Dimanche (DT)

    ea_empty = json.dumps({"AM": ["", ""], "BD": ["", ""]})
    tables = {
        "Acces_Gestionnaires": {"id": [1], "Nom": ["Gestionnaire"]},
        "Agents": {
            "id": [1, 2],
            "Nom": ["Alice MARTIN", "Bob DUPONT"],
            "Code": ["AM", "BD"],
            "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr"],
            "Brigade": ["", ""],
            "Actif": [True, True],
            "Est_Gestionnaire": [False, False],
            "Est_Encadrant": [True, False],
            "Ordre_Affichage": [1, 2],
            "Quotite_Travail": ["100 %", "100 %"],
            "Statut_Validation_Rythme": ["Validé", "Validé"],
        },
        "Demandes_Periodes": {
            "id": [201, 202, 203, 204, 205],
            "Agent": ["Alice MARTIN", "Alice MARTIN", "Alice MARTIN", "Bob DUPONT", "Bob DUPONT"],
            "Code_Agent": ["AM", "AM", "AM", "BD", "BD"],
            "Date_Debut": [ts_01, ts_02, ts_03, ts_09, ts_10],
            "Date_Fin": [ts_01, ts_02, ts_03, ts_09, ts_10],
            "Creneau": ["Journée entière"] * 5,
            "Motif_Conge": [""] * 5,
            "Activite_Libre": ["JFT", "ST", "DT", "ST", "DT"],
            "Motif": ["JFT", "ST", "DT", "ST", "DT"],
            "Type_Demande": ["WE / Férié"] * 5,
            "Statut_Validation": ["En attente"] * 5,
            "Annulation_Demandee": [False] * 5,
            "Inclure_WE_Feries": [True] * 5,
            "Commentaire": [""] * 5,
            "Motif_Refus": [""] * 5,
            "Date_de_saisie": [ts_01 - 86400] * 5,
        },
        "Planning": {
            "id": [1, 2, 3, 4, 5],
            "Date": [ts_01, ts_02, ts_03, ts_09, ts_10],
            "Est_Ferie": [True, False, False, False, False],
            "Etat_Agents": [ea_empty] * 5,
        },
        "Parametres": {
            "id": [1, 2, 3, 4],
            "Cle": ["validation_conges_active", "seuil_encadrants_min", "seuil_agents_hors_encadrants_min", "seuil_permanence_we"],
            "Valeur": [0, 1, 1, 2],
        },
        "Referentiel_Codes": {"id": [1], "Code": ["ST"], "Compte_Absent": [False]},
        "Vacances_Scolaires": {"id": []},
        "Evenements_Collectifs": {"id": []},
        "Types_Evenements": {"id": []},
        "Synthese": {
            "id": [1, 2],
            "Agent": ["Alice MARTIN", "Bob DUPONT"],
            "Code_Agent": ["AM", "BD"],
            "ST": [0, 0],
            "DT": [0, 0],
            "JFT": [0, 0],
            "ASEN": [0, 0],
            "ASIE": [0, 0],
        },
    }

    mock_js = f"""
    const __TABLES__ = {json.dumps(tables, ensure_ascii=False)};
    window.grist = {{
      ready: () => {{}},
      onRecords: () => {{}},
      docApi: {{
        fetchTable: async (name) => JSON.parse(JSON.stringify(__TABLES__[name] || {{ id: [] }})),
        applyUserActions: async () => ({{ retValues: [] }}),
      }},
    }};
    """

    test_js = """
    (async () => {
      await new Promise(r => setTimeout(r, 350));
      const btn = document.getElementById("btnViewWeFeries");
      if (btn && !btn.classList.contains("active")) {
        btn.click();
        await new Promise(r => setTimeout(r, 120));
      }
      const pills = Array.from(document.querySelectorAll("#shortcutsList button.shortcut-pill")).map(b => ({
        text: b.textContent,
        title: b.getAttribute("title") || "",
      }));
      const pre = document.createElement("pre");
      pre.id = "TEST_RESULT";
      pre.textContent = JSON.stringify({ pills });
      document.body.appendChild(pre);
    })();
    """

    dom = _run_widget_in_headless_chrome(tmp_path, spec, mock_js, test_js)
    assert 'id="TEST_RESULT"' in dom
    report = json.loads(dom.split('id="TEST_RESULT">')[1].split("</pre>")[0])

    p_jan1 = next((p for p in report["pills"] if "01/01 – 03/01" in p["text"]), None)
    p_jan9 = next((p for p in report["pills"] if "09/01 – 10/01" in p["text"]), None)
    assert p_jan1 is not None, f"Pastille 01/01 – 03/01 introuvable: {report['pills']}"
    assert p_jan9 is not None, f"Pastille 09/01 – 10/01 introuvable: {report['pills']}"

    assert "1 cand." in p_jan1["text"]
    assert "3 cand." not in p_jan1["text"]
    assert "1 candidat(s) en attente (3 demande(s))" in p_jan1["title"]
    assert "1 agent(s) positionné(s) (3 ligne(s))" in p_jan1["title"]

    assert "1 cand." in p_jan9["text"]
    assert "2 cand." not in p_jan9["text"]
    assert "1 candidat(s) en attente (2 demande(s))" in p_jan9["title"]
    assert "1 agent(s) positionné(s) (2 ligne(s))" in p_jan9["title"]
