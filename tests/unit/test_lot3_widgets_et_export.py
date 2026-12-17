# -*- coding: utf-8 -*-
"""
Tests de fumée et d'intégration hors ligne du Lot 3 :
- branchement effectif des 13 modules widgets/ sur deployer_planning.py ;
- préservation des fonctionnalités clés (filtres en-tête, ancrage, Compte_Absent, multi-sites 0/1/N) ;
- neutralité et portabilité Windows de export_planning_partage.py et export_planning_portable.py.
"""

import datetime
import json
import os
import sys
from unittest.mock import MagicMock

import openpyxl
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import config
import configurer_droits_planning as cdp
import configurer_vues_agents as cva
import configurer_vues_gestionnaires as cvg
import deployer_planning as dp
import export_planning_partage as epp
import export_planning_portable as portable
from tests.unit.test_deploiement_et_formules import _MockGristServer
from widgets.arbitrage_conges_html import generer_widget_arbitrage_conges
from widgets.formule_aide_legende import FORMULE_AIDE_LEGENDE_HTML
from widgets.formule_infobulles import FORMULE_PLANNING_COLLECTIF, FORMULE_SITUATION_JOUR_HTML
from widgets.formule_semainier import FORMULE_SEMAINIER_HTML
from widgets.formule_synthese_html import FORMULE_ACCUEIL_GESTIONNAIRES_HTML, FORMULE_SYNTHESE_HTML
from widgets.gestion_agents_html import generer_widget_gestion_agents
from widgets.planning_interactif_html import generer_widget_planning_interactif


def test_branchement_effectif_vrais_widgets_sur_deployer_planning(monkeypatch, tmp_path):
    """Vérifie que deployer_planning.py charge tous les vrais modules widgets/ (zéro repli minimal)."""
    server = _MockGristServer("DOC_LOT3")
    monkeypatch.setattr("requests.get", server.get)
    monkeypatch.setattr("requests.post", server.post)
    monkeypatch.setattr("requests.patch", server.patch)
    monkeypatch.setattr(dp, "get_grist_credentials", lambda: ("https://grist.exemple.fr/api", "fake-key"))
    monkeypatch.setattr(cdp, "DOSSIER_SAUVEGARDES", str(tmp_path / "sauvegardes_acl"))

    dp.deployer_planning(doc_id="DOC_LOT3", annee=2027, skip_acl=False)

    # Vérifier que les formules déployées sur Planning_HTML, Agents et Acces_Gestionnaires sont les vraies formules
    assert server.tables["Planning_HTML"]["col_fields"]["Html"]["formula"] == FORMULE_PLANNING_COLLECTIF
    assert server.tables["Vues_Agents_HTML"]["col_fields"]["Situation_du_jour_HTML_unifie_"]["formula"] == FORMULE_SITUATION_JOUR_HTML
    assert server.tables["Vues_Agents_HTML"]["col_fields"]["Aide_et_legende_HTML_"]["formula"] == FORMULE_AIDE_LEGENDE_HTML
    assert server.tables["Agents"]["col_fields"]["Semainier_HTML"]["formula"] == FORMULE_SEMAINIER_HTML
    assert server.tables["Acces_Gestionnaires"]["col_fields"]["Synthese_Html"]["formula"] == FORMULE_SYNTHESE_HTML
    assert server.tables["Acces_Gestionnaires"]["col_fields"]["Accueil_Gestionnaires_HTML"]["formula"] == FORMULE_ACCUEIL_GESTIONNAIRES_HTML

    # Vérifier que les sections custom-widget-builder embarquent les vrais couples _html/_js
    custom_secs = [
        s for s in server.meta["_grist_Views_section"]
        if s["fields"].get("parentKey") == "custom" and "custom-widget-builder" in str(s["fields"].get("options", ""))
    ]
    assert len(custom_secs) == 10
    for sec in custom_secs:
        opts = json.loads(json.loads(sec["fields"]["options"])["customView"])
        assert "_html" in opts["widgetOptions"]
        assert "_js" in opts["widgetOptions"]
        assert len(opts["widgetOptions"]["_js"]) > 500


def test_planning_interactif_preserve_filtres_ancrage_et_multisites():
    """Vérifie les filtres d'en-tête, l'ancrage de défilement et le comportement 0/1/N sites."""
    w_deux = generer_widget_planning_interactif(sites_noms=["Site Nord", "Site Sud"], annee=2028)
    html_deux, js_deux = w_deux["_html"], w_deux["_js"]
    assert 'data-filter="Site Nord"' in html_deux
    assert 'data-filter="Site Sud"' in html_deux
    assert 'value="month-2028-01"' in html_deux
    assert "btnResetFilters" in html_deux
    assert ".pi-filter-row" in html_deux
    assert "captureScrollAnchor" in js_deux
    assert "restoreScrollAnchor" in js_deux

    # 0 ou 1 site : le bloc de boutons de filtrage par site est masqué
    w_zero = generer_widget_planning_interactif(sites_noms=[])
    assert 'style="display:none;"' in w_zero["_html"]
    w_un = generer_widget_planning_interactif(sites_noms=["Site Unique"])
    assert 'style="display:none;"' in w_un["_html"]


def test_gestion_agents_et_arbitrage_multisites_et_placeholder():
    w_ga = generer_widget_gestion_agents(sites_noms=["Antenne A", "Antenne B"], email_placeholder="agent@exemple.org")
    assert 'placeholder="agent@exemple.org"' in w_ga["_html"]
    assert 'data-imp="Antenne A"' in w_ga["_html"]
    assert 'data-imp="Antenne B"' in w_ga["_html"]
    assert 'id="gaEstEncadrant"' in w_ga["_html"]
    assert "ga-b-enc" in w_ga["_js"]

    w_ga_mono = generer_widget_gestion_agents(sites_noms=[])
    assert 'style="display:none;"' in w_ga_mono["_html"]

    w_arb = generer_widget_arbitrage_conges(sites_service=["Site Est", "Site Ouest"])
    assert 'data-brigade="Site Est"' in w_arb["_html"]
    assert 'data-brigade="Site Ouest"' in w_arb["_html"]
    assert "seuil_encadrants_min" in w_arb["_js"]
    assert "seuil_agents_hors_encadrants_min" in w_arb["_js"]


def test_aide_legende_contient_pied_de_page_licence():
    assert '<footer class="project-note">' in FORMULE_AIDE_LEGENDE_HTML
    assert "Licence GNU GPL v3" in FORMULE_AIDE_LEGENDE_HTML


def test_presence_exceptionnelle_contextuelle_et_aide_piste2():
    """Vérifie Piste 2 sur le tiroir du planning, le formulaire autonome (agent/tiers) et l'aide en 6 cartes."""
    from widgets.formulaire_html import CASE_VIDE_CODE, generer_widget_formulaire_demande

    assert CASE_VIDE_CODE == "Case vide"

    # 1. Tiroir du Planning partagé : plus d'onglet permanent Effacer une saisie, section contextuelle dédiée
    w_pi = generer_widget_planning_interactif(sites_noms=["Site Nord", "Site Sud"], annee=2027)
    assert 'id="tabEffacer"' not in w_pi["_html"]
    assert 'id="panelEffacer"' not in w_pi["_html"]
    assert 'id="presenceExceptionnelleSection"' in w_pi["_html"]
    assert 'id="btnOpenPresenceExcep"' in w_pi["_html"]
    assert "Effacer une saisie" not in w_pi["_html"]
    assert "Effacer une saisie" not in w_pi["_js"]

    # 2. Formulaire autonome (agent et tiers) : valeur technique Case vide préservée, libellé Présence exceptionnelle
    for mode in ("agent", "tiers"):
        spec = generer_widget_formulaire_demande(mode=mode, agents_choices=["Alice MARTIN", "Bob DUPONT"])
        assert 'id="tabEffacer"' in spec["_html"]
        assert ">Présence exceptionnelle</button>" in spec["_html"]
        assert "Présence exceptionnelle (revenir à présent)" in spec["_html"]
        assert "Pour retirer une saisie simple, cliquez dessus dans le Planning partagé puis sur Supprimer." in spec["_html"]
        assert "Effacer une saisie" not in spec["_html"]
        assert "Effacer une saisie" not in spec["_js"]

    # 3. Aide et légende : 6 cartes, point 3 fusionné, carte 6 conservée, attribution GPL v3 intacte
    assert FORMULE_AIDE_LEGENDE_HTML.count('<div class="guide-card">') == 6
    assert "3. Modifier, supprimer ou déclarer présent" in FORMULE_AIDE_LEGENDE_HTML
    assert "Déclarer présent ce créneau" in FORMULE_AIDE_LEGENDE_HTML
    assert "6. Rejoindre une opération collective" in FORMULE_AIDE_LEGENDE_HTML
    assert "Effacer une saisie" not in FORMULE_AIDE_LEGENDE_HTML
    assert FORMULE_AIDE_LEGENDE_HTML.count('<footer class="project-note">') == 1


def test_export_portable_neutre_sans_credentials_locaux(tmp_path, monkeypatch):
    """Vérifie le parcours d'export portable complet sur poste vierge avec table Planning et Compte_Absent."""
    monkeypatch.delenv("GRIST_API_URL", raising=False)
    monkeypatch.delenv("GRIST_API_KEY", raising=False)
    monkeypatch.setattr(epp, "get_grist_credentials", lambda: (_ for _ in ()).throw(AssertionError("Interdit en mode portable")))
    monkeypatch.setattr(portable, "get_app_dir", lambda: str(tmp_path))
    monkeypatch.setattr(portable, "load_stored_credentials", lambda: ("https://grist.exemple.fr/api", "fake-key"))
    monkeypatch.setattr(portable, "open_file_externally", lambda p: None)

    ts_jour = int(datetime.datetime(2027, 2, 15, tzinfo=datetime.timezone.utc).timestamp())

    def fake_get(url, headers=None, timeout=None, **kwargs):
        assert timeout == epp.REQUEST_TIMEOUT == 20
        resp = MagicMock()
        resp.status_code = 200
        if "/tables/Agents/records" in url:
            resp.json.return_value = {"records": [
                {"id": 1, "fields": {"Code": "AM", "Nom": "Alice MARTIN", "Actif": True, "Ordre_Affichage": 1}},
            ]}
        elif "/tables/Planning/records" in url:
            resp.json.return_value = {"records": [
                {"id": 10, "fields": {"Date": ts_jour, "Est_Ferie": False, "Operations": "", "Etat_Agents": json.dumps({"AM": ["FORM", ""]})}},
            ]}
        elif "/tables/Referentiel_Codes/records" in url:
            resp.json.return_value = {"records": [{"id": 1, "fields": {"Code": "FORM", "Compte_Absent": True}}]}
        else:
            resp.json.return_value = {"records": []}
        return resp

    monkeypatch.setattr("requests.get", fake_get)

    df, agents = epp.load_data_from_grist(api_url="https://grist.exemple.fr/api", api_key="fake-key")
    rules = epp.load_absence_rules_from_grist(api_url="https://grist.exemple.fr/api", api_key="fake-key")
    out_path = str(tmp_path / config.EXPORT_FILENAME)
    epp.create_planning_partage_final(df, agents, out_path, absence_rules=rules)

    assert os.path.isfile(out_path)
    wb = openpyxl.load_workbook(out_path)
    assert "Planning_partage" in wb.sheetnames
    assert config.SERVICE_NOM.upper() in str(wb["Planning_partage"]["A1"].value)
    assert portable.DEFAULT_FILENAME == config.EXPORT_FILENAME
    assert portable.APPDATA_DIR_NAME == config.APPDATA_DIR_NAME
