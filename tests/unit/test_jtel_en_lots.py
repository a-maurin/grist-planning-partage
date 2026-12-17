# -*- coding: utf-8 -*-
"""Tests unitaires pour le placement et la suppression de JTEL en lots (Lot 2)."""

import json
import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from widgets.formulaire_html import (
    COMMON_JS_HELPERS,
    generer_widget_formulaire_demande,
)
from widgets.mes_saisies_html import generer_widget_mes_saisies
from widgets.planning_interactif_html import generer_widget_planning_interactif


def test_jtel_en_lot_elements_ui_present_dans_tous_les_widgets():
    """Vérifie la présence des contrôles JTEL en lot dans les deux formulaires et Mes saisies."""
    form_spec = generer_widget_formulaire_demande(mode="agent")
    assert 'id="recurrenceFreq"' in form_spec["_html"]
    assert 'value="biweekly"' in form_spec["_html"]
    assert 'value="triweekly"' in form_spec["_html"]
    assert 'value="quadweekly"' in form_spec["_html"]
    assert 'id="recurrenceEventsBox"' in form_spec["_html"]
    assert "BulkAddRecord" in form_spec["_js"]
    assert "detectDefaultYearEndIso" in form_spec["_js"]

    plan_spec = generer_widget_planning_interactif()
    assert 'id="recurrenceFreq"' in plan_spec["_html"]
    assert 'id="recurrenceEventsBox"' in plan_spec["_html"]
    assert "BulkAddRecord" in plan_spec["_js"]

    ms_spec = generer_widget_mes_saisies()
    assert 'id="btnBulkDeleteJtel"' in ms_spec["_html"]
    assert "Supprimer en lot" in ms_spec["_html"]
    assert 'id="bulkJtelModalBackdrop"' in ms_spec["_html"]
    assert 'id="bulkDeleteMotif"' in ms_spec["_html"]
    assert 'id="bulkJtelFromDate"' in ms_spec["_html"]
    assert 'id="bulkJtelDow"' in ms_spec["_html"]
    assert "BULK_DELETABLE_MOTIFS" in ms_spec["_js"]
    assert "BulkRemoveRecord" in ms_spec["_js"]


def test_jtel_en_lot_logique_frequence_demi_journees_evenements_et_bulk_add(tmp_path):
    """Teste dans Chromium la logique complète de planRecurrenceDates et buildRecurrenceActions."""
    chrome_bin = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome_bin:
        pytest.skip("Navigateur Chromium/Chrome introuvable.")

    html_file = tmp_path / "test_jtel_lot.html"
    test_script = r"""
    (async function() {
      const results = {};

      // 1. Millésime dynamique (aucun 2027 en dur)
      results.end2028 = detectDefaultYearEndIso("2028-03-14", new Map());
      results.endFromFeries = detectDefaultYearEndIso("", new Map([["2029-01-01", "Jour de l'an"]]));

      // 2. Fréquence quinzaine (biweekly) : mardis 2028-01-04, 2028-01-18, 2028-02-01, 2028-02-15
      const d1 = toDayNum("2028-01-04");
      const d2 = toDayNum("2028-02-20");
      const biDays = collectCandidateDays(d1, d2, "biweekly", []);
      results.biweeklyDates = biDays.map(dayNumToIso);

      // 3. Planification avec blocages stricts, demi-journée et opération collective
      const feriesMap = new Map([["2028-01-18", "Férié test"]]);
      const agentCtx = {
        agentRows: [{
          Nom: "Alice DUPONT",
          Code: "ADU",
          Rythme_Actif: "5 jours (temps plein classique)",
          Quotite_Travail: "100 %",
        }],
      };
      // Demande existante le 2028-02-01 Matin uniquement :
      // - doit autoriser un JTEL Après-midi uniquement
      // - doit bloquer un JTEL Matin uniquement ou Journée entière
      const demRows = [
        {
          Agent: "Alice DUPONT",
          Date_Debut: toDayNum("2028-02-01") * 86400,
          Date_Fin: null,
          Creneau: "Matin uniquement",
          Motif: "CA",
          Statut_Validation: "Validée",
        },
      ];
      // Opération collective le 2028-02-15
      const evRows = [
        {
          Date_Debut: toDayNum("2028-02-15") * 86400,
          Date_Fin: null,
          Creneau: "Journée entière",
          Tout_Le_Service: true,
          Intitule: "Réunion de service",
        },
      ];

      const planFull = planRecurrenceDates({
        agent: "Alice DUPONT",
        debDay: d1,
        finDay: d2,
        freq: "biweekly",
        selectedDows: [],
        creneau: "Journée entière",
        agentCtx,
        feriesMap,
        demRows,
        planRows: [],
        evRows,
      });
      results.planFullReady = planFull.readyDates.map(x => dayNumToIso(x.day));
      results.planFullFeries = planFull.skipped.feries;
      results.planFullExist = planFull.skipped.existants;
      results.planFullEvents = planFull.eventConflicts.map(x => ({ iso: dayNumToIso(x.day), label: x.label }));

      const planAM = planRecurrenceDates({
        agent: "Alice DUPONT",
        debDay: d1,
        finDay: d2,
        freq: "biweekly",
        selectedDows: [],
        creneau: "Après-midi uniquement",
        agentCtx,
        feriesMap,
        demRows,
        planRows: [],
        evRows,
      });
      results.planAMReady = planAM.readyDates.map(x => dayNumToIso(x.day));

      // 4. buildRecurrenceActions : écriture atomique BulkAddRecord + inclusion sélective d'événement + pas de Statut_Validation forcé
      window.grist = {
        docApi: {
          fetchTable: async function(name) {
            if (name === "Demandes_Periodes") {
              return {
                id: [1],
                Agent: ["Alice DUPONT"],
                Date_Debut: [toDayNum("2028-02-01") * 86400],
                Date_Fin: [null],
                Creneau: ["Matin uniquement"],
                Motif: ["CA"],
                Statut_Validation: ["Validée"],
              };
            }
            if (name === "Evenements_Collectifs") {
              return {
                id: [10],
                Date_Debut: [toDayNum("2028-02-15") * 86400],
                Date_Fin: [null],
                Creneau: ["Journée entière"],
                Tout_Le_Service: [true],
                Agents_Concernes: [null],
                Intitule: ["Réunion de service"],
              };
            }
            return { id: [] };
          },
        },
      };

      const builtWithEv = await buildRecurrenceActions(
        "Alice DUPONT", d1, d2, [], "Journée entière", "TT_FLOT", "Télétravail fixe",
        agentCtx, feriesMap, { freq: "biweekly", includedEventDays: [toDayNum("2028-02-15")] }
      );
      results.actionCount = builtWithEv.actions.length;
      results.actionType = builtWithEv.actions[0][0];
      results.actionTable = builtWithEv.actions[0][1];
      results.bulkLen = builtWithEv.actions[0][2].length;
      results.bulkCols = Object.keys(builtWithEv.actions[0][3]);
      results.createdDates = builtWithEv.createdDates;

      const builtCa = await buildRecurrenceActions(
        "Alice DUPONT", d1, d2, [], "Journée entière", "CA", "Congés fractionnés",
        agentCtx, feriesMap, { freq: "biweekly", includedEventDays: [] }
      );
      results.caActionType = builtCa.actions[0][0];
      results.caMotif = builtCa.actions[0][3].Motif_Conge;
      results.caCols = Object.keys(builtCa.actions[0][3]);
      results.caCreatedDates = builtCa.createdDates;

      document.getElementById("out").textContent = JSON.stringify(results);
    })();
    """
    html_file.write_text(
        "<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'></head><body>"
        "<pre id='out'></pre>"
        f"<script>{COMMON_JS_HELPERS}\n{test_script}</script>"
        "</body></html>",
        encoding="utf-8",
    )

    proc = subprocess.run(
        [chrome_bin, "--headless", "--no-sandbox", "--disable-gpu", "--dump-dom", f"file://{html_file}"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert proc.returncode == 0, proc.stderr
    import re
    m = re.search(r'<pre id="out">(.*?)</pre>', proc.stdout, re.DOTALL)
    assert m is not None, proc.stdout
    res = json.loads(m.group(1))

    assert res["end2028"] == "2028-12-31"
    assert res["endFromFeries"] == "2029-12-31"
    assert res["biweeklyDates"] == ["2028-01-04", "2028-01-18", "2028-02-01", "2028-02-15"]
    assert res["planFullReady"] == ["2028-01-04"]
    assert res["planFullFeries"] == ["18/01/2028"]
    assert res["planFullExist"] == ["01/02/2028"]
    assert res["planFullEvents"] == [{"iso": "2028-02-15", "label": "Réunion de service"}]
    # Demi-journée après-midi autorisée malgré CA le matin !
    assert res["planAMReady"] == ["2028-01-04", "2028-02-01"]
    # BulkAddRecord atomique sans Statut_Validation
    assert res["actionCount"] == 1
    assert res["actionType"] == "BulkAddRecord"
    assert res["actionTable"] == "Demandes_Periodes"
    assert res["bulkLen"] == 2
    assert "Statut_Validation" not in res["bulkCols"]
    assert res["createdDates"] == ["04/01/2028", "15/02/2028"]
    assert res["caActionType"] == "BulkAddRecord"
    assert res["caMotif"] == ["CA"]
    assert "Statut_Validation" not in res["caCols"]
    assert res["caCreatedDates"] == ["04/01/2028"]


def test_suppression_en_lot_tous_motifs_et_acl(tmp_path):
    """Vérifie dans Chromium le filtrage par motif (y compris CAEX et RTT) et les ACL dans Mes saisies."""
    chrome_bin = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome_bin:
        pytest.skip("Navigateur Chromium/Chrome introuvable.")

    ms_spec = generer_widget_mes_saisies()
    assert 'id="bulkDeleteMotif"' in ms_spec["_html"]
    html_file = tmp_path / "test_bulk_delete_all.html"
    test_script = r"""
    (function() {
      const agentCtx = {
        connectedAgent: "Alice DUPONT",
        isManager: false,
        validationCongesActive: true,
      };
      const BULK_DELETABLE_MOTIFS = new Set(["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "TT_FLOT", "ASA", "MO", "CM", "CPAT", "ADOP", "TP"]);
      function filterDeletable(rows, motifFilter) {
        const mf = motifFilter && motifFilter !== "all" ? normalizeMotifCode(motifFilter) : "";
        return rows.filter((r) => {
          if (r.Agent !== agentCtx.connectedAgent) return false;
          const m = normalizeMotifCode(r.Motif || r.Motif_Conge || "");
          if (!BULK_DELETABLE_MOTIFS.has(m)) return false;
          if (mf && m !== mf) return false;
          if (r.Statut_Validation === "Refusée") return false;
          if (!canAgentDeleteDemand(r, agentCtx)) return false;
          return true;
        }).map(r => r.id);
      }

      const sampleRows = [
        { id: 1, Agent: "Alice DUPONT", Motif: "TT_FLOT", Motif_Conge: "TT_FLOT", Type_Demande: "Activité", Statut_Validation: "Validée", Date_Debut: toDayNum("2028-05-03") * 86400 },
        { id: 2, Agent: "Alice DUPONT", Motif: "CA", Motif_Conge: "CA", Type_Demande: "Congé", Statut_Validation: "Validée", Date_Debut: toDayNum("2028-05-04") * 86400 },
        { id: 3, Agent: "Alice DUPONT", Motif: "CA", Motif_Conge: "CA", Type_Demande: "Congé", Statut_Validation: "En attente", Date_Debut: toDayNum("2028-05-05") * 86400 },
        { id: 4, Agent: "Alice DUPONT", Motif: "RTT", Motif_Conge: "RTT", Type_Demande: "Congé", Statut_Validation: "En attente", Date_Debut: toDayNum("2028-05-06") * 86400 },
        { id: 5, Agent: "Alice DUPONT", Motif: "Police", Activite_Libre: "Police", Type_Demande: "Activité", Statut_Validation: "Validée", Date_Debut: toDayNum("2028-05-07") * 86400 },
        { id: 6, Agent: "Alice DUPONT", Motif: "CAEX", Motif_Conge: "CAEX", Type_Demande: "Congé", Statut_Validation: "En attente", Date_Debut: toDayNum("2028-05-08") * 86400 },
      ];

      const out = {
        allIds: filterDeletable(sampleRows, "all"),
        caIds: filterDeletable(sampleRows, "CA"),
        caexIds: filterDeletable(sampleRows, "CAEX"),
        ttFlotIds: filterDeletable(sampleRows, "TT_FLOT"),
        rttIds: filterDeletable(sampleRows, "RTT"),
      };
      document.getElementById("out").textContent = JSON.stringify(out);
    })();
    """
    html_file.write_text(
        "<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'></head><body>"
        "<pre id='out'></pre>"
        f"<script>{COMMON_JS_HELPERS}\n{test_script}</script>"
        "</body></html>",
        encoding="utf-8",
    )
    proc = subprocess.run(
        [chrome_bin, "--headless", "--no-sandbox", "--disable-gpu", "--dump-dom", f"file://{html_file}"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert proc.returncode == 0, proc.stderr
    import re
    m = re.search(r'<pre id="out">(.*?)</pre>', proc.stdout, re.DOTALL)
    assert m is not None, proc.stdout
    res = json.loads(m.group(1))
    # id 2 (CA Validée) doit être protégé par canAgentDeleteDemand ; id 5 (Police) n'est pas un motif congé/absence
    assert res["allIds"] == [1, 3, 4, 6]
    assert res["caIds"] == [3]
    assert res["caexIds"] == [6]
    assert res["ttFlotIds"] == [1]
    assert res["rttIds"] == [4]


def test_jtel_annee_deduite_de_table_planning():
    """Vérifie que l'année du 31 décembre est déduite de Planning (sans getFullYear) pour supporter N+1."""
    from widgets.formulaire_html import COMMON_JS_HELPERS

    assert "loadPlanningYear" in COMMON_JS_HELPERS
    assert 'fetchTable("Planning")' in COMMON_JS_HELPERS
    m_fn = re.search(r"function detectDefaultYearEndIso\b.*?^}", COMMON_JS_HELPERS, re.DOTALL | re.MULTILINE)
    assert m_fn is not None
    assert "getFullYear" not in m_fn.group(0)
    assert "getUTCFullYear" not in m_fn.group(0)

    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js requis pour exécuter le test JS.")

    js_probe = r"""
const fs = require("fs");
"""
    # Extraire COMMON_JS_HELPERS et tester detectDefaultYearEndIso avec planningYear="2028"
    script = f"""
global.grist = {{ docApi: {{ fetchTable: async () => ({{ Date: ["2028-01-01"] }}) }} }};
{COMMON_JS_HELPERS}
(async () => {{
  const y = await loadPlanningYear();
  const endFromPlan = detectDefaultYearEndIso("", null, y);
  const endFromStart = detectDefaultYearEndIso("2029-02-05", null, null);
  console.log(JSON.stringify({{ y, endFromPlan, endFromStart }}));
}})();
"""
    res = subprocess.run([node_bin, "-e", script], capture_output=True, text=True, check=True)
    data = json.loads(res.stdout.strip())
    assert data["y"] == "2028"
    assert data["endFromPlan"] == "2028-12-31"
    assert data["endFromPlan"] == "2028-12-31"
    assert data["endFromStart"] in ("2028-12-31", "2029-12-31")
