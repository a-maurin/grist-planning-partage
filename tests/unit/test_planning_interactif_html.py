# -*- coding: utf-8 -*-
"""Tests unitaires ciblés du widget planning interactif (arbitrage direct et JOP/TP automatiques)."""

import datetime
import json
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
from widgets.formule_aide_legende import FORMULE_AIDE_LEGENDE_HTML
from widgets.planning_interactif_html import generer_widget_planning_interactif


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


def _run_chrome_test(tmp_path, filename, harness_js, widget_kwargs=None):
    """Exécute le widget planning interactif dans Chrome/Edge headless avec un harnais JS."""
    chrome_bin = _find_chrome_bin()
    if not chrome_bin:
        pytest.skip("Navigateur Chrome/Chromium/Edge headless introuvable.")

    spec = generer_widget_planning_interactif(**(widget_kwargs or {}))
    html_clean = spec["_html"].replace('<script src="https://docs.getgrist.com/grist-plugin-api.js"></script>', "")
    injection = (
        '<pre id="testResults"></pre>\n'
        f"<script>\n{harness_js}\n</script>\n"
        f"<script>\n{spec['_js']}\n</script>\n"
        "</body>"
    )
    test_html = tmp_path / filename
    test_html.write_text(html_clean.replace("</body>", injection), encoding="utf-8")

    res = subprocess.run(
        [
            chrome_bin,
            "--headless=new",
            "--no-sandbox",
            "--disable-gpu",
            "--virtual-time-budget=3500",
            "--dump-dom",
            test_html.resolve().as_uri(),
        ],
        capture_output=True,
        text=True,
        encoding="utf-8",
        errors="replace",
        timeout=25,
    )
    assert res.returncode == 0, f"Échec navigateur headless : {res.stderr[-500:]}"
    m = re.search(r'<pre id="testResults">(.*?)</pre>', res.stdout, re.DOTALL)
    assert m is not None, "Bloc #testResults absent du DOM."
    return m.group(1)


def test_arbitrage_direct_structure_securite_et_payloads():
    """Vérifie les contrôles d'arbitrage gestionnaire, la garde isManager, les payloads et l'absence de onclick."""
    spec = generer_widget_planning_interactif()
    html = spec["_html"]
    js = spec["_js"]

    assert "onclick=" not in html.lower()
    assert "onclick=" not in js.lower()
    assert ".pi-exist-multiday-warn" in html
    assert ".pi-exist-refus-box" in html

    for marker in (
        "const isManager = Boolean(agentCtx.isManager);",
        'const canArbitratePending = isManager && !isMask && statut === "En attente";',
        'const canArbitrateAnnul = isManager && !isMask && statut === "Validée" && r.Annulation_Demandee === true;',
        "pi-exist-multiday-warn",
        'data-exist-action="arb-validate"',
        'data-exist-action="arb-ask-refuse"',
        'data-exist-action="arb-ask-confirm-annul"',
        'data-exist-action="arb-keep-leave"',
        "submit-refuse",
        "submit-confirm-annul",
        "cancel-refuse",
        "if (!agentCtx.isManager || arbitratingDemandId !== null) return;",
        'Statut_Validation: "Validée", Motif_Refus: "", Annulation_Demandee: false',
        'Statut_Validation: "Refusée", Motif_Refus: motifText, Annulation_Demandee: false',
        'Motif_Refus: motifText || "Annulation confirmée à la demande de l\'agent"',
        "newFields = { Annulation_Demandee: false };",
        "persistCurrentScrollAnchor({ lockForSubmit: true });",
    ):
        assert marker in js, f"Marqueur attendu absent du JS : {marker}"


def test_arbitrage_direct_dom_gestionnaire_vs_agent(tmp_path):
    """Vérifie le rendu DOM et les payloads d'arbitrage (gestionnaire vs agent non gestionnaire) avec Chrome."""
    annee = PLANNING_ANNEE

    def _run_arb_scenario(name, is_manager):
        ts_debut = int(datetime.datetime(annee, 4, 15, 0, 0, tzinfo=datetime.timezone.utc).timestamp())
        ts_fin_multi = int(datetime.datetime(annee, 4, 17, 0, 0, tzinfo=datetime.timezone.utc).timestamp())
        iso_deb = f"{annee}-04-15"
        planning_html = (
            '<div class="planning-wrap"><div class="planning-scroll">'
            '<table class="planning-table"><thead><tr>'
            '<th class="col-date">Date</th><th class="col-eff">Effectif</th><th class="col-ops">Opérations</th>'
            '<th class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-agent-code="AM">AM</th>'
            '</tr></thead><tbody>'
            f'<tr class="row-work" data-date="{iso_deb}" id="day-{iso_deb}">'
            '<td class="col-date">Jeu. 15/04</td><td class="col-eff"><span class="badge-ok">10</span></td>'
            f'<td class="col-ops" data-ops="1" data-date="{iso_deb}">-</td>'
            f'<td class="col-agent" data-brigade="Site Nord" data-date="{iso_deb}" data-agent="Alice MARTIN" data-agent-code="AM"></td>'
            '</tr>'
            '</tbody></table></div></div>'
        )
        harness = f"""
const PLANNING_HTML = {json.dumps(planning_html)};
const appliedCalls = [];
let demandsState = {{
  id: [101, 102, 103],
  Agent: ["Alice MARTIN", "Alice MARTIN", "Alice MARTIN"],
  Date_Debut: [{ts_debut}, {ts_debut}, {ts_debut}],
  Date_Fin: [{ts_fin_multi}, {ts_debut}, {ts_debut}],
  Creneau: ["Journée entière", "Matin uniquement", "Après-midi uniquement"],
  Motif_Conge: ["CA", "ST", "RT"],
  Activite_Libre: ["", "", ""],
  Motif: ["CA", "ST", "RT"],
  Type_Demande: ["Congé", "WE / Férié", "Congé"],
  Statut_Validation: ["En attente", "En attente", "Validée"],
  Inclure_WE_Feries: [false, false, false],
  Commentaire: ["", "", ""],
  Annulation_Demandee: [false, false, true],
}};
window.grist = {{
  ready() {{}},
  onRecords() {{}},
  docApi: {{
    async fetchTable(tbl) {{
      if (tbl === "Agents") {{
        return {{
          id: [1], Nom: ["Alice MARTIN"], Code: ["AM"], Actif: [true],
          Est_Gestionnaire: [{"true" if is_manager else "false"}],
          Est_Connecte: [true], Validation_Conges_Active: [true],
        }};
      }}
      if (tbl === "Jours_Feries") return {{ id: [], Date: [], Nom: [] }};
      if (tbl === "Types_Evenements") return {{ id: [1], Nom: ["Réunion"] }};
      if (tbl === "Demandes_Periodes") return demandsState;
      if (tbl === "Evenements_Collectifs") return {{ id: [], Type_Evenement: [], Intitule: [], Date_Debut: [], Date_Fin: [], Creneau: [], Tout_Le_Service: [], Agents_Concernes: [] }};
      if (tbl === "Planning_HTML") return {{ id: [1], Html: [PLANNING_HTML], Referentiel_UI_JSON: [""] }};
      throw new Error("Unexpected table " + tbl);
    }},
    async applyUserActions(actions) {{
      appliedCalls.push(actions);
      return null;
    }},
  }},
}};

setTimeout(async () => {{
  const out = [];
  try {{
    const cell = document.querySelector('#planningMount td.col-agent[data-date="{iso_deb}"][data-agent="Alice MARTIN"]');
    cell.click();
    await new Promise((r) => setTimeout(r, 40));

    const listEl = document.getElementById("existingDemandsList");
    const arbButtons = Array.from(listEl.querySelectorAll('button[data-exist-action^="arb-"]'));
    out.push("ARB_BTN_COUNT=" + arbButtons.length);
    out.push("MULTIDAY_WARN_COUNT=" + listEl.querySelectorAll(".pi-exist-multiday-warn").length);
    out.push("MULTIDAY_WARN_TEXT=" + (listEl.querySelector(".pi-exist-multiday-warn") ? listEl.querySelector(".pi-exist-multiday-warn").textContent : ""));

    if (arbButtons.length > 0) {{
      const scrollEl = document.querySelector('#planningMount .planning-scroll');
      scrollEl.scrollTop = 123;
      const btnVal = listEl.querySelector('button[data-exist-action="arb-validate"][data-id="101"]');
      btnVal.click();
      await new Promise((r) => setTimeout(r, 40));

      const btnAskRef = listEl.querySelector('button[data-exist-action="arb-ask-refuse"][data-id="102"]');
      btnAskRef.click();
      await new Promise((r) => setTimeout(r, 20));
      const inpRef = listEl.querySelector('input[data-refus-input-id="102"]');
      inpRef.value = "Effectif insuffisant";
      listEl.querySelector('button[data-exist-action="submit-refuse"][data-id="102"]').click();
      await new Promise((r) => setTimeout(r, 40));

      const btnKeep = listEl.querySelector('button[data-exist-action="arb-keep-leave"][data-id="103"]');
      btnKeep.click();
      await new Promise((r) => setTimeout(r, 40));

      const btnAskAnnul = listEl.querySelector('button[data-exist-action="arb-ask-confirm-annul"][data-id="103"]');
      btnAskAnnul.click();
      await new Promise((r) => setTimeout(r, 20));
      listEl.querySelector('button[data-exist-action="submit-confirm-annul"][data-id="103"]').click();
      await new Promise((r) => setTimeout(r, 40));

      const anchor = JSON.parse(window.sessionStorage.getItem("planning_partage_scroll_anchor_v1") || "null");
      out.push("SCROLL_ANCHOR_SAVED=" + Boolean(anchor));
      out.push("CALLS=" + JSON.stringify(appliedCalls));
    }}
  }} catch (err) {{
    out.push("CATCH_ERROR=" + (err && err.message ? err.message : String(err)));
  }}
  document.getElementById("testResults").textContent = out.join("\\n");
}}, 80);
"""
        return _run_chrome_test(
            tmp_path,
            f"test_pi_arb_{name}.html",
            harness,
            widget_kwargs={"agents_choices": ["Alice MARTIN"], "sites_noms": ["Site Nord"], "annee": annee},
        )

    out_agent = _run_arb_scenario("agent", is_manager=False)
    assert "CATCH_ERROR=" not in out_agent
    assert "ARB_BTN_COUNT=0" in out_agent
    assert "MULTIDAY_WARN_COUNT=0" in out_agent

    out_mgr = _run_arb_scenario("manager", is_manager=True)
    assert "CATCH_ERROR=" not in out_mgr
    assert "ARB_BTN_COUNT=6" in out_mgr
    assert "MULTIDAY_WARN_COUNT=1" in out_mgr
    assert "du 15/04 au 17/04" in out_mgr
    assert "SCROLL_ANCHOR_SAVED=true" in out_mgr
    calls_line = next(l for l in out_mgr.splitlines() if l.startswith("CALLS="))
    calls = json.loads(calls_line[len("CALLS="):])
    assert calls[0] == [["UpdateRecord", "Demandes_Periodes", 101, {"Statut_Validation": "Validée", "Motif_Refus": "", "Annulation_Demandee": False}]]
    assert calls[1] == [["UpdateRecord", "Demandes_Periodes", 102, {"Statut_Validation": "Refusée", "Motif_Refus": "Effectif insuffisant", "Annulation_Demandee": False}]]
    assert calls[2] == [["UpdateRecord", "Demandes_Periodes", 103, {"Annulation_Demandee": False}]]
    assert calls[3] == [["UpdateRecord", "Demandes_Periodes", 103, {"Statut_Validation": "Refusée", "Annulation_Demandee": False, "Motif_Refus": "Annulation confirmée à la demande de l'agent"}]]


def test_clarification_annulation_jop_tp_et_aide_legende(tmp_path):
    """Vérifie la clarification JOP/TP dans Aide et légende et dans le panneau latéral Chrome headless."""
    assert "Un JOP ou un temps partiel issu de votre rythme automatique ne se supprime pas comme une saisie manuelle" in FORMULE_AIDE_LEGENDE_HTML
    assert "annulation ponctuelle" in FORMULE_AIDE_LEGENDE_HTML

    annee = PLANNING_ANNEE
    # 2027-03-09 = Mardi, 2027-03-10 = Mercredi, 2027-03-11 = Jeudi, 2027-03-15 = Lundi, 2027-03-23 = Mardi
    iso_mardi = f"{annee}-03-09"
    iso_mercredi = f"{annee}-03-10"
    iso_jeudi = f"{annee}-03-11"
    iso_lundi = f"{annee}-03-15"
    iso_mixte = f"{annee}-03-23"

    planning_html = (
        '<div class="planning-wrap"><div class="planning-scroll">'
        '<table class="planning-table"><thead><tr>'
        '<th class="col-date">Date</th><th class="col-eff">Effectif</th><th class="col-ops">Opérations</th>'
        '<th class="col-agent" data-brigade="Site Nord" data-agent="Alice MARTIN" data-agent-code="AM">AM</th>'
        '</tr></thead><tbody>'
        f'<tr class="row-work" data-date="{iso_mardi}"><td class="col-date">Mar 09/03</td><td class="col-eff">2</td><td class="col-ops" data-ops="1" data-date="{iso_mardi}">-</td><td class="col-agent" data-brigade="Site Nord" data-date="{iso_mardi}" data-agent="Alice MARTIN">1/2 TP</td></tr>'
        f'<tr class="row-work" data-date="{iso_mercredi}"><td class="col-date">Mer 10/03</td><td class="col-eff">2</td><td class="col-ops" data-ops="1" data-date="{iso_mercredi}">-</td><td class="col-agent" data-brigade="Site Nord" data-date="{iso_mercredi}" data-agent="Alice MARTIN">JOP</td></tr>'
        f'<tr class="row-work" data-date="{iso_jeudi}"><td class="col-date">Jeu 11/03</td><td class="col-eff">2</td><td class="col-ops" data-ops="1" data-date="{iso_jeudi}">-</td><td class="col-agent" data-brigade="Site Nord" data-date="{iso_jeudi}" data-agent="Alice MARTIN"></td></tr>'
        f'<tr class="row-work" data-date="{iso_lundi}"><td class="col-date">Lun 15/03</td><td class="col-eff">2</td><td class="col-ops" data-ops="1" data-date="{iso_lundi}">-</td><td class="col-agent" data-brigade="Site Nord" data-date="{iso_lundi}" data-agent="Alice MARTIN">CA</td></tr>'
        f'<tr class="row-work" data-date="{iso_mixte}"><td class="col-date">Mar 23/03</td><td class="col-eff">2</td><td class="col-ops" data-ops="1" data-date="{iso_mixte}">-</td><td class="col-agent" data-brigade="Site Nord" data-date="{iso_mixte}" data-agent="Alice MARTIN">1/2 TP</td></tr>'
        '</tbody></table></div></div>'
    )
    harness = f"""
const PLANNING_HTML = {json.dumps(planning_html)};
const tsUtc = (iso) => Date.parse(iso + "T00:00:00Z") / 1000;
window.grist = {{
  ready() {{}},
  onRecords() {{}},
  docApi: {{
    async fetchTable(tbl) {{
      if (tbl === "Agents") {{
        return {{
          id: [1], Nom: ["Alice MARTIN"], Code: ["AM"], Actif: [true],
          Est_Gestionnaire: [false], Est_Connecte: [true], Validation_Conges_Active: [true],
          Rythme_Actif: ["4 jours (1 repos par semaine)"], Jour_JOP_Actif: ["Mercredi"],
          Demi_Jour_JOP_Actif: ["Journée entière"],
          Date_Premier_JOP_Actif: [null],
          Quotite_Travail: ["80 %"],
          TP_Jours_Actif: ['["Mardi_M"]'],
        }};
      }}
      if (tbl === "Jours_Feries") return {{ id: [], Date: [], Nom: [] }};
      if (tbl === "Types_Evenements") return {{ id: [3], Nom: ["Réunion"] }};
      if (tbl === "Demandes_Periodes") {{
        return {{
          id: [1],
          Agent: ["Alice MARTIN"],
          Date_Debut: [tsUtc("{iso_lundi}")],
          Date_Fin: [tsUtc("{annee}-03-17")],
          Creneau: ["Journée entière"],
          Motif_Conge: ["CA"],
          Activite_Libre: [""],
          Motif: ["CA"],
          Type_Demande: ["Congé"],
          Statut_Validation: ["Validée"],
          Inclure_WE_Feries: [false],
          Commentaire: [""],
          Annulation_Demandee: [false],
        }};
      }}
      if (tbl === "Evenements_Collectifs") {{
        return {{
          id: [10, 11],
          Titre: ["Réunion de service", "Réunion mixte TP"],
          Type_Evenement: [3, 3],
          Date_Debut: [tsUtc("{iso_jeudi}"), tsUtc("{iso_mixte}")],
          Date_Fin: [tsUtc("{iso_jeudi}"), tsUtc("{iso_mixte}")],
          Creneau: ["Journée entière", "Journée entière"],
          Tout_Le_Service: [true, true],
          Agents_Concernes: [["L"], ["L"]],
          Commentaire: ["", ""],
        }};
      }}
      if (tbl === "Planning_HTML") return {{ id: [1], Html: [PLANNING_HTML], Referentiel_UI_JSON: [""] }};
      throw new Error("Unexpected " + tbl);
    }},
    async applyUserActions() {{ return null; }},
  }},
}};

setTimeout(async () => {{
  const out = [];
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));
  const setDate = (iso) => {{
    const d1 = document.getElementById("dateDebut");
    const d2 = document.getElementById("dateFin");
    d1.value = iso;
    d2.value = "";
    d1.dispatchEvent(new Event("change", {{ bubbles: true }}));
  }};
  try {{
    const peSec = document.getElementById("presenceExceptionnelleSection");
    document.querySelector('#planningMount td.col-agent[data-date="{iso_mercredi}"]').click();
    await wait(50);
    const jopEmpty = document.querySelector("#existingDemandsList .pi-exist-empty");
    out.push("JOP_EMPTY=" + (jopEmpty ? jopEmpty.textContent.trim() : ""));
    out.push("JOP_REASON=" + document.getElementById("presenceExcepReason").textContent.trim());
    out.push("JOP_BTN=" + document.getElementById("btnOpenPresenceExcep").textContent.trim());

    setDate("{iso_mardi}");
    await wait(50);
    out.push("TP_BTN=" + document.getElementById("btnOpenPresenceExcep").textContent.trim());
    const activeTp = document.querySelector("#presenceExcepCreneauGroup .creneau-btn.active");
    out.push("TP_CRENEAU=" + (activeTp ? activeTp.dataset.peCreneau : ""));

    setDate("{iso_mixte}");
    await wait(50);
    out.push("MIXED_VISIBLE=" + (!peSec.classList.contains("hidden")));
    out.push("MIXED_BTN=" + document.getElementById("btnOpenPresenceExcep").textContent.trim());
    const activeMix = document.querySelector("#presenceExcepCreneauGroup .creneau-btn.active");
    out.push("MIXED_CRENEAU=" + (activeMix ? activeMix.dataset.peCreneau : ""));

    setDate("{iso_jeudi}");
    await wait(50);
    out.push("EVENT_BTN=" + document.getElementById("btnOpenPresenceExcep").textContent.trim());

    setDate("{iso_lundi}");
    await wait(50);
    out.push("MULTI_BTN=" + document.getElementById("btnOpenPresenceExcep").textContent.trim());
  }} catch (err) {{
    out.push("CATCH_ERROR=" + (err && err.message ? err.message : String(err)));
  }}
  document.getElementById("testResults").textContent = out.join("\\n");
}}, 80);
"""
    txt = _run_chrome_test(
        tmp_path,
        "test_pi_jop_tp_clarif.html",
        harness,
        widget_kwargs={"agents_choices": ["Alice MARTIN"], "sites_noms": ["Site Nord"], "annee": annee},
    )
    assert "CATCH_ERROR=" not in txt
    assert "rythme automatique" in txt
    assert "aucune saisie manuelle à supprimer" in txt
    assert "Repos JOP automatique" in txt
    assert "annuler ponctuellement" in txt
    assert "JOP_BTN=Annuler ce JOP (déclarer présent)" in txt
    assert "TP_BTN=Annuler ce TP (déclarer présent)" in txt
    assert "TP_CRENEAU=Matin uniquement" in txt
    assert "MIXED_VISIBLE=true" in txt
    assert "MIXED_BTN=Annuler ce TP (déclarer présent)" in txt
    assert "MIXED_CRENEAU=Matin uniquement" in txt
    assert "EVENT_BTN=Déclarer présent ce créneau" in txt
    assert "MULTI_BTN=Déclarer présent ce créneau" in txt
