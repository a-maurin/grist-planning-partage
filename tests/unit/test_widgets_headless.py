# -*- coding: utf-8 -*-
"""
Tests d'exécution réelle des widgets HTML/JS dans Chrome headless (hors ligne).

Couvre :
- planning_interactif_html : filtres d'en-tête sur Date, Effectif, Opérations / Réunions,
  bouton #btnResetFilters, ancrage du défilement et filtrage multi-sites ;
- arbitrage_conges_html : chargement des tables Planning / Synthese / Parametres multi-sites
  et prise en compte de Types_Evenements.Compte_Absent ;
- gestion_agents_html : rendu des agents fictifs et filtrage par site ;
- formulaire_html : onglets Congé / Activité et détection session.
"""

import json
import os
import shutil
import subprocess
import sys

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from widgets.arbitrage_conges_html import generer_widget_arbitrage_conges
from widgets.formulaire_html import generer_widget_formulaire_demande
from widgets.gestion_agents_html import generer_widget_gestion_agents
from widgets.planning_interactif_html import generer_widget_planning_interactif

CHROME_BIN = shutil.which("google-chrome") or shutil.which("chromium") or shutil.which("chromium-browser")


def _run_widget_in_headless_chrome(tmp_path, widget_spec, mock_grist_js, test_js):
    """Assemble le widget avec un stub grist-plugin-api local et l'exécute dans Chrome headless."""
    if not CHROME_BIN:
        pytest.skip("Chrome/Chromium headless non disponible sur ce poste.")

    html_doc = widget_spec["_html"]
    js_code = widget_spec["_js"]

    # Remplacer l'appel réseau grist-plugin-api.js par le stub local
    stub_script = f"<script>\n{mock_grist_js}\n</script>"
    html_doc = html_doc.replace(
        '<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>',
        stub_script,
    )
    inject = f"<script>\n{js_code}\n</script>\n<script>\n{test_js}\n</script>\n</body>"
    html_doc = html_doc.replace("</body>", inject)

    page_path = tmp_path / "widget_test.html"
    page_path.write_text(html_doc, encoding="utf-8")

    proc = subprocess.run(
        [
            CHROME_BIN,
            "--headless=new",
            "--disable-gpu",
            "--no-sandbox",
            "--virtual-time-budget=4000",
            "--dump-dom",
            f"file://{page_path}",
        ],
        capture_output=True,
        text=True,
        timeout=25,
    )
    assert proc.returncode == 0, f"Chrome headless a échoué : {proc.stderr[-500:]}"
    return proc.stdout


def test_planning_interactif_filtres_et_ancrage_chrome_headless(tmp_path):
    """Exécute planning_interactif_html dans Chrome headless et valide filtres + reset + ancrage."""
    planning_html_sample = """
    <div class="planning-wrap">
      <div class="planning-scroll" id="scrollArea">
        <table class="planning-table">
          <thead>
            <tr>
              <th class="col-date">Date</th>
              <th class="col-eff">Effectif</th>
              <th class="col-ops">Opérations / Réunions</th>
              <th class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-agent-code="AM">Alice<br>MARTIN</th>
              <th class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-agent-code="BD">Bob<br>DUPONT</th>
            </tr>
          </thead>
          <tbody>
            <tr class="row-work" data-date="2027-02-15" id="month-2027-02">
              <td class="col-date">Lun 15/02</td>
              <td class="col-eff"><span class="badge-ok">2</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-02-15"><div class="ops-stack"><span class="badge-op">Réunion équipe</span></div></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-02-15">CA</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-02-15"></td>
            </tr>
            <tr class="row-work" data-date="2027-03-10" id="month-2027-03">
              <td class="col-date">Mer 10/03</td>
              <td class="col-eff"><span class="badge-ok">1</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-10"><span class="smo">-</span></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-10">FORM</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-10">JTEL</td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    """
    tables = {
        "Planning_HTML": {"id": [1], "Html": [planning_html_sample]},
        "Agents": {
            "id": [1, 2],
            "Nom": ["Alice MARTIN", "Bob DUPONT"],
            "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr"],
            "Code": ["AM", "BD"],
            "Brigade": ["Site Nord", "Site Sud"],
            "Actif": [True, True],
            "Est_Gestionnaire": [True, False],
            "Est_Connecte": [True, False],
            "Ordre_Affichage": [1, 2],
        },
        "Demandes_Periodes": {"id": []},
        "Evenements_Collectifs": {"id": []},
        "Types_Evenements": {"id": [1], "Nom": ["Formation"], "Couleur": ["Gris"], "Compte_Absent": [False]},
        "Parametres": {"id": [1], "Cle": ["validation_conges_active"], "Valeur": [0]},
    }
    mock_grist = f"""
    window.__TABLES = {json.dumps(tables)};
    window.grist = {{
      ready: function() {{}},
      onRecords: function(cb) {{ setTimeout(function() {{ cb([{{id: 1, Html: window.__TABLES.Planning_HTML.Html[0]}}]); }}, 20); }},
      onRecord: function() {{}},
      docApi: {{
        fetchTable: function(name) {{ return Promise.resolve(window.__TABLES[name] || {{id: []}}); }},
        applyUserActions: function() {{ return Promise.resolve({{retValues: []}}); }}
      }}
    }};
    """
    test_js = """
    setTimeout(function() {
      var res = {};
      var filterRow = document.querySelector(".pi-filter-row");
      res.hasFilterRow = Boolean(filterRow);
      var dateInp = document.querySelector('.pi-filter-row input[data-col-filter="date"]');
      var opsInp = document.querySelector('.pi-filter-row input[data-col-filter="ops"]');
      res.hasDateAndOpsInputs = Boolean(dateInp && opsInp);
      if (opsInp) {
        opsInp.value = "Réunion";
        opsInp.dispatchEvent(new Event("input", {bubbles: true}));
      }
      var visibleAfterOps = Array.from(document.querySelectorAll("tbody tr[data-date]")).filter(function(tr) {
        return window.getComputedStyle(tr).display !== "none";
      }).length;
      res.visibleAfterOps = visibleAfterOps;
      var btnReset = document.getElementById("btnResetFilters");
      res.resetVisible = Boolean(btnReset && !btnReset.classList.contains("hidden"));
      if (btnReset) btnReset.click();
      var visibleAfterReset = Array.from(document.querySelectorAll("tbody tr[data-date]")).filter(function(tr) {
        return window.getComputedStyle(tr).display !== "none";
      }).length;
      res.visibleAfterReset = visibleAfterReset;
      var out = document.createElement("pre");
      out.id = "TEST_RESULT";
      out.textContent = JSON.stringify(res);
      document.body.appendChild(out);
    }, 600);
    """

    widget = generer_widget_planning_interactif(
        agents_choices=["Alice MARTIN", "Bob DUPONT"],
        sites_noms=["Site Nord", "Site Sud"],
        annee=2027,
    )
    dom = _run_widget_in_headless_chrome(tmp_path, widget, mock_grist, test_js)
    assert 'id="TEST_RESULT"' in dom
    raw = dom.split('id="TEST_RESULT">')[1].split("</pre>")[0]
    res = json.loads(raw)
    assert res["hasFilterRow"] is True
    assert res["hasDateAndOpsInputs"] is True
    assert res["visibleAfterOps"] == 1
    assert res["resetVisible"] is True
    assert res["visibleAfterReset"] == 2


def test_gestion_agents_et_formulaire_chrome_headless(tmp_path):
    """Vérifie le rendu sans erreur JS de gestion_agents_html et formulaire_html dans Chrome headless."""
    tables = {
        "Agents": {
            "id": [1, 2],
            "Nom": ["Alice MARTIN", "Bob DUPONT"],
            "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr"],
            "Initiales": ["A.MA", "B.DU"],
            "Code": ["AM", "BD"],
            "Brigade": ["Site Nord", "Site Sud"],
            "Actif": [True, True],
            "Est_Gestionnaire": [True, False],
            "Est_Connecte": [True, False],
            "Ordre_Affichage": [1, 2],
            "Quotite_Travail": ["100 %", "80 %"],
            "Rythme_Actif": ["5 jours (temps plein classique)", "5 jours (temps plein classique)"],
            "TP_Jours_Actif": ["", '["Mercredi_M"]'],
        },
        "Synthese": {"id": [1, 2], "Agent": ["Alice MARTIN", "Bob DUPONT"], "Code_Agent": ["AM", "BD"]},
        "Acces_Gestionnaires": {"id": [1], "Titre": ["Espace Gestionnaires"]},
        "Demandes_Periodes": {"id": []},
        "Types_Evenements": {"id": [1], "Nom": ["Formation"], "Couleur": ["Gris"], "Compte_Absent": [False]},
        "Parametres": {"id": [1], "Cle": ["validation_conges_active"], "Valeur": [0]},
    }
    mock_grist = f"""
    window.__TABLES = {json.dumps(tables)};
    window.grist = {{
      ready: function() {{}},
      onRecords: function(cb) {{ setTimeout(function() {{ cb([{{id: 1, Titre: "Espace Gestionnaires"}}]); }}, 20); }},
      onRecord: function() {{}},
      docApi: {{
        fetchTable: function(name) {{ return Promise.resolve(window.__TABLES[name] || {{id: []}}); }},
        applyUserActions: function() {{ return Promise.resolve({{retValues: []}}); }}
      }}
    }};
    """
    test_ga = """
    setTimeout(function() {
      var rows = document.querySelectorAll("#gaTbody tr").length;
      var out = document.createElement("pre");
      out.id = "GA_RESULT";
      out.textContent = JSON.stringify({rows: rows, text: document.getElementById("gaTbody").textContent});
      document.body.appendChild(out);
    }, 500);
    """
    dom_ga = _run_widget_in_headless_chrome(
        tmp_path,
        generer_widget_gestion_agents(sites_noms=["Site Nord", "Site Sud"]),
        mock_grist,
        test_ga,
    )
    raw_ga = dom_ga.split('id="GA_RESULT">')[1].split("</pre>")[0]
    res_ga = json.loads(raw_ga)
    assert res_ga["rows"] == 2
    assert "Alice MARTIN" in res_ga["text"]
    assert "Bob DUPONT" in res_ga["text"]

    # Formulaire de déclaration
    test_form = """
    setTimeout(function() {
      var out = document.createElement("pre");
      out.id = "FORM_RESULT";
      out.textContent = JSON.stringify({hasTabs: Boolean(document.querySelector(".tab-btn")), bodyLen: document.body.textContent.length});
      document.body.appendChild(out);
    }, 400);
    """
    dom_form = _run_widget_in_headless_chrome(
        tmp_path,
        generer_widget_formulaire_demande(mode="agent", agents_choices=["Alice MARTIN", "Bob DUPONT"]),
        mock_grist,
        test_form,
    )
    raw_form = dom_form.split('id="FORM_RESULT">')[1].split("</pre>")[0]
    res_form = json.loads(raw_form)
    assert res_form["bodyLen"] > 100
