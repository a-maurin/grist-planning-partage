# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML interactif pour la page individuelle '📊 Ma synthèse'."""

import json

from widgets.formulaire_html import (
    DEFAULT_AGENTS_CHOICES,
    construire_options_custom_widget,
)


MA_SYNTHESE_CSS = """
:root {
  --primary: #1971c2;
  --primary-light: #e7f5ff;
  --text-dark: #1e293b;
  --text-muted: #64748b;
  --border-color: #e2e8f0;
  --bg-page: #f1f5f9;
  --bg-card: #ffffff;
  --conges-color: #862e9c;
  --conges-bg: #faf5ff;
  --conges-bd: #e9d5ff;
  --rtt-color: #334155;
  --rtt-bg: #f8fafc;
  --rtt-bd: #cbd5e1;
  --abs-color: #be123c;
  --abs-bg: #fff1f2;
  --abs-bd: #fecdd3;
  --sujet-color: #15803d;
  --sujet-bg: #f0fdf4;
  --sujet-bd: #bbf7d0;
  --ast-color: #b45309;
  --ast-bg: #fffbeb;
  --ast-bd: #fde68a;
  --tel-color: #0e7490;
  --tel-bg: #ecfeff;
  --tel-bd: #a5f3fc;
}

*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: var(--bg-page);
  color: var(--text-dark);
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 13px;
  line-height: 1.45;
}

.page {
  max-width: 1120px;
  margin: 0 auto;
  padding: 14px 16px 24px;
}

.header-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 12px;
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 13px 16px;
  margin-bottom: 14px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.header-id {
  display: flex;
  flex-direction: column;
  gap: 4px;
}
.header-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.header-title-row h1 {
  margin: 0;
  font-size: 18px;
  font-weight: 700;
  color: #0f172a;
}
.header-sub {
  margin: 0;
  font-size: 12px;
  color: var(--text-muted);
}
.header-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.manager-picker {
  display: flex;
  align-items: center;
  gap: 8px;
}
.manager-picker label {
  font-size: 12px;
  font-weight: 600;
  color: #475569;
  white-space: nowrap;
}
.manager-picker select {
  min-width: 210px;
  padding: 6px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  background: #ffffff;
  color: #0f172a;
}
.btn-action {
  padding: 6px 12px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
}
.btn-action:hover { background: #f8fafc; }

.pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  background: #e2e8f0;
  color: #334155;
}
.pill-quotite { background: #fce7f3; color: #9d174d; border: 1px solid #fbcfe8; }
.pill-quotite-full { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }

.rythme-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-top: 3px solid var(--primary);
  border-radius: 10px;
  padding: 13px 16px;
  margin-bottom: 14px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.section-label {
  font-size: 11.5px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.4px;
  color: #475569;
  margin: 0 0 10px;
}
.rythme-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(170px, 1fr));
  gap: 10px 14px;
}
.rythme-item-label {
  font-size: 11px;
  color: var(--text-muted);
}
.rythme-item-val {
  font-size: 13px;
  font-weight: 600;
  color: var(--text-dark);
  margin-top: 2px;
}

.cards-grid {
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(300px, 1fr));
  gap: 12px;
  margin-bottom: 14px;
}
.metric-card {
  border-radius: 10px;
  padding: 13px 15px;
  border: 1px solid var(--border-color);
  background: var(--bg-card);
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.card-conges { background: var(--conges-bg); border-color: var(--conges-bd); }
.card-rtt { background: var(--rtt-bg); border-color: var(--rtt-bd); }
.card-abs { background: var(--abs-bg); border-color: var(--abs-bd); }
.card-sujet { background: var(--sujet-bg); border-color: var(--sujet-bd); }
.card-ast { background: var(--ast-bg); border-color: var(--ast-bd); }
.card-tel { background: var(--tel-bg); border-color: var(--tel-bd); }

.card-header-line {
  display: flex;
  justify-content: space-between;
  align-items: baseline;
  gap: 8px;
  margin-bottom: 10px;
}
.card-title {
  font-size: 12px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.4px;
}
.card-big-num {
  font-size: 22px;
  font-weight: 800;
  line-height: 1;
  font-variant-numeric: tabular-nums;
}
.card-conges .card-title, .card-conges .card-big-num { color: var(--conges-color); }
.card-rtt .card-title, .card-rtt .card-big-num { color: var(--rtt-color); }
.card-abs .card-title, .card-abs .card-big-num { color: var(--abs-color); }
.card-sujet .card-title, .card-sujet .card-big-num { color: var(--sujet-color); }
.card-ast .card-title, .card-ast .card-big-num { color: var(--ast-color); }
.card-tel .card-title, .card-tel .card-big-num { color: var(--tel-color); }
.card-pap { background: #f4fdf9; border-color: #96f2d7; }
.card-pap .card-title, .card-pap .card-big-num { color: #087f5b; }

.submetrics-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px 16px;
  padding-top: 8px;
  border-top: 1px solid rgba(15, 23, 42, 0.08);
  font-size: 12px;
}
.submetric-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.submetric-name {
  color: #475569;
  font-size: 11.5px;
}
.submetric-val {
  font-weight: 700;
  color: #0f172a;
  font-variant-numeric: tabular-nums;
}
.submetric-val.is-zero {
  font-weight: 500;
  color: #94a3b8;
}

.panel-card {
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 10px;
  padding: 13px 16px;
  margin-bottom: 14px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.panel-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}
.panel-header .section-label {
  margin: 0;
}

.table-wrap {
  overflow-x: auto;
  border: 1px solid var(--border-color);
  border-radius: 8px;
}
table.monthly-table {
  width: 100%;
  border-collapse: collapse;
  text-align: right;
  white-space: nowrap;
  font-variant-numeric: tabular-nums;
  font-size: 12px;
}
table.monthly-table th,
table.monthly-table td {
  padding: 6px 8px;
  border-bottom: 1px solid #f1f5f9;
}
table.monthly-table thead th {
  background: #f8fafc;
  color: #475569;
  font-weight: 600;
  border-bottom: 2px solid var(--border-color);
}
table.monthly-table th.col-mois,
table.monthly-table td.col-mois {
  text-align: left;
  font-weight: 600;
  color: #1e293b;
  min-width: 96px;
}
table.monthly-table tbody tr:nth-child(even) {
  background: #fcfdfe;
}
table.monthly-table tfoot tr {
  background: #f8fafc;
  font-weight: 700;
  border-top: 2px solid var(--border-color);
}
.val-zero { color: #cbd5e1; font-weight: 400; }
.val-pos { color: #0f172a; font-weight: 600; }
.val-hl {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  font-weight: 700;
}
.hl-conges { background: #f3e8ff; color: var(--conges-color); }
.hl-abs { background: #ffe4e6; color: var(--abs-color); }
.hl-sujet { background: #dcfce7; color: var(--sujet-color); }
.hl-ast { background: #fef3c7; color: var(--ast-color); }
.hl-tel { background: #cffafe; color: var(--tel-color); }
.hl-pap { background: #c3fae8; color: #087f5b; }

.pending-list {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.pending-chip {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 6px 10px;
  border-radius: 8px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  font-size: 12px;
}
.pending-badge {
  font-weight: 700;
  padding: 1px 6px;
  border-radius: 4px;
  background: #fef3c7;
  color: #78350f;
}
.empty-msg {
  margin: 0;
  color: var(--text-muted);
  font-size: 12.5px;
}
.loading-box {
  text-align: center;
  padding: 28px 16px;
  color: var(--text-muted);
  background: var(--bg-card);
  border: 1px solid var(--border-color);
  border-radius: 10px;
}
.hidden { display: none !important; }

@media print {
  body { background: #ffffff; }
  .page { max-width: none; padding: 0; }
  .header-actions { display: none !important; }
  .metric-card, .rythme-card, .panel-card, .header-bar { box-shadow: none; break-inside: avoid; }
  .table-wrap { overflow: visible; }
  table.monthly-table { font-size: 9.5px; }
  table.monthly-table th, table.monthly-table td { padding: 4px 4px; }
  table.monthly-table th.col-mois, table.monthly-table td.col-mois { min-width: 68px; }
}
"""


def generer_widget_ma_synthese(
    agents_choices=None,
    planning_table="Planning",
    synthese_table="Synthese",
):
    """Génère le document HTML complet du widget '📊 Ma synthèse'."""
    agents = list(agents_choices) if agents_choices else list(DEFAULT_AGENTS_CHOICES)
    cfg_json = json.dumps(
        {
            "fallbackAgents": agents,
            "planningTable": planning_table,
            "syntheseTable": synthese_table,
        },
        ensure_ascii=False,
    )

    js_template = r"""
const CFG = __CFG_JSON__;

function escapeHtml(s) {
  return String(s == null ? "" : s)
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;")
    .replace(/'/g, "&#39;");
}

function tableToRows(tableData) {
  if (!tableData || !Array.isArray(tableData.id)) return [];
  const keys = Object.keys(tableData);
  const n = tableData.id.length;
  const rows = [];
  for (let i = 0; i < n; i++) {
    const obj = {};
    for (const k of keys) {
      if (Array.isArray(tableData[k])) obj[k] = tableData[k][i];
    }
    rows.push(obj);
  }
  return rows;
}

function toDayNum(val) {
  if (val === null || val === undefined || val === "") return null;
  if (typeof val === "number" && !Number.isNaN(val)) {
    return Math.floor((val + 43200) / 86400);
  }
  if (typeof val === "string") {
    const m = val.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) {
      return Math.floor(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])) / 86400000);
    }
  }
  return null;
}

function dayNumToFr(dayNum) {
  const dt = new Date(dayNum * 86400000);
  const dd = String(dt.getUTCDate()).padStart(2, "0");
  const mm = String(dt.getUTCMonth() + 1).padStart(2, "0");
  const yyyy = dt.getUTCFullYear();
  return dd + "/" + mm + "/" + yyyy;
}

function dayNumWeekday(dayNum) {
  return new Date(dayNum * 86400000).getUTCDay();
}

function formatGristError(err) {
  if (!err) return "Erreur inconnue.";
  const msg = String(err.message || err);
  return msg.length > 260 ? msg.slice(0, 260) + "…" : msg;
}

async function loadAgentContext(fallbackAgents) {
  let activeAgents = fallbackAgents.slice();
  let connectedAgent = null;
  let isManager = false;
  let agentRows = [];
  try {
    const raw = await grist.docApi.fetchTable("Agents");
    const rows = tableToRows(raw).filter(r => r.Nom && r.Nom !== "Tous les agents" && r.Actif !== false);
    if (rows.length > 0) {
      const orderMap = new Map(fallbackAgents.map((n, idx) => [n, idx]));
      rows.sort((a, b) => {
        const ia = orderMap.has(a.Nom) ? orderMap.get(a.Nom) : 999;
        const ib = orderMap.has(b.Nom) ? orderMap.get(b.Nom) : 999;
        return ia !== ib ? ia - ib : String(a.Nom).localeCompare(String(b.Nom), "fr");
      });
      agentRows = rows;
      activeAgents = rows.map(r => r.Nom);
      const flagged = rows.filter(r => r.Est_Connecte === true);
      if (flagged.length === 1) {
        connectedAgent = flagged[0].Nom;
        isManager = flagged[0].Est_Encadrant === true || rows.length > 1;
      } else if (rows.length === 1) {
        connectedAgent = rows[0].Nom;
        isManager = rows[0].Est_Encadrant === true;
      } else {
        isManager = true;
      }
      if (!isManager && rows.length === 1) {
        try {
          const acc = await grist.docApi.fetchTable("Acces_Gestionnaires");
          if (acc && Array.isArray(acc.id) && acc.id.length > 0) {
            isManager = true;
          }
        } catch (e) {}
      }
    }
  } catch (e) {}
  return { activeAgents, connectedAgent, isManager, agentRows };
}

(function() {
  grist.ready({ requiredAccess: "full" });

  const EXACT_MAP = {
    "ST": "ST", "1/2 ST": "ST",
    "DT": "DT", "1/2 DT": "DT",
    "JFT": "JFT", "1/2 JFT": "JFT",
    "ASEN": "ASEN", "1/2 ASEN": "ASEN",
    "ASIE": "ASIE", "1/2 ASIE": "ASIE",
    "RC": "RC", "1/2 RC": "RC",
    "REC": "REC", "1/2 REC": "REC",
    "RJOP": "RJOP", "1/2 RJOP": "RJOP",
    "RHN": "RHN", "1/2 RHN": "RHN",
    "JSOL": "JSOL",
    "TT_FLOT": "TT_FLOT", "1/2 TT_FLOT": "TT_FLOT",
    "CA": "CA", "1/2 CA": "CA",
    "CAEX": "CAEX", "1/2 CAEX": "CAEX",
    "CAMA": "CAMA", "1/2 CAMA": "CAMA",
    "FRAC": "FRAC", "1/2 FRAC": "FRAC",
    "CET": "CET",
    "RTT": "RTT", "1/2 RTT": "RTT",
    "JOP": "JOP", "1/2 JOP": "JOP",
    "FORM": "FORM", "1/2 FORM": "FORM",
    "FORMATION": "FORM", "1/2 FORMATION": "FORM",
    "ASA": "ASA", "1/2 ASA": "ASA",
    "MO": "MO", "1/2 MO": "MO",
    "CM": "CM",
    "CPAT": "CPAT",
    "ADOP": "ADOP",
    "TP": "TP", "1/2 TP": "TP",
  };

  const MONTHLY_COLS = [
    { key: "CA", label: "CA", hl: "hl-conges" },
    { key: "CAEX", label: "CAEX", hl: "hl-conges" },
    { key: "CAMA", label: "CAMA", hl: "hl-conges" },
    { key: "FRAC", label: "CA-FRAC", hl: "hl-conges" },
    { key: "CET", label: "CET", hl: "hl-conges" },
    { key: "RTT", label: "RTT", hl: "" },
    { key: "JOP", label: "JOP", hl: "" },
    { key: "RC", label: "RC", hl: "" },
    { key: "REC", label: "REC", hl: "" },
    { key: "RJOP", label: "RJOP", hl: "" },
    { key: "RHN", label: "RHN", hl: "" },
    { key: "JSOL", label: "JSOL", hl: "" },
    { key: "TP", label: "TP", hl: "" },
    { key: "ASA", label: "ASA", hl: "hl-abs" },
    { key: "MO", label: "MO", hl: "hl-abs" },
    { key: "CM", label: "CM", hl: "hl-abs" },
    { key: "CPAT", label: "CPAT", hl: "hl-abs" },
    { key: "ADOP", label: "ADOP", hl: "hl-abs" },
    { key: "ST", label: "ST", hl: "hl-sujet" },
    { key: "DT", label: "DT", hl: "hl-sujet" },
    { key: "JFT", label: "JFT", hl: "hl-sujet" },
    { key: "ASEN", label: "ASEN", hl: "hl-ast" },
    { key: "ASIE", label: "ASIE", hl: "hl-ast" },
    { key: "TT_FLOT", label: "TT_FLOT", hl: "hl-tel" },
    { key: "FORM", label: "FORM", hl: "hl-tel" },
    { key: "PAP", label: "PAP", hl: "hl-pap" },
  ];

  const MOIS_NOMS = [
    "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
    "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
  ];

  const loadingBox = document.getElementById("loadingBox");
  const mainContent = document.getElementById("mainContent");
  const agentNameEl = document.getElementById("agentName");
  const agentBadgesEl = document.getElementById("agentBadges");
  const headerSubEl = document.getElementById("headerSub");
  const managerPickerWrap = document.getElementById("managerPickerWrap");
  const agentSelect = document.getElementById("agentSelect");
  const btnPrint = document.getElementById("btnPrint");
  const rythmeGridEl = document.getElementById("rythmeGrid");
  const cardsGridEl = document.getElementById("cardsGrid");
  const emptyCountersEl = document.getElementById("emptyCountersCard");
  const pendingCardEl = document.getElementById("pendingCard");
  const pendingListEl = document.getElementById("pendingList");
  const monthlyPanelEl = document.getElementById("monthlyPanel");
  const monthlyTitleEl = document.getElementById("monthlyTitle");
  const monthlyTableHead = document.getElementById("monthlyHead");
  const monthlyTableBody = document.getElementById("monthlyBody");
  const monthlyTableFoot = document.getElementById("monthlyFoot");

  const ALL_CODE_KEYS = MONTHLY_COLS.map(c => c.key);

  let state = {
    year: new Date().getUTCFullYear(),
    isManager: false,
    selectedAgent: "",
    agentsByName: new Map(),
    syntheseByName: new Map(),
    syntheseByCode: new Map(),
    enabledCodes: new Set(ALL_CODE_KEYS),
    planRows: [],
    demRows: [],
    papRows: [],
    agentList: [],
  };

  function normalizeParamCode(raw) {
    return String(raw || "").trim().toUpperCase().replace(/\s+/g, "_").replace(/-/g, "_");
  }

  function buildEnabledCodes(paramRows) {
    const enabled = new Set(ALL_CODE_KEYS);
    if (!Array.isArray(paramRows) || paramRows.length === 0) return enabled;
    for (const r of paramRows) {
      const code = normalizeParamCode(r && r.Code);
      if (!code || !enabled.has(code)) continue;
      if (r.Afficher_Synthese === false) {
        enabled.delete(code);
      }
    }
    return enabled;
  }

  function fmtVal(n, suffix) {
    const v = Math.round((Number(n) || 0) * 100) / 100;
    const s = (Number.isInteger(v) ? String(v) : String(v).replace(".", ","));
    return suffix ? (s + " " + suffix) : s;
  }

  function fmtDateFr(raw) {
    const dn = toDayNum(raw);
    if (dn === null) return "-";
    return dayNumToFr(dn);
  }

  function detectYear(planRows, demRows) {
    for (const p of planRows) {
      const dn = toDayNum(p.Date);
      if (dn !== null) return new Date(dn * 86400000).getUTCFullYear();
    }
    for (const d of demRows) {
      const dn = toDayNum(d.Date_Debut);
      if (dn !== null) return new Date(dn * 86400000).getUTCFullYear();
    }
    return new Date().getUTCFullYear();
  }

  function extractPlanningSlots(pRow, agCode) {
    if (!pRow || !agCode) return ["", ""];
    const kM = agCode + "_Matin";
    const kAM = agCode + "_ApresMidi";
    if (Object.prototype.hasOwnProperty.call(pRow, kM)) {
      return [String(pRow[kM] || "").trim(), String(pRow[kAM] || "").trim()];
    }
    if (pRow.Etat_Agents) {
      try {
        const parsed = typeof pRow.Etat_Agents === "string"
          ? JSON.parse(pRow.Etat_Agents)
          : pRow.Etat_Agents;
        const pair = parsed && parsed[agCode];
        if (Array.isArray(pair)) {
          return [String(pair[0] || "").trim(), String(pair[1] || "").trim()];
        }
      } catch (e) {}
    }
    return ["", ""];
  }

  function computeMonthlyBreakdown(agentNom, agCode, synVals) {
    const months = Array.from({ length: 12 }, () => {
      const obj = {};
      for (const c of MONTHLY_COLS) obj[c.key] = 0;
      return obj;
    });
    const totals = {};
    for (const c of MONTHLY_COLS) totals[c.key] = 0;

    for (const p of state.planRows) {
      const dn = toDayNum(p.Date);
      if (dn === null) continue;
      const dt = new Date(dn * 86400000);
      if (dt.getUTCFullYear() !== state.year) continue;
      const mIdx = dt.getUTCMonth();
      const slots = extractPlanningSlots(p, agCode);
      for (const rawVal of slots) {
        if (!rawVal) continue;
        const norm = rawVal.toUpperCase().replace(/\s+/g, " ").trim();
        const key = EXACT_MAP[norm];
        if (key && Object.prototype.hasOwnProperty.call(months[mIdx], key)) {
          months[mIdx][key] += 0.5;
          totals[key] += 0.5;
        }
      }
      let isPapDay = false;
      if (p.Agents_PAP) {
        try {
          const papArr = typeof p.Agents_PAP === "string" ? JSON.parse(p.Agents_PAP) : p.Agents_PAP;
          if (Array.isArray(papArr) && papArr.includes(agCode)) isPapDay = true;
        } catch (e) {}
      } else if (state.papRows.length > 0) {
        isPapDay = state.papRows.some(pr => toDayNum(pr.Date) === dn && (pr.Code_Agent === agCode || pr.Agent === agentNom));
      }
      if (isPapDay) {
        const isSlotAbs = (v) => {
          const u = String(v || "").toUpperCase().replace(/\s+/g, " ").trim();
          if (!u) return false;
          const clean = u.replace("1/2 ", "").trim();
          return [
            "REPOS", "JF", "RH", "RC", "REC", "RJOP", "RHN", "JSOL", "JOP",
            "CA", "CAEX", "CAMA", "FRAC", "CET", "RTT",
            "ASA", "MO", "CM", "CPAT", "ADOP", "TP",
          ].includes(clean);
        };
        if (!(isSlotAbs(slots[0]) && isSlotAbs(slots[1]))) {
          months[mIdx].PAP += 1;
          totals.PAP += 1;
        }
      }
    }

    // Réconciliation sur codes confidentiels (MO, CM, CPAT, ADOP, ASA) si jamais masqués dans Planning
    const confKeys = ["MO", "CM", "CPAT", "ADOP", "ASA"];
    for (const ck of confKeys) {
      const target = Number(synVals[ck]) || 0;
      if (Math.abs(totals[ck] - target) > 0.01 && target > 0) {
        const fallbackMonths = Array(12).fill(0);
        let fallbackTot = 0;
        for (const d of state.demRows) {
          if (d.Agent !== agentNom || d.Statut_Validation !== "Validée") continue;
          const m = String(d.Motif || d.Motif_Conge || "").toUpperCase().replace(/\s+/g, " ").trim();
          if (EXACT_MAP[m] !== ck) continue;
          const d1 = toDayNum(d.Date_Debut);
          const d2 = toDayNum(d.Date_Fin) ?? d1;
          if (d1 === null) continue;
          const weight = (d.Creneau === "Matin uniquement" || d.Creneau === "Après-midi uniquement") ? 0.5 : 1;
          for (let day = d1; day <= d2; day++) {
            const wd = dayNumWeekday(day);
            if (!d.Inclure_WE_Feries && (wd === 0 || wd === 6)) continue;
            const dt = new Date(day * 86400000);
            if (dt.getUTCFullYear() !== state.year) continue;
            fallbackMonths[dt.getUTCMonth()] += weight;
            fallbackTot += weight;
          }
        }
        if (Math.abs(fallbackTot - target) <= 0.01) {
          for (let m = 0; m < 12; m++) months[m][ck] = fallbackMonths[m];
          totals[ck] = fallbackTot;
        }
      }
    }

    return { months, totals };
  }

  function formatTpGrid(rawTp) {
    if (!rawTp) return "Aucun créneau fixe";
    let slots = [];
    try {
      slots = typeof rawTp === "string" ? JSON.parse(rawTp) : Array.from(rawTp);
    } catch (e) {
      return "Aucun créneau fixe";
    }
    if (!Array.isArray(slots) || slots.length === 0) return "Aucun créneau fixe";
    const jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"];
    const parts = [];
    for (const j of jours) {
      const hasM = slots.includes(j + "_M");
      const hasAM = slots.includes(j + "_AM");
      if (hasM && hasAM) parts.push(j + " (journée)");
      else if (hasM) parts.push(j + " (matin)");
      else if (hasAM) parts.push(j + " (après-midi)");
    }
    return parts.length ? parts.join(", ") : "Aucun créneau fixe";
  }

  function getSyntheseValues(agentNom, agCode) {
    const s = state.syntheseByName.get(agentNom) || (agCode ? state.syntheseByCode.get(agCode) : null);
    const num = (k) => Number(s && s[k]) || 0;
    const ca = num("CA");
    const caex = num("CAEX");
    const cama = num("CAMA");
    const frac = num("FRAC");
    const cet = num("CET");
    const totConges = s && s.Total_Conges !== undefined && s.Total_Conges !== null
      ? Number(s.Total_Conges) || (ca + caex + cama + frac + cet)
      : (ca + caex + cama + frac + cet);
    return {
      CA: ca,
      CAEX: caex,
      CAMA: cama,
      FRAC: frac,
      CET: cet,
      Total_Conges: totConges,
      RTT: num("RTT"),
      JOP: num("JOP"),
      RC: num("RC"),
      REC: num("REC"),
      RJOP: num("RJOP"),
      RHN: num("RHN"),
      JSOL: num("JSOL"),
      TP: num("TP"),
      ASA: num("ASA"),
      MO: num("MO"),
      CM: num("CM"),
      CPAT: num("CPAT"),
      ADOP: num("ADOP"),
      ST: num("ST"),
      DT: num("DT"),
      JFT: num("JFT"),
      ASEN: num("ASEN"),
      ASIE: num("ASIE"),
      TT_FLOT: num("TT_FLOT"),
      FORM: num("FORM"),
      PAP: num("PAP"),
    };
  }

  function renderSubItem(label, val) {
    const isZero = !val;
    return (
      '<div class="submetric-item">' +
        '<span class="submetric-name">' + escapeHtml(label) + ' :</span>' +
        '<span class="submetric-val' + (isZero ? ' is-zero' : '') + '">' + escapeHtml(fmtVal(val, "j")) + '</span>' +
      '</div>'
    );
  }

  function renderAgentSynthese(agentNom) {
    const ag = state.agentsByName.get(agentNom) || { Nom: agentNom, Code: "", Brigade: "", Quotite_Travail: "100 %" };
    const agCode = ag.Code || "";
    const brigade = String(ag.Brigade || "").trim();
    const quotite = ag.Quotite_Travail || "100 %";
    const vals = getSyntheseValues(agentNom, agCode);

    agentNameEl.textContent = "Ma synthèse " + state.year + " — " + agentNom;
    headerSubEl.textContent = "Compteurs annuels validés, rythme de travail actif et répartition mensuelle sur " + state.year + ".";

    const qClass = quotite === "100 %" ? "pill-quotite-full" : "pill-quotite";
    agentBadgesEl.innerHTML =
      (brigade ? '<span class="pill pill-site">' + escapeHtml(brigade) + '</span>' : '') +
      '<span class="pill ' + qClass + '">Quotité ' + escapeHtml(quotite) + '</span>' +
      (agCode ? '<span class="pill">' + escapeHtml(agCode) + '</span>' : '');

    // Rythme actif
    const rythmeItems = [
      { label: "Rythme de travail", val: ag.Rythme_Actif || "5 jours (temps plein classique)" },
      { label: "Jour JOP actif", val: ag.Jour_JOP_Actif || "Aucun" },
      { label: "Créneau JOP", val: ag.Demi_Jour_JOP_Actif || (ag.Jour_JOP_Actif ? "Journée entière" : "-") },
      { label: "Date premier JOP", val: fmtDateFr(ag.Date_Premier_JOP_Actif) },
    ];
    if (quotite !== "100 %") {
      rythmeItems.push({ label: "Temps partiel fixe", val: formatTpGrid(ag.TP_Jours_Actif) });
    }
    rythmeGridEl.innerHTML = rythmeItems.map(it =>
      '<div>' +
        '<div class="rythme-item-label">' + escapeHtml(it.label) + '</div>' +
        '<div class="rythme-item-val">' + escapeHtml(it.val) + '</div>' +
      '</div>'
    ).join("");

    // Cartes compteurs par famille : cumul (code activé dans Parametres_Synthese ET valeur > 0)
    const families = [
      {
        cls: "card-conges",
        title: "Congés annuels et CET posés",
        items: [
          { key: "CA", label: "CA " + state.year, val: vals.CA },
          { key: "CAEX", label: "CAEX", val: vals.CAEX },
          { key: "CAMA", label: "CAMA", val: vals.CAMA },
          { key: "FRAC", label: "CA-FRAC", val: vals.FRAC },
          { key: "CET", label: "CET", val: vals.CET },
        ],
      },
      {
        cls: "card-rtt",
        title: "RTT, repos et récupérations",
        items: [
          { key: "RTT", label: "RTT", val: vals.RTT },
          { key: "JOP", label: "Jours d'option (JOP)", val: vals.JOP },
          { key: "RC", label: "Repos compensateur (RC)", val: vals.RC },
          { key: "REC", label: "Récupération crédit heures (REC)", val: vals.REC },
          { key: "RJOP", label: "Récupération JOP férié (RJOP)", val: vals.RJOP },
          { key: "RHN", label: "Récupération heures de nuit (RHN)", val: vals.RHN },
          { key: "JSOL", label: "Journée de solidarité (JSOL)", val: vals.JSOL },
          { key: "TP", label: "Temps partiel (TP)", val: vals.TP },
        ],
      },
      {
        cls: "card-abs",
        title: "Absences autorisées, santé et parentalité",
        items: [
          { key: "ASA", label: "ASA", val: vals.ASA },
          { key: "MO", label: "Maladie ordinaire (MO)", val: vals.MO },
          { key: "CM", label: "Congé maternité (CM)", val: vals.CM },
          { key: "CPAT", label: "Congé paternité (CPAT)", val: vals.CPAT },
          { key: "ADOP", label: "Congé d'adoption (ADOP)", val: vals.ADOP },
        ],
      },
      {
        cls: "card-sujet",
        title: "Sujétions week-end et fériés",
        items: [
          { key: "ST", label: "Samedis (ST)", val: vals.ST },
          { key: "DT", label: "Dimanches (DT)", val: vals.DT },
          { key: "JFT", label: "Jours fériés (JFT)", val: vals.JFT },
        ],
      },
      {
        cls: "card-ast",
        title: "Astreintes",
        items: [
          { key: "ASEN", label: "Astreinte encadrant (ASEN)", val: vals.ASEN },
          { key: "ASIE", label: "Astreinte technique (ASIE)", val: vals.ASIE },
        ],
      },
      {
        cls: "card-tel",
        title: "Télétravail et formation",
        items: [
          { key: "TT_FLOT", label: "Télétravail Flottant (TT_FLOT)", val: vals.TT_FLOT },
          { key: "FORM", label: "Formation (FORM)", val: vals.FORM },
        ],
      },
      {
        cls: "card-pap",
        title: "Permanences Prêt à partir (PAP)",
        items: [
          { key: "PAP", label: "Prêt à partir (PAP)", val: vals.PAP },
        ],
      },
    ];

    const renderedCards = [];
    for (const fam of families) {
      const visibleItems = fam.items.filter(it => state.enabledCodes.has(it.key) && (Number(it.val) || 0) > 0);
      if (visibleItems.length === 0) continue;
      const famTotal = visibleItems.reduce((acc, it) => acc + (Number(it.val) || 0), 0);
      renderedCards.push(
        '<div class="metric-card ' + fam.cls + '">' +
          '<div class="card-header-line"><span class="card-title">' + escapeHtml(fam.title) + '</span>' +
            '<span class="card-big-num">' + escapeHtml(fmtVal(famTotal, "j")) + '</span></div>' +
          '<div class="submetrics-list">' +
            visibleItems.map(it => renderSubItem(it.label, it.val)).join("") +
          '</div>' +
        '</div>'
      );
    }

    if (renderedCards.length > 0) {
      cardsGridEl.innerHTML = renderedCards.join("");
      cardsGridEl.classList.remove("hidden");
      emptyCountersEl.classList.add("hidden");
    } else {
      cardsGridEl.innerHTML = "";
      cardsGridEl.classList.add("hidden");
      emptyCountersEl.classList.remove("hidden");
    }

    // Demandes en attente
    const pending = state.demRows
      .filter(d => d.Agent === agentNom && d.Statut_Validation === "En attente")
      .sort((a, b) => (toDayNum(a.Date_Debut) || 0) - (toDayNum(b.Date_Debut) || 0));
    if (pending.length > 0) {
      pendingCardEl.classList.remove("hidden");
      pendingListEl.innerHTML = pending.map(d => {
        const d1 = toDayNum(d.Date_Debut);
        const d2 = toDayNum(d.Date_Fin) ?? d1;
        const per = d1 !== null
          ? (d2 !== d1 ? dayNumToFr(d1) + " → " + dayNumToFr(d2) : dayNumToFr(d1))
          : "-";
        const motif = d.Motif || d.Motif_Conge || d.Activite_Libre || "Demande";
        const creneau = d.Creneau && d.Creneau !== "Journée entière" ? " (" + d.Creneau + ")" : "";
        return (
          '<div class="pending-chip">' +
            '<span class="pending-badge">' + escapeHtml(motif) + '</span>' +
            '<span>' + escapeHtml(per + creneau) + '</span>' +
          '</div>'
        );
      }).join("");
    } else {
      pendingCardEl.classList.add("hidden");
      pendingListEl.innerHTML = "";
    }

    // Récapitulatif mensuel : uniquement les codes activés dans Parametres_Synthese ET > 0
    monthlyTitleEl.textContent = "Récapitulatif mensuel " + state.year;
    const { months, totals } = computeMonthlyBreakdown(agentNom, agCode, vals);
    const activeCols = MONTHLY_COLS.filter(
      c => state.enabledCodes.has(c.key) && ((Number(vals[c.key]) || 0) > 0 || (totals[c.key] || 0) > 0)
    );

    if (activeCols.length === 0) {
      monthlyPanelEl.classList.add("hidden");
      monthlyTableHead.innerHTML = "";
      monthlyTableBody.innerHTML = "";
      monthlyTableFoot.innerHTML = "";
      return;
    }

    monthlyPanelEl.classList.remove("hidden");
    monthlyTableHead.innerHTML =
      '<tr><th class="col-mois">Mois</th>' +
      activeCols.map(c => '<th>' + escapeHtml(c.label) + '</th>').join("") +
      '</tr>';

    monthlyTableBody.innerHTML = MOIS_NOMS.map((nomMois, idx) => {
      const row = months[idx];
      return (
        '<tr><td class="col-mois">' + escapeHtml(nomMois) + '</td>' +
        activeCols.map(c => {
          const v = row[c.key] || 0;
          if (!v) return '<td><span class="val-zero">-</span></td>';
          return '<td><span class="val-pos">' + escapeHtml(fmtVal(v, "")) + '</span></td>';
        }).join("") +
        '</tr>'
      );
    }).join("");

    monthlyTableFoot.innerHTML =
      '<tr><td class="col-mois">Total ' + state.year + '</td>' +
      activeCols.map(c => {
        const v = Number(vals[c.key]) || 0;
        if (!v) return '<td><span class="val-zero">-</span></td>';
        if (c.hl) return '<td><span class="val-hl ' + c.hl + '">' + escapeHtml(fmtVal(v, "")) + '</span></td>';
        return '<td><span class="val-pos">' + escapeHtml(fmtVal(v, "")) + '</span></td>';
      }).join("") +
      '</tr>';
  }

  async function init() {
    try {
      const [agentCtx, rawSyn, rawPlan, rawDem, rawParamsSyn, rawPap] = await Promise.all([
        loadAgentContext(CFG.fallbackAgents),
        grist.docApi.fetchTable(CFG.syntheseTable).catch(() => null),
        grist.docApi.fetchTable(CFG.planningTable).catch(() => null),
        grist.docApi.fetchTable("Demandes_Periodes").catch(() => null),
        grist.docApi.fetchTable("Parametres_Synthese").catch(() => null),
        grist.docApi.fetchTable("Permanences_PAP").catch(() => null),
      ]);

      const synRows = rawSyn ? tableToRows(rawSyn) : [];
      const paramSynRows = rawParamsSyn ? tableToRows(rawParamsSyn) : [];
      state.enabledCodes = buildEnabledCodes(paramSynRows);
      state.planRows = rawPlan ? tableToRows(rawPlan) : [];
      state.demRows = rawDem ? tableToRows(rawDem) : [];
      state.papRows = rawPap ? tableToRows(rawPap) : [];
      state.year = detectYear(state.planRows, state.demRows);

      state.agentsByName = new Map();
      for (const a of (agentCtx.agentRows || [])) {
        if (a && a.Nom) state.agentsByName.set(a.Nom, a);
      }

      state.syntheseByName = new Map();
      state.syntheseByCode = new Map();
      for (const s of synRows) {
        if (s && s.Agent) state.syntheseByName.set(s.Agent, s);
        if (s && s.Code_Agent) state.syntheseByCode.set(s.Code_Agent, s);
      }

      // Pour un agent non-encadrant, Synthese est filtrée par ACL sur sa seule ligne
      const visibleSynNames = synRows.map(s => s.Agent).filter(Boolean);
      const isManager = agentCtx.isManager && (visibleSynNames.length > 1 || (agentCtx.agentRows || []).some(a => a.Est_Connecte === true && a.Est_Encadrant === true));
      state.isManager = isManager;

      let targetAgent = agentCtx.connectedAgent || "";
      if (!targetAgent && visibleSynNames.length === 1) {
        targetAgent = visibleSynNames[0];
      }
      if (!targetAgent && agentCtx.activeAgents.length > 0) {
        targetAgent = agentCtx.activeAgents[0];
      }

      if (isManager) {
        state.agentList = agentCtx.activeAgents.length > 0 ? agentCtx.activeAgents : visibleSynNames;
        agentSelect.innerHTML = state.agentList
          .map(n => '<option value="' + escapeHtml(n) + '">' + escapeHtml(n) + '</option>')
          .join("");
        if (targetAgent && state.agentList.includes(targetAgent)) {
          agentSelect.value = targetAgent;
        } else if (state.agentList.length > 0) {
          targetAgent = state.agentList[0];
          agentSelect.value = targetAgent;
        }
        managerPickerWrap.classList.remove("hidden");
      } else {
        managerPickerWrap.classList.add("hidden");
      }

      state.selectedAgent = targetAgent;
      if (!state.selectedAgent) {
        loadingBox.textContent = "Aucune fiche agent active associée à votre session.";
        return;
      }

      loadingBox.classList.add("hidden");
      mainContent.classList.remove("hidden");
      renderAgentSynthese(state.selectedAgent);
    } catch (err) {
      loadingBox.textContent = "Impossible de charger votre synthèse : " + formatGristError(err);
    }
  }

  agentSelect.addEventListener("change", function() {
    state.selectedAgent = agentSelect.value;
    if (state.selectedAgent) renderAgentSynthese(state.selectedAgent);
  });

  btnPrint.addEventListener("click", function() {
    window.print();
  });

  init();
})();
"""

    js_code = js_template.replace("__CFG_JSON__", cfg_json)

    html_body = f"""<style>{MA_SYNTHESE_CSS}</style>
<div class="page">
  <div id="loadingBox" class="loading-box">Chargement de votre synthèse annuelle…</div>
  <div id="mainContent" class="hidden">
    <div class="header-bar">
      <div class="header-id">
        <div class="header-title-row">
          <h1 id="agentName">Ma synthèse</h1>
          <div id="agentBadges"></div>
        </div>
        <p id="headerSub" class="header-sub"></p>
      </div>
      <div class="header-actions">
        <div id="managerPickerWrap" class="manager-picker hidden">
          <label for="agentSelect">Agent :</label>
          <select id="agentSelect"></select>
        </div>
        <button type="button" id="btnPrint" class="btn-action">Imprimer</button>
      </div>
    </div>

    <div class="rythme-card">
      <h2 class="section-label">Rythme de travail actif</h2>
      <div id="rythmeGrid" class="rythme-grid"></div>
    </div>

    <div id="cardsGrid" class="cards-grid"></div>
    <div id="emptyCountersCard" class="panel-card hidden">
      <p class="empty-msg">Aucun jour comptabilisé pour le moment.</p>
    </div>

    <div id="pendingCard" class="panel-card hidden">
      <h2 class="section-label">Demandes en attente de validation</h2>
      <div id="pendingList" class="pending-list"></div>
    </div>

    <div id="monthlyPanel" class="panel-card">
      <div class="panel-header">
        <h2 id="monthlyTitle" class="section-label">Récapitulatif mensuel</h2>
      </div>
      <div class="table-wrap">
        <table class="monthly-table" id="monthlyTable">
          <thead id="monthlyHead"></thead>
          <tbody id="monthlyBody"></tbody>
          <tfoot id="monthlyFoot"></tfoot>
        </table>
      </div>
    </div>
  </div>
</div>"""

    return {"_html": html_body, "_js": js_code}
