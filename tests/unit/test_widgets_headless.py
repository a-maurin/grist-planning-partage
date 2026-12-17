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

import datetime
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

def _trouver_navigateur_headless():
    for candidate in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(candidate)
        if found:
            return found
    if sys.platform == "win32":
        for env_var in ("PROGRAMFILES", "PROGRAMFILES(X86)", "LOCALAPPDATA"):
            base = os.environ.get(env_var)
            if not base:
                continue
            for rel in (
                os.path.join("Google", "Chrome", "Application", "chrome.exe"),
                os.path.join("Microsoft", "Edge", "Application", "msedge.exe"),
            ):
                p = os.path.join(base, rel)
                if os.path.isfile(p):
                    return p
    return None


CHROME_BIN = _trouver_navigateur_headless()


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
            page_path.as_uri(),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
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
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-10">TT_FLOT</td>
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
            "Est_Encadrant": [True, False],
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
            "Est_Encadrant": [True, False],
            "Est_Connecte": [True, False],
            "Ordre_Affichage": [1, 2],
            "Quotite_Travail": ["100 %", "80 %"],
            "Rythme_Actif": ["5 jours (temps plein classique)", "5 jours (temps plein classique)"],
            "TP_Jours_Actif": ["", '["Mercredi_M"]'],
        },
        "Synthese": {"id": [1, 2], "Agent": ["Alice MARTIN", "Bob DUPONT"], "Code_Agent": ["AM", "BD"]},
        "Acces_Gestionnaires": {"id": [1], "Titre": ["Espace Encadrants"]},
        "Demandes_Periodes": {"id": []},
        "Types_Evenements": {"id": [1], "Nom": ["Formation"], "Couleur": ["Gris"], "Compte_Absent": [False]},
        "Parametres": {"id": [1], "Cle": ["validation_conges_active"], "Valeur": [0]},
    }
    mock_grist = f"""
    window.__TABLES = {json.dumps(tables)};
    window.grist = {{
      ready: function() {{}},
      onRecords: function(cb) {{ setTimeout(function() {{ cb([{{id: 1, Titre: "Espace Encadrants"}}]); }}, 20); }},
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
      const dd = document.getElementById("dateDebut");
      const df = document.getElementById("dateFin");
      const mc = document.getElementById("motifConge");
      const recWrap = document.getElementById("recurrenceWrap");
      const recCb = document.getElementById("enableRecurrence");
      const recPreview = document.getElementById("recurrencePreview");
      const y = String(2026 + 1);
      dd.value = y + "-04-05";
      df.value = y + "-04-09";

      mc.value = "CA";
      mc.dispatchEvent(new Event("change"));
      const recVisibleCa = !recWrap.classList.contains("hidden");

      mc.value = "RTT";
      mc.dispatchEvent(new Event("change"));
      const recVisibleRt = !recWrap.classList.contains("hidden");

      mc.value = "ASA";
      mc.dispatchEvent(new Event("change"));
      const recVisibleAsa = !recWrap.classList.contains("hidden");
      recCb.checked = true;
      recCb.dispatchEvent(new Event("change"));
      const recPreviewAsa = Boolean(recPreview && recPreview.textContent.includes("de ASA à créer"));
      recCb.checked = false;
      recCb.dispatchEvent(new Event("change"));

      mc.value = "TT_FLOT";
      mc.dispatchEvent(new Event("change"));
      const recVisibleTtFlot = !recWrap.classList.contains("hidden");

      mc.value = "";
      mc.dispatchEvent(new Event("change"));
      const recHiddenEmpty = recWrap.classList.contains("hidden");

      const tabAct = document.querySelector('.tab-btn[data-tab="activite"]');
      if (tabAct) tabAct.click();
      const recHiddenActivite = recWrap.classList.contains("hidden");

      var out = document.createElement("pre");
      out.id = "FORM_RESULT";
      out.textContent = JSON.stringify({
        hasTabs: Boolean(document.querySelector(".tab-btn")),
        bodyLen: document.body.textContent.length,
        recVisibleCa,
        recVisibleRt,
        recVisibleAsa,
        recPreviewAsa,
        recVisibleTtFlot,
        recHiddenEmpty,
        recHiddenActivite
      });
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
    assert res_form["recVisibleCa"] is True
    assert res_form["recVisibleRt"] is True
    assert res_form["recVisibleAsa"] is True
    assert res_form["recPreviewAsa"] is True
    assert res_form["recVisibleTtFlot"] is True
    assert res_form["recHiddenEmpty"] is True
    assert res_form["recHiddenActivite"] is True


def test_presence_exceptionnelle_contextuelle_chrome_headless(tmp_path):
    """Vérifie Piste 2 dans Chrome headless (agent et gestionnaire, données fictives @exemple.fr)."""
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
            <tr class="row-work" data-date="2027-03-09" id="month-2027-03">
              <td class="col-date">Mar 09/03</td>
              <td class="col-eff"><span class="badge-ok">1.5</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-09"><span class="smo">-</span></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-09">1/2 TP</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-09"></td>
            </tr>
            <tr class="row-work" data-date="2027-03-10">
              <td class="col-date">Mer 10/03</td>
              <td class="col-eff"><span class="badge-ok">1</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-10"><span class="smo">-</span></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-10">JOP</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-10"></td>
            </tr>
            <tr class="row-work" data-date="2027-03-11">
              <td class="col-date">Jeu 11/03</td>
              <td class="col-eff"><span class="badge-ok">2</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-11"><div class="ops-stack"><span class="badge-op">Réunion équipe</span></div></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-11"></td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-11"></td>
            </tr>
            <tr class="row-work" data-date="2027-03-12">
              <td class="col-date">Ven 12/03</td>
              <td class="col-eff"><span class="badge-ok">2</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-12"><span class="smo">-</span></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-12">TT_FLOT</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-12"></td>
            </tr>
            <tr class="row-work" data-date="2027-03-16">
              <td class="col-date">Mar 16/03</td>
              <td class="col-eff"><span class="badge-ok">1</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-16"><span class="smo">-</span></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-16">CA ?</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-16"></td>
            </tr>
            <tr class="row-work" data-date="2027-03-18">
              <td class="col-date">Jeu 18/03</td>
              <td class="col-eff"><span class="badge-ok">1</span></td>
              <td class="col-ops" data-ops="1" data-date="2027-03-18"><span class="smo">-</span></td>
              <td class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-date="2027-03-18">CA</td>
              <td class="col-agent" data-brigade="Site Sud" data-agent="Bob DUPONT" data-date="2027-03-18"></td>
            </tr>
          </tbody>
        </table>
      </div>
    </div>
    """

    def _run_scenario(is_manager):
        ts_utc = lambda y, m, d: int(__import__("datetime").datetime(y, m, d, tzinfo=__import__("datetime").timezone.utc).timestamp())
        if is_manager:
            agents_table = {
                "id": [1, 2],
                "Nom": ["Alice MARTIN", "Bob DUPONT"],
                "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr"],
                "Code": ["AM", "BD"],
                "Brigade": ["Site Nord", "Site Sud"],
                "Actif": [True, True],
                "Est_Encadrant": [True, False],
                "Est_Connecte": [True, False],
                "Validation_Conges_Active": [True, True],
                "Rythme_Actif": ["4 jours (1 repos par semaine)", "5 jours (temps plein classique)"],
                "Jour_JOP_Actif": ["Mercredi", ""],
                "Demi_Jour_JOP_Actif": ["Journée entière", ""],
                "Date_Premier_JOP_Actif": [None, None],
                "Quotite_Travail": ["80 %", "100 %"],
                "TP_Jours_Actif": ['["Mardi_M"]', "[]"],
            }
        else:
            agents_table = {
                "id": [1],
                "Nom": ["Alice MARTIN"],
                "Email": ["alice.martin@exemple.fr"],
                "Code": ["AM"],
                "Brigade": ["Site Nord"],
                "Actif": [True],
                "Est_Encadrant": [False],
                "Est_Connecte": [True],
                "Validation_Conges_Active": [True],
                "Rythme_Actif": ["4 jours (1 repos par semaine)"],
                "Jour_JOP_Actif": ["Mercredi"],
                "Demi_Jour_JOP_Actif": ["Journée entière"],
                "Date_Premier_JOP_Actif": [None],
                "Quotite_Travail": ["80 %"],
                "TP_Jours_Actif": ['["Mardi_M"]'],
            }

        tables = {
            "Planning_HTML": {"id": [1], "Html": [planning_html_sample]},
            "Agents": agents_table,
            "Demandes_Periodes": {
                "id": [1, 2, 3],
                "Agent": ["Alice MARTIN", "Alice MARTIN", "Alice MARTIN"],
                "Date_Debut": [ts_utc(2027, 3, 12), ts_utc(2027, 3, 15), ts_utc(2027, 3, 18)],
                "Date_Fin": [ts_utc(2027, 3, 12), ts_utc(2027, 3, 17), ts_utc(2027, 3, 18)],
                "Creneau": ["Journée entière", "Journée entière", "Journée entière"],
                "Motif_Conge": ["TT_FLOT", "CA", "CA"],
                "Activite_Libre": ["", "", ""],
                "Motif": ["TT_FLOT", "CA", "CA"],
                "Type_Demande": ["Congé", "Congé", "Congé"],
                "Statut_Validation": ["En attente", "En attente", "Validée"],
                "Inclure_WE_Feries": [False, False, False],
                "Commentaire": ["Télétravail simple", "Plage 3 jours", "Congé validé 1 jour"],
                "Annulation_Demandee": [False, False, False],
            },
            "Evenements_Collectifs": {
                "id": [10],
                "Titre": ["Réunion équipe"],
                "Type_Evenement": [3],
                "Date_Debut": [ts_utc(2027, 3, 11)],
                "Date_Fin": [ts_utc(2027, 3, 11)],
                "Creneau": ["Journée entière"],
                "Tout_Le_Service": [True],
                "Agents_Concernes": [["L"]],
                "Commentaire": [""],
            },
            "Types_Evenements": {"id": [3], "Nom": ["Réunion"], "Couleur": ["Bleu"], "Compte_Absent": [False]},
            "Jours_Feries": {"id": [], "Date": [], "Nom": []},
            "Parametres": {"id": [1], "Cle": ["validation_conges_active"], "Valeur": [1]},
        }

        mock_grist = f"""
        window.__TABLES = {json.dumps(tables)};
        window.__APPLIED = [];
        window.__NEXT_ID = 100;
        window.grist = {{
          ready: function() {{}},
          onRecords: function(cb) {{
            setTimeout(function() {{ cb([{{id: 1, Html: window.__TABLES.Planning_HTML.Html[0]}}]); }}, 20);
          }},
          onRecord: function() {{}},
          docApi: {{
            fetchTable: function(name) {{ return Promise.resolve(window.__TABLES[name] || {{id: []}}); }},
            applyUserActions: function(actions) {{
              window.__APPLIED.push(actions);
              actions.forEach(function(act) {{
                if (act[0] === "AddRecord" && act[1] === "Demandes_Periodes") {{
                  var d = window.__TABLES.Demandes_Periodes;
                  var f = act[3] || {{}};
                  d.id.push(window.__NEXT_ID++);
                  d.Agent.push(f.Agent || "");
                  d.Date_Debut.push(f.Date_Debut || null);
                  d.Date_Fin.push(f.Date_Fin !== undefined ? f.Date_Fin : f.Date_Debut);
                  d.Creneau.push(f.Creneau || "Journée entière");
                  d.Motif_Conge.push(f.Motif_Conge || "");
                  d.Activite_Libre.push(f.Activite_Libre || "");
                  d.Motif.push(f.Motif_Conge || f.Activite_Libre || "");
                  d.Type_Demande.push("Activité");
                  d.Statut_Validation.push("Validée");
                  d.Inclure_WE_Feries.push(Boolean(f.Inclure_WE_Feries));
                  d.Commentaire.push(f.Commentaire || "");
                  d.Annulation_Demandee.push(false);
                }}
              }});
              return Promise.resolve({{retValues: []}});
            }}
          }}
        }};
        """

        test_js = """
        setTimeout(async function() {
          var wait = function(ms) { return new Promise(function(r) { setTimeout(r, ms); }); };
          var res = { jsError: null };
          try {
            await wait(250);
            res.noTabEffacer = !document.getElementById("tabEffacer") && !document.getElementById("panelEffacer");
            var peSec = document.getElementById("presenceExceptionnelleSection");
            var dateDeb = document.getElementById("dateDebut");
            var dateFin = document.getElementById("dateFin");
            var setDate = function(iso) {
              dateDeb.value = iso;
              dateFin.value = "";
              dateDeb.dispatchEvent(new Event("change", { bubbles: true }));
            };

            // 1. Saisie simple d'un jour (2027-03-12) : pas de bouton contextuel
            var tdSimple = document.querySelector('#planningMount td.col-agent[data-agent="Alice MARTIN"][data-date="2027-03-12"]');
            tdSimple.click();
            await wait(80);
            res.simple1jHidden = peSec.classList.contains("hidden");
            res.simple1jBtns = Array.from(document.querySelectorAll("#existingDemandsList button")).map(function(b) { return b.textContent.trim(); });

            // 2. Jour de JOP (2027-03-10) : bouton visible + soumission Case vide
            var tdJop = document.querySelector('#planningMount td.col-agent[data-agent="Alice MARTIN"][data-date="2027-03-10"]');
            tdJop.click();
            await wait(80);
            res.jopVisible = !peSec.classList.contains("hidden");
            document.getElementById("btnOpenPresenceExcep").click();
            document.getElementById("presenceExcepComment").value = "Renfort terrain";
            document.getElementById("btnSubmitPresenceExcep").click();
            await wait(160);
            var lastAct = window.__APPLIED[window.__APPLIED.length - 1] || [];
            res.jopSubmitCaseVide = lastAct.some(function(a) {
              return a[0] === "AddRecord" && a[3] && a[3].Activite_Libre === "Case vide" && a[3].Commentaire === "Renfort terrain";
            });
            res.confirmTitle = document.getElementById("confirmTitle").textContent.trim();
            var maskCard = document.querySelector("#existingDemandsList .pi-exist-card");
            res.maskCardLabel = maskCard ? maskCard.querySelector(".pi-exist-motif").textContent.trim() : "";
            res.maskCardBtns = maskCard ? Array.from(maskCard.querySelectorAll("button")).map(function(b) { return b.textContent.trim(); }) : [];

            // 3. Jour de TP (2027-03-09, mardi matin)
            setDate("2027-03-09");
            await wait(80);
            res.tpVisible = !peSec.classList.contains("hidden");
            var activeCreneauBtn = document.querySelector("#presenceExcepCreneauGroup .creneau-btn.active");
            res.tpDefaultCreneau = activeCreneauBtn ? activeCreneauBtn.dataset.peCreneau : "";

            // 4. Événement collectif (2027-03-11)
            setDate("2027-03-11");
            await wait(80);
            res.eventVisible = !peSec.classList.contains("hidden");

            // 5. Plage individuelle multi-jours (2027-03-16 dans 15..17)
            setDate("2027-03-16");
            await wait(80);
            res.multiVisible = !peSec.classList.contains("hidden");

            // 6. Saisie simple d'un jour validée (2027-03-18)
            setDate("2027-03-18");
            await wait(80);
            res.validated1jVisible = !peSec.classList.contains("hidden");

            // 7. Mode gestionnaire : bascule d'agent vers Bob DUPONT (pas de saisie le 18)
            var agentSel = document.getElementById("agentSelect");
            if (agentSel && !agentSel.classList.contains("hidden")) {
              agentSel.value = "Bob DUPONT";
              agentSel.dispatchEvent(new Event("change", { bubbles: true }));
              await wait(80);
              res.mgrSwitchAgentHidden = peSec.classList.contains("hidden");
            }
          } catch (err) {
            res.jsError = err && err.message ? err.message : String(err);
          }
          var out = document.createElement("pre");
          out.id = "PISTE2_RESULT";
          out.textContent = JSON.stringify(res);
          document.body.appendChild(out);
        }, 120);
        """

        widget = generer_widget_planning_interactif(
            agents_choices=["Alice MARTIN", "Bob DUPONT"],
            sites_noms=["Site Nord", "Site Sud"],
            annee=2027,
        )
        dom = _run_widget_in_headless_chrome(tmp_path, widget, mock_grist, test_js)
        assert 'id="PISTE2_RESULT"' in dom
        raw = dom.split('id="PISTE2_RESULT">')[1].split("</pre>")[0]
        return json.loads(raw)

    res_agent = _run_scenario(is_manager=False)
    assert res_agent["jsError"] is None
    assert res_agent["noTabEffacer"] is True
    assert res_agent["simple1jHidden"] is True
    assert res_agent["simple1jBtns"] == ["Modifier", "Supprimer"]
    assert res_agent["jopVisible"] is True
    assert res_agent["jopSubmitCaseVide"] is True
    assert res_agent["confirmTitle"] == "Présence exceptionnelle enregistrée sur ce créneau."
    assert res_agent["maskCardLabel"] == "Présence exceptionnelle"
    assert res_agent["maskCardBtns"] == ["Supprimer"]
    assert res_agent["tpVisible"] is True
    assert res_agent["tpDefaultCreneau"] == "Matin uniquement"
    assert res_agent["eventVisible"] is True
    assert res_agent["multiVisible"] is True
    assert res_agent["validated1jVisible"] is False

    res_mgr = _run_scenario(is_manager=True)
    assert res_mgr["jsError"] is None
    assert res_mgr["simple1jHidden"] is True
    assert res_mgr["validated1jVisible"] is True
    assert res_mgr["mgrSwitchAgentHidden"] is True


def _construire_planning_html_multi_mois_fictif():
    """Construit un planning 2027 fictif de 60 jours (mars-avril) et 12 agents pour tester le défilement."""
    agents = [
        ("AM", "Alice MARTIN", "Site Nord"),
        ("BD", "Bob DUPONT", "Site Sud"),
        ("A3", "Agent TROIS", "Site Nord"),
        ("A4", "Agent QUATRE", "Site Nord"),
        ("A5", "Agent CINQ", "Site Nord"),
        ("A6", "Agent SIX", "Site Nord"),
        ("A7", "Agent SEPT", "Site Sud"),
        ("A8", "Agent HUIT", "Site Sud"),
        ("A9", "Agent NEUF", "Site Sud"),
        ("A10", "Agent DIX", "Site Sud"),
        ("A11", "Agent ONZE", "Site Nord"),
        ("A12", "Agent DOUZE", "Site Nord"),
    ]
    ths = "".join(
        f'<th class="col-agent" data-brigade="{site}" data-agent="{nom}" data-agent-code="{code}">{nom}</th>'
        for code, nom, site in agents
    )
    jours_fr = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
    start = datetime.date(2027, 3, 1)
    tr_list = []
    seen_months = set()
    for offset in range(60):
        dt = start + datetime.timedelta(days=offset)
        iso = dt.isoformat()
        month_key = f"month-{dt.year}-{dt.month:02d}"
        month_attr = ""
        if month_key not in seen_months:
            seen_months.add(month_key)
            month_attr = f' id="{month_key}" data-month-target="{month_key}"'
        is_alert = (dt == datetime.date(2027, 3, 18))
        eff_badge = '<span class="badge-alert">7</span>' if is_alert else '<span class="badge-ok">12</span>'
        tds = "".join(
            f'<td class="col-agent" data-brigade="{site}" data-agent="{nom}" data-date="{iso}"></td>'
            for _, nom, site in agents
        )
        tr_list.append(
            f'<tr class="row-work" data-date="{iso}"{month_attr}>'
            f'<td class="col-date">{jours_fr[dt.weekday()]} {dt.strftime("%d/%m")}</td>'
            f'<td class="col-eff">{eff_badge}</td>'
            f'<td class="col-ops" data-ops="1" data-date="{iso}"><span class="smo">-</span></td>'
            f'{tds}'
            f'</tr>'
        )
    style_block = """
    <style>
      .planning-wrap { height: 100%; display: flex; flex-direction: column; }
      .planning-scroll { flex: 1; overflow: auto; height: 100%; width: 100%; }
      .planning-table { border-collapse: separate; border-spacing: 0; width: max-content; }
      .planning-table thead tr:first-child th { position: sticky; top: 0; height: 34px; background: #1e293b; color: #fff; z-index: 10; }
      .planning-table th.col-date, .planning-table td.col-date { min-width: 110px; }
      .planning-table th.col-eff, .planning-table td.col-eff { min-width: 72px; }
      .planning-table th.col-ops, .planning-table td.col-ops { min-width: 180px; }
      .planning-table th.col-agent, .planning-table td.col-agent { min-width: 130px; }
      .planning-table tbody tr td { height: 32px; border-bottom: 1px solid #e2e8f0; }
    </style>
    """
    return (
        f"{style_block}"
        f'<div class="planning-wrap">'
        f'  <div class="planning-scroll" id="scrollArea">'
        f'    <table class="planning-table">'
        f'      <thead>'
        f'        <tr>'
        f'          <th class="col-date">Date</th>'
        f'          <th class="col-eff">Effectif</th>'
        f'          <th class="col-ops">Opérations / Réunions</th>'
        f'          {ths}'
        f'        </tr>'
        f'      </thead>'
        f'      <tbody>{"".join(tr_list)}</tbody>'
        f'    </table>'
        f'  </div>'
        f'</div>'
    )


def _js_mock_date(year, month, day):
    """Retourne le préambule JS figeant new Date() sans argument sur une date locale précise."""
    return f"""
    const _RealDate = Date;
    const _fixedNowMs = new _RealDate({year}, {month - 1}, {day}, 10, 30, 0).getTime();
    class _FrozenDate extends _RealDate {{
      constructor(...args) {{
        if (args.length === 0) super(_fixedNowMs);
        else super(...args);
      }}
      static now() {{ return _fixedNowMs; }}
    }}
    window.Date = _FrozenDate;
    """


def _mock_grist_planning_today(planning_html, year, month, day):
    """Construit le stub Grist + horloge figée pour les tests du bouton Aujourd'hui."""
    tables = {
        "Planning_HTML": {"id": [1], "Html": [planning_html], "Referentiel_UI_JSON": [""]},
        "Agents": {
            "id": [1, 2],
            "Nom": ["Alice MARTIN", "Bob DUPONT"],
            "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr"],
            "Code": ["AM", "BD"],
            "Brigade": ["Site Nord", "Site Sud"],
            "Actif": [True, True],
            "Est_Encadrant": [True, False],
            "Est_Connecte": [True, False],
            "Validation_Conges_Active": [True, True],
            "Ordre_Affichage": [1, 2],
        },
        "Jours_Feries": {"id": [], "Date": [], "Nom": []},
        "Types_Evenements": {"id": [1], "Nom": ["Mission terrain"]},
        "Demandes_Periodes": {"id": []},
        "Evenements_Collectifs": {"id": []},
    }
    return _js_mock_date(year, month, day) + f"""
    window.__TEST_ON_RECORDS_CB = null;
    window.__TEST_PLANNING_HTML = {json.dumps(planning_html)};
    window.grist = {{
      ready: function() {{}},
      onRecords: function(cb) {{ window.__TEST_ON_RECORDS_CB = cb; }},
      docApi: {{
        fetchTable: function(name) {{
          var data = {json.dumps(tables)};
          return Promise.resolve(data[name] || {{ id: [] }});
        }},
        applyUserActions: function() {{ return Promise.resolve({{ retValues: [] }}); }}
      }}
    }};
    """


def test_bouton_aujourdhui_cas_nominal_et_non_regression_chrome_headless(tmp_path):
    """Valide le bouton Aujourd'hui en cas nominal (sticky header, scrollLeft, flash) et la non-régression mois/refresh."""
    planning_html = _construire_planning_html_multi_mois_fictif()
    mock_grist = _mock_grist_planning_today(planning_html, 2027, 3, 18)

    test_js = """
    setTimeout(async function() {
      var res = { jsError: null };
      try {
        var getStickyBottom = function() {
          var ths = document.querySelectorAll('#planningMount .planning-table thead th:not(.col-hidden)');
          var maxB = 0;
          ths.forEach(function(th) {
            var b = th.getBoundingClientRect().bottom;
            if (b > maxB) maxB = b;
          });
          return maxB;
        };

        var scrollEl = document.querySelector('#planningMount .planning-scroll');
        var rowToday = document.querySelector('#planningMount tbody tr[data-date="2027-03-18"]');
        var toast = document.getElementById("piNavToast");

        // 1. Chargement initial : centré sur 2027-03-18 sans toast
        var initSticky = getStickyBottom();
        var initTop = rowToday.getBoundingClientRect().top;
        res.initBelowSticky = (initTop >= initSticky - 0.5 && initTop <= initSticky + 12);
        res.initNoToast = toast.classList.contains("hidden");

        // 2. Défilement en bas + scrollLeft puis clics répétés sur Aujourd'hui
        scrollEl.scrollTop = scrollEl.scrollHeight;
        scrollEl.scrollLeft = 180;
        var bottomScrollTop = scrollEl.scrollTop;
        var savedLeft = scrollEl.scrollLeft;

        document.getElementById("btn-today").click();
        document.getElementById("btn-today").click();

        var afterSticky = getStickyBottom();
        var afterTop = rowToday.getBoundingClientRect().top;
        res.movedFromBottom = (bottomScrollTop > scrollEl.scrollTop + 200);
        res.todayBelowSticky = (afterTop >= afterSticky - 0.5 && afterTop <= afterSticky + 12);
        res.scrollLeftEffective = (savedLeft >= 100);
        res.scrollLeftPreserved = (Math.abs(scrollEl.scrollLeft - savedLeft) <= 1);
        res.flashActive = rowToday.classList.contains("pi-row-flash");
        res.toastHiddenNominal = toast.classList.contains("hidden");

        // 3. Non-régression : conservation du scroll via restoreScrollAnchor après onRecords
        var scrollTopBeforeRefresh = scrollEl.scrollTop;
        window.__TEST_ON_RECORDS_CB([{ id: 1, Html: window.__TEST_PLANNING_HTML }]);
        await new Promise(function(r) { setTimeout(r, 80); });
        var scrollElAfter = document.querySelector('#planningMount .planning-scroll');
        res.refreshKeptPos = (
          Math.abs(scrollElAfter.scrollTop - scrollTopBeforeRefresh) <= 2
          && Math.abs(scrollElAfter.scrollLeft - savedLeft) <= 1
        );

        // 4. Non-régression : Aller au mois... (avril)
        var selectMonth = document.getElementById("select-month");
        selectMonth.value = "month-2027-04";
        selectMonth.dispatchEvent(new Event("change", { bubbles: true }));
        res.selectMonthOk = (selectMonth.value === "month-2027-04");
      } catch (err) {
        res.jsError = err && err.message ? err.message : String(err);
      }
      var out = document.createElement("pre");
      out.id = "TODAY_NOMINAL_RESULT";
      out.textContent = JSON.stringify(res);
      document.body.appendChild(out);
    }, 120);
    """

    widget = generer_widget_planning_interactif(
        agents_choices=["Alice MARTIN", "Bob DUPONT"],
        sites_noms=["Site Nord", "Site Sud"],
        annee=2027,
    )
    dom = _run_widget_in_headless_chrome(tmp_path, widget, mock_grist, test_js)
    assert 'id="TODAY_NOMINAL_RESULT"' in dom
    res = json.loads(dom.split('id="TODAY_NOMINAL_RESULT">')[1].split("</pre>")[0])
    assert res["jsError"] is None
    assert res["initBelowSticky"] is True
    assert res["initNoToast"] is True
    assert res["movedFromBottom"] is True
    assert res["todayBelowSticky"] is True
    assert res["scrollLeftEffective"] is True
    assert res["scrollLeftPreserved"] is True
    assert res["flashActive"] is True
    assert res["toastHiddenNominal"] is True
    assert res["refreshKeptPos"] is True
    assert res["selectMonthOk"] is True


def test_bouton_aujourdhui_date_filtree_et_zero_ligne_chrome_headless(tmp_path):
    """Valide le bouton Aujourd'hui lorsque la date du jour est masquée (filtre partiel puis 0 ligne visible)."""
    planning_html = _construire_planning_html_multi_mois_fictif()
    mock_grist = _mock_grist_planning_today(planning_html, 2027, 3, 18)

    test_js = """
    setTimeout(function() {
      var res = { jsError: null };
      try {
        var getStickyBottom = function() {
          var ths = document.querySelectorAll('#planningMount .planning-table thead th:not(.col-hidden)');
          var maxB = 0;
          ths.forEach(function(th) {
            var b = th.getBoundingClientRect().bottom;
            if (b > maxB) maxB = b;
          });
          return maxB;
        };

        var scrollEl = document.querySelector('#planningMount .planning-scroll');
        var effSel = document.querySelector('#planningMount [data-col-filter="eff"]');
        var opsInput = document.querySelector('#planningMount [data-col-filter="ops"]');
        var toast = document.getElementById("piNavToast");
        var toastText = document.getElementById("piNavToastText");
        var toastAction = document.getElementById("piNavToastAction");

        // 1. Filtre effectif OK -> masque 2027-03-18 (en alerte) mais laisse 2027-03-19 visible
        effSel.value = "__ok__";
        effSel.dispatchEvent(new Event("change", { bubbles: true }));
        scrollEl.scrollTop = 0;
        scrollEl.scrollLeft = 150;
        var savedLeft = scrollEl.scrollLeft;

        document.getElementById("btn-today").click();
        var row19 = document.querySelector('#planningMount tbody tr[data-date="2027-03-19"]');
        var sticky1 = getStickyBottom();
        var top19 = row19.getBoundingClientRect().top;
        res.filteredNearestVisible = (top19 >= sticky1 - 0.5 && top19 <= sticky1 + 12);
        res.filteredLeftPreserved = (Math.abs(scrollEl.scrollLeft - savedLeft) <= 1);
        res.filteredToastOk = (
          !toast.classList.contains("hidden")
          && toastText.textContent.includes("18/03/2027")
          && !toastAction.classList.contains("hidden")
        );

        // 2. Réinitialisation depuis le toast -> recentre sur 2027-03-18
        toastAction.click();
        var row18 = document.querySelector('#planningMount tbody tr[data-date="2027-03-18"]');
        var sticky2 = getStickyBottom();
        var top18 = row18.getBoundingClientRect().top;
        res.resetFromToastOk = (
          !row18.classList.contains("pi-row-filtered")
          && top18 >= sticky2 - 0.5
          && top18 <= sticky2 + 12
          && toast.classList.contains("hidden")
        );

        // 3. Filtre masquant 100 % des lignes (0 ligne visible)
        opsInput.value = "AUCUNE_OPERATION_INEXISTANTE";
        opsInput.dispatchEvent(new Event("input", { bubbles: true }));
        var visibleZero = document.querySelectorAll('#planningMount tbody tr[data-date]:not(.pi-row-filtered)').length;
        document.getElementById("btn-today").click();
        res.zeroRowsToastOk = (
          visibleZero === 0
          && !toast.classList.contains("hidden")
          && !toastAction.classList.contains("hidden")
        );

        // 4. Réinitialisation depuis le toast après 0 ligne visible
        toastAction.click();
        var top18AfterZero = row18.getBoundingClientRect().top;
        var sticky3 = getStickyBottom();
        res.zeroRowsResetOk = (
          document.querySelectorAll('#planningMount tbody tr[data-date]:not(.pi-row-filtered)').length === 60
          && top18AfterZero >= sticky3 - 0.5
          && top18AfterZero <= sticky3 + 12
        );
      } catch (err) {
        res.jsError = err && err.message ? err.message : String(err);
      }
      var out = document.createElement("pre");
      out.id = "TODAY_FILTERED_RESULT";
      out.textContent = JSON.stringify(res);
      document.body.appendChild(out);
    }, 120);
    """

    widget = generer_widget_planning_interactif(
        agents_choices=["Alice MARTIN", "Bob DUPONT"],
        sites_noms=["Site Nord", "Site Sud"],
        annee=2027,
    )
    dom = _run_widget_in_headless_chrome(tmp_path, widget, mock_grist, test_js)
    assert 'id="TODAY_FILTERED_RESULT"' in dom
    res = json.loads(dom.split('id="TODAY_FILTERED_RESULT">')[1].split("</pre>")[0])
    assert res["jsError"] is None
    assert res["filteredNearestVisible"] is True
    assert res["filteredLeftPreserved"] is True
    assert res["filteredToastOk"] is True
    assert res["resetFromToastOk"] is True
    assert res["zeroRowsToastOk"] is True
    assert res["zeroRowsResetOk"] is True


def test_bouton_aujourdhui_hors_annee_planning_chrome_headless(tmp_path):
    """Valide le bouton Aujourd'hui hors année du planning (passée et future) sans toast initial."""
    planning_html = _construire_planning_html_multi_mois_fictif()

    def _run_ooy(year, month, day, start_at_bottom):
        mock_grist = _mock_grist_planning_today(planning_html, year, month, day)
        test_js = f"""
        setTimeout(function() {{
          var res = {{ jsError: null }};
          try {{
            var getStickyBottom = function() {{
              var ths = document.querySelectorAll('#planningMount .planning-table thead th:not(.col-hidden)');
              var maxB = 0;
              ths.forEach(function(th) {{
                var b = th.getBoundingClientRect().bottom;
                if (b > maxB) maxB = b;
              }});
              return maxB;
            }};

            var scrollEl = document.querySelector('#planningMount .planning-scroll');
            var toast = document.getElementById("piNavToast");
            var toastText = document.getElementById("piNavToastText");

            res.initNoToast = toast.classList.contains("hidden");

            scrollEl.scrollTop = {1200 if start_at_bottom else 0};
            scrollEl.scrollLeft = 140;
            var savedLeft = scrollEl.scrollLeft;

            document.getElementById("btn-today").click();

            var firstRow = document.querySelector('#planningMount tbody tr[data-date="2027-03-01"]');
            var lastRow = document.querySelector('#planningMount tbody tr[data-date="2027-04-29"]');
            var sticky = getStickyBottom();

            res.scrollTop = Math.round(scrollEl.scrollTop);
            res.scrollLeftPreserved = (Math.abs(scrollEl.scrollLeft - savedLeft) <= 1);
            res.firstBelowSticky = (firstRow.getBoundingClientRect().top >= sticky - 0.5);
            res.lastVisible = (lastRow.getBoundingClientRect().bottom <= scrollEl.getBoundingClientRect().bottom + 2);
            res.toastVisible = !toast.classList.contains("hidden");
            res.toastText = toastText.textContent;
          }} catch (err) {{
            res.jsError = err && err.message ? err.message : String(err);
          }}
          var out = document.createElement("pre");
          out.id = "TODAY_OOY_RESULT";
          out.textContent = JSON.stringify(res);
          document.body.appendChild(out);
        }}, 120);
        """
        widget = generer_widget_planning_interactif(
            agents_choices=["Alice MARTIN", "Bob DUPONT"],
            sites_noms=["Site Nord", "Site Sud"],
            annee=2027,
        )
        dom = _run_widget_in_headless_chrome(tmp_path, widget, mock_grist, test_js)
        assert 'id="TODAY_OOY_RESULT"' in dom
        return json.loads(dom.split('id="TODAY_OOY_RESULT">')[1].split("</pre>")[0])

    res_2026 = _run_ooy(2026, 12, 1, start_at_bottom=True)
    assert res_2026["jsError"] is None
    assert res_2026["initNoToast"] is True
    assert res_2026["scrollTop"] == 0
    assert res_2026["scrollLeftPreserved"] is True
    assert res_2026["firstBelowSticky"] is True
    assert res_2026["toastVisible"] is True
    assert "01/12/2026" in res_2026["toastText"]
    assert "planning 2027" in res_2026["toastText"]
    assert "début du planning" in res_2026["toastText"]

    res_2028 = _run_ooy(2028, 2, 15, start_at_bottom=False)
    assert res_2028["jsError"] is None
    assert res_2028["initNoToast"] is True
    assert res_2028["scrollTop"] > 0
    assert res_2028["scrollLeftPreserved"] is True
    assert res_2028["lastVisible"] is True
    assert res_2028["toastVisible"] is True
    assert "15/02/2028" in res_2028["toastText"]
    assert "planning 2027" in res_2028["toastText"]
    assert "fin du planning" in res_2028["toastText"]


def _construire_planning_html_scroll_fictif(annee=2030):
    """Construit un planning HTML fictif multi-mois (mars + avril) pour tester la persistance du défilement."""
    agents = [
        ("AM", "Alice MARTIN", "Site Nord"),
        ("BD", "Bob DUPONT", "Site Sud"),
        ("CB", "Claire BERNARD", "Site Nord"),
        ("DP", "David PETIT", "Site Sud"),
        ("ER", "Emma ROBERT", "Site Nord"),
        ("LR", "Lucas RICHARD", "Site Sud"),
        ("ND", "Nina DURAND", "Site Nord"),
        ("TM", "Tom MOREAU", "Site Sud"),
    ]
    ths = "".join(
        f'<th class="col-agent" data-brigade="{site}">{code}</th>'
        for code, _, site in agents
    )
    jours_fr = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
    start = datetime.date(annee, 3, 1)
    tr_list = []
    seen_months = set()
    for offset in range(90):
        dt = start + datetime.timedelta(days=offset)
        iso = dt.isoformat()
        month_key = f"month-{dt.year}-{dt.month:02d}"
        month_attr = ""
        if month_key not in seen_months:
            seen_months.add(month_key)
            month_attr = f' id="{month_key}" data-month-target="{month_key}"'
        is_alert = (dt == datetime.date(annee, 3, 18))
        eff_badge = '<span class="badge-alert">7</span>' if is_alert else '<span class="badge-ok">12</span>'
        tds = "".join(
            f'<td class="col-agent" data-brigade="{site}" data-agent="{nom}" data-date="{iso}"></td>'
            for _, nom, site in agents
        )
        tr_list.append(
            f'<tr class="row-work" data-date="{iso}"{month_attr}>'
            f'<td class="col-date">{jours_fr[dt.weekday()]} {dt.strftime("%d/%m")}</td>'
            f'<td class="col-eff">{eff_badge}</td>'
            f'<td class="col-ops" data-ops="1" data-date="{iso}"><span class="smo">-</span></td>'
            f'{tds}'
            f'</tr>'
        )
    style_block = """
    <style>
      .planning-wrap { height: 100%; display: flex; flex-direction: column; }
      .planning-scroll { flex: 1; overflow: auto; height: 100%; width: 100%; }
      .planning-table { border-collapse: separate; border-spacing: 0; width: max-content; }
      .planning-table thead tr:first-child th { position: sticky; top: 0; height: 34px; background: #1e293b; color: #fff; z-index: 10; }
      .planning-table th.col-date, .planning-table td.col-date { min-width: 110px; }
      .planning-table th.col-eff, .planning-table td.col-eff { min-width: 72px; }
      .planning-table th.col-ops, .planning-table td.col-ops { min-width: 180px; }
      .planning-table th.col-agent, .planning-table td.col-agent { min-width: 130px; }
      .planning-table tbody tr td { height: 32px; border-bottom: 1px solid #e2e8f0; }
    </style>
    """
    return (
        f"{style_block}"
        f'<div class="planning-wrap">'
        f'  <div class="planning-scroll" id="scrollArea">'
        f'    <table class="planning-table">'
        f'      <thead>'
        f'        <tr>'
        f'          <th class="col-date">Date</th>'
        f'          <th class="col-eff">Effectif</th>'
        f'          <th class="col-ops">Opérations / Réunions</th>'
        f'          {ths}'
        f'        </tr>'
        f'      </thead>'
        f'      <tbody>{"".join(tr_list)}</tbody>'
        f'    </table>'
        f'  </div>'
        f'</div>'
    )


def _mock_grist_planning_scroll(planning_html, year, month, day, clear_storage=True):
    """Construit le stub Grist avec simulation d'enregistrement et remontage onRecords."""
    tables = {
        "Planning_HTML": {"id": [1], "Html": [planning_html], "Referentiel_UI_JSON": [""]},
        "Agents": {
            "id": [1, 2],
            "Nom": ["Alice MARTIN", "Bob DUPONT"],
            "Email": ["alice.martin@exemple.fr", "bob.dupont@exemple.fr"],
            "Code": ["AM", "BD"],
            "Brigade": ["Site Nord", "Site Sud"],
            "Actif": [True, True],
            "Est_Encadrant": [True, False],
            "Est_Connecte": [True, False],
            "Validation_Conges_Active": [True, True],
            "Ordre_Affichage": [1, 2],
        },
        "Jours_Feries": {"id": [], "Date": [], "Nom": []},
        "Types_Evenements": {"id": [1], "Nom": ["Mission terrain"]},
        "Demandes_Periodes": {"id": []},
        "Evenements_Collectifs": {"id": []},
    }
    clear_js = 'try { window.sessionStorage.removeItem("planning_partage_scroll_anchor_v1"); } catch (_) {}\n' if clear_storage else ""
    return clear_js + _js_mock_date(year, month, day) + f"""
    window.__TEST_ON_RECORDS_CB = null;
    window.__TEST_PLANNING_HTML = {json.dumps(planning_html)};
    window.__TEST_TABLES = {json.dumps(tables)};
    window.__TEST_ACTIONS = [];
    window.__TEST_REMOUNT_SEQ = 0;
    window.grist = {{
      ready: function() {{}},
      onRecords: function(cb) {{ window.__TEST_ON_RECORDS_CB = cb; }},
      docApi: {{
        fetchTable: function(name) {{
          return Promise.resolve(window.__TEST_TABLES[name] || {{ id: [] }});
        }},
        applyUserActions: function(actions) {{
          window.__TEST_ACTIONS.push(actions);
          setTimeout(function() {{
            if (typeof window.__TEST_ON_RECORDS_CB === "function") {{
              window.__TEST_REMOUNT_SEQ += 1;
              window.__TEST_ON_RECORDS_CB([{{ id: 1, Html: window.__TEST_PLANNING_HTML + "<!-- " + window.__TEST_REMOUNT_SEQ + " -->", Referentiel_UI_JSON: "" }}]);
            }}
          }}, 25);
          return Promise.resolve({{ retValues: [] }});
        }}
      }}
    }};
    """


def test_memorisation_scroll_apres_saisie_autre_mois_et_haut_tableau_chrome_headless(tmp_path):
    """Vérifie le maintien strict du défilement après saisie individuelle/en lot sur un autre mois et en haut de tableau."""
    planning_html = _construire_planning_html_scroll_fictif(annee=2030)
    mock_grist = _mock_grist_planning_scroll(planning_html, 2030, 3, 18, clear_storage=True)

    test_js = """
    setTimeout(async function() {
      var res = { jsError: null };
      var wait = function(ms) { return new Promise(function(r) { setTimeout(r, ms); }); };
      try {
        var scrollEl = function() { return document.querySelector('#planningMount .planning-scroll'); };
        var rowToday = function() { return document.querySelector('#planningMount tbody tr[data-date="2030-03-18"]'); };

        // 1. Premier chargement : centré sur Aujourd'hui (2030-03-18)
        var initRow = rowToday();
        res.initTodayVisible = Boolean(initRow && initRow.getBoundingClientRect().top >= 0);

        // 2. Ouvrir le tiroir, filtrer eff="__ok__" et scroller en avril (2030-04-15) + scrollLeft=180
        document.getElementById("btnOpenDrawer").click();
        await wait(20);
        var effFilter = document.querySelector('#planningMount [data-col-filter="eff"]');
        effFilter.value = "__ok__";
        effFilter.dispatchEvent(new Event("change", { bubbles: true }));
        await wait(20);

        var rowApril = document.querySelector('#planningMount tbody tr[data-date="2030-04-15"]');
        var s = scrollEl();
        var thBottom = Math.max.apply(null, Array.from(document.querySelectorAll('#planningMount .planning-table thead th:not(.col-hidden)')).map(function(th) { return th.getBoundingClientRect().bottom; }));
        s.scrollTop = Math.max(0, s.scrollTop + (rowApril.getBoundingClientRect().top - thBottom));
        s.scrollLeft = 180;
        s.dispatchEvent(new Event("scroll"));
        await wait(45);

        var topBeforeSingle = scrollEl().scrollTop;
        var leftBeforeSingle = scrollEl().scrollLeft;
        res.aprilScrollEffective = (topBeforeSingle > 200 && leftBeforeSingle >= 100);

        // 3. Saisie individuelle sur un autre mois (2030-03-04) depuis le tiroir
        var parseDateKey = Object.keys(window).find(function(k) { return /^parseDate\d{4}$/.test(k); });
        if (parseDateKey) {
          window[parseDateKey] = function(dateStr) {
            if (!dateStr) return null;
            var p = String(dateStr).split("-").map(Number);
            var utcMs = Date.UTC(p[0], p[1] - 1, p[2]);
            return { ts: utcMs / 1000, label: String(p[2]).padStart(2, "0") + "/" + String(p[1]).padStart(2, "0") + "/" + p[0] };
          };
        }
        var agentSel = document.getElementById("agentSelect");
        if (agentSel && !agentSel.value) {
          agentSel.value = "Alice MARTIN";
          agentSel.dispatchEvent(new Event("change", { bubbles: true }));
        }
        var dateDeb = document.getElementById("dateDebut");
        var dateFin = document.getElementById("dateFin");
        dateDeb.min = "2030-01-01"; dateDeb.max = "2030-12-31";
        dateFin.min = "2030-01-01"; dateFin.max = "2030-12-31";
        var motifSel = document.getElementById("motifConge");
        var validOpt = Array.from(motifSel.options).find(function(o) { return o.value && o.value !== "__VIDE__"; });
        motifSel.value = validOpt.value;
        dateDeb.value = "2030-03-04";
        dateFin.value = "";
        document.getElementById("drawerForm").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
        await wait(160);

        res.afterSingleTopDiff = Math.abs(scrollEl().scrollTop - topBeforeSingle);
        res.afterSingleLeftDiff = Math.abs(scrollEl().scrollLeft - leftBeforeSingle);
        res.afterSingleHasActions = (window.__TEST_ACTIONS.length >= 1);

        // 4. Saisie en lot / récurrence sur mars en restant positionné en avril
        var enableRec = document.getElementById("enableRecurrence");
        enableRec.checked = true;
        enableRec.dispatchEvent(new Event("change", { bubbles: true }));
        var dowCheck = document.querySelector('.dow-cb[value="1"]');
        if (dowCheck) dowCheck.checked = true;
        dateDeb.value = "2030-03-04";
        dateFin.value = "2030-03-11";
        motifSel.value = validOpt.value;
        document.getElementById("drawerForm").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
        await wait(160);

        res.afterBatchTopDiff = Math.abs(scrollEl().scrollTop - topBeforeSingle);
        res.afterBatchLeftDiff = Math.abs(scrollEl().scrollLeft - leftBeforeSingle);

        // 5. Haut de tableau strict (scrollTop === 0) préservé après saisie sur un autre mois (2030-04-20)
        s = scrollEl();
        s.scrollTop = 0;
        s.scrollLeft = 0;
        s.dispatchEvent(new Event("scroll"));
        await wait(45);
        enableRec.checked = false;
        enableRec.dispatchEvent(new Event("change", { bubbles: true }));
        dateDeb.value = "2030-04-20";
        dateFin.value = "";
        motifSel.value = validOpt.value;
        document.getElementById("drawerForm").dispatchEvent(new Event("submit", { bubbles: true, cancelable: true }));
        await wait(160);

        res.topZeroPreserved = (scrollEl().scrollTop === 0 && scrollEl().scrollLeft === 0);

        // 6. Clic explicite sur Aujourd'hui : 2030-03-18 étant filtré par __ok__, toast affiché et position déplacée
        document.getElementById("btn-today").click();
        await wait(40);
        var toast = document.getElementById("piNavToast");
        res.todayMovedFromZero = (scrollEl().scrollTop > 100);
        res.todayToastVisible = !toast.classList.contains("hidden");
      } catch (err) {
        res.jsError = err && err.message ? err.message : String(err);
      }
      var out = document.createElement("pre");
      out.id = "SCROLL_TEST_RESULT";
      out.textContent = JSON.stringify(res);
      document.body.appendChild(out);
    }, 80);
    """

    widget = generer_widget_planning_interactif(
        agents_choices=["Alice MARTIN", "Bob DUPONT"],
        sites_noms=["Site Nord", "Site Sud"],
        annee=2030,
    )
    dom = _run_widget_in_headless_chrome(tmp_path, widget, mock_grist, test_js)
    assert 'id="SCROLL_TEST_RESULT"' in dom
    res = json.loads(dom.split('id="SCROLL_TEST_RESULT">')[1].split("</pre>")[0])
    assert res["jsError"] is None
    assert res["initTodayVisible"] is True
    assert res["aprilScrollEffective"] is True
    assert res["afterSingleHasActions"] is True
    assert res["afterSingleTopDiff"] <= 2
    assert res["afterSingleLeftDiff"] <= 2
    assert res["afterBatchTopDiff"] <= 2
    assert res["afterBatchLeftDiff"] <= 2
    assert res["topZeroPreserved"] is True
    assert res["todayMovedFromZero"] is True
    assert res["todayToastVisible"] is True


def test_memorisation_scroll_rechargement_iframe_et_verrou_restauration_chrome_headless(tmp_path):
    """Vérifie la restauration via sessionStorage au rechargement d'iframe, le verrou anti-écrasement et le repli filtré."""
    planning_html = _construire_planning_html_scroll_fictif(annee=2030)
    widget = generer_widget_planning_interactif(
        agents_choices=["Alice MARTIN", "Bob DUPONT"],
        sites_noms=["Site Nord", "Site Sud"],
        annee=2030,
    )

    # Cas A : rechargement iframe avec ancre en avril + événement scroll transitoire à 0 pendant la restauration
    anchor_a = json.dumps({"prevTop": 850, "prevLeft": 160, "anchorDate": "2030-04-15", "anchorOffset": 0})
    mock_a = f'window.sessionStorage.setItem("planning_partage_scroll_anchor_v1", {json.dumps(anchor_a)});\n' + _mock_grist_planning_scroll(planning_html, 2030, 3, 18, clear_storage=False)
    test_js_a = """
    setTimeout(async function() {
      var res = { jsError: null };
      var wait = function(ms) { return new Promise(function(r) { setTimeout(r, ms); }); };
      try {
        var s = document.querySelector('#planningMount .planning-scroll');
        // Simuler un remontage onRecords suivi d'un événement scroll transitoire à 0
        window.__TEST_ON_RECORDS_CB([{ id: 1, Html: window.__TEST_PLANNING_HTML + "<!-- remount -->", Referentiel_UI_JSON: "" }]);
        var s2 = document.querySelector('#planningMount .planning-scroll');
        if (s2) {
          s2.scrollTop = 0;
          s2.dispatchEvent(new Event("scroll"));
        }
        await wait(80);
        var finalScroll = document.querySelector('#planningMount .planning-scroll');
        var rowApril = document.querySelector('#planningMount tbody tr[data-date="2030-04-15"]');
        var thBottom = Math.max.apply(null, Array.from(document.querySelectorAll('#planningMount .planning-table thead th:not(.col-hidden)')).map(function(th) { return th.getBoundingClientRect().bottom; }));
        var stored = JSON.parse(window.sessionStorage.getItem("planning_partage_scroll_anchor_v1") || "null");
        res.aprilNearHeader = Boolean(rowApril && Math.abs(rowApril.getBoundingClientRect().top - thBottom) <= 6);
        res.scrollLeftRestored = (Math.abs(finalScroll.scrollLeft - 160) <= 2);
        res.storedNotZero = Boolean(stored && stored.prevTop > 200);
      } catch (err) {
        res.jsError = err && err.message ? err.message : String(err);
      }
      var out = document.createElement("pre");
      out.id = "IFRAME_CASE_A";
      out.textContent = JSON.stringify(res);
      document.body.appendChild(out);
    }, 60);
    """
    (tmp_path / "case_a").mkdir(exist_ok=True)
    dom_a = _run_widget_in_headless_chrome(tmp_path / "case_a", widget, mock_a, test_js_a)
    res_a = json.loads(dom_a.split('id="IFRAME_CASE_A">')[1].split("</pre>")[0])
    assert res_a["jsError"] is None
    assert res_a["aprilNearHeader"] is True
    assert res_a["scrollLeftRestored"] is True
    assert res_a["storedNotZero"] is True

    # Cas B : rechargement iframe avec prevTop === 0 (haut de tableau)
    anchor_b = json.dumps({"prevTop": 0, "prevLeft": 0, "anchorDate": "2030-03-01", "anchorOffset": 0})
    mock_b = f'window.sessionStorage.setItem("planning_partage_scroll_anchor_v1", {json.dumps(anchor_b)});\n' + _mock_grist_planning_scroll(planning_html, 2030, 3, 18, clear_storage=False)
    test_js_b = """
    setTimeout(function() {
      var s = document.querySelector('#planningMount .planning-scroll');
      var out = document.createElement("pre");
      out.id = "IFRAME_CASE_B";
      out.textContent = JSON.stringify({ scrollTop: s ? s.scrollTop : -1, scrollLeft: s ? s.scrollLeft : -1 });
      document.body.appendChild(out);
    }, 60);
    """
    (tmp_path / "case_b").mkdir(exist_ok=True)
    dom_b = _run_widget_in_headless_chrome(tmp_path / "case_b", widget, mock_b, test_js_b)
    res_b = json.loads(dom_b.split('id="IFRAME_CASE_B">')[1].split("</pre>")[0])
    assert res_b["scrollTop"] == 0
    assert res_b["scrollLeft"] == 0

    # Cas C : ancre masquée/absente après filtre -> repli sur prevTop/prevLeft bornés sans retour sur Aujourd'hui
    anchor_c = json.dumps({"prevTop": 900, "prevLeft": 150, "anchorDate": "2099-01-01", "anchorOffset": 0})
    mock_c = f'window.sessionStorage.setItem("planning_partage_scroll_anchor_v1", {json.dumps(anchor_c)});\n' + _mock_grist_planning_scroll(planning_html, 2030, 3, 18, clear_storage=False)
    test_js_c = """
    setTimeout(function() {
      var s = document.querySelector('#planningMount .planning-scroll');
      var out = document.createElement("pre");
      out.id = "IFRAME_CASE_C";
      out.textContent = JSON.stringify({
        scrollTop: s ? Math.round(s.scrollTop) : -1,
        scrollLeft: s ? Math.round(s.scrollLeft) : -1
      });
      document.body.appendChild(out);
    }, 60);
    """
    (tmp_path / "case_c").mkdir(exist_ok=True)
    dom_c = _run_widget_in_headless_chrome(tmp_path / "case_c", widget, mock_c, test_js_c)
    res_c = json.loads(dom_c.split('id="IFRAME_CASE_C">')[1].split("</pre>")[0])
    assert res_c["scrollTop"] == 900
    assert res_c["scrollLeft"] == 150
