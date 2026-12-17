# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML plein écran d'arbitrage des congés pour les gestionnaires."""

import html as _html
import json

from config import (
    PLANNING_ANNEE,
    SEUIL_AGENTS_HORS_ENCADRANTS_MIN,
    SEUIL_ENCADRANTS_MIN,
    SEUIL_PERMANENCE_WE,
    SITES_SERVICE,
)
from widgets.formulaire_html import (
    COMMON_JS_HELPERS,
    CONGES_NECESSITANT_VALIDATION,
    DEFAULT_AGENTS_CHOICES,
    WE_FERIES_NECESSITANT_VALIDATION,
    construire_options_custom_widget,
)

ORDER_MAP = {}

DEFAULT_SEUILS = {
    "encadrants": SEUIL_ENCADRANTS_MIN,
    "agents": SEUIL_AGENTS_HORS_ENCADRANTS_MIN,
    "we": SEUIL_PERMANENCE_WE,
}

SANS_WE_CODES = ["ASEN", "ASIE", "ST", "DT", "JFT"]

DEFAULT_ABSENT_CODES = [
    "CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA", "MO", "CM", "CPAT", "ADOP", "TP", "JF", "REPOS",
]

MOIS_FR = [
    "Janvier 2027", "Février 2027", "Mars 2027", "Avril 2027",
    "Mai 2027", "Juin 2027", "Juillet 2027", "Août 2027",
    "Septembre 2027", "Octobre 2027", "Novembre 2027", "Décembre 2027",
]

BADGE_COLORS = {
    "Repos": {"bg": "#fff4e6", "fg": "#d9480f"},
    "JF": {"bg": "#d0ebff", "fg": "#1864ab"},
    "RH": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "1/2 RH": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "JOP": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "1/2 JOP": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "RC": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "1/2 RC": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "REC": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "1/2 REC": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "RJOP": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "1/2 RJOP": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "RHN": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "1/2 RHN": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "JSOL": {"bg": "#ffe8cc", "fg": "#c2410c"},
    "TT_FLOT": {"bg": "#c5f6fa", "fg": "#0c8599"},
    "1/2 TT_FLOT": {"bg": "#c5f6fa", "fg": "#0c8599"},
    "RS": {"bg": "#e9ecef", "fg": "#495057"},
    "RCM": {"bg": "#e9ecef", "fg": "#495057"},
    "ST": {"bg": "#d3f9d8", "fg": "#2b8a3e"},
    "DT": {"bg": "#d3f9d8", "fg": "#2b8a3e"},
    "JFT": {"bg": "#d3f9d8", "fg": "#2b8a3e"},
    "ASIE": {"bg": "#fff3bf", "fg": "#f08c00"},
    "ASEN": {"bg": "#fff3bf", "fg": "#f08c00"},
    "CA": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "1/2 CA": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "CAEX": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "1/2 CAEX": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "CAMA": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "1/2 CAMA": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "RTT": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "1/2 RTT": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "FRAC": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "1/2 FRAC": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "CET": {"bg": "#f3d9fa", "fg": "#862e9c"},
    "FORM": {"bg": "#e8eaf6", "fg": "#283593"},
    "ASA": {"bg": "#fce4ec", "fg": "#ad1457"},
    "1/2 ASA": {"bg": "#fce4ec", "fg": "#ad1457"},
    "MO": {"bg": "#ffebee", "fg": "#b71c1c"},
    "1/2 MO": {"bg": "#ffebee", "fg": "#b71c1c"},
    "CM": {"bg": "#ffebee", "fg": "#b71c1c"},
    "CPAT": {"bg": "#ffebee", "fg": "#b71c1c"},
    "ADOP": {"bg": "#ffebee", "fg": "#b71c1c"},
    "TP": {"bg": "#f1f5f9", "fg": "#334155"},
    "1/2 TP": {"bg": "#f1f5f9", "fg": "#334155"},
}

EVENT_COLORS_VIVID = {
    "Vert": {"bg": "#43a047", "fg": "#ffffff", "bd": "#388e3c"},
    "Bleu": {"bg": "#1e88e5", "fg": "#ffffff", "bd": "#1976d2"},
    "Orange": {"bg": "#fb8c00", "fg": "#ffffff", "bd": "#f57c00"},
    "Violet": {"bg": "#8e24aa", "fg": "#ffffff", "bd": "#7b1fa2"},
    "Ardoise": {"bg": "#546e7a", "fg": "#ffffff", "bd": "#455a64"},
    "Gris": {"bg": "#78909c", "fg": "#ffffff", "bd": "#607d8b"},
    "Cyan": {"bg": "#00acc1", "fg": "#ffffff", "bd": "#0097a7"},
    "Rouge": {"bg": "#e53935", "fg": "#ffffff", "bd": "#d32f2f"},
    "Jaune": {"bg": "#fdd835", "fg": "#000000", "bd": "#fbc02d"},
}

ARBITRAGE_CSS = """
*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  height: 100%;
  background: #f8fafc;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 12px;
  line-height: 1.4;
}
.app-shell {
  display: flex;
  flex-direction: column;
  height: 100vh;
  overflow: hidden;
}
.top-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px 12px;
  padding: 9px 14px;
  background: #ffffff;
  border-bottom: 1px solid #cbd5e1;
  z-index: 40;
}
.top-left {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 10px;
}
.page-title {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
  color: #1e293b;
}
.kpi-strip {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.kpi-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  border: 1px solid transparent;
}
.kpi-pending { background: #fef3c7; color: #92400e; border-color: #fcd34d; }
.kpi-annul { background: #f3e8ff; color: #6b21a8; border-color: #d8b4fe; }
.kpi-alert { background: #fee2e2; color: #991b1b; border-color: #fca5a5; }
.kpi-ok { background: #dcfce7; color: #166534; border-color: #86efac; }
.top-controls {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.btn-group {
  display: inline-flex;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  overflow: hidden;
  background: #ffffff;
}
.btn-seg {
  border: none;
  border-right: 1px solid #cbd5e1;
  background: #ffffff;
  color: #334155;
  padding: 5px 10px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-seg:last-child { border-right: none; }
.btn-seg:hover { background: #f1f5f9; }
.btn-seg.active { background: #1d4ed8; color: #ffffff; }
.nav-box {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
.btn-ctl, .select-ctl {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #1e293b;
  border-radius: 6px;
  padding: 5px 9px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-ctl:hover { background: #f1f5f9; }
.btn-ctl-primary {
  background: #1d4ed8;
  border-color: #1d4ed8;
  color: #ffffff;
}
.btn-ctl-primary:hover { background: #1e40af; }
.btn-ctl-recent {
  background: #f8fafc;
  border-color: #94a3b8;
  color: #334155;
}
.shortcuts-bar {
  display: flex;
  align-items: center;
  gap: 8px;
  padding: 7px 14px;
  background: #f1f5f9;
  border-bottom: 1px solid #cbd5e1;
  overflow-x: auto;
  flex-shrink: 0;
}
.shortcuts-label {
  font-size: 11px;
  font-weight: 700;
  color: #475569;
  white-space: nowrap;
}
.shortcut-pill {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  padding: 4px 10px;
  border-radius: 999px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #1e293b;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  white-space: nowrap;
  cursor: pointer;
}
.shortcut-pill:hover { border-color: #1d4ed8; background: #eff6ff; }
.shortcut-pill.active {
  background: #1d4ed8;
  border-color: #1d4ed8;
  color: #ffffff;
}
.shortcut-pill.has-alert:not(.active) {
  border-color: #ef4444;
  background: #fef2f2;
  color: #991b1b;
}
.shortcut-count {
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10.5px;
  background: rgba(15, 23, 42, 0.08);
}
.shortcut-pill.active .shortcut-count {
  background: rgba(255, 255, 255, 0.22);
}
.shortcut-alert-dot {
  display: inline-block;
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 10.5px;
  font-weight: 700;
  background: #dc2626;
  color: #ffffff;
}
.shortcut-empty {
  font-size: 11.5px;
  color: #15803d;
  font-weight: 600;
}
.legend-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 5px 14px;
  background: #ffffff;
  border-bottom: 1px solid #e2e8f0;
  font-size: 11px;
  color: #475569;
  flex-shrink: 0;
}
.legend-items {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 12px;
}
.legend-item {
  display: inline-flex;
  align-items: center;
  gap: 5px;
}
.leg-swatch {
  display: inline-block;
  width: 14px;
  height: 12px;
  border-radius: 3px;
}
.leg-valid { background: #f3d9fa; border: 1px solid #d8b4fe; }
.leg-pending { background: #fef3c7; border: 2px dashed #d97706; }
.leg-alert { background: #fee2e2; border: 2px dashed #dc2626; }
.leg-annul { background: #f3e8ff; border: 2px dashed #7c3aed; }
.leg-vac { background: #ede9fe; border: 1px solid #c4b5fd; }
.main-body {
  flex: 1;
  display: flex;
  min-height: 0;
  overflow: hidden;
  position: relative;
}
.timeline-pane {
  flex: 1;
  min-width: 0;
  overflow: auto;
  background: #ffffff;
}
.timeline-table {
  border-collapse: separate;
  border-spacing: 0;
  width: 100%;
  background: #ffffff;
}
.timeline-table th,
.timeline-table td {
  border-right: 1px solid #e2e8f0;
  border-bottom: 1px solid #e2e8f0;
  padding: 3px 4px;
  text-align: center;
  vertical-align: middle;
}
.col-agent-sticky {
  position: sticky;
  left: 0;
  width: 190px;
  min-width: 190px;
  max-width: 190px;
  text-align: left !important;
  background: #ffffff;
  z-index: 15;
  padding: 5px 8px !important;
  border-right: 2px solid #cbd5e1 !important;
}
.timeline-table thead tr.row-days th {
  position: sticky;
  top: 0;
  z-index: 20;
  background: #1e293b;
  color: #ffffff;
  min-width: 66px;
  height: 52px;
  padding: 4px 3px;
  font-weight: 600;
}
.timeline-table thead tr.row-days th.col-agent-sticky {
  z-index: 35;
  background: #0f172a;
  color: #ffffff;
}
.timeline-table thead tr.row-eff th {
  position: sticky;
  top: 52px;
  z-index: 20;
  background: #f8fafc;
  color: #0f172a;
  height: 44px;
  padding: 3px 3px;
  border-bottom: 2px solid #cbd5e1;
}
.timeline-table thead tr.row-eff th.col-agent-sticky {
  z-index: 35;
  background: #f1f5f9;
  font-size: 10.5px;
  color: #334155;
}
.day-hdr-btn {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  width: 100%;
  border: none;
  background: transparent;
  color: inherit;
  font-family: inherit;
  font-size: 11px;
  cursor: pointer;
  padding: 1px;
}
.day-hdr-btn:hover { opacity: 0.9; text-decoration: underline; }
.th-we { background: #334155 !important; }
.th-jf { background: #1e3a8a !important; }
.th-vac { box-shadow: inset 0 3px 0 #a78bfa; }
.th-today { box-shadow: inset 0 3px 0 #38bdf8; }
.th-day-ops {
  display: inline-block;
  max-width: 60px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  padding: 0 4px;
  border-radius: 3px;
  font-size: 10.5px;
  font-weight: 700;
}
.eff-cell-alert {
  background: #fef2f2 !important;
  color: #991b1b !important;
}
.eff-cell-warn {
  background: #fffbeb !important;
  color: #92400e !important;
}
.eff-cell-we {
  background: #f1f5f9 !important;
  color: #64748b !important;
}
.eff-main {
  font-size: 11.5px;
  font-weight: 700;
  white-space: nowrap;
}
.eff-sub {
  font-size: 10.5px;
  color: #475569;
  white-space: nowrap;
}
.eff-sub-bad {
  color: #dc2626;
  font-weight: 700;
}
.group-row td {
  background: #e2e8f0;
  color: #1e293b;
  font-weight: 700;
  font-size: 11px;
  text-align: left !important;
  padding: 4px 10px !important;
}
.group-row td.col-agent-sticky {
  background: #e2e8f0;
  border-right: none !important;
}
.agent-row:hover td:not(.col-agent-sticky) {
  background-color: #f8fafc;
}
.agent-cell-inner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
}
.agent-name {
  font-weight: 600;
  color: #0f172a;
  white-space: nowrap;
  overflow: hidden;
  text-overflow: ellipsis;
}
.agent-badges {
  display: inline-flex;
  align-items: center;
  gap: 3px;
  flex-shrink: 0;
}
.brig-tag {
  display: inline-block;
  padding: 1px 4px;
  border-radius: 3px;
  font-size: 10.5px;
  font-weight: 700;
  color: #ffffff;
}
.brig-site-0 { background: #2563eb; }
.brig-site-1 { background: #16a34a; }
.brig-site-2 { background: #d97706; }
.brig-site-3 { background: #7c3aed; }
.brig-site-def { background: #475569; }
.quot-tag {
  padding: 1px 4px;
  border-radius: 3px;
  font-size: 10.5px;
  font-weight: 600;
  background: #fff7ed;
  color: #c2410c;
  border: 1px solid #fed7aa;
}
.cell-we { background: #f1f5f9; }
.cell-vac { background: #f5f3ff; }
.cell-jf { background: #eff6ff; }
.cell-selected-day { box-shadow: inset 0 0 0 2px #3b82f6; }
.cell-stack {
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  gap: 2px;
  min-height: 28px;
}
.slot-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  padding: 2px 5px;
  border-radius: 4px;
  font-size: 10.5px;
  font-weight: 600;
  max-width: 60px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.req-btn {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  gap: 2px;
  padding: 2px 5px;
  border-radius: 5px;
  font-family: inherit;
  font-size: 10.5px;
  font-weight: 700;
  cursor: pointer;
  max-width: 62px;
  white-space: nowrap;
}
.req-btn:hover { transform: translateY(-1px); box-shadow: 0 2px 4px rgba(15, 23, 42, 0.16); }
.req-btn-pending {
  background: #fef3c7;
  color: #92400e;
  border: 2px dashed #d97706;
}
.req-btn-alert {
  background: #fee2e2;
  color: #991b1b;
  border: 2px dashed #dc2626;
}
.req-btn-annul {
  background: #f3e8ff;
  color: #6b21a8;
  border: 2px dashed #7c3aed;
}
.req-btn-selected {
  outline: 2px solid #1d4ed8;
  outline-offset: 1px;
}
.side-panel {
  width: 430px;
  max-width: 48vw;
  min-width: 340px;
  background: #ffffff;
  border-left: 2px solid #cbd5e1;
  display: flex;
  flex-direction: column;
  z-index: 30;
  box-shadow: -4px 0 16px rgba(15, 23, 42, 0.08);
}
.side-panel.hidden { display: none !important; }
.panel-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  padding: 12px 14px;
  background: #f8fafc;
  border-bottom: 1px solid #cbd5e1;
}
.panel-title {
  margin: 0;
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}
.panel-sub {
  margin: 3px 0 0;
  font-size: 11.5px;
  color: #475569;
}
.btn-close {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #334155;
  border-radius: 6px;
  width: 28px;
  height: 28px;
  font-size: 14px;
  font-weight: 700;
  cursor: pointer;
  flex-shrink: 0;
}
.btn-close:hover { background: #f1f5f9; }
.panel-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 14px;
  display: flex;
  flex-direction: column;
  gap: 12px;
}
.req-card {
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 10px 12px;
  background: #ffffff;
}
.req-card-primary {
  border-left: 4px solid #1d4ed8;
  background: #f8fafc;
}
.req-card-head {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.req-agent-title {
  font-size: 13px;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
}
.status-chip {
  padding: 2px 7px;
  border-radius: 999px;
  font-size: 10.5px;
  font-weight: 700;
  white-space: nowrap;
}
.chip-pending { background: #fef3c7; color: #92400e; }
.chip-annul { background: #f3e8ff; color: #6b21a8; }
.chip-valid { background: #dcfce7; color: #166534; }
.chip-refused { background: #fee2e2; color: #991b1b; }
.rank-chip {
  padding: 1px 6px;
  border-radius: 4px;
  font-size: 10.5px;
  font-weight: 700;
  background: #e0f2fe;
  color: #0369a1;
}
.req-meta {
  font-size: 12px;
  color: #1e293b;
  margin-bottom: 8px;
}
.conflict-box {
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 6px;
  padding: 6px 8px;
  margin-bottom: 8px;
  font-size: 11px;
  color: #991b1b;
}
.conflict-box ul {
  margin: 2px 0 0;
  padding-left: 16px;
}
.gain-box {
  background: #ecfdf5;
  border: 1px solid #a7f3d0;
  border-radius: 6px;
  padding: 5px 8px;
  margin-bottom: 8px;
  font-size: 11px;
  color: #065f46;
  font-weight: 600;
}
.equity-grid {
  display: flex;
  flex-direction: column;
  gap: 4px;
  background: #f1f5f9;
  border-radius: 6px;
  padding: 7px 9px;
  margin-bottom: 9px;
  font-size: 11px;
}
.equity-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
}
.equity-k {
  color: #475569;
  font-weight: 600;
  flex-shrink: 0;
}
.equity-v {
  color: #0f172a;
  text-align: right;
}
.comment-line {
  margin-top: 2px;
  font-style: italic;
  color: #334155;
}
.refus-input {
  width: 100%;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 11.5px;
  margin-bottom: 7px;
}
.action-row {
  display: flex;
  gap: 7px;
}
.btn-act {
  flex: 1;
  padding: 7px 10px;
  border: none;
  border-radius: 6px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
}
.btn-act:disabled { opacity: 0.55; cursor: not-allowed; }
.btn-accept { background: #16a34a; color: #ffffff; }
.btn-accept:hover:not(:disabled) { background: #15803d; }
.btn-refuse { background: #dc2626; color: #ffffff; }
.btn-refuse:hover:not(:disabled) { background: #b91c1c; }
.btn-annul-confirm { background: #7c3aed; color: #ffffff; }
.btn-annul-confirm:hover:not(:disabled) { background: #6d28d9; }
.btn-keep { background: #475569; color: #ffffff; }
.btn-keep:hover:not(:disabled) { background: #334155; }
.btn-undo { background: #e2e8f0; color: #1e293b; }
.btn-undo:hover:not(:disabled) { background: #cbd5e1; }
.banner-error {
  margin: 12px 14px;
  padding: 10px 12px;
  border-radius: 8px;
  background: #fef2f2;
  border: 1px solid #fca5a5;
  color: #991b1b;
  font-weight: 600;
}
.toast-bar {
  position: fixed;
  bottom: 16px;
  left: 50%;
  transform: translateX(-50%);
  display: flex;
  align-items: center;
  gap: 12px;
  background: #0f172a;
  color: #ffffff;
  padding: 9px 14px;
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.25);
  font-size: 12px;
  z-index: 60;
}
.toast-bar.hidden { display: none !important; }
.toast-undo {
  border: 1px solid #94a3b8;
  background: #1e293b;
  color: #ffffff;
  border-radius: 5px;
  padding: 4px 9px;
  font-family: inherit;
  font-size: 11px;
  font-weight: 700;
  cursor: pointer;
}
.toast-undo:hover { background: #334155; }
.validation-mode-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  padding: 7px 14px;
  border-bottom: 1px solid #cbd5e1;
  font-size: 12px;
}
.validation-mode-bar.is-strict {
  background: #f8fafc;
  border-bottom-color: #e2e8f0;
  color: #334155;
}
.validation-mode-bar.is-free {
  background: #fffbeb;
  border-bottom-color: #fcd34d;
  color: #78350f;
}
.validation-mode-info {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.mode-badge {
  display: inline-block;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}
.validation-mode-bar.is-strict .mode-badge {
  background: #e2e8f0;
  color: #1e293b;
}
.validation-mode-bar.is-free .mode-badge {
  background: #fde68a;
  color: #92400e;
}
.mode-text {
  font-weight: 500;
}
.btn-mode-toggle {
  font-weight: 600;
}
.validation-mode-bar.is-free .btn-mode-toggle {
  background: #92400e;
  border-color: #78350f;
  color: #ffffff;
}
.validation-mode-bar.is-free .btn-mode-toggle:hover:not(:disabled) {
  background: #78350f;
}
.kpi-rythme { background: #e0f2fe; color: #0369a1; border-color: #bae6fd; }
.kpi-we { background: #d3f9d8; color: #2b8a3e; border-color: #8ce99a; }
.we-filter-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px 12px;
  padding: 6px 14px;
  background: #f0fdf4;
  border-bottom: 1px solid #bbf7d0;
}
.we-filter-label {
  font-size: 11px;
  font-weight: 700;
  color: #166534;
}
.shortcut-we-ok-dot {
  display: inline-block;
  padding: 0 5px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  background: #dcfce7;
  color: #166534;
  border: 1px solid #86efac;
}
.shortcut-we-conflict-dot {
  display: inline-block;
  padding: 0 5px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  background: #fee2e2;
  color: #991b1b;
  border: 1px solid #fca5a5;
}
.req-btn-we-valid {
  background: #d3f9d8;
  color: #1b4332;
  border: 1px solid #40c057;
}
.req-btn-we-valid:hover {
  background: #b2f2bb;
}
.btn-batch-we {
  margin-top: 8px;
  width: 100%;
  background: #16a34a;
  color: #ffffff;
  border: 1px solid #15803d;
  font-weight: 700;
}
.btn-batch-we:hover:not(:disabled) {
  background: #15803d;
}
.we-summary-box {
  background: #f0fdf4;
  border: 1px solid #86efac;
  border-radius: 8px;
  padding: 9px 11px;
  margin-bottom: 10px;
  font-size: 11px;
  color: #14532d;
}
.we-summary-box.we-summary-alert {
  background: #fffbeb;
  border-color: #fcd34d;
  color: #78350f;
}
.we-summary-title {
  font-weight: 700;
  font-size: 12px;
  margin-bottom: 4px;
}
.we-summary-line {
  margin-top: 3px;
  line-height: 1.4;
}
.we-scope-chip {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  margin-left: 4px;
  background: #d3f9d8;
  color: #2b8a3e;
  border: 1px solid #8ce99a;
}
.we-scope-chip.is-single {
  background: #e0f2fe;
  color: #0369a1;
  border-color: #bae6fd;
}
.we-warn-chip {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 700;
  margin-left: 4px;
  background: #fff3bf;
  color: #b45309;
  border: 1px solid #fcd34d;
}
.rythmes-pane {
  flex: 1;
  overflow-y: auto;
  padding: 16px;
  background: #f8fafc;
}
.ry-empty {
  max-width: 680px;
  margin: 24px auto;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 22px;
  text-align: center;
  color: #475569;
  font-size: 13px;
}
.ry-grid {
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(420px, 1fr));
  gap: 12px;
  max-width: 1280px;
  margin: 0 auto;
}
.ry-card {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  padding: 13px 15px;
  box-shadow: 0 1px 3px rgba(15, 23, 42, 0.04);
}
.ry-card-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}
.ry-cols {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 10px;
  margin-bottom: 10px;
}
.ry-col {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 7px;
  padding: 8px 10px;
  font-size: 12px;
}
.ry-col-new {
  background: #eff6ff;
  border-color: #bfdbfe;
}
.ry-col-title {
  font-size: 11px;
  font-weight: 700;
  color: #475569;
  margin-bottom: 4px;
  text-transform: uppercase;
}
.ry-col-new .ry-col-title { color: #1d4ed8; }
@media (max-width: 960px) {
  .main-body { flex-direction: column; overflow-y: auto; }
  .side-panel { width: 100%; max-width: 100%; min-width: 0; border-left: none; border-top: 2px solid #cbd5e1; }
  .ry-grid { grid-template-columns: 1fr; }
  .ry-cols { grid-template-columns: 1fr; }
}
.hidden { display: none !important; }
"""


def _wrap_arbitrage_html_doc(title, body_inner):
    """Enveloppe le corps du widget d'arbitrage dans un document HTML autonome."""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{title}</title>\n"
        '  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>\n'
        f"  <style>{ARBITRAGE_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_inner}\n"
        "</body>\n"
        "</html>"
    )


def generer_widget_arbitrage_conges(agents_choices=None, sites_service=None, annee=None):
    """Génère le code HTML et JS de la page plein écran 'Arbitrages'."""
    agents = list(agents_choices or DEFAULT_AGENTS_CHOICES)
    sites = list(SITES_SERVICE if sites_service is None else sites_service)
    annee_cible = int(annee or PLANNING_ANNEE)
    site_names = [
        s["nom"].strip() if isinstance(s, dict) else str(s or "").strip()
        for s in sites
        if (s.get("nom") if isinstance(s, dict) else s)
    ]
    if len(site_names) >= 2:
        brigade_filter_html = (
            '        <div class="btn-group" id="brigadeFilterGroup" role="group" aria-label="Filtre par implantation">\n'
            '          <button type="button" class="btn-seg active" data-brigade="ALL">Tout le service</button>\n'
            + "".join(
                f'          <button type="button" class="btn-seg" data-brigade="{_html.escape(s, quote=True)}">{_html.escape(s)}</button>\n'
                for s in site_names
            )
            + '        </div>'
        )
    else:
        brigade_filter_html = '        <div class="btn-group" id="brigadeFilterGroup" role="group" aria-label="Filtre par implantation" style="display:none;"></div>'

    mois_opts = "\n".join(
        f'          <option value="{idx + 1}">{label}</option>'
        for idx, label in enumerate(MOIS_FR)
    )

    body_html = f"""  <div class="app-shell">
    <header class="top-bar">
      <div class="top-left">
        <h1 class="page-title">Arbitrages</h1>
        <div class="btn-group" id="arbModeGroup" role="tablist" aria-label="Volet d'arbitrage">
          <button type="button" class="btn-seg active" id="btnViewConges" data-view="conges">Congés à arbitrer (0)</button>
          <button type="button" class="btn-seg" id="btnViewWeFeries" data-view="we_feries">WE et fériés (0)</button>
          <button type="button" class="btn-seg" id="btnViewRythmes" data-view="rythmes">Rythmes et temps partiel (0)</button>
        </div>
        <div id="kpiStrip" class="kpi-strip"></div>
      </div>
      <div class="top-controls">
{brigade_filter_html}
        <div class="btn-group" id="windowModeGroup" role="group" aria-label="Amplitude d'affichage">
          <button type="button" class="btn-seg active" data-mode="quinzaine">Quinzaine</button>
          <button type="button" class="btn-seg" data-mode="mois">Mois</button>
        </div>
        <div class="nav-box">
          <button type="button" id="btnPrev" class="btn-ctl" title="Période précédente">◀</button>
          <select id="monthSelect" class="select-ctl" aria-label="Choisir un mois">
{mois_opts}
          </select>
          <button type="button" id="btnNext" class="btn-ctl" title="Période suivante">▶</button>
          <button type="button" id="btnToday" class="btn-ctl btn-ctl-primary">Aujourd'hui</button>
        </div>
        <button type="button" id="btnRecent" class="btn-ctl btn-ctl-recent hidden">Décisions récentes (0)</button>
        <button type="button" id="btnRefresh" class="btn-ctl">Actualiser</button>
      </div>
    </header>

    <div id="validationModeBar" class="validation-mode-bar is-strict hidden" role="status">
      <div class="validation-mode-info">
        <span id="validationModeBadge" class="mode-badge">Validation hiérarchique active</span>
        <span id="validationModeText" class="mode-text">Les congés, week-ends/fériés travaillés (ST, DT, JFT) et changements de rythme sont soumis à arbitrage.</span>
      </div>
      <div class="validation-mode-actions">
        <button type="button" id="btnToggleValidation" class="btn-ctl btn-mode-toggle">Passer en saisie prévisionnelle libre</button>
      </div>
    </div>

    <div id="weFilterBar" class="we-filter-bar hidden" role="group" aria-label="Filtre des week-ends et jours fériés">
      <span class="we-filter-label">Affichage WE et fériés :</span>
      <div class="btn-group" id="weFilterGroup">
        <button type="button" class="btn-seg active" id="btnWeFilterArbitrate" data-wefilter="to_arbitrate">À arbitrer (0)</button>
        <button type="button" class="btn-seg" id="btnWeFilterAll" data-wefilter="all">Tous les WE et fériés (0)</button>
      </div>
    </div>

    <div id="shortcutsBar" class="shortcuts-bar">
      <span class="shortcuts-label">Périodes à arbitrer :</span>
      <span id="shortcutsList" style="display:flex; gap:6px; align-items:center;"></span>
    </div>

    <div class="legend-bar">
      <div class="legend-items">
        <span class="legend-item"><span class="leg-swatch leg-valid"></span> Congé ou repos validé</span>
        <span class="legend-item"><span class="leg-swatch leg-pending"></span> Demande en attente</span>
        <span class="legend-item"><span class="leg-swatch leg-alert"></span> Sous-effectif ou conflit opération</span>
        <span class="legend-item"><span class="leg-swatch leg-annul"></span> Annulation demandée</span>
        <span class="legend-item"><span class="leg-swatch leg-vac"></span> Vacances scolaires zone A</span>
      </div>
      <div id="windowRangeLabel" style="font-weight:600;"></div>
    </div>

    <div id="errorBox" class="banner-error hidden" role="alert"></div>

    <div class="main-body">
      <div id="timelinePane" class="timeline-pane">
        <table class="timeline-table" id="timelineTable">
          <thead id="timelineHead"></thead>
          <tbody id="timelineBody"></tbody>
        </table>
      </div>
      <div id="rythmesPane" class="rythmes-pane hidden"></div>
      <aside id="sidePanel" class="side-panel hidden" aria-label="Comparatif d'arbitrage">
        <div class="panel-header">
          <div>
            <h2 id="panelTitle" class="panel-title">Comparatif</h2>
            <p id="panelSub" class="panel-sub"></p>
          </div>
          <button type="button" id="btnClosePanel" class="btn-close" title="Fermer">✕</button>
        </div>
        <div id="panelBody" class="panel-body"></div>
      </aside>
    </div>

    <div id="toastBar" class="toast-bar hidden" role="status">
      <span id="toastText"></span>
      <button type="button" id="btnToastUndo" class="toast-undo hidden">Annuler cette décision</button>
    </div>
  </div>"""

    cfg_json = json.dumps({
        "agentsFallback": agents,
        "orderMap": ORDER_MAP,
        "defaultSeuils": DEFAULT_SEUILS,
        "sansWeCodes": SANS_WE_CODES,
        "defaultAbsentCodes": DEFAULT_ABSENT_CODES,
        "congesValidation": CONGES_NECESSITANT_VALIDATION,
        "weFeriesValidation": WE_FERIES_NECESSITANT_VALIDATION,
        "badgeColors": BADGE_COLORS,
        "eventColorsVivid": EVENT_COLORS_VIVID,
    }, ensure_ascii=False)

    js_template = """
(function() {
  const CFG = __CFG_JSON__;
  __COMMON_HELPERS__

  grist.ready({ requiredAccess: "full" });

  const kpiStripEl = document.getElementById("kpiStrip");
  const viewModeBtns = Array.from(document.querySelectorAll("#arbModeGroup .btn-seg"));
  const btnViewCongesEl = document.getElementById("btnViewConges");
  const btnViewWeFeriesEl = document.getElementById("btnViewWeFeries");
  const btnViewRythmesEl = document.getElementById("btnViewRythmes");
  const weFilterBarEl = document.getElementById("weFilterBar");
  const weFilterBtns = Array.from(document.querySelectorAll("#weFilterGroup .btn-seg"));
  const btnWeFilterArbitrateEl = document.getElementById("btnWeFilterArbitrate");
  const btnWeFilterAllEl = document.getElementById("btnWeFilterAll");
  const shortcutsBarEl = document.getElementById("shortcutsBar");
  const legendBarEl = document.querySelector(".legend-bar");
  const brigadeFilterGroupEl = document.getElementById("brigadeFilterGroup");
  const windowModeGroupEl = document.getElementById("windowModeGroup");
  const navBoxEl = document.querySelector(".nav-box");
  const timelinePaneEl = document.getElementById("timelinePane");
  const rythmesPaneEl = document.getElementById("rythmesPane");
  const brigadeBtns = Array.from(document.querySelectorAll("#brigadeFilterGroup .btn-seg"));
  const modeBtns = Array.from(document.querySelectorAll("#windowModeGroup .btn-seg"));
  const btnPrevEl = document.getElementById("btnPrev");
  const btnNextEl = document.getElementById("btnNext");
  const monthSelectEl = document.getElementById("monthSelect");
  const btnTodayEl = document.getElementById("btnToday");
  const btnRecentEl = document.getElementById("btnRecent");
  const btnRefreshEl = document.getElementById("btnRefresh");
  const validationModeBarEl = document.getElementById("validationModeBar");
  const validationModeBadgeEl = document.getElementById("validationModeBadge");
  const validationModeTextEl = document.getElementById("validationModeText");
  const btnToggleValidationEl = document.getElementById("btnToggleValidation");
  const shortcutsListEl = document.getElementById("shortcutsList");
  const windowRangeLabelEl = document.getElementById("windowRangeLabel");
  const errorBoxEl = document.getElementById("errorBox");
  const timelineHeadEl = document.getElementById("timelineHead");
  const timelineBodyEl = document.getElementById("timelineBody");
  const sidePanelEl = document.getElementById("sidePanel");
  const panelTitleEl = document.getElementById("panelTitle");
  const panelSubEl = document.getElementById("panelSub");
  const panelBodyEl = document.getElementById("panelBody");
  const btnClosePanelEl = document.getElementById("btnClosePanel");
  const toastBarEl = document.getElementById("toastBar");
  const toastTextEl = document.getElementById("toastText");
  const btnToastUndoEl = document.getElementById("btnToastUndo");

  const CONGES_SET = new Set(CFG.congesValidation.map(c => normCode(c)));
  const WE_FERIES_SET = new Set((CFG.weFeriesValidation || ["ST", "DT", "JFT"]).map(c => normCode(c)));
  const ASTREINTES_SET = new Set(["ASEN", "ASIE"]);
  const SANS_WE_SET = new Set(CFG.sansWeCodes.map(c => normCode(c)));
  const DAYS_SHORT = ["Dim", "Lun", "Mar", "Mer", "Jeu", "Ven", "Sam"];
  const MONTHS_SHORT = ["janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."];

  function siteAbbr(siteName, allSites) {
    const s = String(siteName || "").trim();
    if (!s) return "";
    const initials = (allSites || []).map(x => String(x || "").trim().slice(0, 1).toUpperCase());
    const uniqueInitials = new Set(initials).size === initials.length;
    return uniqueInitials ? s.slice(0, 1).toUpperCase() : s;
  }

  const state = {
    activeView: "conges",
    weFilterMode: "to_arbitrate",
    brigadeFilter: "ALL",
    windowMode: "quinzaine",
    windowStartIso: "2027-01-04",
    hasInitializedWindow: false,
    selectedReqId: null,
    selectedDayIso: null,
    panelMode: null,
    recentDecisions: [],
    savingIds: new Set(),
    togglingValidation: false,
    toastTimer: null,
    data: null,
    inFlightLoad: null,
    reloadRequested: false,
  };

  const ACT_ALIASES = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
  };

  function normActLabel(s) {
    return String(s || "")
      .toUpperCase()
      .normalize("NFD")
      .replace(/[\\u0300-\\u036f]/g, "")
      .replace(/\\s+/g, " ")
      .trim();
  }

  function normCode(s) {
    return String(s || "").toUpperCase().replace(/1\\/2/g, "").replace(/\\s+/g, " ").trim();
  }

  function gristDateToIso(val) {
    if (val === null || val === undefined || val === "") return "";
    let ts = val;
    if (Array.isArray(val) && val[0] === "d") ts = val[1];
    if (typeof ts === "number" && !isNaN(ts)) {
      const ms = ts > 1e11 ? ts : ts * 1000;
      const d = new Date(ms);
      return d.getUTCFullYear() + "-" + String(d.getUTCMonth() + 1).padStart(2, "0") + "-" + String(d.getUTCDate()).padStart(2, "0");
    }
    const s = String(ts).trim();
    if (/^\\d{4}-\\d{2}-\\d{2}/.test(s)) return s.slice(0, 10);
    return "";
  }

  function parseGristDateTimeTs(val) {
    if (val === null || val === undefined || val === "") return null;
    let ts = val;
    if (Array.isArray(val) && (val[0] === "D" || val[0] === "d")) ts = val[1];
    if (typeof ts === "number" && !isNaN(ts)) {
      return ts > 1e11 ? ts / 1000 : ts;
    }
    const parsed = Date.parse(String(ts));
    return isNaN(parsed) ? null : parsed / 1000;
  }

  function formatDateFr(iso) {
    if (!iso) return "";
    const p = iso.split("-");
    return p[2] + "/" + p[1] + "/" + p[0];
  }

  function formatShortDateFr(iso) {
    if (!iso) return "";
    const p = iso.split("-");
    return p[2] + "/" + p[1];
  }

  function formatDateTimeParis(ts) {
    if (ts === null || ts === undefined) return "Non horodatée";
    try {
      return new Intl.DateTimeFormat("fr-FR", {
        timeZone: "Europe/Paris",
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      }).format(new Date(ts * 1000));
    } catch (e) {
      return "Non horodatée";
    }
  }

  function isoToUtcMs(iso) {
    const [y, m, d] = iso.split("-").map(Number);
    return Date.UTC(y, m - 1, d);
  }

  function utcMsToIso(ms) {
    const d = new Date(ms);
    return d.getUTCFullYear() + "-" + String(d.getUTCMonth() + 1).padStart(2, "0") + "-" + String(d.getUTCDate()).padStart(2, "0");
  }

  function addDaysIso(iso, delta) {
    return utcMsToIso(isoToUtcMs(iso) + delta * 86400000);
  }

  function weekdayUtc(iso) {
    return new Date(isoToUtcMs(iso)).getUTCDay();
  }

  function mondayOfWeekIso(iso) {
    const wd = weekdayUtc(iso);
    const diff = wd === 0 ? -6 : 1 - wd;
    const monday = addDaysIso(iso, diff);
    return monday < "2027-01-01" ? "2027-01-01" : monday;
  }

  function clamp2027(iso) {
    if (!iso || iso < "2027-01-01") return "2027-01-01";
    if (iso > "2027-12-31") return "2027-12-31";
    return iso;
  }

  function today2027Iso() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return clamp2027(y + "-" + m + "-" + d);
  }

  function fmtHalfNum(val) {
    const rounded = Math.round(val * 10) / 10;
    return Number.isInteger(rounded) ? String(rounded) : String(rounded).replace(".", ",");
  }

  function cleanGristList(val) {
    if (!Array.isArray(val)) return [];
    return val[0] === "L" ? val.slice(1) : val.slice();
  }

  function isAbsentCode(val, absentSet, extraAbsentSet) {
    if (!val) return false;
    const u = normActLabel(val);
    if (!u || u === "CASE VIDE" || u === "CASE VIDE (PRESENCE NORMALE)") return false;
    const uClean = u.includes("1/2") ? normActLabel(u.replace(/1\\/2/g, "")) : u;
    const candidates = [u];
    if (uClean && uClean !== u) candidates.push(uClean);
    if (ACT_ALIASES[u]) candidates.push(ACT_ALIASES[u]);
    if (uClean && ACT_ALIASES[uClean]) candidates.push(ACT_ALIASES[uClean]);
    for (const c of candidates) {
      if (absentSet && absentSet.has(c)) return true;
      if (extraAbsentSet && extraAbsentSet.has(c)) return true;
    }
    return false;
  }

  function getSlotsForCreneau(creneau) {
    if (creneau === "Matin uniquement") return [0];
    if (creneau === "Après-midi uniquement") return [1];
    return [0, 1];
  }

  function displayCodeForCreneau(motif, creneau) {
    const m = String(motif || "").trim();
    if (!m) return "";
    if (creneau === "Matin uniquement" || creneau === "Après-midi uniquement") {
      return m.startsWith("1/2") ? m : "1/2 " + m;
    }
    return m;
  }

  function getRequestCoveredDays(req, planningByIso) {
    const debIso = req.debIso;
    const finIso = req.finIso || debIso;
    if (!debIso || !finIso || finIso < debIso) return [];
    const start = debIso < "2027-01-01" ? "2027-01-01" : debIso;
    const end = finIso > "2027-12-31" ? "2027-12-31" : finIso;
    if (end < start) return [];
    const sansWe = SANS_WE_SET.has(normCode(req.motif));
    const days = [];
    for (let cur = start; cur <= end; cur = addDaysIso(cur, 1)) {
      const pRow = planningByIso.get(cur);
      const wd = weekdayUtc(cur);
      const isWe = wd === 0 || wd === 6;
      const isFerie = pRow ? Boolean(pRow.Est_Ferie) : false;
      if ((isWe || isFerie) && !req.inclureWe && !sansWe) {
        continue;
      }
      days.push(cur);
    }
    return days;
  }

  function buildDataModel(tables) {
    const rawAgents = tableToRows(tables.Agents);
    const activeAgents = rawAgents
      .filter(a => a.Nom && a.Nom !== "Tous les agents" && a.Code !== "TOUS" && a.Actif !== false)
      .sort((a, b) => {
        const oa = Number(a.Ordre_Affichage || 0) || 100;
        const ob = Number(b.Ordre_Affichage || 0) || 100;
        if (oa !== ob) return oa - ob;
        const ba = String(a.Brigade || "").localeCompare(String(b.Brigade || ""), "fr");
        if (ba !== 0) return ba;
        return String(a.Nom).localeCompare(String(b.Nom), "fr");
      });

    const agentsByNom = new Map();
    const agentsByCode = new Map();
    for (const a of activeAgents) {
      agentsByNom.set(a.Nom, a);
      if (a.Code) agentsByCode.set(a.Code, a);
    }

    const flagged = activeAgents.filter(a => a.Est_Connecte === true);
    let accessDenied = false;
    if (tables.accesDenied) {
      accessDenied = true;
    } else if (flagged.length === 1 && flagged[0].Est_Encadrant !== true && activeAgents.length === 1) {
      accessDenied = true;
    } else if (activeAgents.length === 1 && activeAgents[0].Est_Encadrant !== true) {
      accessDenied = true;
    }

    const seuils = {
      encadrants: CFG.defaultSeuils.encadrants !== undefined ? Number(CFG.defaultSeuils.encadrants) : 1,
      agents: CFG.defaultSeuils.agents !== undefined ? Number(CFG.defaultSeuils.agents) : 4,
      we: CFG.defaultSeuils.we !== undefined ? Number(CFG.defaultSeuils.we) : 2,
    };
    const activeSites = Array.from(new Set(activeAgents.map(a => String(a.Brigade || "").trim()).filter(Boolean))).sort();
    function siteBadgeClass(site) {
      const idx = activeSites.indexOf(site);
      return idx >= 0 ? ("brig-site-" + (idx % 4)) : "brig-site-def";
    }
    let validationParamId = null;
    let validationActive = true;
    for (const p of tableToRows(tables.Parametres)) {
      const cle = String(p.Cle || "").trim();
      const val = Number(p.Valeur);
      if (isNaN(val)) continue;
      if (cle === "seuil_encadrants_min") seuils.encadrants = val;
      else if (cle === "seuil_agents_hors_encadrants_min") seuils.agents = val;
      else if (cle === "seuil_permanence_we") seuils.we = val;
      else if (cle === "validation_conges_active") {
        validationParamId = p.id;
        validationActive = val !== 0;
      }
    }

    const refAbsentSet = new Set();
    const refCodes = tableToRows(tables.Referentiel_Codes);
    for (const rc of refCodes) {
      if (rc.Code && rc.Compte_Absent) {
        const cNorm = normActLabel(rc.Code);
        if (cNorm) {
          refAbsentSet.add(cNorm);
          if (ACT_ALIASES[cNorm]) refAbsentSet.add(ACT_ALIASES[cNorm]);
        }
      }
    }
    if (refAbsentSet.size === 0) {
      for (const c of CFG.defaultAbsentCodes) refAbsentSet.add(normActLabel(c));
    }

    const actAbsentSet = new Set();
    const typesById = new Map();
    for (const t of tableToRows(tables.Types_Evenements)) {
      const nomType = String(t.Nom || "").trim();
      const compteAbsent = Boolean(t.Compte_Absent);
      typesById.set(t.id, { Nom: nomType, Couleur: String(t.Couleur || "").trim(), Compte_Absent: compteAbsent });
      if (compteAbsent && nomType) {
        const tNorm = normActLabel(nomType);
        if (tNorm) {
          actAbsentSet.add(tNorm);
          if (ACT_ALIASES[tNorm]) actAbsentSet.add(ACT_ALIASES[tNorm]);
        }
      }
    }

    const absentSet = new Set([...refAbsentSet, ...actAbsentSet]);

    const planningByIso = new Map();
    for (const r of tableToRows(tables.Planning)) {
      const iso = gristDateToIso(r.Date);
      if (!iso) continue;
      let ea = {};
      if (r.Etat_Agents) {
        try {
          ea = typeof r.Etat_Agents === "string" ? JSON.parse(r.Etat_Agents) : r.Etat_Agents;
        } catch (e) {
          ea = {};
        }
      }
      planningByIso.set(iso, {
        iso,
        Jour: r.Jour || "",
        Est_Ferie: Boolean(r.Est_Ferie),
        Etat_Agents: ea || {},
      });
    }

    const events = [];
    for (const ev of tableToRows(tables.Evenements_Collectifs)) {
      const debIso = gristDateToIso(ev.Date_Debut);
      if (!debIso) continue;
      const finIso = gristDateToIso(ev.Date_Fin) || debIso;
      const typeInfo = typesById.get(ev.Type_Evenement) || { Nom: "", Couleur: "", Compte_Absent: false };
      const intitule = String(ev.Intitule || "").trim();
      const nomType = typeInfo.Nom;
      let label = "Événement collectif";
      if (intitule && nomType && intitule.toUpperCase() !== nomType.toUpperCase()) {
        label = nomType + " : " + intitule;
      } else {
        label = nomType || intitule || "Événement collectif";
      }
      const cibles = cleanGristList(ev.Agents_Concernes);
      events.push({
        id: ev.id,
        debIso,
        finIso,
        creneau: String(ev.Creneau || "Journée entière").trim() || "Journée entière",
        label,
        nomType,
        intitule,
        compteAbsent: Boolean(typeInfo.Compte_Absent),
        couleur: typeInfo.Couleur,
        toutLeService: Boolean(ev.Tout_Le_Service) || cibles.includes("Tout le service"),
        cibles,
      });
    }

    const vacances = [];
    for (const v of tableToRows(tables.Vacances_Scolaires)) {
      const debIso = gristDateToIso(v.Date_Debut);
      const finIso = gristDateToIso(v.Date_Fin) || debIso;
      if (!debIso || finIso < "2027-01-01" || debIso > "2027-12-31") continue;
      const zone = String(v.Zone || "").trim();
      if (zone && !zone.toLowerCase().includes("zone a")) continue;
      vacances.push({
        id: v.id,
        libelle: String(v.Libelle || "Vacances scolaires").trim(),
        debIso: debIso < "2027-01-01" ? "2027-01-01" : debIso,
        finIso: finIso > "2027-12-31" ? "2027-12-31" : finIso,
      });
    }
    vacances.sort((a, b) => a.debIso.localeCompare(b.debIso));

    const vacDayMap = new Map();
    for (const vac of vacances) {
      for (let d = vac.debIso; d <= vac.finIso; d = addDaysIso(d, 1)) {
        if (!vacDayMap.has(d)) vacDayMap.set(d, vac);
      }
    }

    const syntheseByCode = new Map();
    const syntheseByNom = new Map();
    for (const s of tableToRows(tables.Synthese)) {
      const info = {
        st: Number(s.ST || 0),
        dt: Number(s.DT || 0),
        jft: Number(s.JFT || 0),
        asen: Number(s.ASEN || 0),
        asie: Number(s.ASIE || 0),
      };
      if (s.Code_Agent) syntheseByCode.set(s.Code_Agent, info);
      if (s.Agent) syntheseByNom.set(s.Agent, info);
    }

    const rawDemandes = tableToRows(tables.Demandes_Periodes).sort((a, b) => a.id - b.id);
    const demandes = rawDemandes.map(r => {
      const motif = String(r.Motif || r.Motif_Conge || r.Activite_Libre || "").trim();
      const debIso = gristDateToIso(r.Date_Debut);
      const finIso = gristDateToIso(r.Date_Fin) || debIso;
      const creneau = String(r.Creneau || "Journée entière").trim() || "Journée entière";
      const typeDemande = String(
        r.Type_Demande
        || (CONGES_SET.has(normCode(motif))
          ? "Congé"
          : (WE_FERIES_SET.has(normCode(motif)) ? "WE / Férié" : "Activité"))
      );
      const agObj = agentsByNom.get(r.Agent) || agentsByCode.get(r.Code_Agent) || null;
      const req = {
        id: r.id,
        agent: r.Agent || (agObj ? agObj.Nom : ""),
        codeAgent: r.Code_Agent || (agObj ? agObj.Code : ""),
        brigade: agObj ? (agObj.Brigade || "") : "",
        debIso,
        finIso,
        creneau,
        motif,
        typeDemande,
        statut: String(r.Statut_Validation || ""),
        annulationDemandee: Boolean(r.Annulation_Demandee),
        inclureWe: Boolean(r.Inclure_WE_Feries),
        commentaire: String(r.Commentaire || "").trim(),
        motifRefus: String(r.Motif_Refus || "").trim(),
        dateSaisieTs: parseGristDateTimeTs(r.Date_de_saisie),
        coveredDays: [],
        eventConflicts: [],
        thresholdAlertDays: [],
      };
      req.coveredDays = getRequestCoveredDays(req, planningByIso);
      req.weightDays = req.coveredDays.length * (creneau === "Matin uniquement" || creneau === "Après-midi uniquement" ? 0.5 : 1);
      return req;
    });

    const isLeaveCandidate = (r) => {
      if (!r.agent || !r.motif || r.motif === "Case vide" || r.motif === "Case vide (présence normale)") return false;
      return r.typeDemande === "Congé" || CONGES_SET.has(normCode(r.motif));
    };

    const isWeFerieCandidate = (r) => {
      if (!r.agent || !r.motif || r.motif === "Case vide" || r.motif === "Case vide (présence normale)") return false;
      return r.typeDemande === "WE / Férié" || WE_FERIES_SET.has(normCode(r.motif));
    };

    const requestsToArbitrate = demandes.filter(r =>
      isLeaveCandidate(r)
      && r.coveredDays.length > 0
      && (r.statut === "En attente" || (r.statut === "Validée" && r.annulationDemandee))
    );

    const weFeriesToArbitrate = demandes.filter(r =>
      isWeFerieCandidate(r)
      && r.coveredDays.length > 0
      && (r.statut === "En attente" || (r.statut === "Validée" && r.annulationDemandee))
    );

    const weFeriesValidated = demandes.filter(r =>
      isWeFerieCandidate(r)
      && r.coveredDays.length > 0
      && r.statut === "Validée"
      && !r.annulationDemandee
    );

    const weFeriesAll = [...weFeriesToArbitrate, ...weFeriesValidated];
    const allRequestsToArbitrate = [...requestsToArbitrate, ...weFeriesAll];
    const pendingRequests = requestsToArbitrate.filter(r => r.statut === "En attente");
    const annulRequests = requestsToArbitrate.filter(r => r.statut === "Validée" && r.annulationDemandee);
    const wePendingRequests = weFeriesToArbitrate.filter(r => r.statut === "En attente");
    const weAnnulRequests = weFeriesToArbitrate.filter(r => r.statut === "Validée" && r.annulationDemandee);

    // Calcul des congés déjà accordés sur les vacances scolaires (dédupliqués par demi-journée)
    const validatedSlotsByAgent = new Map();
    for (const r of demandes) {
      if (r.statut !== "Validée" || !r.agent) continue;
      if (!validatedSlotsByAgent.has(r.agent)) validatedSlotsByAgent.set(r.agent, new Map());
      const slotMap = validatedSlotsByAgent.get(r.agent);
      const isClear = r.motif === "Case vide" || r.motif === "Case vide (présence normale)";
      const isLeaveAbsent = isLeaveCandidate(r) && isAbsentCode(r.motif, absentSet);
      if (!isClear && !isLeaveAbsent) continue;
      const slotsIdx = getSlotsForCreneau(r.creneau);
      for (const dayIso of r.coveredDays) {
        const cur = slotMap.get(dayIso) || [false, false];
        for (const sIdx of slotsIdx) {
          cur[sIdx] = !isClear;
        }
        slotMap.set(dayIso, cur);
      }
    }

    const vacStatsByAgent = new Map();
    for (const ag of activeAgents) {
      const slotMap = validatedSlotsByAgent.get(ag.Nom) || new Map();
      let total = 0;
      const details = [];
      const countedSlots = new Set();
      for (const vac of vacances) {
        let sub = 0;
        for (let d = vac.debIso; d <= vac.finIso; d = addDaysIso(d, 1)) {
          const slots = slotMap.get(d);
          if (!slots) continue;
          for (const idx of [0, 1]) {
            const key = d + "#" + idx;
            if (slots[idx] && !countedSlots.has(key)) {
              countedSlots.add(key);
              sub += 0.5;
            }
          }
        }
        if (sub > 0) {
          total += sub;
          details.push({ libelle: vac.libelle, jours: sub });
        }
      }
      vacStatsByAgent.set(ag.Nom, { total, details });
    }

    // Indexation des demandes à arbitrer et événements par jour
    const pendingByDay = new Map();
    const annulByDay = new Map();
    const reqsByAgentDay = new Map();
    for (const r of requestsToArbitrate) {
      const mapDay = r.statut === "En attente" ? pendingByDay : annulByDay;
      for (const dayIso of r.coveredDays) {
        if (!mapDay.has(dayIso)) mapDay.set(dayIso, []);
        mapDay.get(dayIso).push(r);
        const key = r.codeAgent + "|" + dayIso;
        if (!reqsByAgentDay.has(key)) reqsByAgentDay.set(key, []);
        reqsByAgentDay.get(key).push(r);
      }
    }

    const wePendingByDay = new Map();
    const weAnnulByDay = new Map();
    const weValidatedByDay = new Map();
    const weReqsByAgentDay = new Map();
    const weAllReqsByAgentDay = new Map();
    for (const r of weFeriesToArbitrate) {
      const mapDay = r.statut === "En attente" ? wePendingByDay : weAnnulByDay;
      for (const dayIso of r.coveredDays) {
        if (!mapDay.has(dayIso)) mapDay.set(dayIso, []);
        mapDay.get(dayIso).push(r);
        const key = r.codeAgent + "|" + dayIso;
        if (!weReqsByAgentDay.has(key)) weReqsByAgentDay.set(key, []);
        weReqsByAgentDay.get(key).push(r);
        if (!weAllReqsByAgentDay.has(key)) weAllReqsByAgentDay.set(key, []);
        weAllReqsByAgentDay.get(key).push(r);
      }
    }
    for (const r of weFeriesValidated) {
      for (const dayIso of r.coveredDays) {
        if (!weValidatedByDay.has(dayIso)) weValidatedByDay.set(dayIso, []);
        weValidatedByDay.get(dayIso).push(r);
        const key = r.codeAgent + "|" + dayIso;
        if (!weAllReqsByAgentDay.has(key)) weAllReqsByAgentDay.set(key, []);
        weAllReqsByAgentDay.get(key).push(r);
      }
    }

    // Indexation des désignations PAP par date ISO
    const papByIso = new Map();
    for (const pr of tableToRows(tables.Permanences_PAP)) {
      const pIso = gristDateToIso(pr.Date);
      if (!pIso) continue;
      let cPap = String(pr.Code_Agent || "").trim();
      if (!cPap && pr.Agent && agentsByNom.has(pr.Agent)) {
        cPap = String(agentsByNom.get(pr.Agent).Code || "").trim();
      }
      if (!cPap) continue;
      if (!papByIso.has(pIso)) papByIso.set(pIso, new Set());
      papByIso.get(pIso).add(cPap);
    }
    for (const [pIso, pRow] of planningByIso.entries()) {
      const rawPap = pRow && pRow.Agents_PAP;
      if (!rawPap) continue;
      try {
        const arr = typeof rawPap === "string" ? JSON.parse(rawPap) : rawPap;
        if (Array.isArray(arr)) {
          for (const cPap of arr) {
            if (!cPap) continue;
            if (!papByIso.has(pIso)) papByIso.set(pIso, new Set());
            papByIso.get(pIso).add(String(cPap).trim());
          }
        }
      } catch (e) {}
    }

    // Détection des conflits avec opérations collectives et désignations PAP
    for (const r of allRequestsToArbitrate) {
      r.papConflicts = [];
      const reqSlots = getSlotsForCreneau(r.creneau);
      for (const dayIso of r.coveredDays) {
        const papSet = papByIso.get(dayIso);
        if (papSet && r.codeAgent && papSet.has(r.codeAgent)) {
          r.papConflicts.push({ dayIso });
        }
        for (const ev of events) {
          if (dayIso < ev.debIso || dayIso > ev.finIso) continue;
          const mobilized = ev.toutLeService || ev.cibles.includes(r.agent) || ev.cibles.includes(r.codeAgent);
          if (!mobilized) continue;
          const evSlots = getSlotsForCreneau(ev.creneau);
          const overlaps = reqSlots.some(s => evSlots.includes(s));
          if (overlaps) {
            r.eventConflicts.push({ dayIso, label: ev.label, creneau: ev.creneau });
          }
        }
      }
    }

    const dayMetricsByIso = new Map();
    function computeDayMetrics(dayIso) {
      if (dayMetricsByIso.has(dayIso)) return dayMetricsByIso.get(dayIso);
      const pRow = planningByIso.get(dayIso);
      const ea = pRow ? pRow.Etat_Agents : {};
      const wd = weekdayUtc(dayIso);
      const isWe = wd === 0 || wd === 6;
      const isFerie = pRow ? Boolean(pRow.Est_Ferie) : false;
      const isWorkday = !isWe && !isFerie;

      const actSlotsByCode = new Map();
      const projSlotsByCode = new Map();
      const weProjSlotsByCode = new Map();
      const weValidatedAgents = [];
      const weAstreinteAgents = [];
      for (const ag of activeAgents) {
        const rawSlots = Array.isArray(ea[ag.Code]) ? ea[ag.Code] : ["", ""];
        const s0 = rawSlots[0] || "";
        const s1 = rawSlots[1] || "";
        actSlotsByCode.set(ag.Code, [s0, s1]);
        projSlotsByCode.set(ag.Code, [s0, s1]);
        weProjSlotsByCode.set(ag.Code, [s0, s1]);
        const n0 = normCode(s0);
        const n1 = normCode(s1);
        if (WE_FERIES_SET.has(n0) || WE_FERIES_SET.has(n1)) {
          const codeShown = WE_FERIES_SET.has(n0) ? s0 : s1;
          weValidatedAgents.push({ nom: ag.Nom, code: ag.Code, brigade: ag.Brigade || "", motif: codeShown });
        }
        if (ASTREINTES_SET.has(n0) || ASTREINTES_SET.has(n1)) {
          const astShown = ASTREINTES_SET.has(n0) ? s0 : s1;
          weAstreinteAgents.push({ nom: ag.Nom, code: ag.Code, brigade: ag.Brigade || "", motif: astShown });
        }
      }

      const dayPending = pendingByDay.get(dayIso) || [];
      const dayAnnul = annulByDay.get(dayIso) || [];
      const dayWePending = wePendingByDay.get(dayIso) || [];
      const dayWeAnnul = weAnnulByDay.get(dayIso) || [];
      const dayWeValidated = weValidatedByDay.get(dayIso) || [];
      const seenWeValCodes = new Set(weValidatedAgents.map(a => a.code));
      for (const r of dayWeValidated) {
        if (r.codeAgent && !seenWeValCodes.has(r.codeAgent)) {
          seenWeValCodes.add(r.codeAgent);
          weValidatedAgents.push({ nom: r.agent, code: r.codeAgent, brigade: r.brigade || "", motif: r.motif });
        }
      }
      for (const r of dayPending) {
        const cur = projSlotsByCode.get(r.codeAgent) || ["", ""];
        const code = displayCodeForCreneau(r.motif, r.creneau);
        for (const sIdx of getSlotsForCreneau(r.creneau)) {
          cur[sIdx] = code;
        }
        projSlotsByCode.set(r.codeAgent, cur);
      }
      for (const r of dayWePending) {
        const cur = weProjSlotsByCode.get(r.codeAgent) || ["", ""];
        const code = displayCodeForCreneau(r.motif, r.creneau);
        for (const sIdx of getSlotsForCreneau(r.creneau)) {
          cur[sIdx] = code;
        }
        weProjSlotsByCode.set(r.codeAgent, cur);
      }

      const dayEvents = events.filter(ev => dayIso >= ev.debIso && dayIso <= ev.finIso);
      const dayAbsEvLabels = new Set();
      for (const ev of dayEvents) {
        if (!ev.compteAbsent) continue;
        for (const rawLbl of [ev.intitule, ev.nomType]) {
          const n = normActLabel(rawLbl);
          if (n) {
            dayAbsEvLabels.add(n);
            if (ACT_ALIASES[n]) dayAbsEvLabels.add(ACT_ALIASES[n]);
          }
        }
      }

      function countStats(slotsMap) {
        let g = 0;
        let encMatin = 0;
        let encAprem = 0;
        let agMatin = 0;
        let agAprem = 0;
        const bySite = {};
        for (const s of activeSites) bySite[s] = 0;
        for (const ag of activeAgents) {
          const sl = slotsMap.get(ag.Code) || ["", ""];
          const absM = isAbsentCode(sl[0], absentSet, dayAbsEvLabels);
          const absA = isAbsentCode(sl[1], absentSet, dayAbsEvLabels);
          const pres = 1 - (absM ? 0.5 : 0) - (absA ? 0.5 : 0);
          g += pres;
          const b = String(ag.Brigade || "").trim();
          if (b && Object.prototype.hasOwnProperty.call(bySite, b)) bySite[b] += pres;
          if (Boolean(ag.Est_Encadrant)) {
            if (!absM) encMatin += 1;
            if (!absA) encAprem += 1;
          } else {
            if (!absM) agMatin += 1;
            if (!absA) agAprem += 1;
          }
        }
        return {
          global: g,
          sites: bySite,
          encMatin,
          encAprem,
          encMin: Math.min(encMatin, encAprem),
          agMatin,
          agAprem,
          agMin: Math.min(agMatin, agAprem),
        };
      }

      const act = countStats(actSlotsByCode);
      const proj = countStats(projSlotsByCode);
      const weProj = countStats(weProjSlotsByCode);

      const alertEncadrants = isWorkday && proj.encMin < seuils.encadrants;
      const alertAgents = isWorkday && proj.agMin < seuils.agents;
      const alertWe = !isWorkday && proj.global < seuils.we;
      const isUnderThreshold = alertEncadrants || alertAgents || alertWe;
      const hasPendingOrAnnul = dayPending.length > 0 || dayAnnul.length > 0;
      const hasArbitrageAlert = isWorkday ? isUnderThreshold : (hasPendingOrAnnul && isUnderThreshold);

      const hasWePendingOrAnnul = dayWePending.length > 0 || dayWeAnnul.length > 0;
      const weValidCount = weValidatedAgents.length;
      const weValidBySite = {};
      for (const s of activeSites) weValidBySite[s] = 0;
      for (const a of weValidatedAgents) {
        const b = String(a.brigade || "").trim();
        if (b && Object.prototype.hasOwnProperty.call(weValidBySite, b)) weValidBySite[b] += 1;
      }
      const weTarget = seuils.we;
      const weCandidateCodes = new Set(weValidatedAgents.map(a => a.code));
      for (const r of dayWePending) {
        if (r.codeAgent) weCandidateCodes.add(r.codeAgent);
      }
      const weTotalCandidatesCount = weCandidateCodes.size;
      const weHasConflict = hasWePendingOrAnnul && weTotalCandidatesCount > weTarget;
      const weHasAlert = weHasConflict;

      const metric = {
        iso: dayIso,
        isWe,
        isFerie,
        isWorkday,
        vac: vacDayMap.get(dayIso) || null,
        act,
        proj,
        weProj,
        alertEncadrants,
        alertAgents,
        alertWe,
        isUnderThreshold,
        hasPendingOrAnnul,
        hasArbitrageAlert,
        hasWePendingOrAnnul,
        weTotalCandidatesCount,
        weHasConflict,
        weValidCount,
        weValidBySite,
        weTarget,
        weHasAlert,
        weValidatedAgents,
        weAstreinteAgents,
        dayPending,
        dayAnnul,
        dayWePending,
        dayWeAnnul,
        dayWeValidated,
        dayEvents,
        dayAbsEvLabels,
        actSlotsByCode,
      };
      dayMetricsByIso.set(dayIso, metric);
      return metric;
    }

    for (let d = "2027-01-01"; d <= "2027-12-31"; d = addDaysIso(d, 1)) {
      computeDayMetrics(d);
    }

    for (const r of requestsToArbitrate) {
      for (const dayIso of r.coveredDays) {
        const dm = computeDayMetrics(dayIso);
        if (dm.hasArbitrageAlert) {
          const reasons = [];
          if (dm.alertEncadrants) reasons.push("Encadrants " + dm.proj.encMin + "/" + seuils.encadrants);
          if (dm.alertAgents) reasons.push("Agents " + dm.proj.agMin + "/" + seuils.agents);
          if (dm.alertWe) reasons.push("WE/JF " + fmtHalfNum(dm.proj.global) + "/" + fmtHalfNum(seuils.we));
          r.thresholdAlertDays.push({ dayIso, reasons });
        }
      }
    }

    // Construction des raccourcis de périodes à arbitrer
    const activeDaySet = new Set();
    for (const r of requestsToArbitrate) {
      for (const d of r.coveredDays) activeDaySet.add(d);
    }
    const sortedActiveDays = Array.from(activeDaySet).sort();
    const shortcuts = [];
    const vacBuckets = new Map();
    const nonVacDays = [];

    for (const d of sortedActiveDays) {
      const vac = vacDayMap.get(d);
      if (vac) {
        if (!vacBuckets.has(vac.id)) vacBuckets.set(vac.id, { vac, days: [] });
        vacBuckets.get(vac.id).days.push(d);
      } else {
        nonVacDays.push(d);
      }
    }

    for (const bucket of vacBuckets.values()) {
      const firstDay = bucket.days[0];
      const vacLen = Math.round((isoToUtcMs(bucket.vac.finIso) - isoToUtcMs(bucket.vac.debIso)) / 86400000) + 1;
      const jumpIso = vacLen > 14 ? mondayOfWeekIso(firstDay) : mondayOfWeekIso(bucket.vac.debIso);
      shortcuts.push({
        id: "vac-" + bucket.vac.id,
        label: bucket.vac.libelle,
        startIso: bucket.vac.debIso,
        endIso: bucket.vac.finIso,
        jumpIso,
        days: bucket.days,
      });
    }

    let cluster = [];
    for (const d of nonVacDays) {
      if (cluster.length === 0) {
        cluster.push(d);
      } else {
        const prev = cluster[cluster.length - 1];
        const gap = Math.round((isoToUtcMs(d) - isoToUtcMs(prev)) / 86400000);
        if (gap <= 4) {
          cluster.push(d);
        } else {
          shortcuts.push(makeClusterShortcut(cluster));
          cluster = [d];
        }
      }
    }
    if (cluster.length > 0) shortcuts.push(makeClusterShortcut(cluster));

    function makeClusterShortcut(days) {
      const s = days[0];
      const e = days[days.length - 1];
      const label = s === e ? formatShortDateFr(s) : (formatShortDateFr(s) + " – " + formatShortDateFr(e));
      return {
        id: "blk-" + s,
        label: "Période " + label,
        startIso: s,
        endIso: e,
        jumpIso: mondayOfWeekIso(s),
        days,
      };
    }

    for (const sc of shortcuts) {
      const reqIds = new Set();
      let hasAlert = false;
      for (const d of sc.days) {
        const dm = computeDayMetrics(d);
        if (dm.hasArbitrageAlert) hasAlert = true;
        for (const r of dm.dayPending) reqIds.add(r.id);
        for (const r of dm.dayAnnul) reqIds.add(r.id);
      }
      for (const id of reqIds) {
        const rq = requestsToArbitrate.find(x => x.id === id);
        if (rq && rq.eventConflicts.length > 0) hasAlert = true;
      }
      sc.reqCount = reqIds.size;
      sc.hasAlert = hasAlert;
    }
    shortcuts.sort((a, b) => a.startIso.localeCompare(b.startIso));

    const alertDaysCount = Array.from(dayMetricsByIso.values()).filter(dm => dm.hasArbitrageAlert && dm.hasPendingOrAnnul).length;

    // Contexte WE / fériés par candidature (portée ST+DT, astreinte ou absence sur le WE concerné)
    function getWeekendWindowForDays(days) {
      const win = new Set();
      for (const d of days) {
        win.add(d);
        const wd = weekdayUtc(d);
        if (wd === 6) {
          const sun = addDaysIso(d, 1);
          if (sun <= "2027-12-31") win.add(sun);
        } else if (wd === 0) {
          const sat = addDaysIso(d, -1);
          if (sat >= "2027-01-01") win.add(sat);
        }
      }
      return Array.from(win).sort();
    }

    const nonRefusedByAgent = new Map();
    for (const d of demandes) {
      if (!d.agent || d.statut === "Refusée" || d.motif === "Case vide" || d.motif === "Case vide (présence normale)") continue;
      if (!nonRefusedByAgent.has(d.agent)) nonRefusedByAgent.set(d.agent, []);
      nonRefusedByAgent.get(d.agent).push(d);
    }

    for (const req of weFeriesAll) {
      const weDays = getWeekendWindowForDays(req.coveredDays);
      const weDaySet = new Set(weDays);
      const agDems = nonRefusedByAgent.get(req.agent) || [];
      let hasSat = false;
      let hasSun = false;
      let hasJft = false;
      const astreintesOnWe = [];
      const absencesOnWe = [];

      for (const d of weDays) {
        const wd = weekdayUtc(d);
        const dm = computeDayMetrics(d);
        const sl = dm.actSlotsByCode.get(req.codeAgent) || ["", ""];
        for (const val of sl) {
          const n = normCode(val);
          if (!n) continue;
          if (n === "ST" || (wd === 6 && WE_FERIES_SET.has(n))) hasSat = true;
          if (n === "DT" || (wd === 0 && WE_FERIES_SET.has(n))) hasSun = true;
          if (n === "JFT") hasJft = true;
          if (ASTREINTES_SET.has(n)) {
            const label = val + " le " + formatShortDateFr(d);
            if (!astreintesOnWe.includes(label)) astreintesOnWe.push(label);
          }
          if (CONGES_SET.has(n) && n !== "RH" && n !== "REPOS" && n !== "JF") {
            const label = val + " le " + formatShortDateFr(d);
            if (!absencesOnWe.includes(label)) absencesOnWe.push(label);
          }
        }
      }

      for (const other of agDems) {
        const overlapsWe = other.coveredDays.some(d => weDaySet.has(d));
        if (!overlapsWe) continue;
        const n = normCode(other.motif);
        if (WE_FERIES_SET.has(n)) {
          for (const d of other.coveredDays) {
            if (!weDaySet.has(d)) continue;
            const wd = weekdayUtc(d);
            if (n === "ST" || wd === 6) hasSat = true;
            if (n === "DT" || wd === 0) hasSun = true;
            if (n === "JFT") hasJft = true;
          }
        } else if (ASTREINTES_SET.has(n)) {
          for (const d of other.coveredDays) {
            if (!weDaySet.has(d)) continue;
            const label = other.motif + " le " + formatShortDateFr(d);
            if (!astreintesOnWe.includes(label)) astreintesOnWe.push(label);
          }
        } else if (CONGES_SET.has(n)) {
          for (const d of other.coveredDays) {
            if (!weDaySet.has(d)) continue;
            const label = other.motif + " le " + formatShortDateFr(d) + (other.statut === "En attente" ? " (en attente)" : "");
            if (!absencesOnWe.includes(label)) absencesOnWe.push(label);
          }
        }
      }

      let scopeLabel = "Journée seule (" + normCode(req.motif) + ")";
      let isFullWeekend = false;
      if (hasSat && hasSun) {
        scopeLabel = "WE complet (ST + DT)";
        isFullWeekend = true;
      } else if (hasJft && !hasSat && !hasSun) {
        scopeLabel = "Jour férié (JFT)";
      }
      req.weContext = {
        weDays,
        isFullWeekend,
        scopeLabel,
        astreintesOnWe,
        absencesOnWe,
      };
    }

    // Raccourcis dédiés aux WE et jours fériés (toutes saisies ST/DT/JFT non refusées)
    const weActiveDaySet = new Set();
    for (const r of weFeriesAll) {
      for (const d of r.coveredDays) weActiveDaySet.add(d);
    }
    const sortedWeActiveDays = Array.from(weActiveDaySet).sort();
    const weShortcutsAll = [];
    let weCluster = [];
    for (const d of sortedWeActiveDays) {
      if (weCluster.length === 0) {
        weCluster.push(d);
      } else {
        const prev = weCluster[weCluster.length - 1];
        const gap = Math.round((isoToUtcMs(d) - isoToUtcMs(prev)) / 86400000);
        if (gap <= 1) {
          weCluster.push(d);
        } else {
          weShortcutsAll.push(makeWeClusterShortcut(weCluster));
          weCluster = [d];
        }
      }
    }
    if (weCluster.length > 0) weShortcutsAll.push(makeWeClusterShortcut(weCluster));

    function makeWeClusterShortcut(days) {
      const s = days[0];
      const e = days[days.length - 1];
      const hasFerie = days.some(d => computeDayMetrics(d).isFerie);
      const hasWe = days.some(d => computeDayMetrics(d).isWe);
      const prefix = hasWe && hasFerie ? "WE+JF " : (hasFerie ? "JF " : "WE ");
      const label = prefix + (s === e ? formatShortDateFr(s) : (formatShortDateFr(s) + " – " + formatShortDateFr(e)));
      const pendingReqIds = new Set();
      const allReqIds = new Set();
      const pendingAgentKeys = new Set();
      const allAgentKeys = new Set();
      const agentKeyOf = (r) => String((r && (r.codeAgent || r.agent)) || "").trim();
      let minVal = Infinity;
      let maxVal = 0;
      const maxBySite = {};
      for (const siteName of activeSites) maxBySite[siteName] = 0;
      let hasConflict = false;
      for (const d of days) {
        const dm = computeDayMetrics(d);
        if (dm.weValidCount < minVal) minVal = dm.weValidCount;
        if (dm.weValidCount > maxVal) maxVal = dm.weValidCount;
        for (const siteName of activeSites) {
          const sv = (dm.weValidBySite && dm.weValidBySite[siteName]) || 0;
          if (sv > maxBySite[siteName]) maxBySite[siteName] = sv;
        }
        if (dm.weHasConflict) hasConflict = true;
        for (const r of dm.dayWePending) {
          pendingReqIds.add(r.id);
          allReqIds.add(r.id);
          const k = agentKeyOf(r);
          if (k) { pendingAgentKeys.add(k); allAgentKeys.add(k); }
        }
        for (const r of dm.dayWeAnnul) {
          pendingReqIds.add(r.id);
          allReqIds.add(r.id);
          const k = agentKeyOf(r);
          if (k) { pendingAgentKeys.add(k); allAgentKeys.add(k); }
        }
        for (const r of dm.dayWeValidated) {
          allReqIds.add(r.id);
          const k = agentKeyOf(r);
          if (k) allAgentKeys.add(k);
        }
        for (const a of (dm.weValidatedAgents || [])) {
          const k = String((a && (a.code || a.nom)) || "").trim();
          if (k) allAgentKeys.add(k);
        }
      }
      if (minVal === Infinity) minVal = 0;
      const valSummary = minVal === maxVal
        ? (minVal + "/" + seuils.we + " val.")
        : (minVal + "–" + maxVal + "/" + seuils.we + " val.");
      const brigadeSummary = activeSites.length >= 2
        ? activeSites.map(sn => siteAbbr(sn, activeSites) + ":" + (maxBySite[sn] || 0)).join(" ")
        : "";
      return {
        id: "we-" + s,
        label,
        startIso: s,
        endIso: e,
        jumpIso: mondayOfWeekIso(s),
        days,
        reqCount: pendingReqIds.size,
        allReqCount: allReqIds.size,
        candCount: pendingAgentKeys.size,
        allCandCount: allAgentKeys.size,
        hasPending: pendingReqIds.size > 0,
        hasConflict,
        valSummary,
        brigadeSummary,
        hasAlert: hasConflict,
      };
    }

    const weShortcutsToArbitrate = weShortcutsAll.filter(sc => sc.hasPending);
    const weShortcuts = weShortcutsToArbitrate;
    const weConflictClustersCount = weShortcutsToArbitrate.filter(sc => sc.hasConflict).length;
    const weAlertDaysCount = Array.from(dayMetricsByIso.values()).filter(dm => dm.weHasAlert).length;

    const pendingRhythms = activeAgents
      .filter(a => a.Statut_Validation_Rythme === "En attente")
      .map(a => ({
        id: a.id,
        nom: a.Nom,
        code: a.Code || "",
        brigade: a.Brigade || "",
        quotite: a.Quotite_Travail || "100 %",
        dateDemandeIso: gristDateToIso(a.Date_Demande),
        rythmeActif: a.Rythme_Actif || "5 jours (temps plein classique)",
        jourJopActif: a.Jour_JOP_Actif || "",
        demiJopActif: a.Demi_Jour_JOP_Actif || "",
        dateJopActifIso: gristDateToIso(a.Date_Premier_JOP_Actif),
        dateJopActifRaw: a.Date_Premier_JOP_Actif ?? null,
        tpJoursActif: a.TP_Jours_Actif || "",
        demandeRythme: a.Demande_Rythme || "5 jours (temps plein classique)",
        demandeJourJop: a.Demande_Jour_JOP || "",
        demandeDemiJop: a.Demande_Demi_Jour_JOP || "",
        demandeDateJopIso: gristDateToIso(a.Demande_Date_Premier_JOP),
        tpJoursDemande: a.Demande_TP_Jours || "",
        decideParRaw: a.Decide_Par_Rythme || "",
        dateDecisionRaw: a.Date_Decision_Rythme ?? null,
      }));

    return {
      accessDenied,
      activeAgents,
      activeSites,
      siteBadgeClass,
      pendingRhythms,
      seuils,
      validationConfig: { active: validationActive, paramId: validationParamId },
      absentSet,
      actAbsentSet,
      demandes,
      requestsToArbitrate,
      weFeriesToArbitrate,
      weFeriesValidated,
      weFeriesAll,
      allRequestsToArbitrate,
      pendingRequests,
      annulRequests,
      wePendingRequests,
      weAnnulRequests,
      vacStatsByAgent,
      syntheseByCode,
      syntheseByNom,
      reqsByAgentDay,
      weReqsByAgentDay,
      weAllReqsByAgentDay,
      dayMetricsByIso,
      computeDayMetrics,
      shortcuts,
      weShortcuts,
      weShortcutsToArbitrate,
      weShortcutsAll,
      alertDaysCount,
      weAlertDaysCount,
      weConflictClustersCount,
    };
  }

  function getVisibleWindowDays() {
    const start = clamp2027(state.windowStartIso);
    if (state.windowMode === "mois") {
      const [y, m] = start.split("-").map(Number);
      const lastDay = new Date(Date.UTC(y, m, 0)).getUTCDate();
      const days = [];
      for (let d = 1; d <= lastDay; d++) {
        days.push(y + "-" + String(m).padStart(2, "0") + "-" + String(d).padStart(2, "0"));
      }
      return days;
    }
    const days = [];
    let cur = start;
    for (let i = 0; i < 14 && cur <= "2027-12-31"; i++) {
      days.push(cur);
      cur = addDaysIso(cur, 1);
    }
    return days;
  }

  function getBadgeStyleAttr(code) {
    const u = String(code || "").trim().toUpperCase();
    const pair = CFG.badgeColors[u] || { bg: "#f1f5f9", fg: "#1e293b" };
    return "background:" + pair.bg + ";color:" + pair.fg + ";";
  }

  function renderTopBar(model) {
    const pCount = model.pendingRequests.length;
    const aCount = model.annulRequests.length;
    const wePCount = (model.wePendingRequests || []).length;
    const weACount = (model.weAnnulRequests || []).length;
    const weTotCount = wePCount + weACount;
    const weScArbCount = (model.weShortcutsToArbitrate || []).length;
    const weScAllCount = (model.weShortcutsAll || []).length;
    const weConflictCount = model.weConflictClustersCount || 0;
    const rCount = (model.pendingRhythms || []).length;
    const alCount = state.activeView === "we_feries" ? weConflictCount : model.alertDaysCount;
    if (btnViewCongesEl) {
      btnViewCongesEl.textContent = "Congés à arbitrer (" + (pCount + aCount) + ")";
      btnViewCongesEl.classList.toggle("active", state.activeView === "conges");
    }
    if (btnViewWeFeriesEl) {
      btnViewWeFeriesEl.textContent = "WE et fériés (" + weTotCount + ")";
      btnViewWeFeriesEl.classList.toggle("active", state.activeView === "we_feries");
    }
    if (btnWeFilterArbitrateEl) {
      btnWeFilterArbitrateEl.textContent = "À arbitrer (" + weScArbCount + ")";
      btnWeFilterArbitrateEl.classList.toggle("active", state.weFilterMode === "to_arbitrate");
    }
    if (btnWeFilterAllEl) {
      btnWeFilterAllEl.textContent = "Tous les WE et fériés (" + weScAllCount + ")";
      btnWeFilterAllEl.classList.toggle("active", state.weFilterMode === "all");
    }
    if (btnViewRythmesEl) {
      btnViewRythmesEl.textContent = "Rythmes et temps partiel (" + rCount + ")";
      btnViewRythmesEl.classList.toggle("active", state.activeView === "rythmes");
    }
    const parts = state.activeView === "we_feries"
      ? [
          '<span class="kpi-pill kpi-we">' + wePCount + (wePCount > 1 ? " vœux en attente" : " vœu en attente") + "</span>",
          '<span class="kpi-pill kpi-pending">' + weScArbCount + " WE/JF à arbitrer</span>",
          ...(weACount > 0 ? ['<span class="kpi-pill kpi-annul">' + weACount + (weACount > 1 ? " annulations" : " annulation") + "</span>"] : []),
        ]
      : [
          '<span class="kpi-pill kpi-pending">' + pCount + " en attente</span>",
          '<span class="kpi-pill kpi-annul">' + aCount + (aCount > 1 ? " annulations" : " annulation") + "</span>",
        ];
    if (state.activeView !== "we_feries" && weTotCount > 0) {
      parts.push('<span class="kpi-pill kpi-we">' + weTotCount + " WE/JF</span>");
    }
    if (rCount > 0) {
      parts.push('<span class="kpi-pill kpi-rythme">' + rCount + (rCount > 1 ? " rythmes" : " rythme") + "</span>");
    }
    if (alCount > 0) {
      const alTxt = state.activeView === "we_feries"
        ? (alCount + " WE/JF en conflit")
        : (alCount + (alCount > 1 ? " jours en alerte" : " jour en alerte"));
      parts.push('<span class="kpi-pill kpi-alert">' + alTxt + "</span>");
    } else {
      parts.push('<span class="kpi-pill kpi-ok">' + (state.activeView === "we_feries" ? "Aucun conflit WE/JF" : "Aucune alerte de seuil") + "</span>");
    }
    kpiStripEl.innerHTML = parts.join("");

    const monthNum = Number(state.windowStartIso.split("-")[1]) || 1;
    monthSelectEl.value = String(monthNum);

    if (state.recentDecisions.length > 0) {
      btnRecentEl.classList.remove("hidden");
      btnRecentEl.textContent = "Décisions récentes (" + state.recentDecisions.length + ")";
    } else {
      btnRecentEl.classList.add("hidden");
    }
  }

  function getActiveWeShortcuts(model) {
    if (state.weFilterMode === "all") return model.weShortcutsAll || [];
    return model.weShortcutsToArbitrate || [];
  }

  function renderShortcuts(model, visibleDays) {
    const isWeView = state.activeView === "we_feries";
    const list = isWeView ? getActiveWeShortcuts(model) : model.shortcuts;
    if (list.length === 0) {
      if (isWeView) {
        const emptyWe = state.weFilterMode === "all"
          ? "Aucune saisie ST, DT ou JFT enregistrée sur l'année."
          : "Aucune candidature WE ou jour férié (ST, DT, JFT) en attente d'arbitrage.";
        shortcutsListEl.innerHTML = '<span class="shortcut-empty">' + escapeHtml(emptyWe) + "</span>";
      } else {
        shortcutsListEl.innerHTML = '<span class="shortcut-empty">Aucune demande en attente ou d\\'annulation à arbitrer.</span>';
      }
      return;
    }
    const visSet = new Set(visibleDays);
    shortcutsListEl.innerHTML = list.map(sc => {
      const isActive = sc.days.some(d => visSet.has(d));
      const cls = ["shortcut-pill"];
      if (isActive) cls.push("active");
      if (sc.hasAlert) cls.push("has-alert");
      if (isWeView) {
        let badgesHtml = "";
        if (sc.hasPending) {
          badgesHtml = sc.hasConflict
            ? ' <span class="shortcut-we-conflict-dot">Conflit</span>'
            : ' <span class="shortcut-we-ok-dot">Sans conflit</span>';
        }
        const sitePart = sc.brigadeSummary ? (" · " + sc.brigadeSummary) : "";
        const candCount = Number(sc.candCount != null ? sc.candCount : (sc.reqCount || 0));
        const allCandCount = Number(sc.allCandCount != null ? sc.allCandCount : (sc.allReqCount || 0));
        const candTxt = candCount > 0 ? (" · " + candCount + " cand.") : "";
        const tip = "Validés : " + sc.valSummary + (sc.brigadeSummary ? (" (" + sc.brigadeSummary + ")") : "") + " · " + candCount + " candidat(s) en attente (" + sc.reqCount + " demande(s)) · " + allCandCount + " agent(s) positionné(s) (" + sc.allReqCount + " ligne(s))";
        return '<button type="button" class="' + cls.join(" ") + '" data-jump="' + escapeHtml(sc.jumpIso) + '" data-scid="' + escapeHtml(sc.id) + '" title="' + escapeHtml(tip) + '">'
          + escapeHtml(sc.label)
          + ' <span class="shortcut-count">' + escapeHtml(sc.valSummary + sitePart + candTxt) + "</span>"
          + badgesHtml
          + "</button>";
      }
      const alertHtml = sc.hasAlert ? '<span class="shortcut-alert-dot">Alerte</span>' : "";
      return '<button type="button" class="' + cls.join(" ") + '" data-jump="' + escapeHtml(sc.jumpIso) + '" data-scid="' + escapeHtml(sc.id) + '">'
        + escapeHtml(sc.label)
        + ' <span class="shortcut-count">' + sc.reqCount + " dem.</span>"
        + alertHtml
        + "</button>";
    }).join("");
  }

  function renderTimeline(model, visibleDays) {
    if (visibleDays.length === 0) {
      windowRangeLabelEl.textContent = "";
      timelineHeadEl.innerHTML = "";
      timelineBodyEl.innerHTML = "";
      return;
    }
    const firstIso = visibleDays[0];
    const lastIso = visibleDays[visibleDays.length - 1];
    windowRangeLabelEl.textContent = "Du " + formatDateFr(firstIso) + " au " + formatDateFr(lastIso);
    const todayIso = today2027Iso();

    // En-têtes jours + bandeau effectifs
    let rowDays = '<tr class="row-days"><th class="col-agent-sticky">Agent / Implantation</th>';
    let rowEff = '<tr class="row-eff"><th class="col-agent-sticky">Effectifs (actuel → projeté)</th>';

    for (const dayIso of visibleDays) {
      const dm = model.computeDayMetrics(dayIso);
      const wd = weekdayUtc(dayIso);
      const parts = dayIso.split("-");
      const dayLabel = DAYS_SHORT[wd] + " " + parts[2] + "/" + parts[1];
      const thCls = [];
      if (dm.isFerie) thCls.push("th-jf");
      else if (dm.isWe) thCls.push("th-we");
      if (dm.vac) thCls.push("th-vac");
      if (dayIso === todayIso) thCls.push("th-today");

      let opsHtml = "";
      if (dm.dayEvents.length > 0) {
        const ev = dm.dayEvents[0];
        const evC = CFG.eventColorsVivid[ev.couleur] || { bg: "#64748b", fg: "#ffffff", bd: "#475569" };
        const more = dm.dayEvents.length > 1 ? " (+" + (dm.dayEvents.length - 1) + ")" : "";
        const title = dm.dayEvents.map(x => x.label + " (" + x.creneau + ")").join(" | ");
        opsHtml = '<span class="th-day-ops" style="background:' + evC.bg + ";color:" + evC.fg + ";border:1px solid " + evC.bd + ';" title="' + escapeHtml(title) + '">' + escapeHtml(ev.label + more) + "</span>";
      }
      const vacAttr = dm.vac ? ' title="' + escapeHtml(dm.vac.libelle) + '"' : "";
      rowDays += '<th class="' + thCls.join(" ") + '"' + vacAttr + '><button type="button" class="day-hdr-btn" data-day="' + dayIso + '"><span>' + dayLabel + "</span>" + opsHtml + "</button></th>";

      const isWeView = state.activeView === "we_feries";
      const effCls = [];
      let mainEff = "";
      let subEff = "";
      if (isWeView) {
        if (dm.weHasAlert) effCls.push("eff-cell-alert");
        else if (!dm.isWorkday && !dm.hasWePendingOrAnnul) effCls.push("eff-cell-we");
        else if (!dm.isWorkday && dm.weValidCount >= dm.weTarget) effCls.push("eff-cell-warn");

        if (!dm.isWorkday || dm.hasWePendingOrAnnul) {
          const valTxt = fmtHalfNum(dm.weValidCount);
          const projWeTxt = fmtHalfNum(dm.weProj.global);
          mainEff = dm.weProj.global !== dm.weValidCount ? (valTxt + " → " + projWeTxt) : valTxt;
          const sitesListEff = model.activeSites || [];
          const siteStr = sitesListEff.length >= 2
            ? (" · " + sitesListEff.map(s => siteAbbr(s, sitesListEff) + ":" + ((dm.weValidBySite && dm.weValidBySite[s]) || 0)).join(" "))
            : "";
          subEff = '<div class="eff-sub">Cible ' + fmtHalfNum(dm.weTarget) + escapeHtml(siteStr) + "</div>";
        } else {
          mainEff = fmtHalfNum(dm.act.global);
          subEff = '<div class="eff-sub">Sem.</div>';
        }
      } else {
        if (dm.hasArbitrageAlert) effCls.push("eff-cell-alert");
        else if (!dm.isWorkday && !dm.hasPendingOrAnnul) effCls.push("eff-cell-we");
        else if (dm.isWorkday && dm.proj.global !== dm.act.global && (dm.proj.encMin === model.seuils.encadrants || dm.proj.agMin === model.seuils.agents)) effCls.push("eff-cell-warn");

        const actTxt = fmtHalfNum(dm.act.global);
        const projTxt = fmtHalfNum(dm.proj.global);
        mainEff = dm.proj.global !== dm.act.global ? (actTxt + " → " + projTxt) : actTxt;

        if (dm.isWorkday) {
          const encCls = dm.alertEncadrants ? "eff-sub-bad" : "";
          const agCls = dm.alertAgents ? "eff-sub-bad" : "";
          subEff = '<div class="eff-sub"><span class="' + encCls + '">Enc:' + dm.proj.encMin + '</span> <span class="' + agCls + '">Ag:' + dm.proj.agMin + "</span></div>";
        } else {
          subEff = '<div class="eff-sub">' + (dm.isFerie ? "JF" : "WE") + "</div>";
        }
      }
      const effTitle = (!isWeView && dm.isWorkday && (dm.proj.encMatin !== dm.proj.encAprem || dm.proj.agMatin !== dm.proj.agAprem))
        ? ' title="' + escapeHtml("Enc M:" + dm.proj.encMatin + "/AM:" + dm.proj.encAprem + " · Ag M:" + dm.proj.agMatin + "/AM:" + dm.proj.agAprem) + '"'
        : "";
      rowEff += '<th class="' + effCls.join(" ") + '"' + effTitle + '><div class="eff-main">' + mainEff + "</div>" + subEff + "</th>";
    }
    rowDays += "</tr>";
    rowEff += "</tr>";
    timelineHeadEl.innerHTML = rowDays + rowEff;

    // Corps : agents regroupés par implantation
    const groups = [];
    const sitesList = model.activeSites || [];
    for (const s of sitesList) {
      if (state.brigadeFilter === "ALL" || state.brigadeFilter === s) {
        const ags = model.activeAgents.filter(a => String(a.Brigade || "").trim() === s);
        if (ags.length > 0) groups.push({ label: "Implantation : " + s, agents: ags });
      }
    }
    const autres = model.activeAgents.filter(a => !sitesList.includes(String(a.Brigade || "").trim()));
    if (state.brigadeFilter === "ALL" && autres.length > 0) {
      groups.push({ label: sitesList.length > 0 ? "Autres agents" : "Équipe", agents: autres });
    }

    const colSpan = visibleDays.length + 1;
    let bodyHtml = "";
    for (const grp of groups) {
      bodyHtml += '<tr class="group-row"><td class="col-agent-sticky">' + escapeHtml(grp.label) + " (" + grp.agents.length + ')</td><td colspan="' + (colSpan - 1) + '"></td></tr>';
      for (const ag of grp.agents) {
        const bNom = String(ag.Brigade || "").trim();
        const brigCls = model.siteBadgeClass ? model.siteBadgeClass(bNom) : "brig-site-def";
        const brigLetter = bNom ? escapeHtml(bNom.slice(0, 1).toUpperCase()) : "S";
        const quot = ag.Quotite_Travail && ag.Quotite_Travail !== "100 %" ? '<span class="quot-tag">' + escapeHtml(ag.Quotite_Travail) + "</span>" : "";
        bodyHtml += '<tr class="agent-row"><td class="col-agent-sticky"><div class="agent-cell-inner"><span class="agent-name" title="' + escapeHtml(ag.Nom) + '">' + escapeHtml(ag.Nom) + '</span><span class="agent-badges">' + quot + '<span class="brig-tag ' + brigCls + '">' + brigLetter + "</span></span></div></td>";

        for (const dayIso of visibleDays) {
          const dm = model.computeDayMetrics(dayIso);
          const tdCls = [];
          if (dm.isFerie) tdCls.push("cell-jf");
          else if (dm.isWe) tdCls.push("cell-we");
          else if (dm.vac) tdCls.push("cell-vac");
          if (state.selectedDayIso === dayIso) tdCls.push("cell-selected-day");

          const activeReqsMap = state.activeView === "we_feries" ? (model.weAllReqsByAgentDay || model.weReqsByAgentDay) : model.reqsByAgentDay;
          const reqs = activeReqsMap.get(ag.Code + "|" + dayIso) || [];
          const slots = dm.actSlotsByCode.get(ag.Code) || ["", ""];
          const s0 = slots[0] || "";
          const s1 = slots[1] || "";

          let cellHtml = "";
          if (reqs.length > 0) {
            const primary = reqs[0];
            const extra = reqs.length > 1 ? " (+" + (reqs.length - 1) + ")" : "";
            const isSel = state.selectedReqId === primary.id ? " req-btn-selected" : "";
            const hasEvConflict = primary.eventConflicts.some(c => c.dayIso === dayIso);
            const hasSeuilAlert = primary.thresholdAlertDays.some(a => a.dayIso === dayIso);
            const isWeValidatedRow = state.activeView === "we_feries" && primary.statut === "Validée" && !primary.annulationDemandee;
            let btnCls = "req-btn ";
            if (primary.annulationDemandee) btnCls += "req-btn-annul";
            else if (isWeValidatedRow) btnCls += "req-btn-we-valid";
            else if (hasEvConflict || hasSeuilAlert || (state.activeView === "we_feries" && dm.weHasConflict)) btnCls += "req-btn-alert";
            else btnCls += "req-btn-pending";

            const codeTxt = displayCodeForCreneau(primary.motif, primary.creneau);
            const tag = primary.annulationDemandee
              ? "Annul."
              : (isWeValidatedRow ? "✓" : (hasEvConflict ? "⚡" : ((hasSeuilAlert || (state.activeView === "we_feries" && dm.weHasConflict)) ? "⚠️" : "")));
            const labelTxt = (tag ? tag + " " : "") + codeTxt + extra;
            const tipParts = [ag.Nom + " : " + codeTxt + " (" + primary.creneau + ") · " + primary.statut];
            if (primary.annulationDemandee) tipParts.push("Annulation demandée");
            if (state.activeView === "we_feries" && dm.weHasConflict) tipParts.push("Conflit : " + dm.weTotalCandidatesCount + " candidats pour cible " + dm.weTarget);
            if (hasEvConflict) tipParts.push("Conflit opération collective");
            if (hasSeuilAlert) tipParts.push("Passage sous seuil d'effectif");
            cellHtml = '<button type="button" class="' + btnCls + isSel + '" data-reqid="' + primary.id + '" data-day="' + dayIso + '" title="' + escapeHtml(tipParts.join(" · ")) + '">' + escapeHtml(labelTxt) + "</button>";
            const slotTitle = (val, prefix) => {
              const baseTitle = prefix ? prefix + " : " + val : val;
              if (isAbsentCode(val, model.actAbsentSet, dm.dayAbsEvLabels) && !CONGES_SET.has(normCode(val))) {
                return baseTitle + " · Activité comptée absente (déclaration directe)";
              }
              return baseTitle;
            };
            if (primary.creneau === "Matin uniquement" && s1) {
              cellHtml = cellHtml + '<span class="slot-badge" style="' + getBadgeStyleAttr(s1) + '" title="' + escapeHtml(slotTitle(s1, "Après-midi")) + '">' + escapeHtml(s1) + "</span>";
            } else if (primary.creneau === "Après-midi uniquement" && s0) {
              cellHtml = '<span class="slot-badge" style="' + getBadgeStyleAttr(s0) + '" title="' + escapeHtml(slotTitle(s0, "Matin")) + '">' + escapeHtml(s0) + "</span>" + cellHtml;
            }
          } else if (s0 || s1) {
            const slotTitle = (val, prefix) => {
              const baseTitle = prefix ? prefix + " : " + val : val;
              if (isAbsentCode(val, model.actAbsentSet, dm.dayAbsEvLabels) && !CONGES_SET.has(normCode(val))) {
                return baseTitle + " · Activité comptée absente (déclaration directe)";
              }
              return baseTitle;
            };
            if (s0 === s1) {
              cellHtml = '<span class="slot-badge" style="' + getBadgeStyleAttr(s0) + '" title="' + escapeHtml(slotTitle(s0, "")) + '">' + escapeHtml(s0) + "</span>";
            } else {
              const p0 = s0 ? '<span class="slot-badge" style="' + getBadgeStyleAttr(s0) + '" title="' + escapeHtml(slotTitle(s0, "Matin")) + '">' + escapeHtml(s0) + "</span>" : "";
              const p1 = s1 ? '<span class="slot-badge" style="' + getBadgeStyleAttr(s1) + '" title="' + escapeHtml(slotTitle(s1, "Après-midi")) + '">' + escapeHtml(s1) + "</span>" : "";
              cellHtml = p0 + p1;
            }
          }

          bodyHtml += '<td class="' + tdCls.join(" ") + '"><div class="cell-stack">' + cellHtml + "</div></td>";
        }
        bodyHtml += "</tr>";
      }
    }
    timelineBodyEl.innerHTML = bodyHtml;
  }

  function formatPeriodText(req) {
    const d1 = formatDateFr(req.debIso);
    const d2 = formatDateFr(req.finIso);
    const range = d1 === d2 ? d1 : ("du " + d1 + " au " + d2);
    return range + " · " + req.creneau + " (" + fmtHalfNum(req.weightDays) + " j)";
  }

  function renderComparisonCard(model, req, isPrimary, rankNum) {
    const isSaving = state.savingIds.has(req.id);
    const isWeReq = Boolean(req.weContext) || req.typeDemande === "WE / Férié" || WE_FERIES_SET.has(normCode(req.motif));
    const brigCls = model.siteBadgeClass ? model.siteBadgeClass(req.brigade) : "brig-site-def";
    const showSiteBadge = (model.activeSites || []).length >= 2 && Boolean(req.brigade);
    const siteTagHtml = showSiteBadge ? '<span class="brig-tag ' + brigCls + '">' + escapeHtml(req.brigade) + "</span>" : "";
    const statusChip = req.annulationDemandee
      ? '<span class="status-chip chip-annul">Annulation demandée</span>'
      : (req.statut === "En attente"
        ? '<span class="status-chip chip-pending">En attente</span>'
        : (req.statut === "Validée"
          ? '<span class="status-chip chip-valid">Validée</span>'
          : '<span class="status-chip chip-refused">Refusée</span>'));

    const rankHtml = rankNum
      ? '<span class="rank-chip">' + (isWeReq ? (rankNum === 1 ? "1er équité" : rankNum + "e équité") : (rankNum === 1 ? "1er dépôt" : rankNum + "e dépôt")) + "</span>"
      : "";

    let weScopeHtml = "";
    if (isWeReq && req.weContext) {
      const scopeCls = req.weContext.isFullWeekend ? "we-scope-chip" : "we-scope-chip is-single";
      weScopeHtml += '<span class="' + scopeCls + '">' + escapeHtml(req.weContext.scopeLabel) + "</span>";
      if (req.weContext.astreintesOnWe.length > 0) {
        weScopeHtml += '<span class="we-warn-chip" title="' + escapeHtml(req.weContext.astreintesOnWe.join(", ")) + '">Astreinte WE</span>';
      }
      if (req.weContext.absencesOnWe.length > 0) {
        weScopeHtml += '<span class="we-warn-chip" title="' + escapeHtml(req.weContext.absencesOnWe.join(", ")) + '">Absence WE</span>';
      }
    }

    let conflictsHtml = "";
    const conflictItems = [];
    for (const al of req.thresholdAlertDays) {
      conflictItems.push("Sous-effectif le " + formatShortDateFr(al.dayIso) + " : " + al.reasons.join(", "));
    }
    for (const ev of req.eventConflicts) {
      conflictItems.push("Mobilisé sur « " + ev.label + " » le " + formatShortDateFr(ev.dayIso) + " (" + ev.creneau + ")");
    }
    for (const pc of (req.papConflicts || [])) {
      conflictItems.push("⚠ PAP / conflit le " + formatShortDateFr(pc.dayIso) + " : agent désigné Prêt à partir ce jour (prévoir un remplacement)");
    }
    if (isWeReq && req.weContext) {
      if (req.weContext.astreintesOnWe.length > 0) {
        conflictItems.push("Astreinte déjà posée sur ce week-end : " + req.weContext.astreintesOnWe.join(", "));
      }
      if (req.weContext.absencesOnWe.length > 0) {
        conflictItems.push("Absence ou congé sur ce week-end : " + req.weContext.absencesOnWe.join(", "));
      }
    }
    if (conflictItems.length > 0) {
      conflictsHtml = '<div class="conflict-box"><strong>Points d\\'attention :</strong><ul>'
        + conflictItems.map(txt => "<li>" + escapeHtml(txt) + "</li>").join("")
        + "</ul></div>";
    }

    let gainHtml = "";
    if (req.annulationDemandee) {
      const perDayGain = (req.creneau === "Matin uniquement" || req.creneau === "Après-midi uniquement") ? 0.5 : 1;
      gainHtml = isWeReq
        ? '<div class="gain-box">Confirmer l\\'annulation retire ' + fmtHalfNum(perDayGain) + " agent(s) de la permanence sur la journée concernée.</div>"
        : '<div class="gain-box">Confirmer l\\'annulation libère +' + fmtHalfNum(perDayGain) + " agent(s) par jour concerné.</div>";
    }

    const vacInfo = model.vacStatsByAgent.get(req.agent) || { total: 0, details: [] };
    const vacDetailTxt = vacInfo.details.length > 0
      ? " (" + vacInfo.details.map(d => d.libelle + " : " + fmtHalfNum(d.jours) + " j").join(", ") + ")"
      : "";

    const syn = model.syntheseByCode.get(req.codeAgent) || model.syntheseByNom.get(req.agent) || { st: 0, dt: 0, jft: 0, asen: 0, asie: 0 };
    const weTot = syn.st + syn.dt + syn.jft;
    const astTot = syn.asen + syn.asie;
    const sujTxt = "WE et fériés : " + fmtHalfNum(weTot) + " (ST " + syn.st + ", DT " + syn.dt + ", JFT " + syn.jft + ") · Astreintes : " + fmtHalfNum(astTot) + " (ASEN " + syn.asen + ", ASIE " + syn.asie + ")";

    const commentTxt = req.commentaire ? '<div class="comment-line">« ' + escapeHtml(req.commentaire) + " »</div>" : '<div class="comment-line" style="color:#64748b;">Aucun commentaire</div>';

    let actionsHtml = "";
    if (req.annulationDemandee) {
      const keepLabel = isWeReq ? "Maintenir la permanence" : "Maintenir le congé";
      actionsHtml = '<input type="text" class="refus-input" id="motifInput-' + req.id + '" placeholder="Précision éventuelle (facultatif)" value="' + escapeHtml(req.motifRefus) + '">'
        + '<div class="action-row">'
        + '<button type="button" class="btn-act btn-annul-confirm" data-action="confirm-annul" data-reqid="' + req.id + '"' + (isSaving ? " disabled" : "") + ">Confirmer l'annulation</button>"
        + '<button type="button" class="btn-act btn-keep" data-action="keep-leave" data-reqid="' + req.id + '"' + (isSaving ? " disabled" : "") + ">" + keepLabel + "</button>"
        + "</div>";
    } else if (req.statut === "En attente") {
      actionsHtml = '<input type="text" class="refus-input" id="motifInput-' + req.id + '" placeholder="Motif du refus (facultatif, visible par l\\'agent)" value="' + escapeHtml(req.motifRefus) + '">'
        + '<div class="action-row">'
        + '<button type="button" class="btn-act btn-accept" data-action="validate" data-reqid="' + req.id + '"' + (isSaving ? " disabled" : "") + ">Valider</button>"
        + '<button type="button" class="btn-act btn-refuse" data-action="refuse" data-reqid="' + req.id + '"' + (isSaving ? " disabled" : "") + ">Refuser</button>"
        + "</div>";
    } else if (isWeReq && req.statut === "Validée") {
      actionsHtml = '<input type="text" class="refus-input" id="motifInput-' + req.id + '" placeholder="Motif du refus (facultatif, visible par l\\'agent)" value="' + escapeHtml(req.motifRefus) + '">'
        + '<div class="action-row">'
        + '<button type="button" class="btn-act btn-refuse" data-action="refuse" data-reqid="' + req.id + '"' + (isSaving ? " disabled" : "") + ">Refuser</button>"
        + '<button type="button" class="btn-act btn-keep" data-action="set-pending" data-reqid="' + req.id + '"' + (isSaving ? " disabled" : "") + ">Repasser en attente</button>"
        + "</div>";
    }

    const equityHtml = isWeReq
      ? '<div class="equity-grid">'
        + '<div class="equity-row"><span class="equity-k">WE et fériés validés (2027)</span><span class="equity-v"><strong>' + fmtHalfNum(weTot) + " j</strong> (ST " + syn.st + ", DT " + syn.dt + ", JFT " + syn.jft + ")</span></div>"
        + '<div class="equity-row"><span class="equity-k">Astreintes validées (2027)</span><span class="equity-v"><strong>' + fmtHalfNum(astTot) + " j</strong> (ASEN " + syn.asen + ", ASIE " + syn.asie + ")</span></div>"
        + '<div class="equity-row"><span class="equity-k">Dépôt et commentaire</span><span class="equity-v">' + escapeHtml(formatDateTimeParis(req.dateSaisieTs)) + commentTxt + "</span></div>"
        + "</div>"
      : '<div class="equity-grid">'
        + '<div class="equity-row"><span class="equity-k">Dépôt et commentaire</span><span class="equity-v">' + escapeHtml(formatDateTimeParis(req.dateSaisieTs)) + commentTxt + "</span></div>"
        + '<div class="equity-row"><span class="equity-k">Congés sur vacances scolaires</span><span class="equity-v"><strong>' + fmtHalfNum(vacInfo.total) + " j</strong>" + escapeHtml(vacDetailTxt) + "</span></div>"
        + '<div class="equity-row"><span class="equity-k">Sujétions assurées (2027)</span><span class="equity-v">' + escapeHtml(sujTxt) + "</span></div>"
        + "</div>";

    const papBadgeHtml = (req.papConflicts && req.papConflicts.length > 0)
      ? '<span class="we-warn-chip">⚠ PAP / conflit</span>'
      : "";
    return '<div class="req-card' + (isPrimary ? " req-card-primary" : "") + '">'
      + '<div class="req-card-head">'
      + '<div class="req-agent-title"><span>' + escapeHtml(req.agent) + '</span>'
      + siteTagHtml
      + rankHtml + papBadgeHtml + "</div>"
      + statusChip
      + "</div>"
      + '<div class="req-meta"><strong>' + escapeHtml(displayCodeForCreneau(req.motif, req.creneau)) + "</strong> — " + escapeHtml(formatPeriodText(req)) + weScopeHtml + "</div>"
      + gainHtml
      + conflictsHtml
      + equityHtml
      + actionsHtml
      + "</div>";
  }

  function renderSidePanel(model) {
    if (!state.panelMode) {
      sidePanelEl.classList.add("hidden");
      return;
    }

    if (state.panelMode === "recent") {
      sidePanelEl.classList.remove("hidden");
      panelTitleEl.textContent = "Décisions récentes de la séance";
      panelSubEl.textContent = state.recentDecisions.length + " décision(s) enregistrée(s) · possibilité de retour arrière";
      if (state.recentDecisions.length === 0) {
        panelBodyEl.innerHTML = '<div style="color:#64748b;">Aucune décision enregistrée pendant cette session.</div>';
        return;
      }
      panelBodyEl.innerHTML = state.recentDecisions.slice().reverse().map((dec, revIdx) => {
        const idx = state.recentDecisions.length - 1 - revIdx;
        return '<div class="req-card">'
          + '<div class="req-card-head">'
          + '<div class="req-agent-title">' + escapeHtml(dec.agent) + " · " + escapeHtml(dec.motif) + "</div>"
          + '<span class="status-chip ' + (dec.actionCode === "validate" || dec.actionCode === "keep-leave" ? "chip-valid" : "chip-refused") + '">' + escapeHtml(dec.actionLabel) + "</span>"
          + "</div>"
          + '<div class="req-meta">' + escapeHtml(dec.periodLabel) + "</div>"
          + '<div class="action-row">'
          + '<button type="button" class="btn-act btn-undo" data-undo-idx="' + idx + '">Rétablir l\\'état précédent</button>'
          + "</div>"
          + "</div>";
      }).join("");
      return;
    }

    const isWeView = state.activeView === "we_feries";
    const pool = isWeView ? (model.weFeriesAll || model.weFeriesToArbitrate || []) : model.requestsToArbitrate;
    const getWeTotalForReq = (r) => {
      const syn = model.syntheseByCode.get(r.codeAgent) || model.syntheseByNom.get(r.agent) || { st: 0, dt: 0, jft: 0 };
      return Number(syn.st || 0) + Number(syn.dt || 0) + Number(syn.jft || 0);
    };
    const compareWeCandidates = (a, b) => {
      const diff = getWeTotalForReq(a) - getWeTotalForReq(b);
      if (diff !== 0) return diff;
      return compareByDepositOrder(a, b);
    };
    const sortFn = isWeView ? compareWeCandidates : compareByDepositOrder;

    let primaryReq = null;
    let list = [];
    let summaryDays = [];
    if (state.panelMode === "request" && state.selectedReqId !== null) {
      primaryReq = pool.find(r => r.id === state.selectedReqId) || null;
      if (primaryReq) {
        const targetDays = new Set(primaryReq.coveredDays);
        summaryDays = primaryReq.coveredDays.slice();
        const concurrents = pool.filter(r =>
          r.id !== primaryReq.id && r.coveredDays.some(d => targetDays.has(d))
        );
        concurrents.sort(sortFn);
        list = [primaryReq, ...concurrents];
        panelTitleEl.textContent = (isWeView ? "Arbitrage WE/JF : " : "Arbitrage : ") + primaryReq.agent;
        panelSubEl.textContent = list.length > 1
          ? list.length + (isWeView ? " candidatures sur la même date (tri par équité WE/JF puis dépôt)" : " demandes sur la même période (comparatif par ancienneté de dépôt)")
          : (isWeView ? "Seule candidature en attente sur cette date" : "Aucune autre demande en attente sur ces dates");
      }
    }

    if (!primaryReq && state.selectedDayIso) {
      const dm = model.computeDayMetrics(state.selectedDayIso);
      summaryDays = [state.selectedDayIso];
      list = (isWeView ? [...dm.dayWePending, ...dm.dayWeAnnul, ...(dm.dayWeValidated || [])] : [...dm.dayPending, ...dm.dayAnnul]).sort(sortFn);
      panelTitleEl.textContent = (isWeView ? "Permanence du " : "Situation du ") + formatDateFr(state.selectedDayIso);
      const sitesListSub = model.activeSites || [];
      const weSiteDetailSub = sitesListSub.length >= 2
        ? (" · " + sitesListSub.map(s => s + " " + ((dm.weValidBySite && dm.weValidBySite[s]) || 0)).join(", "))
        : "";
      panelSubEl.textContent = isWeView
        ? (dm.weValidCount + " / " + fmtHalfNum(dm.weTarget) + " validé(s)" + weSiteDetailSub + " · " + list.length + " position(s)")
        : ("Effectif actuel " + fmtHalfNum(dm.act.global) + " · projeté " + fmtHalfNum(dm.proj.global)
          + (dm.isWorkday ? " (Encadrants " + dm.proj.encMin + ", Agents " + dm.proj.agMin + ")" : ""));
    }

    if (list.length === 0 && !state.selectedDayIso) {
      state.panelMode = null;
      sidePanelEl.classList.add("hidden");
      return;
    }

    let weSummaryHtml = "";
    if (isWeView && summaryDays.length > 0) {
      const refDay = state.selectedDayIso && summaryDays.includes(state.selectedDayIso) ? state.selectedDayIso : summaryDays[0];
      const dm = model.computeDayMetrics(refDay);
      const sitesListSum = model.activeSites || [];
      const hasMultiSites = sitesListSum.length >= 2;
      const valListTxt = dm.weValidatedAgents.length > 0
        ? dm.weValidatedAgents.map(a => a.nom + " (" + (hasMultiSites && a.brigade ? (a.brigade + " · ") : "") + a.motif + ")").join(", ")
        : "Aucun agent validé pour le moment";
      const astListTxt = dm.weAstreinteAgents.length > 0
        ? dm.weAstreinteAgents.map(a => a.nom + " (" + a.motif + ")").join(", ")
        : "Aucune astreinte renseignée";
      const sumCls = dm.weHasAlert ? "we-summary-box we-summary-alert" : "we-summary-box";
      const clusterSc = (model.weShortcutsAll || []).find(sc => sc.days.includes(refDay));
      const weWindowDays = clusterSc ? clusterSc.days : [refDay];
      const batchMap = new Map();
      let canBatchValidate = true;
      for (const wdIso of weWindowDays) {
        const wdm = model.computeDayMetrics(wdIso);
        if (wdm.weTotalCandidatesCount > wdm.weTarget) {
          canBatchValidate = false;
        }
        for (const pr of (wdm.dayWePending || [])) {
          if (pr.statut === "En attente" && !pr.annulationDemandee) {
            batchMap.set(pr.id, pr);
          }
        }
      }
      const batchReqs = Array.from(batchMap.values());
      let batchBtnHtml = "";
      if (canBatchValidate && batchReqs.length > 0) {
        const idsAttr = batchReqs.map(r => r.id).join(",");
        const isSavingBatch = batchReqs.some(r => state.savingIds.has(r.id));
        const batchLbl = weWindowDays.length > 1
          ? ("Valider tout le week-end (" + batchReqs.length + (batchReqs.length > 1 ? " vœux)" : " vœu)"))
          : ("Valider " + (batchReqs.length > 1 ? ("les " + batchReqs.length + " vœux") : "ce vœu"));
        batchBtnHtml = '<button type="button" class="btn-act btn-batch-we" data-action="validate-we-batch" data-reqids="' + idsAttr + '"' + (isSavingBatch ? " disabled" : "") + ">" + escapeHtml(batchLbl) + "</button>";
      }
      const siteDetailSum = hasMultiSites
        ? (" (" + sitesListSum.map(s => s + " " + ((dm.weValidBySite && dm.weValidBySite[s]) || 0)).join(", ") + ")")
        : "";
      weSummaryHtml = '<div class="' + sumCls + '">'
        + '<div class="we-summary-title">Couverture du ' + escapeHtml(formatDateFr(refDay)) + " : " + dm.weValidCount + " / " + fmtHalfNum(dm.weTarget) + " validé(s)" + escapeHtml(siteDetailSum) + "</div>"
        + '<div class="we-summary-line"><strong>Déjà validés :</strong> ' + escapeHtml(valListTxt) + "</div>"
        + '<div class="we-summary-line"><strong>Astreintes (hors validation) :</strong> ' + escapeHtml(astListTxt) + "</div>"
        + batchBtnHtml
        + "</div>";
    }

    sidePanelEl.classList.remove("hidden");
    if (list.length === 0) {
      const dm = model.computeDayMetrics(state.selectedDayIso);
      const evHtml = dm.dayEvents.length > 0
        ? '<div class="req-card"><strong>Opérations collectives du jour :</strong><ul>' + dm.dayEvents.map(e => "<li>" + escapeHtml(e.label) + " (" + escapeHtml(e.creneau) + ")</li>").join("") + "</ul></div>"
        : "";
      const emptyTxt = isWeView
        ? "Aucune candidature WE ou jour férié (ST, DT, JFT) à arbitrer pour cette journée."
        : "Aucune demande de congé ou d'annulation à arbitrer pour cette journée.";
      panelBodyEl.innerHTML = weSummaryHtml + evHtml + '<div class="req-card" style="color:#475569;">' + emptyTxt + "</div>";
      return;
    }

    const byRank = list.slice().sort(sortFn);
    const rankById = new Map(byRank.map((r, i) => [r.id, i + 1]));
    panelBodyEl.innerHTML = weSummaryHtml + list.map(r =>
      renderComparisonCard(model, r, primaryReq && r.id === primaryReq.id, list.length > 1 ? rankById.get(r.id) : null)
    ).join("");
  }

  function compareByDepositOrder(a, b) {
    if (a.dateSaisieTs !== null && b.dateSaisieTs !== null && a.dateSaisieTs !== b.dateSaisieTs) {
      return a.dateSaisieTs - b.dateSaisieTs;
    }
    if (a.dateSaisieTs !== null && b.dateSaisieTs === null) return -1;
    if (a.dateSaisieTs === null && b.dateSaisieTs !== null) return 1;
    return a.id - b.id;
  }

  function showToast(text, allowUndo) {
    if (state.toastTimer) clearTimeout(state.toastTimer);
    toastTextEl.textContent = text;
    btnToastUndoEl.classList.toggle("hidden", !allowUndo);
    toastBarEl.classList.remove("hidden");
    state.toastTimer = setTimeout(() => {
      toastBarEl.classList.add("hidden");
    }, 8000);
  }

  function renderValidationModeBar(model) {
    const active = !model.validationConfig || model.validationConfig.active !== false;
    validationModeBarEl.classList.remove("hidden", "is-free", "is-strict");
    validationModeBarEl.classList.add(active ? "is-strict" : "is-free");
    validationModeBadgeEl.textContent = active
      ? "Validation hiérarchique active"
      : "Mode prévisionnel libre actif";
    validationModeTextEl.textContent = active
      ? "Les congés, week-ends/fériés travaillés (ST, DT, JFT) et changements de rythme sont soumis à arbitrage."
      : "Les congés et rythmes sont validés d'office (mode prévisionnel) · Les week-ends et fériés travaillés (ST, DT, JFT) restent soumis à arbitrage.";
    btnToggleValidationEl.disabled = Boolean(state.togglingValidation);
    btnToggleValidationEl.textContent = state.togglingValidation
      ? "Mise à jour..."
      : (active ? "Passer en saisie prévisionnelle libre" : "Réactiver la validation hiérarchique");
  }

  async function toggleValidationMode() {
    if (!state.data || state.data.accessDenied || state.togglingValidation) return;
    const cfg = state.data.validationConfig || { active: true, paramId: null };
    const nextActive = !cfg.active;
    const nextVal = nextActive ? 1 : 0;
    const action = cfg.paramId !== null && cfg.paramId !== undefined
      ? ["UpdateRecord", "Parametres", cfg.paramId, { Valeur: nextVal }]
      : ["AddRecord", "Parametres", null, {
          Cle: "validation_conges_active",
          Valeur: nextVal,
          Description: "Validation hiérarchique des absences et rythmes (0 = saisie prévisionnelle libre, 1 = validation requise)",
        }];

    state.togglingValidation = true;
    renderValidationModeBar(state.data);
    try {
      await grist.docApi.applyUserActions([action]);
      await loadAllData(true);
      showToast(
        nextActive
          ? "Validation hiérarchique réactivée."
          : "Mode prévisionnel libre activé : absences et rythmes validés d'office.",
        false
      );
    } catch (err) {
      errorBoxEl.textContent = "Impossible de modifier le mode de validation : " + (err && (err.message || String(err)));
      errorBoxEl.classList.remove("hidden");
    } finally {
      state.togglingValidation = false;
      if (state.data && !state.data.accessDenied) {
        renderValidationModeBar(state.data);
      }
    }
  }

  function formatTpDisplay(raw) {
    let arr = [];
    try {
      if (Array.isArray(raw)) arr = raw;
      else if (typeof raw === "string" && raw.trim().startsWith("[")) arr = JSON.parse(raw);
    } catch (e) { arr = []; }
    if (!arr || arr.length === 0) return "Aucun créneau défini";
    return arr.join(", ").replace(/_M/g, " (matin)").replace(/_AM/g, " (après-midi)");
  }

  function formatRythmeBlock(rythme, jour, demi, dateIso, tpRaw, quotite) {
    const details = [rythme || "5 jours (temps plein classique)"];
    if (jour) details.push("Jour JOP : " + jour + (demi ? " (" + demi + ")" : ""));
    if (dateIso) details.push("1er JOP : " + formatDateFr(dateIso));
    if (quotite && quotite !== "100 %") details.push("Temps partiel : " + formatTpDisplay(tpRaw));
    return details.map(line => "<div>" + escapeHtml(line) + "</div>").join("");
  }

  function renderRythmesPane(model) {
    if (!rythmesPaneEl) return;
    const items = (model.pendingRhythms || []).filter(
      r => state.brigadeFilter === "ALL" || r.brigade === state.brigadeFilter
    );
    if (items.length === 0) {
      rythmesPaneEl.innerHTML = '<div class="ry-empty">Aucune demande de rythme de travail ou de temps partiel en attente de validation.</div>';
      return;
    }
    rythmesPaneEl.innerHTML = '<div class="ry-grid">' + items.map(r => {
      const isSaving = state.savingIds.has("ry-" + r.id);
      const brigCls = model.siteBadgeClass ? model.siteBadgeClass(r.brigade) : "brig-site-def";
      const dateDem = r.dateDemandeIso ? "Demande du " + formatDateFr(r.dateDemandeIso) : "Demande en attente";
      return (
        '<article class="ry-card">' +
          '<div class="ry-card-head">' +
            '<div class="req-agent-title"><span>' + escapeHtml(r.nom) + "</span>" +
            '<span class="brig-tag ' + brigCls + '">' + escapeHtml(r.brigade || "service") + "</span>" +
            '<span class="quot-tag">Quotité ' + escapeHtml(r.quotite) + "</span></div>" +
            '<span class="status-chip chip-pending">' + escapeHtml(dateDem) + "</span>" +
          "</div>" +
          '<div class="ry-cols">' +
            '<div class="ry-col"><div class="ry-col-title">Situation actuelle</div>' +
            formatRythmeBlock(r.rythmeActif, r.jourJopActif, r.demiJopActif, r.dateJopActifIso, r.tpJoursActif, r.quotite) +
            "</div>" +
            '<div class="ry-col ry-col-new"><div class="ry-col-title">Souhait demandé</div>' +
            formatRythmeBlock(r.demandeRythme, r.demandeJourJop, r.demandeDemiJop, r.demandeDateJopIso, r.tpJoursDemande, r.quotite) +
            "</div>" +
          "</div>" +
          '<div class="action-row">' +
            '<button type="button" class="btn-act btn-accept" data-ry-action="validate" data-agentid="' + r.id + '"' + (isSaving ? " disabled" : "") + ">Valider</button>" +
            '<button type="button" class="btn-act btn-refuse" data-ry-action="refuse" data-agentid="' + r.id + '"' + (isSaving ? " disabled" : "") + ">Refuser</button>" +
          "</div>" +
        "</article>"
      );
    }).join("") + "</div>";
  }

  function renderAll() {
    if (!state.data) return;
    if (state.data.accessDenied) {
      validationModeBarEl.classList.add("hidden");
      errorBoxEl.textContent = "Accès réservé aux gestionnaires : vous ne disposez pas des droits d'arbitrage.";
      errorBoxEl.classList.remove("hidden");
      timelineHeadEl.innerHTML = "";
      timelineBodyEl.innerHTML = "";
      if (rythmesPaneEl) rythmesPaneEl.innerHTML = "";
      return;
    }
    errorBoxEl.classList.add("hidden");
    const visibleDays = getVisibleWindowDays();
    renderTopBar(state.data);
    renderValidationModeBar(state.data);

    const isRy = state.activeView === "rythmes";
    const isWe = state.activeView === "we_feries";
    if (weFilterBarEl) weFilterBarEl.classList.toggle("hidden", !isWe);
    if (shortcutsBarEl) shortcutsBarEl.classList.toggle("hidden", isRy);
    if (legendBarEl) legendBarEl.classList.toggle("hidden", isRy);
    if (windowModeGroupEl) windowModeGroupEl.classList.toggle("hidden", isRy);
    if (navBoxEl) navBoxEl.classList.toggle("hidden", isRy);
    if (timelinePaneEl) timelinePaneEl.classList.toggle("hidden", isRy);
    if (rythmesPaneEl) rythmesPaneEl.classList.toggle("hidden", !isRy);

    if (isRy) {
      renderRythmesPane(state.data);
      if (state.panelMode !== "recent") {
        state.panelMode = null;
        sidePanelEl.classList.add("hidden");
      } else {
        renderSidePanel(state.data);
      }
    } else {
      renderShortcuts(state.data, visibleDays);
      renderTimeline(state.data, visibleDays);
      renderSidePanel(state.data);
    }
  }

  async function applyBatchValidateWe(reqIds) {
    if (!state.data || !Array.isArray(reqIds) || reqIds.length === 0) return;
    const allPool = state.data.allRequestsToArbitrate || state.data.requestsToArbitrate;
    const targets = reqIds
      .map(id => allPool.find(r => r.id === id))
      .filter(r => r && r.statut === "En attente" && !r.annulationDemandee && !state.savingIds.has(r.id));
    if (targets.length === 0) return;

    const actions = [];
    const decEntries = [];
    for (const req of targets) {
      state.savingIds.add(req.id);
      actions.push(["UpdateRecord", "Demandes_Periodes", req.id, {
        Statut_Validation: "Validée",
        Motif_Refus: "",
        Annulation_Demandee: false,
      }]);
      decEntries.push({
        id: req.id,
        agent: req.agent,
        motif: displayCodeForCreneau(req.motif, req.creneau),
        periodLabel: formatPeriodText(req),
        actionCode: "validate",
        actionLabel: "Validée",
        previousFields: {
          Statut_Validation: req.statut,
          Motif_Refus: req.motifRefus,
          Annulation_Demandee: req.annulationDemandee,
        },
      });
    }
    renderSidePanel(state.data);
    try {
      await grist.docApi.applyUserActions(actions);
      for (const entry of decEntries) {
        state.recentDecisions.push(entry);
      }
      await loadAllData(true);
      showToast(targets.length + (targets.length > 1 ? " vœux WE/férié validés." : " vœu WE/férié validé."), true);
    } catch (err) {
      errorBoxEl.textContent = "Échec de la validation groupée : " + (err && (err.message || String(err)));
      errorBoxEl.classList.remove("hidden");
    } finally {
      for (const req of targets) {
        state.savingIds.delete(req.id);
      }
      if (state.data) renderSidePanel(state.data);
    }
  }

  async function applyDecision(reqId, actionCode) {
    if (!state.data) return;
    const allPool = state.data.allRequestsToArbitrate || state.data.requestsToArbitrate;
    const req = allPool.find(r => r.id === reqId);
    if (!req || state.savingIds.has(reqId)) return;

    const inputEl = document.getElementById("motifInput-" + reqId);
    const motifText = inputEl ? inputEl.value.trim() : "";

    const previousFields = {
      Statut_Validation: req.statut,
      Motif_Refus: req.motifRefus,
      Annulation_Demandee: req.annulationDemandee,
    };

    let newFields;
    let actionLabel;
    if (actionCode === "validate") {
      newFields = { Statut_Validation: "Validée", Motif_Refus: "", Annulation_Demandee: false };
      actionLabel = "Validée";
    } else if (actionCode === "refuse") {
      newFields = { Statut_Validation: "Refusée", Motif_Refus: motifText, Annulation_Demandee: false };
      actionLabel = "Refusée";
    } else if (actionCode === "confirm-annul") {
      newFields = {
        Statut_Validation: "Refusée",
        Annulation_Demandee: false,
        Motif_Refus: motifText || "Annulation confirmée à la demande de l'agent",
      };
      actionLabel = "Annulation confirmée";
    } else if (actionCode === "keep-leave") {
      newFields = { Annulation_Demandee: false };
      actionLabel = "Congé maintenu";
    } else if (actionCode === "set-pending") {
      newFields = { Statut_Validation: "En attente", Motif_Refus: "", Annulation_Demandee: false };
      actionLabel = "Repassée en attente";
    } else {
      return;
    }

    state.savingIds.add(reqId);
    renderSidePanel(state.data);
    try {
      await grist.docApi.applyUserActions([["UpdateRecord", "Demandes_Periodes", reqId, newFields]]);
      state.recentDecisions.push({
        id: reqId,
        agent: req.agent,
        motif: displayCodeForCreneau(req.motif, req.creneau),
        periodLabel: formatPeriodText(req),
        actionCode,
        actionLabel,
        previousFields,
      });
      await loadAllData(true);
      showToast(actionLabel + " pour " + req.agent + ".", true);
    } catch (err) {
      errorBoxEl.textContent = formatGristError(err);
      errorBoxEl.classList.remove("hidden");
    } finally {
      state.savingIds.delete(reqId);
      renderAll();
    }
  }

  async function applyRhythmDecision(agentId, actionCode) {
    if (!state.data) return;
    const item = (state.data.pendingRhythms || []).find(r => r.id === agentId);
    const saveKey = "ry-" + agentId;
    if (!item || state.savingIds.has(saveKey)) return;

    const previousFields = {
      Statut_Validation_Rythme: "En attente",
      Rythme_Actif: item.rythmeActif,
      Jour_JOP_Actif: item.jourJopActif,
      Demi_Jour_JOP_Actif: item.demiJopActif,
      Date_Premier_JOP_Actif: item.dateJopActifRaw,
      TP_Jours_Actif: item.tpJoursActif,
      Decide_Par_Rythme: item.decideParRaw,
      Date_Decision_Rythme: item.dateDecisionRaw,
    };
    const nextStatus = actionCode === "validate" ? "Validé" : "Refusé";
    const actionLabel = actionCode === "validate" ? "Rythme validé" : "Rythme refusé";

    state.savingIds.add(saveKey);
    renderRythmesPane(state.data);
    try {
      await grist.docApi.applyUserActions([["UpdateRecord", "Agents", agentId, { Statut_Validation_Rythme: nextStatus }]]);
      state.recentDecisions.push({
        kind: "rythme",
        id: agentId,
        agent: item.nom,
        motif: "Rythme et temps partiel",
        periodLabel: item.demandeRythme + (item.quotite !== "100 %" ? " · " + item.quotite : ""),
        actionCode,
        actionLabel,
        previousFields,
      });
      await loadAllData(true);
      showToast(actionLabel + " pour " + item.nom + ".", true);
    } catch (err) {
      errorBoxEl.textContent = formatGristError(err);
      errorBoxEl.classList.remove("hidden");
    } finally {
      state.savingIds.delete(saveKey);
      renderAll();
    }
  }

  async function undoDecision(idx) {
    const dec = state.recentDecisions[idx];
    const saveKey = dec ? (dec.kind === "rythme" ? ("ry-" + dec.id) : dec.id) : null;
    if (!dec || state.savingIds.has(saveKey)) return;
    state.savingIds.add(saveKey);
    try {
      const tbl = dec.kind === "rythme" ? "Agents" : "Demandes_Periodes";
      await grist.docApi.applyUserActions([["UpdateRecord", tbl, dec.id, dec.previousFields]]);
      state.recentDecisions.splice(idx, 1);
      await loadAllData(true);
      showToast("Décision rétablie pour " + dec.agent + ".", false);
    } catch (err) {
      errorBoxEl.textContent = formatGristError(err);
      errorBoxEl.classList.remove("hidden");
    } finally {
      state.savingIds.delete(saveKey);
      renderAll();
    }
  }

  async function loadAllData(preserveWindow) {
    if (state.inFlightLoad) {
      state.reloadRequested = true;
      return state.inFlightLoad;
    }
    state.inFlightLoad = (async () => {
      try {
        try {
          await grist.docApi.fetchTable("Acces_Gestionnaires");
        } catch (err) {
          state.data = { accessDenied: true };
          renderAll();
          return;
        }

        const [
          Agents,
          Demandes_Periodes,
          Planning,
          Parametres,
          Referentiel_Codes,
          Vacances_Scolaires,
          Evenements_Collectifs,
          Types_Evenements,
          Synthese,
          Permanences_PAP,
        ] = await Promise.all([
          grist.docApi.fetchTable("Agents"),
          grist.docApi.fetchTable("Demandes_Periodes"),
          grist.docApi.fetchTable("Planning"),
          grist.docApi.fetchTable("Parametres"),
          grist.docApi.fetchTable("Referentiel_Codes"),
          grist.docApi.fetchTable("Vacances_Scolaires"),
          grist.docApi.fetchTable("Evenements_Collectifs"),
          grist.docApi.fetchTable("Types_Evenements"),
          grist.docApi.fetchTable("Synthese"),
          grist.docApi.fetchTable("Permanences_PAP").catch(() => null),
        ]);

        state.data = buildDataModel({
          Agents,
          Demandes_Periodes,
          Planning,
          Parametres,
          Referentiel_Codes,
          Vacances_Scolaires,
          Evenements_Collectifs,
          Types_Evenements,
          Synthese,
          Permanences_PAP,
        });

        if (!preserveWindow && !state.hasInitializedWindow) {
          state.hasInitializedWindow = true;
          const hasCongesToArb = state.data.shortcuts.length > 0;
          const hasWeToArb = (state.data.weShortcuts || []).length > 0;
          const isFreeMode = state.data.validationConfig && state.data.validationConfig.active === false;
          if ((isFreeMode || !hasCongesToArb) && hasWeToArb) {
            state.activeView = "we_feries";
            const weTarget = state.data.weShortcuts.find(s => s.hasAlert) || state.data.weShortcuts[0];
            state.windowStartIso = clamp2027(weTarget.jumpIso);
          } else if (hasCongesToArb) {
            const target = state.data.shortcuts.find(s => s.hasAlert) || state.data.shortcuts[0];
            state.windowStartIso = clamp2027(target.jumpIso);
          } else {
            state.windowStartIso = mondayOfWeekIso(today2027Iso());
          }
        }
        renderAll();
      } catch (err) {
        errorBoxEl.textContent = "Impossible de charger les données d'arbitrage : " + (err && (err.message || String(err)));
        errorBoxEl.classList.remove("hidden");
      } finally {
        state.inFlightLoad = null;
        if (state.reloadRequested) {
          state.reloadRequested = false;
          loadAllData(true);
        }
      }
    })();
    return state.inFlightLoad;
  }

  viewModeBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const nextView = btn.dataset.view || "conges";
      if (state.activeView !== nextView) {
        state.activeView = nextView;
        if (state.panelMode !== "recent") {
          state.panelMode = null;
          state.selectedReqId = null;
          state.selectedDayIso = null;
        }
        if (state.data && (nextView === "we_feries" || nextView === "conges")) {
          const scList = nextView === "we_feries" ? getActiveWeShortcuts(state.data) : (state.data.shortcuts || []);
          const visSet = new Set(getVisibleWindowDays());
          const alreadyVisible = scList.some(sc => sc.days.some(d => visSet.has(d)));
          if (!alreadyVisible && scList.length > 0) {
            const target = scList.find(s => s.hasAlert) || scList[0];
            state.windowStartIso = clamp2027(target.jumpIso);
          }
        }
      }
      renderAll();
    });
  });

  weFilterBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      const nextFilter = btn.dataset.wefilter || "to_arbitrate";
      if (state.weFilterMode !== nextFilter) {
        state.weFilterMode = nextFilter;
        if (state.data) {
          const scList = getActiveWeShortcuts(state.data);
          const visSet = new Set(getVisibleWindowDays());
          const alreadyVisible = scList.some(sc => sc.days.some(d => visSet.has(d)));
          if (!alreadyVisible && scList.length > 0) {
            const target = scList.find(s => s.hasAlert) || scList[0];
            state.windowStartIso = clamp2027(target.jumpIso);
          }
        }
      }
      renderAll();
    });
  });

  if (rythmesPaneEl) {
    rythmesPaneEl.addEventListener("click", (ev) => {
      const btn = ev.target.closest("[data-ry-action]");
      if (!btn) return;
      applyRhythmDecision(Number(btn.dataset.agentid), btn.dataset.ryAction);
    });
  }

  brigadeBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      brigadeBtns.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      state.brigadeFilter = btn.dataset.brigade || "ALL";
      renderAll();
    });
  });

  modeBtns.forEach(btn => {
    btn.addEventListener("click", () => {
      modeBtns.forEach(b => b.classList.remove("active"));
      btn.classList.add("active");
      state.windowMode = btn.dataset.mode || "quinzaine";
      if (state.windowMode === "mois") {
        const parts = state.windowStartIso.split("-");
        state.windowStartIso = parts[0] + "-" + parts[1] + "-01";
      } else {
        state.windowStartIso = mondayOfWeekIso(state.windowStartIso);
      }
      renderAll();
    });
  });

  btnPrevEl.addEventListener("click", () => {
    if (state.windowMode === "mois") {
      const [y, m] = state.windowStartIso.split("-").map(Number);
      const prevM = Math.max(1, m - 1);
      state.windowStartIso = y + "-" + String(prevM).padStart(2, "0") + "-01";
    } else {
      state.windowStartIso = clamp2027(addDaysIso(state.windowStartIso, -7));
    }
    renderAll();
  });

  btnNextEl.addEventListener("click", () => {
    if (state.windowMode === "mois") {
      const [y, m] = state.windowStartIso.split("-").map(Number);
      const nextM = Math.min(12, m + 1);
      state.windowStartIso = y + "-" + String(nextM).padStart(2, "0") + "-01";
    } else {
      state.windowStartIso = clamp2027(addDaysIso(state.windowStartIso, 7));
    }
    renderAll();
  });

  monthSelectEl.addEventListener("change", () => {
    const m = Number(monthSelectEl.value) || 1;
    const first = "2027-" + String(m).padStart(2, "0") + "-01";
    state.windowStartIso = state.windowMode === "mois" ? first : mondayOfWeekIso(first);
    renderAll();
  });

  btnTodayEl.addEventListener("click", () => {
    const t = today2027Iso();
    state.windowStartIso = state.windowMode === "mois" ? t.slice(0, 7) + "-01" : mondayOfWeekIso(t);
    renderAll();
  });

  btnRecentEl.addEventListener("click", () => {
    state.panelMode = "recent";
    state.selectedReqId = null;
    state.selectedDayIso = null;
    renderAll();
  });

  btnRefreshEl.addEventListener("click", () => {
    loadAllData(true);
  });

  btnToggleValidationEl.addEventListener("click", () => {
    toggleValidationMode();
  });

  shortcutsListEl.addEventListener("click", (ev) => {
    const btn = ev.target.closest("[data-jump]");
    if (!btn) return;
    const jump = btn.dataset.jump;
    state.windowStartIso = state.windowMode === "mois" ? jump.slice(0, 7) + "-01" : mondayOfWeekIso(jump);
    renderAll();
  });

  timelineHeadEl.addEventListener("click", (ev) => {
    const btn = ev.target.closest("[data-day]");
    if (!btn) return;
    state.panelMode = "day";
    state.selectedDayIso = btn.dataset.day;
    state.selectedReqId = null;
    renderAll();
  });

  timelineBodyEl.addEventListener("click", (ev) => {
    const btn = ev.target.closest("[data-reqid]");
    if (!btn) return;
    state.panelMode = "request";
    state.selectedReqId = Number(btn.dataset.reqid);
    state.selectedDayIso = btn.dataset.day || null;
    renderAll();
  });

  panelBodyEl.addEventListener("click", (ev) => {
    const actBtn = ev.target.closest("[data-action]");
    if (actBtn) {
      if (actBtn.dataset.action === "validate-we-batch") {
        const ids = String(actBtn.dataset.reqids || "")
          .split(",")
          .map(s => Number(s.trim()))
          .filter(n => Number.isFinite(n) && n > 0);
        applyBatchValidateWe(ids);
        return;
      }
      applyDecision(Number(actBtn.dataset.reqid), actBtn.dataset.action);
      return;
    }
    const undoBtn = ev.target.closest("[data-undo-idx]");
    if (undoBtn) {
      undoDecision(Number(undoBtn.dataset.undoIdx));
    }
  });

  btnClosePanelEl.addEventListener("click", () => {
    state.panelMode = null;
    state.selectedReqId = null;
    state.selectedDayIso = null;
    renderAll();
  });

  btnToastUndoEl.addEventListener("click", () => {
    if (state.recentDecisions.length > 0) {
      undoDecision(state.recentDecisions.length - 1);
    }
  });

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && state.panelMode) {
      state.panelMode = null;
      state.selectedReqId = null;
      state.selectedDayIso = null;
      renderAll();
    }
  });

  if (typeof grist.onRecords === "function") {
    grist.onRecords(() => {
      if (state.savingIds.size === 0 && !state.togglingValidation) {
        loadAllData(true);
      }
    });
  }

  loadAllData(false);
})();
"""

    js_code = (
        js_template
        .replace("__CFG_JSON__", cfg_json)
        .replace("__COMMON_HELPERS__", COMMON_JS_HELPERS.strip())
    )

    return {
        "_html": _wrap_arbitrage_html_doc("Arbitrages", body_html),
        "_js": js_code.strip(),
    }


__all__ = [
    "BADGE_COLORS",
    "DEFAULT_ABSENT_CODES",
    "DEFAULT_SEUILS",
    "EVENT_COLORS_VIVID",
    "MOIS_FR",
    "ORDER_MAP",
    "SANS_WE_CODES",
    "construire_options_custom_widget",
    "generer_widget_arbitrage_conges",
]
