# -*- coding: utf-8 -*-
"""Tests unitaires du widget gestionnaire '🗂️ Historique des saisies'."""

import os
import re
import shutil
import subprocess
import sys

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

from config import PLANNING_ANNEE
from widgets.historique_gestionnaires_html import generer_widget_historique_gestionnaires


def _find_chrome_bin():
    """Localise Chrome ou Edge headless sur Linux ou Windows."""
    for name in ("google-chrome", "chromium", "chromium-browser", "chrome", "msedge"):
        found = shutil.which(name)
        if found:
            return found
    local_app_data = os.environ.get("LOCALAPPDATA", "")
    candidates = [
        r"C:\Program Files\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Google\Chrome\Application\chrome.exe",
        r"C:\Program Files (x86)\Microsoft\Edge\Application\msedge.exe",
        r"C:\Program Files\Microsoft\Edge\Application\msedge.exe",
    ]
    if local_app_data:
        candidates.append(os.path.join(local_app_data, r"Google\Chrome\Application\chrome.exe"))
    for path in candidates:
        if os.path.exists(path):
            return path
    return None


def test_widget_historique_gestionnaires_structure():
    """Vérifie les filtres, la détection des chevauchements et l'absence de confirm natif."""
    spec = generer_widget_historique_gestionnaires()
    html = spec["_html"]
    js = spec["_js"]

    assert "🗂️ Historique des saisies" in html
    assert 'id="histOverlapOnly"' in html
    assert 'id="btnExportCsv"' in html
    assert 'id="hgSelectAll"' in html
    assert 'id="hgBulkBar"' in html
    assert 'id="btnBulkClear"' in html
    assert 'id="btnBulkDelete"' in html
    assert 'id="hgBulkBackdrop"' in html
    assert 'id="hgBulkBtnConfirm"' in html
    assert "hg-sort-ind" in html
    assert 'aria-sort="descending"' in html
    assert 'aria-sort="none"' in html
    assert "computeOverlapIds" in js
    assert "BulkRemoveRecord" in js
    assert "Acces_Gestionnaires" in js
    assert "window.confirm(" not in js
    assert "confirm(" not in js
    assert "alert(" not in js
    assert "onclick=" not in html
    assert "onclick=" not in js
    assert " & " not in html


def test_widget_historique_gestionnaires_chevauchements_chrome(tmp_path):
    """Vérifie le repérage et le filtrage des chevauchements dans Chrome headless."""
    chrome_bin = _find_chrome_bin()
    if not chrome_bin:
        pytest.skip("Navigateur Chromium/Chrome introuvable.")

    annee = PLANNING_ANNEE
    spec = generer_widget_historique_gestionnaires()
    html_clean = spec["_html"].replace('<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>', "")
    test_html = tmp_path / "test_hist_ges.html"

    harness = f"""
<pre id="testResults"></pre>
<script>
const out = [];
window.addEventListener("error", (e) => out.push("JS_ERR=" + e.message));
const tsUtc = (iso) => Date.parse(iso + "T00:00:00Z") / 1000;
window.grist = {{
  ready() {{}},
  onRecords() {{}},
  docApi: {{
    async fetchTable(name) {{
      if (name === "Acces_Gestionnaires") return {{ id: [1], Titre: ["G"] }};
      if (name === "Agents") return {{ id: [1], Nom: ["Claire BERNARD"], Code: ["CB"], Actif: [true], Est_Gestionnaire: [true], Est_Connecte: [true] }};
      if (name === "Planning_HTML") return {{ id: [1], Referentiel_UI_JSON: [JSON.stringify({{ types_evenements: [{{ id: 3, Nom: "Réunion" }}] }})] }};
      if (name === "Demandes_Periodes") {{
        return {{
          id: [7, 8, 9],
          Agent: ["Claire BERNARD", "Claire BERNARD", "Claire BERNARD"],
          Auteur_de_la_saisie: ["Claire BERNARD", "Claire BERNARD", "Claire BERNARD"],
          Type_Demande: ["Congé", "Activité", "Congé"],
          Date_Debut: [tsUtc("{annee}-04-05"), tsUtc("{annee}-04-06"), tsUtc("{annee}-06-10")],
          Date_Fin: [tsUtc("{annee}-04-07"), null, null],
          Creneau: ["Journée entière", "Matin uniquement", "Journée entière"],
          Motif_Conge: ["CA", "", "RT"],
          Activite_Libre: ["", "Réunion", ""],
          Motif: ["CA", "Réunion", "RT"],
          Statut_Validation: ["Validée", "Validée", "Validée"],
          Annulation_Demandee: [false, false, false],
          Inclure_WE_Feries: [false, false, false],
          Commentaire: ["", "", ""],
          Motif_Refus: ["", "", ""],
          Date_de_saisie: [1800000000, 1800001000, 1800002000],
        }};
      }}
      throw new Error("Unexpected " + name);
    }},
    async applyUserActions() {{}},
  }},
}};
</script>
<script>
{spec["_js"]}
</script>
<script>
(async () => {{
  await new Promise(r => setTimeout(r, 120));
  const rowDates = () => Array.from(document.querySelectorAll("#hgTbody tr")).map(tr => tr.children[5].textContent.trim()).join("|");
  const thSaisie = document.querySelector('th[data-sort="dateSaisie"]');
  const thDebut = document.querySelector('th[data-sort="dateDebut"]');
  out.push("INIT_SAISIE=" + thSaisie.classList.contains("is-sorted") + "|" + thSaisie.getAttribute("aria-sort") + "|" + thSaisie.querySelector(".hg-sort-ind").textContent);
  out.push("INIT_DEBUT=" + thDebut.classList.contains("is-sorted") + "|" + thDebut.getAttribute("aria-sort") + "|" + thDebut.querySelector(".hg-sort-ind").textContent);
  out.push("ALL_ROWS=" + document.querySelectorAll("#hgTbody tr").length);
  out.push("OV_BADGE=" + document.getElementById("hgOverlapBadge").textContent);
  thDebut.click();
  out.push("DEB_DESC_TH=" + thDebut.classList.contains("is-sorted") + "|" + thDebut.getAttribute("aria-sort") + "|" + thDebut.querySelector(".hg-sort-ind").textContent);
  out.push("DEB_DESC_SAISIE=" + thSaisie.getAttribute("aria-sort") + "|" + thSaisie.querySelector(".hg-sort-ind").textContent);
  out.push("DEB_DESC_DATES=" + rowDates());
  thDebut.click();
  out.push("DEB_ASC_TH=" + thDebut.getAttribute("aria-sort") + "|" + thDebut.querySelector(".hg-sort-ind").textContent);
  out.push("DEB_ASC_DATES=" + rowDates());
  document.getElementById("histOverlapOnly").click();
  out.push("OV_FILTERED=" + document.querySelectorAll("#hgTbody tr").length);
  document.getElementById("testResults").textContent = out.join("\\n");
}})();
</script>
"""
    test_html.write_text(html_clean.replace("</body>", harness + "\n</body>"), encoding="utf-8")
    res = subprocess.run(
        [
            chrome_bin,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--virtual-time-budget=2000",
            "--dump-dom",
            test_html.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=15,
        check=True,
    )
    m = re.search(r'<pre id="testResults">(.*?)</pre>', res.stdout, re.DOTALL)
    assert m is not None
    txt = m.group(1)
    assert "JS_ERR=" not in txt, txt
    assert "INIT_SAISIE=true|descending|▼" in txt
    assert "INIT_DEBUT=false|none|↕" in txt
    assert "ALL_ROWS=3" in txt
    assert "2 en chevauchement" in txt
    assert "DEB_DESC_TH=true|descending|▼" in txt
    assert "DEB_DESC_SAISIE=none|↕" in txt
    assert f"DEB_DESC_DATES=10/06/{annee}|06/04/{annee}|05/04/{annee} → 07/04/{annee}" in txt
    assert "DEB_ASC_TH=ascending|▲" in txt
    assert f"DEB_ASC_DATES=05/04/{annee} → 07/04/{annee}|06/04/{annee}|10/06/{annee}" in txt
    assert "OV_FILTERED=2" in txt


def test_widget_historique_gestionnaires_selection_et_suppression_lot_chrome(tmp_path):
    """Vérifie la sélection filtrée, Maj+clic, purge, suppression en lot et export CSV."""
    chrome_bin = _find_chrome_bin()
    if not chrome_bin:
        pytest.skip("Navigateur Chromium/Chrome introuvable.")

    annee = PLANNING_ANNEE
    spec = generer_widget_historique_gestionnaires()
    html_clean = spec["_html"].replace('<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>', "")
    test_html = tmp_path / "test_hist_ges_bulk.html"

    harness = f"""
<pre id="testResults"></pre>
<script>
const out = [];
window.addEventListener("error", (e) => out.push("JS_ERR=" + e.message));
const tsUtc = (iso) => Date.parse(iso + "T00:00:00Z") / 1000;
let lastCsvText = "";
const origCreateObjectURL = URL.createObjectURL.bind(URL);
URL.createObjectURL = (blob) => {{
  if (blob && typeof blob.text === "function") {{
    blob.text().then((t) => {{ lastCsvText = t; }});
  }}
  return origCreateObjectURL(blob);
}};
const origAnchorClick = HTMLAnchorElement.prototype.click;
HTMLAnchorElement.prototype.click = function() {{
  if (this.download) return;
  return origAnchorClick.apply(this, arguments);
}};

let rowsDb = [
  {{ id: 10, Agent: "Alice MARTIN", Auteur_de_la_saisie: "Alice MARTIN", Type_Demande: "Congé", Date_Debut: tsUtc("{annee}-04-05"), Date_Fin: tsUtc("{annee}-04-07"), Creneau: "Journée entière", Motif_Conge: "CA", Activite_Libre: "", Motif: "CA", Statut_Validation: "Validée", Annulation_Demandee: false, Inclure_WE_Feries: false, Commentaire: "", Motif_Refus: "", Date_de_saisie: 1800004000 }},
  {{ id: 11, Agent: "Alice MARTIN", Auteur_de_la_saisie: "Alice MARTIN", Type_Demande: "Activité", Date_Debut: tsUtc("{annee}-04-06"), Date_Fin: null, Creneau: "Matin uniquement", Motif_Conge: "", Activite_Libre: "Réunion", Motif: "Réunion", Statut_Validation: "Validée", Annulation_Demandee: false, Inclure_WE_Feries: false, Commentaire: "", Motif_Refus: "", Date_de_saisie: 1800003000 }},
  {{ id: 12, Agent: "Bob DUPONT", Auteur_de_la_saisie: "Bob DUPONT", Type_Demande: "Congé", Date_Debut: tsUtc("{annee}-05-10"), Date_Fin: null, Creneau: "Journée entière", Motif_Conge: "RT", Activite_Libre: "", Motif: "RT", Statut_Validation: "En attente", Annulation_Demandee: false, Inclure_WE_Feries: false, Commentaire: "", Motif_Refus: "", Date_de_saisie: 1800002000 }},
  {{ id: 13, Agent: "Claire BERNARD", Auteur_de_la_saisie: "Claire BERNARD", Type_Demande: "Congé", Date_Debut: tsUtc("{annee}-06-15"), Date_Fin: tsUtc("{annee}-06-16"), Creneau: "Journée entière", Motif_Conge: "CA", Activite_Libre: "", Motif: "CA", Statut_Validation: "Refusée", Annulation_Demandee: false, Inclure_WE_Feries: false, Commentaire: "", Motif_Refus: "Effectif", Date_de_saisie: 1800001000 }},
];
const userActions = [];

window.grist = {{
  ready() {{}},
  onRecords() {{}},
  docApi: {{
    async fetchTable(name) {{
      if (name === "Acces_Gestionnaires") return {{ id: [1], Titre: ["G"] }};
      if (name === "Agents") return {{ id: [1, 2, 3], Nom: ["Alice MARTIN", "Bob DUPONT", "Claire BERNARD"], Code: ["AM", "BD", "CB"], Actif: [true, true, true], Est_Gestionnaire: [true, true, true], Est_Connecte: [true, true, true] }};
      if (name === "Planning_HTML") return {{ id: [1], Referentiel_UI_JSON: [JSON.stringify({{ types_evenements: [{{ id: 3, Nom: "Réunion" }}] }})] }};
      if (name === "Demandes_Periodes") {{
        const cols = {{ id: [], Agent: [], Auteur_de_la_saisie: [], Type_Demande: [], Date_Debut: [], Date_Fin: [], Creneau: [], Motif_Conge: [], Activite_Libre: [], Motif: [], Statut_Validation: [], Annulation_Demandee: [], Inclure_WE_Feries: [], Commentaire: [], Motif_Refus: [], Date_de_saisie: [] }};
        for (const r of rowsDb) {{
          for (const k of Object.keys(cols)) cols[k].push(r[k]);
        }}
        return cols;
      }}
      throw new Error("Unexpected " + name);
    }},
    async applyUserActions(actions) {{
      userActions.push(actions);
      for (const act of actions) {{
        if (act[0] === "RemoveRecord" && act[1] === "Demandes_Periodes") {{
          rowsDb = rowsDb.filter(r => r.id !== act[2]);
        }} else if (act[0] === "BulkRemoveRecord" && act[1] === "Demandes_Periodes") {{
          const toDel = new Set(act[2]);
          rowsDb = rowsDb.filter(r => !toDel.has(r.id));
        }}
      }}
    }},
  }},
}};
</script>
<script>
{spec["_js"]}
</script>
<script>
(async () => {{
  const wait = (ms) => new Promise(r => setTimeout(r, ms));
  await wait(120);

  const selectAll = document.getElementById("hgSelectAll");
  const bulkBar = document.getElementById("hgBulkBar");
  const bulkCount = document.getElementById("hgBulkCount");
  const btnBulkDelete = document.getElementById("btnBulkDelete");
  const cbById = (id) => document.querySelector('input.hg-row-cb[data-id="' + id + '"]');

  out.push("INIT_BAR_HIDDEN=" + bulkBar.classList.contains("hidden"));

  // 1. Sélection partielle + état indeterminate + classe hg-row-selected
  cbById(10).click();
  out.push("PARTIAL_INDET=" + selectAll.indeterminate + "|" + selectAll.checked);
  out.push("ROW10_SELECTED_CLS=" + cbById(10).closest("tr").classList.contains("hg-row-selected"));
  out.push("BAR_TEXT=" + bulkCount.textContent + "|" + btnBulkDelete.textContent);

  // 2. Maj + clic de 10 vers 12 (sélectionne 10, 11, 12)
  const evShift = new MouseEvent("click", {{ bubbles: true, cancelable: true, shiftKey: true }});
  cbById(12).dispatchEvent(evShift);
  out.push("SHIFT_COUNT=" + bulkCount.textContent);

  // 3. Tri de colonne : conserve les lignes cochées
  document.querySelector('th[data-sort="agent"]').click();
  out.push("AFTER_SORT=" + bulkCount.textContent + "|" + cbById(10).checked + "|" + cbById(11).checked + "|" + cbById(12).checked);

  // 4. Filtre par agent Alice MARTIN : purge 12 hors filtre
  const agentFilter = document.getElementById("histAgentFilter");
  agentFilter.value = "Alice MARTIN";
  agentFilter.dispatchEvent(new Event("change", {{ bubbles: true }}));
  out.push("AFTER_FILTER_ALICE=" + bulkCount.textContent + "|" + selectAll.checked + "|" + selectAll.indeterminate);

  // 5. Tout désélectionner puis sélection globale limitée aux lignes filtrées (Alice uniquement)
  document.getElementById("btnBulkClear").click();
  out.push("AFTER_CLEAR=" + bulkBar.classList.contains("hidden"));
  selectAll.checked = true;
  selectAll.dispatchEvent(new Event("change", {{ bubbles: true }}));
  out.push("SELECT_ALL_ALICE=" + bulkCount.textContent);

  // Retour tous agents : seuls 10 et 11 doivent être cochés (12 et 13 non cochés)
  agentFilter.value = "";
  agentFilter.dispatchEvent(new Event("change", {{ bubbles: true }}));
  out.push("BACK_ALL_AGENTS=" + bulkCount.textContent + "|" + cbById(12).checked + "|" + cbById(13).checked + "|" + selectAll.indeterminate);

  // 6. Export CSV : vérifie absence de colonne sélection et présence des 13 colonnes métier
  document.getElementById("btnExportCsv").click();
  await wait(50);
  const csvFirstLine = lastCsvText.replace(/^\\uFEFF/, "").split(/\\r?\\n/)[0];
  out.push("CSV_HEADER=" + csvFirstLine);

  // 7. Suppression unitaire d'une ligne cochée (11) retire son ID de la sélection
  document.querySelector('button[data-act="ask-del"][data-id="11"]').click();
  document.querySelector('button[data-act="confirm-del"][data-id="11"]').click();
  await wait(80);
  out.push("AFTER_UNIT_DEL=" + bulkCount.textContent + "|" + document.getElementById("hgCountBadge").textContent);

  // 8. Re-cocher 12 pour tester la modale de confirmation (agents + dates extrêmes) et Escape
  cbById(12).click();
  btnBulkDelete.click();
  const backdrop = document.getElementById("hgBulkBackdrop");
  out.push("MODAL_OPEN=" + backdrop.classList.contains("open"));
  out.push("MODAL_SUMMARY=" + document.getElementById("hgBulkSummary").textContent.replace(/\\s+/g, " ").trim());
  document.dispatchEvent(new KeyboardEvent("keydown", {{ key: "Escape", bubbles: true }}));
  out.push("MODAL_AFTER_ESC=" + backdrop.classList.contains("open"));

  // 9. Réouverture et confirmation BulkRemoveRecord
  btnBulkDelete.click();
  document.getElementById("hgBulkBtnConfirm").click();
  await wait(100);
  const lastAct = userActions[userActions.length - 1][0];
  out.push("BULK_ACT=" + JSON.stringify(lastAct));
  out.push("AFTER_BULK_BAR_HIDDEN=" + bulkBar.classList.contains("hidden"));
  out.push("AFTER_BULK_BADGES=" + document.getElementById("hgCountBadge").textContent + "|" + document.getElementById("hgOverlapBadge").classList.contains("hidden"));
  out.push("AFTER_BULK_BANNER=" + document.getElementById("hgBanner").textContent);

  document.getElementById("testResults").textContent = out.join("\\n");
}})();
</script>
"""
    test_html.write_text(html_clean.replace("</body>", harness + "\n</body>"), encoding="utf-8")
    res = subprocess.run(
        [
            chrome_bin,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--virtual-time-budget=3000",
            "--dump-dom",
            test_html.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=20,
        check=True,
    )
    m = re.search(r'<pre id="testResults">(.*?)</pre>', res.stdout, re.DOTALL)
    assert m is not None
    txt = m.group(1)
    assert "JS_ERR=" not in txt, txt
    assert "INIT_BAR_HIDDEN=true" in txt
    assert "PARTIAL_INDET=true|false" in txt
    assert "ROW10_SELECTED_CLS=true" in txt
    assert "BAR_TEXT=1 saisie(s) sélectionnée(s)|Supprimer la sélection (1)" in txt
    assert "SHIFT_COUNT=3 saisie(s) sélectionnée(s)" in txt
    assert "AFTER_SORT=3 saisie(s) sélectionnée(s)|true|true|true" in txt
    assert "AFTER_FILTER_ALICE=2 saisie(s) sélectionnée(s)|true|false" in txt
    assert "AFTER_CLEAR=true" in txt
    assert "SELECT_ALL_ALICE=2 saisie(s) sélectionnée(s)" in txt
    assert "BACK_ALL_AGENTS=2 saisie(s) sélectionnée(s)|false|false|true" in txt
    assert 'CSV_HEADER="ID";"Date de saisie";"Auteur";"Agent";"Type";"Date début";"Date fin";"Créneau";"Motif";"Statut";"Chevauchement";"Commentaire";"Motif de refus"' in txt
    assert "AFTER_UNIT_DEL=1 saisie(s) sélectionnée(s)|3 saisies" in txt
    assert "MODAL_OPEN=true" in txt
    assert "Nombre de saisies : 2" in txt
    assert "Agent(s) concerné(s) : Alice MARTIN, Bob DUPONT" in txt
    assert f"Dates extrêmes : 05/04/{annee} → 10/05/{annee}" in txt
    assert "MODAL_AFTER_ESC=false" in txt
    assert 'BULK_ACT=["BulkRemoveRecord","Demandes_Periodes",[10,12]]' in txt
    assert "AFTER_BULK_BAR_HIDDEN=true" in txt
    assert "AFTER_BULK_BADGES=1 saisie|true" in txt
    assert "AFTER_BULK_BANNER=2 saisies supprimées." in txt
