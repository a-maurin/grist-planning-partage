# -*- coding: utf-8 -*-
"""
Tests unitaires du dispositif PAP (« Prêts à partir ») dans grist-planning-partage.

Couvre :
- Schéma (Permanences_PAP, Planning.Agents_PAP, Synthese.PAP, 26 compteurs Parametres_Synthese) ;
- Formules Grist (Agents_PAP, gristHelper_Compteurs excluant les absences totales) ;
- ACL fail-closed sur Permanences_PAP (OWNER + Est_Encadrant) ;
- Widgets HTML (planning collectif, situation du jour, semainier, arbitrage, ma synthèse) ;
- Export Excel (repli silencieux si Permanences_PAP absente, fond pastel et ligne PAP) ;
- Cycle complet Désigner PAP -> Retirer PAP dans Chrome headless (0/2 -> 1/2 -> 0/2, zéro erreur JS).
"""

import datetime
import json
import os
import re
import sys
from types import SimpleNamespace

import openpyxl
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import configurer_colonnes as cc
import configurer_droits_planning as cdp
import configurer_vues_agents as cva
import creer_planning_partage as cpp
import export_planning_partage as epp
from tests.unit.test_widgets_headless import (
    _run_widget_in_headless_chrome,
    _trouver_navigateur_headless,
)
from widgets.arbitrage_conges_html import generer_widget_arbitrage_conges
from widgets.formule_infobulles import (
    FORMULE_PLANNING_COLLECTIF,
    FORMULE_SITUATION_JOUR_HTML,
)
from widgets.formule_semainier import FORMULE_SEMAINIER_HTML
from widgets.planning_interactif_html import generer_widget_planning_interactif


class _FakeTable:
    def __init__(self, rows):
        self._rows = list(rows)
        self.all = list(rows)

    def lookupRecords(self, **kwargs):
        sort_by = kwargs.pop("sort_by", None)
        res = [r for r in self._rows if all(getattr(r, k, None) == v for k, v in kwargs.items())]
        if sort_by:
            res.sort(key=lambda r: getattr(r, sort_by, 0))
        return res

    def lookupOne(self, **kwargs):
        res = self.lookupRecords(**kwargs)
        return res[0] if res else None


def _eval_grist_formula(formula_str, rec_fields, tables):
    sanitized = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", r"__rec_\1", formula_str)
    ns = dict(tables)
    ns["rec"] = SimpleNamespace(**rec_fields)
    for k, v in rec_fields.items():
        ns[f"__rec_{k}"] = v
    wrapped = "def _eval():\n" + "\n".join("    " + line for line in sanitized.splitlines()) + "\n"
    exec(compile(wrapped, "<grist_formula>", "exec"), ns)
    return ns["_eval"]()


def test_schema_et_parametres_pap_idempotent():
    """Vérifie le schéma Permanences_PAP, untieColIdFromLabel, masquage menu et 26 compteurs."""
    assert "Permanences_PAP" in cpp.TABLES_METIER
    assert "Permanences_PAP" in cva.TABLES_BRUTES_A_MASQUER
    assert len(cpp.PARAMETRES_SYNTHESE_DEFAULTS) == 26
    assert ("PAP", "Prêt à partir (PAP)", "Permanences PAP", 26) in cpp.PARAMETRES_SYNTHESE_DEFAULTS
    assert "PAP" not in cpp.PARAMETRES_SYNTHESE_DEFAULT_FALSE

    defs = {t["id"]: t for t in cpp._definitions_tables_initiales()}
    assert "Permanences_PAP" in defs
    pap_cols = {c["id"]: c["fields"] for c in defs["Permanences_PAP"]["columns"]}
    assert set(pap_cols.keys()) == {"Date", "Agent", "Code_Agent", "Commentaire", "Designe_Par", "Date_Saisie"}
    for col_id, fields in pap_cols.items():
        assert fields.get("untieColIdFromLabel") is True, f"untieColIdFromLabel manquant sur Permanences_PAP.{col_id}"

    plan_cols = {c["id"]: c["fields"] for c in defs["Planning"]["columns"]}
    assert "Agents_PAP" in plan_cols
    assert plan_cols["Agents_PAP"].get("untieColIdFromLabel") is True

    syn_cols = {c["id"]: c["fields"] for c in defs["Synthese"]["columns"]}
    assert "PAP" in syn_cols
    assert syn_cols["PAP"].get("untieColIdFromLabel") is True


def test_formules_agents_pap_et_compteur_synthese_exclut_absence_totale():
    """Vérifie Planning.Agents_PAP et Synthese.gristHelper_Compteurs (exclusion des absences totales)."""
    d1 = datetime.date(2028, 3, 15)
    d2 = datetime.date(2028, 3, 16)
    d3 = datetime.date(2028, 3, 17)
    d4 = datetime.date(2028, 3, 18)

    agents = _FakeTable([
        SimpleNamespace(Nom="Alice DUPONT", Code="ADU", Actif=True),
        SimpleNamespace(Nom="Bob MARTIN", Code="BMA", Actif=True),
    ])
    pap_tbl = _FakeTable([
        SimpleNamespace(Date=d1, Agent="Alice DUPONT", Code_Agent="ADU"),
        SimpleNamespace(Date=d1, Agent="Bob MARTIN", Code_Agent=""),
    ])

    raw_codes = _eval_grist_formula(
        cc.FORMULE_PLANNING_AGENTS_PAP,
        {"Date": d1},
        {"Permanences_PAP": pap_tbl, "Agents": agents},
    )
    assert json.loads(raw_codes) == ["ADU", "BMA"]

    ref_codes = _FakeTable([
        SimpleNamespace(Code="CA", Compte_Absent=True),
        SimpleNamespace(Code="MO", Compte_Absent=True),
        SimpleNamespace(Code="Repos", Compte_Absent=True),
        SimpleNamespace(Code="TT_FLOT", Compte_Absent=False),
    ])
    planning_rows = _FakeTable([
        # d1 : présent journée entière -> compte PAP (+1)
        SimpleNamespace(Date=d1, Etat_Agents=json.dumps({"ADU": ["", ""]}), Agents_PAP=json.dumps(["ADU"])),
        # d2 : demi-journée absence -> compte PAP (+1)
        SimpleNamespace(Date=d2, Etat_Agents=json.dumps({"ADU": ["1/2 CA", ""]}), Agents_PAP=json.dumps(["ADU"])),
        # d3 : absence totale (CA) -> exclu du compteur PAP (+0)
        SimpleNamespace(Date=d3, Etat_Agents=json.dumps({"ADU": ["CA", "CA"]}), Agents_PAP=json.dumps(["ADU"])),
        # d4 : télétravail TT_FLOT (non absent) -> compte PAP (+1)
        SimpleNamespace(Date=d4, Etat_Agents=json.dumps({"ADU": ["TT_FLOT", "TT_FLOT"]}), Agents_PAP=json.dumps(["ADU"])),
    ])

    raw_counts = _eval_grist_formula(
        cc.FORMULE_HELPER_COMPTEURS,
        {"Code_Agent": "ADU"},
        {"Planning": planning_rows, "Referentiel_Codes": ref_codes},
    )
    counts = json.loads(raw_counts)
    assert counts["PAP"] == 3
    assert counts["CA"] == 1.5
    assert counts["TT_FLOT"] == 1


def test_acl_permanences_pap_fail_closed():
    """Vérifie les règles ACL fail-closed de Permanences_PAP basées sur OWNER et Est_Encadrant."""
    assert {"tableId": "Permanences_PAP", "colIds": "*"} in cdp.RESSOURCES_ACL
    res_map = {(r["tableId"], r["colIds"]): idx + 1 for idx, r in enumerate(cdp.RESSOURCES_ACL)}
    regles = cdp.construire_regles_acl(res_map, annee=2028)

    pap_res_id = res_map[("Permanences_PAP", "*")]
    pap_rules = [r for r in regles if r["resource"] == pap_res_id]
    assert len(pap_rules) == 3
    assert pap_rules[0]["permissionsText"] == "+R+U+C+D"
    assert "Est_Encadrant" in pap_rules[0]["aclFormula"]
    assert "OWNER" in pap_rules[0]["aclFormula"]
    assert "Est_Gestionnaire" not in pap_rules[0]["aclFormula"]
    assert pap_rules[1]["permissionsText"] == "+R-U-C-D"
    assert pap_rules[1]["aclFormula"] == cdp.EST_AGENT_ACTIF
    assert pap_rules[2]["permissionsText"] == "-R-U-C-D"
    assert pap_rules[2]["aclFormula"] == ""


def test_planning_collectif_situation_du_jour_et_semainier_pap():
    """Vérifie le rendu vert pastel, les badges PAP et les alertes de conflit (TT_FLOT, CA)."""
    d1 = datetime.date(2028, 4, 10)
    d2 = datetime.date(2028, 4, 11)
    agents = [
        SimpleNamespace(id=1, Nom="Alice DUPONT", Code="ADU", Initiales="AD", Brigade="Site Nord", Actif=True, Ordre_Affichage=1, Est_Encadrant=False),
        SimpleNamespace(id=2, Nom="Bob MARTIN", Code="BMA", Initiales="BM", Brigade="Site Nord", Actif=True, Ordre_Affichage=2, Est_Encadrant=True),
    ]
    planning_rows = [
        SimpleNamespace(
            Date=d1, Jour="Lundi", Est_Ferie=False, Operations="",
            Etat_Agents=json.dumps({"ADU": ["", ""], "BMA": ["TT_FLOT", "TT_FLOT"]}),
            Effectifs_Presents=2, Effectifs_Par_Site=json.dumps({"Site Nord": 2}),
            Alerte_effectifs="", Agents_PAP=json.dumps(["ADU", "BMA"]),
        ),
        SimpleNamespace(
            Date=d2, Jour="Mardi", Est_Ferie=False, Operations="",
            Etat_Agents=json.dumps({"ADU": ["CA", "CA"], "BMA": ["", ""]}),
            Effectifs_Presents=1, Effectifs_Par_Site=json.dumps({"Site Nord": 1}),
            Alerte_effectifs="", Agents_PAP=json.dumps(["ADU"]),
        ),
    ]
    tables = {
        "Agents": _FakeTable(agents),
        "Planning": _FakeTable(planning_rows),
        "Demandes_Periodes": _FakeTable([]),
        "Evenements_Collectifs": _FakeTable([]),
        "Types_Evenements": _FakeTable([]),
        "Referentiel_Codes": _FakeTable([
            SimpleNamespace(Code="CA", Compte_Absent=True),
            SimpleNamespace(Code="TT_FLOT", Compte_Absent=False),
        ]),
        "Vacances_Scolaires": _FakeTable([]),
        "Permanences_PAP": _FakeTable([]),
        "TODAY": lambda: d1,
    }

    html_plan = _eval_grist_formula(FORMULE_PLANNING_COLLECTIF, {}, tables)
    assert "#e6fcf5" in html_plan
    assert "#20c997" in html_plan
    assert 'class="col-agent cell-pap"' in html_plan
    assert 'class="col-agent cell-pap-conflict"' in html_plan
    assert "⚠ PAP / conflit" in html_plan
    assert "JTEL" not in FORMULE_PLANNING_COLLECTIF

    html_sit = _eval_grist_formula(FORMULE_SITUATION_JOUR_HTML, {}, tables)
    assert "[PAP]" in html_sit
    assert "[⚠ PAP / conflit]" in html_sit
    assert '"pap":' in html_sit

    html_sem = _eval_grist_formula(
        FORMULE_SEMAINIER_HTML,
        {"id": 2, "Code": "BMA", "Nom": "Bob MARTIN", "Brigade": "Site Nord", "Actif": True},
        tables,
    )
    assert '"is_pap": true' in html_sem
    assert '"is_pap_conflict": true' in html_sem
    assert "⚠ PAP / conflit" in html_sem


def test_arbitrage_widget_detecte_conflit_pap():
    """Vérifie la détection de conflit PAP dans le widget d'arbitrage."""
    spec = generer_widget_arbitrage_conges(agents_choices=["Alice DUPONT", "Bob MARTIN"])
    js = spec["_js"]
    assert 'fetchTable("Permanences_PAP")' in js
    assert "papConflicts" in js
    assert "⚠ PAP / conflit" in js


def test_export_excel_pap_pastel_et_synthese(tmp_path, monkeypatch):
    """Vérifie le repli silencieux de load_pap_from_grist, le fond pastel et la ligne PAP."""
    monkeypatch.setattr(epp, "get_grist_credentials", lambda: ("https://grist.exemple.fr/api", "fake-key"))

    class _Resp404:
        status_code = 404
        def json(self):
            return {}

    monkeypatch.setattr(epp.requests, "get", lambda *a, **k: _Resp404())
    assert epp.load_pap_from_grist() == set()

    d1 = datetime.date(2028, 5, 10)
    d2 = datetime.date(2028, 5, 11)
    df = [
        {"Date": d1, "Jour": "Mercredi", "Est_Ferie": False, "Opérations / Réunions": "",
         "Alice DUPONT_Matin": "", "Alice DUPONT_AprèsMidi": ""},
        {"Date": d2, "Jour": "Jeudi", "Est_Ferie": False, "Opérations / Réunions": "",
         "Alice DUPONT_Matin": "CA", "Alice DUPONT_AprèsMidi": "CA"},
    ]
    pap_assignments = {(d1, "Alice DUPONT"), (d2, "Alice DUPONT")}
    out_xlsx = tmp_path / "planning_pap.xlsx"

    epp.create_planning_partage_final(
        df, ["Alice DUPONT"], str(out_xlsx), vacances_list=[], pap_assignments=pap_assignments
    )
    wb = openpyxl.load_workbook(out_xlsx)

    ws_lin = wb["Planning_partage"]
    # Ligne 3 = d1 (Alice DUPONT matin/après-midi = colonnes 4 et 5)
    assert ws_lin.cell(row=3, column=4).value == "PAP"
    assert ws_lin.cell(row=3, column=4).fill.start_color.rgb.endswith("E6FCF5")
    # Ligne 4 = d2 (CA + PAP -> affiche CA (PAP) sans écraser la couleur d'absence)
    assert "PAP" in str(ws_lin.cell(row=4, column=4).value)

    ws_syn = wb["Synthese_annuelle"]
    syn_vals = {ws_syn.cell(row=r, column=1).value: ws_syn.cell(row=r, column=2).value for r in range(3, ws_syn.max_row + 1)}
    assert syn_vals["PAP"] == 1  # d2 exclu car absence totale CA


def test_planning_interactif_pap_cycle_complet_chrome(tmp_path):
    """Vérifie le cycle réel Désigner PAP -> Retirer PAP dans Chrome headless (0/2 -> 1/2 -> 0/2, zéro erreur JS)."""
    spec = generer_widget_planning_interactif(agents_choices=["Alice DUPONT", "Bob MARTIN"])
    assert "onclick=" not in spec["_html"]
    assert "onclick=" not in spec["_js"]
    assert "showConfirmation" not in spec["_js"]
    assert "JTEL" not in spec["_js"]

    if not _trouver_navigateur_headless():
        pytest.skip("Chrome/Chromium headless non disponible sur ce poste.")

    ts_2027_06_14 = int(datetime.datetime(2027, 6, 14, tzinfo=datetime.timezone.utc).timestamp())
    mock_grist = f"""
    window.__jsErrors = [];
    window.addEventListener("error", (e) => window.__jsErrors.push(e.message || String(e)));
    window.addEventListener("unhandledrejection", (e) => window.__jsErrors.push(String(e.reason || e)));
    window.__appliedActions = [];
    const __papStore = [];
    let __nextPapId = 100;
    const __planningHtml = `
      <div class="planning-wrap"><div class="planning-scroll" id="scrollArea">
      <table class="planning-table">
        <thead><tr>
          <th class="col-date">Date</th>
          <th class="col-eff">Effectif</th>
          <th class="col-ops">Opérations / Réunions</th>
          <th class="col-agent" data-brigade="Site Nord" data-agent="Alice DUPONT" data-agent-code="ADU">Alice<br>DUPONT</th>
          <th class="col-agent" data-brigade="Site Nord" data-agent="Bob MARTIN" data-agent-code="BMA">Bob<br>MARTIN</th>
        </tr></thead>
        <tbody>
        <tr class="row-work" data-date="2027-06-14">
          <td class="col-date">Lun 14/06</td>
          <td class="col-eff">2</td>
          <td class="col-ops" data-ops="1" data-date="2027-06-14">-</td>
          <td class="col-agent" data-brigade="Site Nord" data-date="2027-06-14" data-agent="Alice DUPONT" data-agent-code="ADU"></td>
          <td class="col-agent" data-brigade="Site Nord" data-date="2027-06-14" data-agent="Bob MARTIN" data-agent-code="BMA"></td>
        </tr>
      </tbody></table></div></div>`;
    window.grist = {{
      ready: () => {{}},
      onRecord: () => {{}},
      onRecords: () => {{}},
      docApi: {{
        fetchTable: async (tbl) => {{
          if (tbl === "Agents") return {{
            id: [1, 2],
            Nom: ["Alice DUPONT", "Bob MARTIN"],
            Code: ["ADU", "BMA"],
            Brigade: ["Site Nord", "Site Nord"],
            Actif: [true, true],
            Est_Encadrant: [true, false],
            Est_Connecte: [true, false],
          }};
          if (tbl === "Acces_Gestionnaires") return {{ id: [1], Titre: ["Espace Encadrants"] }};
          if (tbl === "Parametres") return {{ id: [1], Cle: ["validation_conges_active"], Valeur: [1] }};
          if (tbl === "Planning") return {{ id: [1], Date: [{ts_2027_06_14}] }};
          if (tbl === "Planning_HTML") return {{ id: [1], Html: [__planningHtml] }};
          if (tbl === "Permanences_PAP") return {{
            id: __papStore.map(r => r.id),
            Date: __papStore.map(r => r.Date),
            Agent: __papStore.map(r => r.Agent),
            Code_Agent: __papStore.map(r => r.Code_Agent),
            Commentaire: __papStore.map(r => r.Commentaire),
            Designe_Par: __papStore.map(r => r.Designe_Par),
            Date_Saisie: __papStore.map(r => r.Date_Saisie),
          }};
          if (tbl === "Demandes_Periodes") return {{ id: [], Agent: [], Date_Debut: [], Date_Fin: [], Motif: [], Creneau: [], Statut_Validation: [] }};
          if (tbl === "Evenements_Collectifs") return {{ id: [], Date_Debut: [], Date_Fin: [], Intitule: [], Creneau: [], Tout_Le_Service: [], Agents_Concernes: [] }};
          if (tbl === "Types_Evenements") return {{ id: [], Nom: [], Couleur: [], Compte_Absent: [] }};
          if (tbl === "Jours_Feries") return {{ id: [], Date: [], Libelle: [] }};
          return {{ id: [] }};
        }},
        applyUserActions: async (actions) => {{
          for (const act of actions) {{
            window.__appliedActions.push(act);
            if (act[0] === "AddRecord" && act[1] === "Permanences_PAP") {{
              __papStore.push(Object.assign({{ id: ++__nextPapId }}, act[3]));
            }} else if (act[0] === "RemoveRecord" && act[1] === "Permanences_PAP") {{
              const idx = __papStore.findIndex(r => r.id === act[2]);
              if (idx !== -1) __papStore.splice(idx, 1);
            }}
          }}
          return {{ retValues: [__nextPapId] }};
        }},
      }},
    }};
    """

    test_js = """
    (async () => {
      const wait = (ms) => new Promise(r => setTimeout(r, ms));
      const res = { jsErrors: window.__jsErrors };
      try {
        await wait(350);
        const cell = document.querySelector('td.col-agent[data-agent="Alice DUPONT"][data-date="2027-06-14"]');
        cell.click();
        await wait(150);

        res.badge0 = document.getElementById("papCountBadge").textContent.trim();
        res.secVisible = !document.getElementById("papManagerSection").classList.contains("hidden");

        const addBtn = document.querySelector('button[data-pap-action="add-current"]');
        addBtn.click();
        await wait(250);
        res.badge1 = document.getElementById("papCountBadge").textContent.trim();
        res.bannerAfterAdd = !document.getElementById("confirmBanner").classList.contains("hidden");
        res.titleAfterAdd = document.getElementById("confirmTitle").textContent.trim();

        const remBtn = document.querySelector('button[data-pap-action="remove-current"]');
        remBtn.click();
        await wait(250);
        res.badge2 = document.getElementById("papCountBadge").textContent.trim();
        res.bannerAfterRem = !document.getElementById("confirmBanner").classList.contains("hidden");
        res.titleAfterRem = document.getElementById("confirmTitle").textContent.trim();
        res.actions = window.__appliedActions.map(a => [a[0], a[1]]);
      } catch (err) {
        res.caught = String(err && err.stack ? err.stack : err);
      }
      const out = document.createElement("pre");
      out.id = "pap-test-result";
      out.textContent = JSON.stringify(res);
      document.body.appendChild(out);
    })();
    """

    dom = _run_widget_in_headless_chrome(tmp_path, spec, mock_grist, test_js)
    m = re.search(r'<pre id="pap-test-result">(.*?)</pre>', dom, re.DOTALL)
    assert m is not None, "Résultat du test PAP introuvable dans le DOM headless."
    res = json.loads(m.group(1).replace("&quot;", '"').replace("&amp;", "&"))
    assert res["jsErrors"] == [], f"Erreurs JS détectées : {res['jsErrors']}"
    assert res["secVisible"] is True
    assert res["badge0"] == "0/2"
    assert res["badge1"] == "1/2"
    assert res["badge2"] == "0/2"
    assert res["bannerAfterAdd"] is True
    assert "PAP désigné" in res["titleAfterAdd"]
    assert res["bannerAfterRem"] is True
    assert "retirée" in res["titleAfterRem"]
    assert res["actions"] == [["AddRecord", "Permanences_PAP"], ["RemoveRecord", "Permanences_PAP"]]
