# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML interactif plein écran pour le planning partagé Grist."""

import html as _html
import json

from config import PLANNING_ANNEE, SITES_NOMS
from widgets.formulaire_html import (
    CASE_VIDE_CODE,
    COMMON_JS_HELPERS,
    CONGES_NECESSITANT_VALIDATION,
    CRENEAUX_CHOICES,
    DEFAULT_ACTIVITE_COLOR,
    DEFAULT_AGENTS_CHOICES,
    DEFAULT_TYPES_EVENEMENTS,
    DEMANDE_TILE_COLORS,
    FORM_COMPACT_CSS,
    MOTIFS_CONGES_OPTIONS,
    MOTIFS_NECESSITANT_VALIDATION,
    WE_FERIES_NECESSITANT_VALIDATION,
    _construire_options_types,
    _construire_tuiles_activites,
    _construire_tuiles_conges,
    construire_options_custom_widget,
)

PLANNING_INTERACTIF_CSS = FORM_COMPACT_CSS + """
html, body {
  height: 100%;
  overflow: hidden;
  background: #fafbfc;
}
.sr-only {
  position: absolute !important;
  width: 1px !important;
  height: 1px !important;
  padding: 0 !important;
  margin: -1px !important;
  overflow: hidden !important;
  clip: rect(0, 0, 0, 0) !important;
  white-space: nowrap !important;
  border: 0 !important;
}
.pi-shell {
  box-sizing: border-box;
  display: flex;
  flex-direction: column;
  height: 100vh;
  width: 100%;
  overflow: hidden;
  background: #fafbfc;
}
.pi-topbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 8px;
  padding: 7px 12px;
  background: #ffffff;
  border-bottom: 1px solid #dee2e6;
  z-index: 110;
  flex-shrink: 0;
}
.pi-brand {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.pi-title {
  font-size: 13.5px;
  font-weight: 700;
  color: #1c7ed6;
  margin: 0;
}
.pi-user-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 600;
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #bfdbfe;
}
.pi-user-badge.is-manager {
  background: #fef3c7;
  color: #92400e;
  border-color: #fde68a;
}
.pi-user-badge.is-readonly {
  background: #f1f5f9;
  color: #475569;
  border-color: #cbd5e1;
}
.pi-controls {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.pi-btn-group {
  display: inline-flex;
  border-radius: 5px;
  overflow: hidden;
  border: 1px solid #ced4da;
}
.pi-topbar .btn-filter {
  background: #ffffff;
  color: #495057;
  border: none;
  border-right: 1px solid #ced4da;
  padding: 5px 10px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s ease, color 0.15s ease;
}
.pi-topbar .btn-filter:last-child {
  border-right: none;
}
.pi-topbar .btn-filter:hover {
  background: #f8f9fa;
}
.pi-topbar .btn-filter.active {
  background: #1971c2;
  color: #ffffff;
}
.pi-topbar .select-month {
  width: auto;
  background: #ffffff;
  border: 1px solid #ced4da;
  border-radius: 5px;
  padding: 4px 8px;
  font-size: 11.5px;
  font-weight: 600;
  color: #495057;
  cursor: pointer;
}
.pi-btn-nav {
  background: #f1f5f9;
  color: #334155;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  padding: 5px 10px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.pi-btn-nav:hover {
  background: #e2e8f0;
}
.pi-btn-primary {
  background: #1971c2;
  color: #ffffff;
  border: none;
  border-radius: 5px;
  padding: 5px 12px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.pi-btn-primary:hover {
  background: #1864ab;
}
.pi-stage {
  flex: 1;
  position: relative;
  overflow: hidden;
  min-height: 0;
}
.pi-loading {
  position: absolute;
  inset: 0;
  display: flex;
  align-items: center;
  justify-content: center;
  color: #64748b;
  font-size: 13px;
  background: #fafbfc;
  z-index: 20;
}
.pi-mount {
  height: 100%;
  width: 100%;
  overflow: hidden;
}
.pi-mount .planning-wrap {
  height: 100%;
}
.pi-mount .planning-nav {
  display: none !important;
}
/* Repères d'édition sur la grille */
.pi-mount th.col-agent.col-self-header {
  box-shadow: inset 0 -3px 0 #339af0;
  background-color: #1e293b;
}
.pi-mount td.col-agent.cell-editable {
  cursor: pointer;
  transition: background-color 0.12s ease, box-shadow 0.12s ease;
}
.pi-mount td.col-agent.cell-editable:hover {
  box-shadow: inset 0 0 0 2px #339af0;
  background-color: #e7f5ff !important;
}
.pi-mount td.col-agent.cell-selected,
.pi-mount td.col-ops.cell-selected {
  box-shadow: inset 0 0 0 2px #1971c2 !important;
  background-color: #d0ebff !important;
}
.pi-mount td.col-agent.cell-in-range,
.pi-mount td.col-ops.cell-in-range {
  background-color: #e7f5ff !important;
  box-shadow: inset 2px 0 0 #339af0, inset -2px 0 0 #339af0;
}
.pi-mount td.col-ops.cell-ops-editable {
  cursor: pointer;
  transition: background-color 0.12s ease, box-shadow 0.12s ease;
}
.pi-mount td.col-ops.cell-ops-editable:hover {
  box-shadow: inset 0 0 0 2px #339af0;
  background-color: #e7f5ff !important;
}
.pi-mount.is-picking-range td.cell-editable,
.pi-mount.is-picking-range td.cell-ops-editable {
  cursor: crosshair !important;
}
/* Pastilles de demandes en attente */
.pi-pending-wrap {
  display: flex;
  flex-direction: column;
  align-items: center;
  gap: 2px;
  margin-top: 3px;
}
.pi-pending-badge {
  display: inline-block;
  padding: 1px 5px;
  border-radius: 4px;
  border: 1px dashed #9c36b5;
  background: #f8f0fc;
  color: #70208a;
  font-size: 10px;
  font-weight: 700;
  line-height: 1.2;
  max-width: 92px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
.pi-annul-badge {
  display: inline-block;
  padding: 1px 5px;
  border-radius: 4px;
  border: 1px dashed #e03131;
  background: #fff5f5;
  color: #c92a2a;
  font-size: 10px;
  font-weight: 700;
  line-height: 1.2;
  max-width: 92px;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
}
/* Tiroir latéral escamotable */
.pi-drawer {
  position: fixed;
  top: 0;
  right: 0;
  bottom: 0;
  width: 420px;
  max-width: 95vw;
  background: #ffffff;
  border-left: 1px solid #cbd5e1;
  box-shadow: -6px 0 24px rgba(15, 23, 42, 0.16);
  z-index: 1200;
  transform: translateX(100%);
  transition: transform 0.22s cubic-bezier(0.16, 1, 0.3, 1);
  display: flex;
  flex-direction: column;
  overflow: hidden;
}
.pi-drawer.open {
  transform: translateX(0);
}
@media (min-width: 761px) {
  .pi-shell.drawer-open {
    padding-right: 420px;
  }
}
.drawer-header {
  display: flex;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
  padding: 12px 14px;
  background: #f8fafc;
  border-bottom: 1px solid #e2e8f0;
  flex-shrink: 0;
}
.drawer-header h2 {
  margin: 0 0 2px;
  font-size: 14.5px;
  font-weight: 700;
  color: #0f172a;
}
.drawer-subtitle {
  margin: 0;
  font-size: 11.5px;
  color: #64748b;
}
.drawer-close {
  background: transparent;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  color: #475569;
  font-size: 16px;
  line-height: 1;
  padding: 3px 8px;
  cursor: pointer;
}
.drawer-close:hover {
  background: #e2e8f0;
  color: #0f172a;
}
.drawer-body {
  flex: 1;
  overflow-y: auto;
  padding: 12px 14px;
}
/* Styles du formulaire dans le tiroir */
.tabs-2 {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 4px;
  background: #f1f5f9;
  padding: 3px;
  border-radius: 7px;
  margin-bottom: 8px;
}
.pi-presence-section {
  margin-bottom: 12px;
  padding: 9px 10px;
  border: 1px solid #bae6fd;
  border-radius: 8px;
  background: #f0f9ff;
}
.pi-presence-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.pi-presence-reason {
  font-size: 11px;
  color: #0369a1;
  line-height: 1.35;
}
.pi-presence-btn {
  padding: 5px 10px;
  border: 1px solid #0284c7;
  border-radius: 6px;
  background: #ffffff;
  color: #0369a1;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.pi-presence-btn:hover {
  background: #e0f2fe;
}
.pi-presence-panel {
  margin-top: 9px;
  padding-top: 9px;
  border-top: 1px solid #bae6fd;
  display: flex;
  flex-direction: column;
  gap: 7px;
}
.pi-presence-actions {
  display: flex;
  gap: 6px;
  justify-content: flex-end;
}
.tiles-grid {
  display: grid;
  grid-template-columns: repeat(2, minmax(0, 1fr));
  gap: 5px;
}
.famille-group {
  margin-bottom: 8px;
}
.famille-group:last-child {
  margin-bottom: 0;
}
.famille-title {
  font-size: 10px;
  font-weight: 700;
  text-transform: uppercase;
  letter-spacing: 0.04em;
  color: #64748b;
  margin-bottom: 4px;
}
.activite-tiles-scroll {
  max-height: 200px;
  overflow-y: auto;
  padding-right: 2px;
}
.filter-input {
  margin-bottom: 7px;
  padding: 5px 8px !important;
  font-size: 12px !important;
}
.empty-filter-msg {
  font-size: 11.5px;
  color: #64748b;
  padding: 8px 4px;
  text-align: center;
}
.motif-tile {
  display: flex;
  align-items: center;
  gap: 6px;
  width: 100%;
  min-width: 0;
  padding: 5px 7px;
  border: 1px solid var(--tile-bd, #cbd5e1);
  background: #ffffff;
  border-radius: 6px;
  font-family: inherit;
  font-size: 11.5px;
  color: #1e293b;
  text-align: left;
  cursor: pointer;
  transition: border-color 0.12s, background-color 0.12s, box-shadow 0.12s;
}
.motif-tile:hover {
  background: var(--tile-bg, #f8fafc);
  border-color: var(--tile-fg, #334155);
}
.motif-tile.selected {
  background: var(--tile-bg, #eff6ff);
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.28);
  font-weight: 600;
}
.tile-badge {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
  min-width: 36px;
  padding: 2px 5px;
  border-radius: 4px;
  background: var(--tile-bg, #f1f5f9);
  color: var(--tile-fg, #334155);
  border: 1px solid var(--tile-bd, #cbd5e1);
  font-size: 10.5px;
  font-weight: 700;
}
.tile-dot {
  width: 9px;
  height: 9px;
  border-radius: 50%;
  flex-shrink: 0;
  background: var(--tile-fg, #0369a1);
  box-shadow: 0 0 0 2px var(--tile-bg, #e0f2fe);
}
.pi-pap-section {
  background: #f4fdf9;
  border: 1px solid #96f2d7;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 12px;
}
.pi-pap-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 8px;
}
.pi-pap-title {
  margin: 0;
  font-size: 12px;
  font-weight: 700;
  color: #087f5b;
}
.pi-pap-count {
  font-size: 11px;
  font-weight: 700;
  padding: 2px 7px;
  border-radius: 999px;
  background: #c3fae8;
  color: #087f5b;
  border: 1px solid #63e6be;
}
.pi-pap-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 8px;
}
.pi-pap-item {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 5px 8px;
  background: #ffffff;
  border: 1px solid #c3fae8;
  border-radius: 6px;
  font-size: 12px;
}
.pi-pap-item.is-conflict {
  background: #fff9db;
  border-color: #fcc419;
}
.pi-pap-conflict {
  display: inline-block;
  margin-left: 6px;
  padding: 1px 5px;
  border-radius: 4px;
  font-size: 10px;
  font-weight: 700;
  background: #ffe8cc;
  color: #b45309;
  border: 1px solid #fd7e14;
}
.pi-pap-actions {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  flex-wrap: wrap;
}
.pi-pap-btn {
  padding: 5px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
  border: 1px solid #20c997;
  background: #e6fcf5;
  color: #087f5b;
}
.pi-pap-btn:hover:not(:disabled) {
  background: #c3fae8;
}
.pi-pap-btn.is-remove {
  border-color: #fca5a5;
  background: #fef2f2;
  color: #991b1b;
}
.pi-pap-btn.is-remove:hover:not(:disabled) {
  background: #fee2e2;
}
.pi-pap-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.pi-pap-warn {
  margin-top: 6px;
  font-size: 11px;
  color: #b45309;
  background: #fff3bf;
  border: 1px solid #ffd43b;
  border-radius: 5px;
  padding: 5px 8px;
}
.tile-label {
  min-width: 0;
  overflow: hidden;
  text-overflow: ellipsis;
  white-space: nowrap;
  line-height: 1.25;
}
.creneau-group {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 4px;
  background: #f1f5f9;
  padding: 3px;
  border-radius: 6px;
}
.creneau-btn {
  border: none;
  background: transparent;
  padding: 5px 6px;
  border-radius: 4px;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  color: #475569;
  cursor: pointer;
  transition: background 0.12s, color 0.12s;
}
.creneau-btn.selected {
  background: #ffffff;
  color: #1d4ed8;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.1);
}
.summary-card {
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  padding: 9px 10px;
  margin-bottom: 8px;
}
.summary-title {
  margin: 0 0 6px;
  font-size: 12px;
  font-weight: 700;
  color: #0f172a;
}
.summary-empty {
  margin: 0;
  font-size: 11.5px;
  color: #64748b;
  line-height: 1.4;
}
.summary-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  padding: 3px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
  border: 1px solid transparent;
  margin-bottom: 6px;
}
.summary-rows {
  font-size: 11.5px;
}
.summary-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 3px 0;
  border-bottom: 1px dashed #e2e8f0;
}
.summary-row:last-child {
  border-bottom: none;
}
.summary-k {
  color: #64748b;
  flex-shrink: 0;
}
.summary-v {
  color: #0f172a;
  font-weight: 600;
  text-align: right;
  word-break: break-word;
}
.summary-notes {
  margin: 6px 0 0;
  padding: 6px 8px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 11px;
  color: #334155;
  line-height: 1.4;
}
.summary-notes div + div {
  margin-top: 2px;
}
.live-conflict-alert {
  margin-top: 7px;
  padding: 7px 9px;
  border-radius: 6px;
  background: #fffbeb;
  border: 1px solid #fcd34d;
  color: #92400e;
  font-size: 11.5px;
  line-height: 1.4;
}
.live-conflict-alert.is-blocking {
  background: #fef2f2;
  border-color: #fecaca;
  color: #991b1b;
}
.confirm-banner {
  background: #f0fdf4;
  border: 1px solid #86efac;
  border-radius: 8px;
  padding: 9px 11px;
  margin-bottom: 10px;
}
.confirm-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 6px;
}
.confirm-head-left {
  display: flex;
  align-items: center;
  gap: 7px;
  color: #166534;
  font-weight: 700;
  font-size: 12.5px;
}
.confirm-check {
  width: 20px;
  height: 20px;
  border-radius: 50%;
  background: #dcfce7;
  color: #16a34a;
  display: inline-flex;
  align-items: center;
  justify-content: center;
  flex-shrink: 0;
}
.confirm-close {
  border: 1px solid #bbf7d0;
  background: #ffffff;
  color: #166534;
  border-radius: 5px;
  padding: 2px 8px;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.confirm-banner .recap {
  margin-bottom: 0;
  background: #ffffff;
}
.pi-btn-range {
  display: inline-flex;
  align-items: center;
  justify-content: center;
  width: 100%;
  margin-top: 6px;
  padding: 5px 8px;
  border: 1px dashed #3b82f6;
  border-radius: 5px;
  background: #eff6ff;
  color: #1d4ed8;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.12s, border-color 0.12s, color 0.12s;
}
.pi-btn-range:hover {
  background: #dbeafe;
}
.pi-btn-range.active {
  border-style: solid;
  border-color: #d97706;
  background: #fef3c7;
  color: #92400e;
}
.pi-exist-section {
  margin-bottom: 10px;
  padding: 8px 9px;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 7px;
}
.pi-exist-title {
  margin: 0 0 6px;
  font-size: 11.5px;
  font-weight: 700;
  color: #334155;
  text-transform: uppercase;
  letter-spacing: 0.03em;
}
.pi-exist-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.pi-exist-empty {
  font-size: 11.5px;
  color: #64748b;
  font-style: italic;
}
.pi-exist-card {
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 7px 8px;
  font-size: 11.5px;
}
.pi-exist-top {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 5px;
  margin-bottom: 4px;
}
.pi-exist-motif {
  font-weight: 700;
  color: #0f172a;
}
.pi-exist-meta {
  font-size: 11px;
  color: #475569;
  margin-bottom: 4px;
}
.pi-exist-badge {
  display: inline-block;
  padding: 1px 6px;
  border-radius: 999px;
  font-size: 10px;
  font-weight: 600;
  background: #e2e8f0;
  color: #334155;
}
.pi-exist-badge.is-ok {
  background: #dcfce7;
  color: #166534;
}
.pi-exist-badge.is-wait {
  background: #fef3c7;
  color: #92400e;
}
.pi-exist-badge.is-annul {
  background: #fee2e2;
  color: #991b1b;
}
.pi-exist-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 5px;
}
.pi-mini-btn {
  border: 1px solid #cbd5e1;
  background: #f8fafc;
  color: #1e293b;
  border-radius: 4px;
  padding: 3px 8px;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.pi-mini-btn:hover:not(:disabled) {
  background: #e2e8f0;
}
.pi-mini-btn.is-danger {
  border-color: #fecaca;
  background: #fef2f2;
  color: #b91c1c;
}
.pi-mini-btn.is-danger:hover:not(:disabled) {
  background: #fee2e2;
}
.pi-mini-btn.is-warn {
  border-color: #fcd34d;
  background: #fffbeb;
  color: #92400e;
}
.pi-mini-btn.is-warn:hover:not(:disabled) {
  background: #fef3c7;
}
.pi-mini-btn.is-primary {
  border-color: #0891b2;
  background: #0891b2;
  color: #ffffff;
}
.pi-mini-btn.is-primary:hover:not(:disabled) {
  background: #0e7490;
  border-color: #0e7490;
}
.pi-mini-btn.is-success {
  border-color: #86efac;
  background: #f0fdf4;
  color: #166534;
}
.pi-mini-btn.is-success:hover:not(:disabled) {
  background: #dcfce7;
}
.pi-mini-btn:disabled {
  opacity: 0.55;
  cursor: not-allowed;
}
.pi-exist-multiday-warn {
  margin-top: 4px;
  padding: 4px 7px;
  border-radius: 4px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  font-size: 11px;
  line-height: 1.3;
}
.pi-exist-refus-box {
  margin-top: 6px;
  padding: 6px;
  border-radius: 5px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  display: flex;
  flex-direction: column;
  gap: 5px;
}
.pi-exist-refus-input {
  width: 100%;
  padding: 4px 7px;
  border: 1px solid #fca5a5;
  border-radius: 4px;
  background: #ffffff;
  color: #0f172a;
  font-family: inherit;
  font-size: 11px;
}
.pi-exist-refus-input:focus {
  outline: none;
  border-color: #dc2626;
}
.pi-ops-join-section {
  background: #ecfeff;
  border-color: #a5f3fc;
}
.pi-ops-join-note {
  font-size: 10.5px;
  color: #0e7490;
  margin-top: 3px;
}
.pi-edit-banner {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 7px 9px;
  margin-bottom: 8px;
  background: #eff6ff;
  border: 1px solid #93c5fd;
  border-radius: 6px;
  color: #1e3a8a;
  font-size: 11.5px;
  font-weight: 600;
}
.pi-btn-reset-filters {
  background: #eff6ff;
  color: #1d4ed8;
  border: 1px solid #93c5fd;
  border-radius: 5px;
  padding: 5px 10px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
  white-space: nowrap;
}
.pi-btn-reset-filters:hover {
  background: #dbeafe;
}
.pi-mount .planning-table tbody tr {
  scroll-margin-top: calc(var(--pi-head-row-h, 32px) + 34px);
}
.pi-mount .planning-table thead tr:first-child th.col-agent {
  height: auto;
}
.pi-mount .planning-table thead tr.pi-filter-row th {
  position: sticky;
  top: var(--pi-head-row-h, 32px);
  height: 30px;
  min-height: 30px;
  padding: 3px 4px;
  background: #f1f5f9;
  color: #1e293b;
  border-bottom: 2px solid #cbd5e1;
  z-index: 19;
  vertical-align: middle;
  font-weight: 500;
}
.pi-mount .planning-table thead tr.pi-filter-row th.col-date {
  z-index: 29;
  left: 0;
  background: #e2e8f0;
  padding-left: 6px !important;
}
.pi-mount .planning-table thead tr.pi-filter-row th.col-eff {
  z-index: 29;
  left: 130px;
  background: #e2e8f0;
}
.pi-mount .planning-table thead tr.pi-filter-row th.col-ops {
  z-index: 29;
  left: 205px;
  background: #e2e8f0;
}
.pi-col-filter-input,
.pi-col-filter-select {
  width: 100%;
  max-width: 100%;
  box-sizing: border-box;
  height: 22px;
  padding: 1px 4px;
  font-family: inherit;
  font-size: 10.5px;
  line-height: 1.2;
  color: #0f172a;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 4px;
  outline: none;
}
.pi-col-filter-input:focus,
.pi-col-filter-select:focus {
  border-color: #1971c2;
  box-shadow: 0 0 0 2px rgba(25, 113, 194, 0.16);
}
.pi-col-filter-input.is-active,
.pi-col-filter-select.is-active {
  border-color: #1971c2;
  background: #eff6ff;
  color: #1e3a8a;
  font-weight: 600;
}
.pi-mount .planning-table tbody tr.pi-row-filtered {
  display: none !important;
}
.pi-mount .planning-table tbody tr.pi-empty-filter-row td {
  height: auto;
  padding: 16px 14px;
  text-align: left;
  background: #f8fafc;
  color: #475569;
  font-size: 12px;
}
.pi-empty-filter-box {
  display: inline-flex;
  align-items: center;
  gap: 10px;
  position: sticky;
  left: 12px;
}
@keyframes piTodayFlash {
  0% {
    background-color: #bae6fd;
    box-shadow: inset 0 0 0 2px #0284c7;
  }
  65% {
    background-color: #dbeafe;
    box-shadow: inset 0 0 0 2px #38bdf8;
  }
  100% {
    background-color: transparent;
    box-shadow: none;
  }
}
.pi-mount .planning-table tbody tr.pi-row-flash td {
  animation: piTodayFlash 1.4s ease-out;
}
.pi-nav-toast {
  position: absolute;
  bottom: 16px;
  left: 50%;
  transform: translateX(-50%);
  z-index: 60;
  display: inline-flex;
  align-items: center;
  gap: 10px;
  max-width: min(680px, calc(100% - 32px));
  padding: 9px 14px;
  background: #0f172a;
  color: #f8fafc;
  border-radius: 8px;
  box-shadow: 0 8px 24px rgba(15, 23, 42, 0.28);
  font-size: 12px;
  line-height: 1.35;
}
.pi-nav-toast.hidden {
  display: none !important;
}
.pi-nav-toast-text {
  flex: 1;
}
.pi-nav-toast-action {
  background: #38bdf8;
  color: #0f172a;
  border: none;
  border-radius: 5px;
  padding: 4px 10px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 700;
  cursor: pointer;
  white-space: nowrap;
}
.pi-nav-toast-action:hover {
  background: #7dd3fc;
}
.pi-nav-toast-action.hidden {
  display: none !important;
}
.pi-nav-toast-close {
  background: transparent;
  color: #cbd5e1;
  border: none;
  font-size: 16px;
  line-height: 1;
  cursor: pointer;
  padding: 0 2px;
}
.pi-nav-toast-close:hover {
  color: #ffffff;
}
"""


def generer_widget_planning_interactif(agents_choices=None, sites_noms=None, annee=None):
    """Génère le code HTML et JS du widget plein écran de planning partagé interactif."""
    agents = list(agents_choices or DEFAULT_AGENTS_CHOICES)
    sites = list(SITES_NOMS if sites_noms is None else sites_noms)
    annee_cible = int(annee or PLANNING_ANNEE)
    if len(sites) >= 2:
        site_buttons_html = (
            '        <div class="pi-btn-group" role="group" aria-label="Filtrer par implantation">\n'
            '          <button type="button" class="btn-filter active" id="filter-all" data-filter="all">Tout le service</button>\n'
            + "".join(
                f'          <button type="button" class="btn-filter" data-filter="{_html.escape(s, quote=True)}">{_html.escape(s)}</button>\n'
                for s in sites
            )
            + '        </div>'
        )
    else:
        site_buttons_html = '        <div class="pi-btn-group" role="group" aria-label="Filtrer par implantation" style="display:none;"></div>'

    mois_noms = (
        "Janvier", "Février", "Mars", "Avril", "Mai", "Juin",
        "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre",
    )
    month_options_html = "\n".join(
        f'          <option value="month-{annee_cible}-{idx:02d}">{nom}</option>'
        for idx, nom in enumerate(mois_noms, 1)
    )

    creneaux_opts = "\n".join(
        f'              <option value="{c}">{c}</option>'
        for c in CRENEAUX_CHOICES
    )
    creneaux_btns = "\n".join(
        f'              <button type="button" class="creneau-btn{" selected" if c == "Journée entière" else ""}" '
        f'data-creneau="{c}" aria-pressed="{"true" if c == "Journée entière" else "false"}">{c}</button>'
        for c in CRENEAUX_CHOICES
    )
    motifs_opts = "\n".join(
        f'              <option value="{code}">{label}</option>'
        for code, label in MOTIFS_CONGES_OPTIONS
        if code != CASE_VIDE_CODE
    )
    conges_tiles = _construire_tuiles_conges()
    activites_opts = _construire_options_types(use_id_value=False, include_case_vide=False)
    activites_tiles = _construire_tuiles_activites()
    ev_types_opts = _construire_options_types(use_id_value=True, include_case_vide=False)

    html_doc = f"""<!DOCTYPE html>
<html lang="fr">
<head>
  <meta charset="utf-8">
  <meta name="viewport" content="width=device-width, initial-scale=1.0">
  <title>Planning partagé interactif</title>
  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>
  <style>{PLANNING_INTERACTIF_CSS}</style>
  <style id="planningBaseStyles"></style>
</head>
<body>
  <div class="pi-shell">
    <header class="pi-topbar">
      <div class="pi-brand">
        <h1 class="pi-title">📅 Planning partagé</h1>
        <span id="userContextBadge" class="pi-user-badge">Chargement...</span>
      </div>
      <div class="pi-controls">
{site_buttons_html}
        <select class="select-month" id="select-month" aria-label="Aller au mois">
          <option value="">Aller au mois...</option>
{month_options_html}
        </select>
        <button type="button" class="pi-btn-nav" id="btn-today">Aujourd'hui</button>
        <button type="button" class="pi-btn-reset-filters hidden" id="btnResetFilters" title="Effacer tous les filtres par colonne">Réinitialiser les filtres</button>
        <button type="button" class="pi-btn-nav" id="btn-refresh">Actualiser</button>
        <button type="button" class="pi-btn-primary" id="btnOpenDrawer">+ Nouvelle saisie</button>
      </div>
    </header>

    <main class="pi-stage">
      <div id="planningLoading" class="pi-loading">Chargement du planning partagé...</div>
      <div id="planningMount" class="pi-mount"></div>
      <div id="piNavToast" class="pi-nav-toast hidden" role="status" aria-live="polite">
        <span id="piNavToastText" class="pi-nav-toast-text"></span>
        <button type="button" id="piNavToastAction" class="pi-nav-toast-action hidden"></button>
        <button type="button" id="piNavToastClose" class="pi-nav-toast-close" aria-label="Fermer le message">×</button>
      </div>
    </main>
  </div>

  <aside id="saisieDrawer" class="pi-drawer" aria-hidden="true" aria-labelledby="drawerTitle">
    <div class="drawer-header">
      <div>
        <h2 id="drawerTitle">Nouvelle saisie</h2>
        <p id="drawerSubtitle" class="drawer-subtitle">Sélectionnez une case ou remplissez les champs.</p>
      </div>
      <button type="button" id="btnCloseDrawer" class="drawer-close" aria-label="Fermer le panneau">×</button>
    </div>

    <div class="drawer-body">
      <div id="confirmBanner" class="confirm-banner hidden" role="status" aria-live="polite">
        <div class="confirm-head">
          <div class="confirm-head-left">
            <span class="confirm-check" aria-hidden="true">
              <svg width="13" height="13" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="3" stroke-linecap="round" stroke-linejoin="round">
                <polyline points="20 6 9 17 4 12"></polyline>
              </svg>
            </span>
            <span id="confirmTitle">Enregistrement effectué avec succès.</span>
          </div>
          <button type="button" id="btnCloseConfirm" class="confirm-close">Fermer</button>
        </div>
        <div id="recapBox" class="recap"></div>
      </div>

      <div id="errorBox" class="error-box" role="alert"></div>
      <div id="conflictBox" class="conflict-box" role="alert"></div>

      <div id="agentDrawerView">
        <section id="agentDayEventsSection" class="pi-exist-section pi-ops-join-section hidden">
          <h3 id="agentDayEventsTitle" class="pi-exist-title">Opérations collectives prévues ce jour</h3>
          <div id="agentDayEventsList" class="pi-exist-list"></div>
        </section>

        <section id="existingDemandsSection" class="pi-exist-section">
          <h3 id="existingDemandsTitle" class="pi-exist-title">Saisies enregistrées ce jour</h3>
          <div id="existingDemandsList" class="pi-exist-list"></div>
        </section>

        <section id="papManagerSection" class="pi-pap-section hidden">
          <div class="pi-pap-head">
            <h3 class="pi-pap-title">Prêts à partir (PAP) du jour</h3>
            <span id="papCountBadge" class="pi-pap-count">0/2</span>
          </div>
          <div id="papDayList" class="pi-pap-list"></div>
          <div id="papCurrentAgentActions" class="pi-pap-actions"></div>
          <div id="papConflictWarn" class="pi-pap-warn hidden"></div>
        </section>

        <section id="presenceExceptionnelleSection" class="pi-presence-section hidden">
          <div class="pi-presence-head">
            <span id="presenceExcepReason" class="pi-presence-reason"></span>
            <button type="button" id="btnOpenPresenceExcep" class="pi-presence-btn">Déclarer présent ce créneau</button>
          </div>
          <div id="presenceExcepPanel" class="pi-presence-panel hidden">
            <div class="field">
              <label class="lbl">Créneau de présence exceptionnelle</label>
              <div class="creneau-group" id="presenceExcepCreneauGroup" role="group" aria-label="Créneau de présence exceptionnelle">
                <button type="button" class="creneau-btn active" data-pe-creneau="Journée entière" aria-pressed="true">Journée entière</button>
                <button type="button" class="creneau-btn" data-pe-creneau="Matin uniquement" aria-pressed="false">Matin</button>
                <button type="button" class="creneau-btn" data-pe-creneau="Après-midi uniquement" aria-pressed="false">Après-midi</button>
              </div>
            </div>
            <div class="field">
              <label class="lbl" for="presenceExcepComment">Motif facultatif</label>
              <input type="text" id="presenceExcepComment" placeholder="Ex. permanence, renfort, mission ponctuelle...">
            </div>
            <div class="pi-presence-actions">
              <button type="button" id="btnCancelPresenceExcep" class="pi-mini-btn">Annuler</button>
              <button type="button" id="btnSubmitPresenceExcep" class="pi-mini-btn is-primary">Confirmer la présence</button>
            </div>
          </div>
        </section>

        <div id="editDemandBanner" class="pi-edit-banner hidden">
          <span>Modification de la saisie en cours</span>
          <button type="button" id="btnCancelEditDemand" class="pi-mini-btn">Annuler</button>
        </div>

        <form id="drawerForm" novalidate>
          <div class="block">
            <div class="field">
              <label class="lbl" for="agentSelect">Agent concerné <span class="req">*</span></label>
              <div id="agentLockedBox" class="agent-locked hidden">
                <span id="agentLockedName"></span>
                <span class="agent-badge">Session</span>
              </div>
              <select id="agentSelect" name="Agent" required></select>
            </div>
          </div>

          <div class="block">
            <label class="lbl">Nature de la saisie <span class="req">*</span></label>
            <div class="tabs tabs-2" role="tablist">
              <button type="button" class="tab-btn active" id="tabConge" role="tab" aria-selected="true">Congé et télétravail</button>
              <button type="button" class="tab-btn" id="tabActivite" role="tab" aria-selected="false">Activité et mission</button>
            </div>

            <div id="panelConge" class="field">
              <select id="motifConge" class="sr-only" tabindex="-1" aria-label="Motif de congé ou télétravail">
                <option value="">-- Sélectionnez un motif --</option>
{motifs_opts}
              </select>
              <div id="congeTilesGrid" class="tiles-grid">
{conges_tiles}
              </div>
              <span class="hint hidden" id="hintCongeLibre">Mode prévisionnel actif : absence inscrite directement au planning sans validation préalable.</span>
              <span class="hint hidden" id="hintMultiJopTp">Sur plusieurs jours, vos repos JOP et votre temps partiel récurrent sont préservés automatiquement.</span>
            </div>

            <div id="panelActivite" class="field hidden">
              <select id="activiteLibre" class="sr-only" tabindex="-1" aria-label="Activité ou mission">
                <option value="">-- Sélectionnez une activité --</option>
{activites_opts}
              </select>
              <input type="search" id="activiteFilter" class="filter-input" placeholder="Filtrer une activité..." aria-label="Filtrer une activité">
              <div id="activiteTilesGrid" class="activite-tiles-scroll">
{activites_tiles}
              </div>
              <span class="hint">Validée automatiquement et comptée présente en situation du jour.</span>
            </div>

            <div id="recurrenceBox" class="recurrence-box hidden">
              <label class="check-row">
                <input type="checkbox" id="enableRecurrence">
                <span>Poser en lot (récurrence sur la période)</span>
              </label>
              <div id="recurrenceDaysBox" class="hidden">
                <div class="rec-freq-row">
                  <label for="recurrenceFreq">Fréquence :</label>
                  <select id="recurrenceFreq">
                    <option value="weekly">Chaque semaine (jours au choix)</option>
                    <option value="biweekly">Toutes les 2 semaines (quinzaine)</option>
                    <option value="triweekly">Toutes les 3 semaines</option>
                    <option value="quadweekly">Toutes les 4 semaines</option>
                  </select>
                </div>
                <div id="recurrenceWeekdaysRow" class="weekdays-row">
                  <label class="weekday-pill"><input type="checkbox" class="rec-dow" value="1">Lun</label>
                  <label class="weekday-pill"><input type="checkbox" class="rec-dow" value="2">Mar</label>
                  <label class="weekday-pill"><input type="checkbox" class="rec-dow" value="3">Mer</label>
                  <label class="weekday-pill"><input type="checkbox" class="rec-dow" value="4">Jeu</label>
                  <label class="weekday-pill"><input type="checkbox" class="rec-dow" value="5">Ven</label>
                </div>
                <span id="recurrencePreview" class="hint"></span>
                <div id="recurrenceEventsBox" class="rec-events-box hidden"></div>
              </div>
            </div>

            <div id="inclureWeBox" class="field hidden" style="margin-top: 6px;">
              <label class="check-row">
                <input type="checkbox" id="inclureWe">
                <span>Inclure les week-ends et jours fériés</span>
              </label>
            </div>
            <span id="hintWeAuto" class="hint hidden">Les week-ends et jours fériés sont inclus automatiquement pour ce code.</span>
          </div>

          <div class="block">
            <label class="lbl">Dates et créneau <span class="req">*</span></label>
            <div class="grid-2">
              <div class="field">
                <label class="lbl" for="dateDebut">Date début</label>
                <input type="date" id="dateDebut" min="2027-01-01" max="2027-12-31" required>
              </div>
              <div class="field">
                <label class="lbl" for="dateFin">Date fin</label>
                <input type="date" id="dateFin" min="2027-01-01" max="2027-12-31">
              </div>
            </div>
            <button type="button" id="btnPickRangeEnd" class="pi-btn-range">Choisir la fin sur la grille</button>
            <div class="field" style="margin-top: 6px;">
              <label class="lbl" for="creneau">Créneau</label>
              <select id="creneau" name="Creneau" class="sr-only" tabindex="-1">
{creneaux_opts}
              </select>
              <div id="creneauGroup" class="creneau-group" role="group" aria-label="Créneau horaire">
{creneaux_btns}
              </div>
            </div>
          </div>

          <div class="block">
            <div class="field">
              <label class="lbl" for="commentaire">Précisions</label>
              <textarea id="commentaire" placeholder="Précision facultative..."></textarea>
            </div>
          </div>

          <div id="liveSummaryCard" class="summary-card">
            <h3 class="summary-title">Synthèse avant enregistrement</h3>
            <p id="summaryEmpty" class="summary-empty">Sélectionnez un agent, une période et un motif pour afficher l'aperçu.</p>
            <div id="summaryBody" class="hidden"></div>
            <div id="liveConflictAlert" class="live-conflict-alert hidden" role="status"></div>
          </div>

          <button type="submit" id="btnSubmit" class="btn-primary">Enregistrer</button>
        </form>
      </div>

      <div id="eventDrawerView" class="hidden">
        <section id="existingEventsSection" class="pi-exist-section">
          <h3 id="existingEventsTitle" class="pi-exist-title">Opérations / Réunions prévues</h3>
          <div id="existingEventsList" class="pi-exist-list"></div>
        </section>

        <div id="editEventBanner" class="pi-edit-banner hidden">
          <span>Modification de l'événement en cours</span>
          <button type="button" id="btnCancelEditEvent" class="pi-mini-btn">Annuler</button>
        </div>

        <form id="eventForm" novalidate>
          <div class="block">
            <div class="field">
              <label class="lbl" for="evType">Type d'événement <span class="req">*</span></label>
              <select id="evType" required>
                <option value="">-- Sélectionnez un type --</option>
{ev_types_opts}
              </select>
            </div>
            <div class="field">
              <label class="lbl" for="evIntitule">Intitulé / Description <span class="req">*</span></label>
              <input type="text" id="evIntitule" placeholder="Ex : Opération contrôle eau secteur Nord" required>
            </div>
          </div>

          <div class="block">
            <div class="grid-2">
              <div class="field">
                <label class="lbl" for="evDateDebut">Date de début <span class="req">*</span></label>
                <input type="date" id="evDateDebut" min="2027-01-01" max="2027-12-31" required>
              </div>
              <div class="field">
                <label class="lbl" for="evDateFin">Date de fin</label>
                <input type="date" id="evDateFin" min="2027-01-01" max="2027-12-31">
              </div>
            </div>
            <button type="button" id="btnEvPickRangeEnd" class="pi-btn-range">Choisir la fin sur la grille</button>
            <div class="field" style="margin-top: 6px;">
              <label class="lbl" for="evCreneau">Créneau horaire</label>
              <select id="evCreneau">
{creneaux_opts}
              </select>
            </div>
          </div>

          <div class="block">
            <label class="lbl">Mobilisation des agents</label>
            <div class="field">
              <label class="check-row">
                <input type="checkbox" id="evToutLeService">
                <span>Tout le service concerné</span>
              </label>
            </div>
            <div id="evAgentsGrid" class="agents-grid"></div>
          </div>

          <button type="submit" id="btnSubmitEvent" class="btn-primary">Enregistrer l'événement</button>
        </form>
      </div>
    </div>
  </aside>
</body>
</html>"""

    cfg_json = json.dumps({
        "fallbackAgents": agents,
        "congesValidation": CONGES_NECESSITANT_VALIDATION,
        "weFeriesValidation": WE_FERIES_NECESSITANT_VALIDATION,
        "motifsValidation": MOTIFS_NECESSITANT_VALIDATION,
        "caseVideCode": CASE_VIDE_CODE,
        "defaultTypesEvenements": DEFAULT_TYPES_EVENEMENTS,
        "tileColors": DEMANDE_TILE_COLORS,
        "defaultActiviteColor": DEFAULT_ACTIVITE_COLOR,
    }, ensure_ascii=False)

    js_template = r"""
const CFG = __CFG_JSON__;
__COMMON_JS_HELPERS__

(function() {
  grist.ready({ requiredAccess: "full" });

  let agentCtx = {
    activeAgents: CFG.fallbackAgents,
    connectedAgent: null,
    isManager: false,
    validationCongesActive: true,
    agentRows: [],
  };
  let feriesMap = new Map(DEFAULT_FERIES_2027);
  let demandesRows = [];
  let eventsRows = [];
  let papRows = [];
  let papActionBusy = false;
  let includedEventDays = new Set();
  let typesMap = new Map((CFG.defaultTypesEvenements || []).map(t => [String(t.id), t.Nom]));
  let activeBrigade = "all";
  let columnFilters = {
    date: "",
    eff: "",
    ops: "",
  };
  let hasInitialScrolled = false;
  const SCROLL_STORAGE_KEY = "planning_partage_scroll_anchor_v1";
  let savedScrollAnchor = null;
  let pendingSubmitScrollAnchor = null;
  let isRestoringScroll = false;
  let scrollPersistRafId = null;
  let drawerMode = "agent";
  let selectionState = null;
  let pickingRangeEnd = false;
  let editingDemandId = null;
  let confirmDeleteDemandId = null;
  let refusingDemandId = null;
  let refusingDemandAction = null;
  let arbitratingDemandId = null;
  let editingEventId = null;
  let confirmDeleteEventId = null;
  let currentTab = "conge";
  let lastRawHtml = "";
  let pendingConflictPayload = null;
  let refreshTimerId = null;
  let eventJoinBusy = false;
  let navToastTimerId = null;
  let navToastActionHandler = null;
  let rowFlashTimerId = null;
  let lastFlashedRow = null;

  const userContextBadge = document.getElementById("userContextBadge");
  const filterButtons = Array.from(document.querySelectorAll(".pi-topbar .btn-filter"));
  const selectMonth = document.getElementById("select-month");
  const btnToday = document.getElementById("btn-today");
  const btnResetFilters = document.getElementById("btnResetFilters");
  const btnRefresh = document.getElementById("btn-refresh");
  const btnOpenDrawer = document.getElementById("btnOpenDrawer");
  const planningLoading = document.getElementById("planningLoading");
  const planningMount = document.getElementById("planningMount");
  const planningBaseStyles = document.getElementById("planningBaseStyles");
  const piNavToast = document.getElementById("piNavToast");
  const piNavToastText = document.getElementById("piNavToastText");
  const piNavToastAction = document.getElementById("piNavToastAction");
  const piNavToastClose = document.getElementById("piNavToastClose");

  const piShell = document.querySelector(".pi-shell");
  const saisieDrawer = document.getElementById("saisieDrawer");
  const drawerTitle = document.getElementById("drawerTitle");
  const drawerSubtitle = document.getElementById("drawerSubtitle");
  const btnCloseDrawer = document.getElementById("btnCloseDrawer");
  const confirmBanner = document.getElementById("confirmBanner");
  const confirmTitle = document.getElementById("confirmTitle");
  const btnCloseConfirm = document.getElementById("btnCloseConfirm");
  const recapBox = document.getElementById("recapBox");
  const conflictBox = document.getElementById("conflictBox");

  const agentDrawerView = document.getElementById("agentDrawerView");
  const agentDayEventsSection = document.getElementById("agentDayEventsSection");
  const agentDayEventsTitle = document.getElementById("agentDayEventsTitle");
  const agentDayEventsList = document.getElementById("agentDayEventsList");
  const existingDemandsTitle = document.getElementById("existingDemandsTitle");
  const existingDemandsList = document.getElementById("existingDemandsList");
  const papManagerSection = document.getElementById("papManagerSection");
  const papCountBadge = document.getElementById("papCountBadge");
  const papDayList = document.getElementById("papDayList");
  const papCurrentAgentActions = document.getElementById("papCurrentAgentActions");
  const papConflictWarn = document.getElementById("papConflictWarn");
  const presenceExceptionnelleSection = document.getElementById("presenceExceptionnelleSection");
  const presenceExcepReason = document.getElementById("presenceExcepReason");
  const btnOpenPresenceExcep = document.getElementById("btnOpenPresenceExcep");
  const presenceExcepPanel = document.getElementById("presenceExcepPanel");
  const presenceExcepCreneauGroup = document.getElementById("presenceExcepCreneauGroup");
  const presenceExcepComment = document.getElementById("presenceExcepComment");
  const btnCancelPresenceExcep = document.getElementById("btnCancelPresenceExcep");
  const btnSubmitPresenceExcep = document.getElementById("btnSubmitPresenceExcep");
  const editDemandBanner = document.getElementById("editDemandBanner");
  const btnCancelEditDemand = document.getElementById("btnCancelEditDemand");
  const drawerForm = document.getElementById("drawerForm");
  const agentSelect = document.getElementById("agentSelect");
  const agentLockedBox = document.getElementById("agentLockedBox");
  const agentLockedName = document.getElementById("agentLockedName");
  const tabConge = document.getElementById("tabConge");
  const tabActivite = document.getElementById("tabActivite");
  const panelConge = document.getElementById("panelConge");
  const panelActivite = document.getElementById("panelActivite");
  const motifCongeSelect = document.getElementById("motifConge");
  const congeTilesGrid = document.getElementById("congeTilesGrid");
  const hintCongeLibre = document.getElementById("hintCongeLibre");
  const hintMultiJopTp = document.getElementById("hintMultiJopTp");
  const activiteSelect = document.getElementById("activiteLibre");
  const activiteFilterInput = document.getElementById("activiteFilter");
  const activiteTilesGrid = document.getElementById("activiteTilesGrid");
  const recurrenceBox = document.getElementById("recurrenceBox");
  const enableRecurrence = document.getElementById("enableRecurrence");
  const recurrenceDaysBox = document.getElementById("recurrenceDaysBox");
  const recurrenceFreq = document.getElementById("recurrenceFreq");
  const recurrenceWeekdaysRow = document.getElementById("recurrenceWeekdaysRow");
  const recurrencePreview = document.getElementById("recurrencePreview");
  const recurrenceEventsBox = document.getElementById("recurrenceEventsBox");
  const dowCheckboxes = Array.from(document.querySelectorAll(".rec-dow"));
  const inclureWeBox = document.getElementById("inclureWeBox");
  const inclureWeCheckbox = document.getElementById("inclureWe");
  const hintWeAuto = document.getElementById("hintWeAuto");
  const dateDebutInput = document.getElementById("dateDebut");
  const dateFinInput = document.getElementById("dateFin");
  const btnPickRangeEnd = document.getElementById("btnPickRangeEnd");
  const creneauSelect = document.getElementById("creneau");
  const creneauGroup = document.getElementById("creneauGroup");
  const commentaireInput = document.getElementById("commentaire");
  const summaryEmpty = document.getElementById("summaryEmpty");
  const summaryBody = document.getElementById("summaryBody");
  const liveConflictAlert = document.getElementById("liveConflictAlert");
  const btnSubmit = document.getElementById("btnSubmit");

  const eventDrawerView = document.getElementById("eventDrawerView");
  const existingEventsTitle = document.getElementById("existingEventsTitle");
  const existingEventsList = document.getElementById("existingEventsList");
  const editEventBanner = document.getElementById("editEventBanner");
  const btnCancelEditEvent = document.getElementById("btnCancelEditEvent");
  const eventForm = document.getElementById("eventForm");
  const evTypeSelect = document.getElementById("evType");
  const evIntituleInput = document.getElementById("evIntitule");
  const evDateDebutInput = document.getElementById("evDateDebut");
  const evDateFinInput = document.getElementById("evDateFin");
  const btnEvPickRangeEnd = document.getElementById("btnEvPickRangeEnd");
  const evCreneauSelect = document.getElementById("evCreneau");
  const evToutLeServiceCheckbox = document.getElementById("evToutLeService");
  const evAgentsGrid = document.getElementById("evAgentsGrid");
  const btnSubmitEvent = document.getElementById("btnSubmitEvent");

  function stripAccentsUpper(txt) {
    return String(txt || "")
      .trim()
      .normalize("NFD")
      .replace(/[\u0300-\u036f]/g, "")
      .toUpperCase();
  }

  function getTileColors(codeOrNom) {
    const k = stripAccentsUpper(codeOrNom);
    if (CFG.tileColors && Object.prototype.hasOwnProperty.call(CFG.tileColors, k)) {
      return CFG.tileColors[k];
    }
    if (k.includes("REUNION") || k.includes("SEMINAIRE") || k.includes("FORMATION")) {
      return (CFG.tileColors && CFG.tileColors.REUNION) || CFG.defaultActiviteColor;
    }
    return CFG.defaultActiviteColor;
  }

  function classifyActiviteFamily(nom) {
    const k = stripAccentsUpper(nom);
    if (["ST", "DT", "JFT", "ASEN", "ASIE"].includes(k)) {
      return "Astreintes et week-ends";
    }
    if (
      ["FORM", "FORMATION", "RCM", "SEMINAIRE", "REUNION", "REUNION DE SERVICE"].includes(k)
      || k.includes("REUNION")
      || k.includes("FORMATION")
      || k.includes("SEMINAIRE")
    ) {
      return "Réunions et formations";
    }
    return "Missions et terrain";
  }

  function isReadOnlyViewer() {
    return !agentCtx.isManager && !agentCtx.connectedAgent;
  }

  function extractPlanningHtml(rec) {
    if (!rec || typeof rec !== "object") return "";
    if (typeof rec.Html === "string" && rec.Html.trim()) return rec.Html;
    if (typeof rec.Html_Direction === "string" && rec.Html_Direction.trim()) return rec.Html_Direction;
    return "";
  }

  function updateContextBadge() {
    if (!userContextBadge) return;
    const readOnly = isReadOnlyViewer();
    if (btnOpenDrawer) {
      btnOpenDrawer.classList.toggle("hidden", readOnly);
    }
    if (agentCtx.isManager) {
      userContextBadge.textContent = agentCtx.connectedAgent
        ? ("Gestionnaire : " + agentCtx.connectedAgent)
        : "Mode gestionnaire";
      userContextBadge.classList.add("is-manager");
      userContextBadge.classList.remove("is-readonly");
    } else if (agentCtx.connectedAgent) {
      userContextBadge.textContent = agentCtx.connectedAgent;
      userContextBadge.classList.remove("is-manager");
      userContextBadge.classList.remove("is-readonly");
    } else {
      userContextBadge.textContent = "Lecture seule (Lecteur externe)";
      userContextBadge.classList.remove("is-manager");
      userContextBadge.classList.add("is-readonly");
    }
  }

  function getSelectedAgent() {
    return (!agentSelect.classList.contains("hidden"))
      ? agentSelect.value
      : (agentCtx.connectedAgent || agentSelect.value);
  }

  function applyAgentField(preferredAgent) {
    agentSelect.innerHTML = "";
    const emptyOpt = document.createElement("option");
    emptyOpt.value = "";
    emptyOpt.textContent = "-- Sélectionnez un agent --";
    agentSelect.appendChild(emptyOpt);

    for (const nom of agentCtx.activeAgents) {
      const opt = document.createElement("option");
      opt.value = nom;
      opt.textContent = nom;
      agentSelect.appendChild(opt);
    }

    if (agentCtx.connectedAgent && !agentCtx.isManager) {
      agentSelect.value = agentCtx.connectedAgent;
      agentSelect.classList.add("hidden");
      agentLockedName.textContent = agentCtx.connectedAgent;
      agentLockedBox.classList.remove("hidden");
    } else {
      agentLockedBox.classList.add("hidden");
      agentSelect.classList.remove("hidden");
      if (preferredAgent && agentCtx.activeAgents.includes(preferredAgent)) {
        agentSelect.value = preferredAgent;
      } else if (agentCtx.connectedAgent && agentCtx.activeAgents.includes(agentCtx.connectedAgent)) {
        agentSelect.value = agentCtx.connectedAgent;
      } else {
        agentSelect.value = "";
      }
    }
  }

  function clearConflictBox() {
    pendingConflictPayload = null;
    conflictBox.style.display = "none";
    conflictBox.innerHTML = "";
  }

  function applyBrigadeFilter(brigade) {
    activeBrigade = brigade || "all";
    const cols = planningMount.querySelectorAll(".col-agent");
    for (const el of cols) {
      const b = el.getAttribute("data-brigade");
      el.classList.toggle("col-hidden", activeBrigade !== "all" && b !== activeBrigade);
    }
    for (const btn of filterButtons) {
      btn.classList.toggle("active", btn.getAttribute("data-filter") === activeBrigade);
    }
  }

  function hasAnyColumnFilter() {
    if (String(columnFilters.date || "").trim()) return true;
    if (String(columnFilters.eff || "")) return true;
    return Boolean(String(columnFilters.ops || "").trim());
  }

  function collectColumnFilterMetadata() {
    const effSet = new Set();
    const opsSet = new Set();
    let hasAlert = false;

    planningMount.querySelectorAll(".planning-table tbody tr[data-date]").forEach((tr) => {
      const effTd = tr.querySelector("td.col-eff");
      if (effTd) {
        if (effTd.querySelector(".badge-alert")) {
          hasAlert = true;
        }
        const m = (effTd.textContent || "").match(/\d+/);
        if (m) {
          effSet.add(Number(m[0]));
        }
      }

      const opsTd = tr.querySelector("td.col-ops");
      if (opsTd) {
        opsTd.querySelectorAll(".badge-op").forEach((op) => {
          const txt = (op.textContent || "").trim();
          if (txt) opsSet.add(txt);
        });
      }
    });

    return {
      hasAlert,
      effValues: Array.from(effSet).sort((a, b) => a - b),
      opsValues: Array.from(opsSet).sort((a, b) => a.localeCompare(b, "fr", { sensitivity: "base" })),
    };
  }

  function buildColumnFilterRow() {
    const table = planningMount.querySelector(".planning-table");
    const thead = table ? table.querySelector("thead") : null;
    const firstRow = thead ? thead.querySelector("tr") : null;
    if (!table || !thead || !firstRow) return;

    const dateHdr = firstRow.querySelector("th.col-date");
    const headHeight = Math.round((dateHdr || firstRow).getBoundingClientRect().height || 0);
    table.style.setProperty("--pi-head-row-h", (headHeight > 0 ? headHeight : 32) + "px");

    thead.querySelectorAll("tr.pi-filter-row").forEach((el) => el.remove());
    const oldList = planningMount.querySelector("#piOpsFilterList");
    if (oldList) oldList.remove();

    const meta = collectColumnFilterMetadata();
    const opsDatalist = document.createElement("datalist");
    opsDatalist.id = "piOpsFilterList";
    ["Avec opération", "Sans opération", ...meta.opsValues].forEach((val) => {
      const opt = document.createElement("option");
      opt.value = val;
      opsDatalist.appendChild(opt);
    });
    table.parentElement.appendChild(opsDatalist);

    const filterRow = document.createElement("tr");
    filterRow.className = "pi-filter-row";

    Array.from(firstRow.children).forEach((hdrTh) => {
      if (hdrTh.classList.contains("col-agent")) {
        hdrTh.rowSpan = 2;
        return;
      }
      const th = document.createElement("th");
      if (hdrTh.classList.contains("col-date")) {
        th.className = "col-date";
        const inp = document.createElement("input");
        inp.type = "search";
        inp.className = "pi-col-filter-input";
        inp.dataset.colFilter = "date";
        inp.placeholder = "Filtrer...";
        inp.setAttribute("aria-label", "Filtrer par date");
        inp.value = columnFilters.date || "";
        inp.addEventListener("input", () => {
          columnFilters.date = inp.value;
          applyColumnFilters();
        });
        inp.addEventListener("keydown", (ev) => {
          if (ev.key === "Escape" && inp.value) {
            ev.stopPropagation();
            inp.value = "";
            columnFilters.date = "";
            applyColumnFilters();
          }
        });
        th.appendChild(inp);
        filterRow.appendChild(th);
      } else if (hdrTh.classList.contains("col-eff")) {
        th.className = "col-eff";
        const sel = document.createElement("select");
        sel.className = "pi-col-filter-select";
        sel.dataset.colFilter = "eff";
        sel.setAttribute("aria-label", "Filtrer par effectif");
        const effOpts = [{ value: "", label: "Tous" }];
        if (meta.hasAlert || columnFilters.eff === "__alert__") {
          effOpts.push({ value: "__alert__", label: "⚠ Alerte" });
        }
        effOpts.push({ value: "__ok__", label: "Sans alerte" });
        for (const n of meta.effValues) {
          effOpts.push({ value: String(n), label: String(n) });
        }
        if (columnFilters.eff && !effOpts.some((o) => o.value === columnFilters.eff)) {
          effOpts.push({ value: columnFilters.eff, label: columnFilters.eff });
        }
        for (const o of effOpts) {
          const opt = document.createElement("option");
          opt.value = o.value;
          opt.textContent = o.label;
          sel.appendChild(opt);
        }
        sel.value = columnFilters.eff || "";
        sel.addEventListener("change", () => {
          columnFilters.eff = sel.value;
          applyColumnFilters();
        });
        th.appendChild(sel);
        filterRow.appendChild(th);
      } else if (hdrTh.classList.contains("col-ops")) {
        th.className = "col-ops";
        const inp = document.createElement("input");
        inp.type = "search";
        inp.className = "pi-col-filter-input";
        inp.dataset.colFilter = "ops";
        inp.setAttribute("list", "piOpsFilterList");
        inp.placeholder = "Filtrer...";
        inp.setAttribute("aria-label", "Filtrer par opération ou réunion");
        inp.value = columnFilters.ops || "";
        inp.addEventListener("input", () => {
          columnFilters.ops = inp.value;
          applyColumnFilters();
        });
        inp.addEventListener("keydown", (ev) => {
          if (ev.key === "Escape" && inp.value) {
            ev.stopPropagation();
            inp.value = "";
            columnFilters.ops = "";
            applyColumnFilters();
          }
        });
        th.appendChild(inp);
        filterRow.appendChild(th);
      }
    });

    thead.appendChild(filterRow);
  }

  function resetColumnFilters() {
    columnFilters = {
      date: "",
      eff: "",
      ops: "",
    };
    const filterRow = planningMount.querySelector(".planning-table thead tr.pi-filter-row");
    if (filterRow) {
      filterRow.querySelectorAll("[data-col-filter]").forEach((ctrl) => {
        ctrl.value = "";
      });
    }
    applyColumnFilters();
  }

  function applyColumnFilters() {
    const table = planningMount.querySelector(".planning-table");
    const tbody = table ? table.querySelector("tbody") : null;
    if (!table || !tbody) return;

    const firstRow = table.querySelector("thead tr:first-child");
    const dateQuery = stripAccentsUpper(columnFilters.date);
    const effVal = String(columnFilters.eff || "");
    const opsRaw = String(columnFilters.ops || "").trim();
    const opsQuery = stripAccentsUpper(opsRaw);

    const rows = Array.from(tbody.querySelectorAll("tr[data-date]"));
    const totalRows = rows.length;
    let visibleCount = 0;

    for (const tr of rows) {
      let match = true;

      if (dateQuery) {
        const dateTd = tr.querySelector("td.col-date");
        const hay = stripAccentsUpper(
          (dateTd ? dateTd.textContent : "")
          + " "
          + (dateTd ? (dateTd.getAttribute("title") || "") : "")
          + " "
          + (tr.dataset.date || "")
        );
        if (!hay.includes(dateQuery)) {
          match = false;
        }
      }

      if (match && effVal) {
        const effTd = tr.querySelector("td.col-eff");
        if (!effTd) {
          match = false;
        } else if (effVal === "__alert__") {
          match = Boolean(effTd.querySelector(".badge-alert"));
        } else if (effVal === "__ok__") {
          match = !effTd.querySelector(".badge-alert");
        } else {
          const m = (effTd.textContent || "").match(/\d+/);
          match = Boolean(m && m[0] === effVal);
        }
      }

      if (match && opsQuery) {
        const opsTd = tr.querySelector("td.col-ops");
        const opBadges = opsTd ? Array.from(opsTd.querySelectorAll(".badge-op")) : [];
        if (opsQuery === "AVEC OPERATION" || opsQuery === "AVEC OPERATIONS") {
          match = opBadges.length > 0;
        } else if (opsQuery === "SANS OPERATION" || opsQuery === "SANS OPERATIONS" || opsRaw === "-") {
          match = opBadges.length === 0;
        } else {
          const opsHay = stripAccentsUpper(
            opBadges.map((b) => (b.textContent || "") + " " + (b.getAttribute("title") || "")).join(" ")
          );
          match = opsHay.includes(opsQuery);
        }
      }

      tr.classList.toggle("pi-row-filtered", !match);
      if (match) visibleCount += 1;
    }

    tbody.querySelectorAll("tr.pi-empty-filter-row").forEach((el) => el.remove());
    if (totalRows > 0 && visibleCount === 0) {
      const emptyTr = document.createElement("tr");
      emptyTr.className = "pi-empty-filter-row";
      const emptyTd = document.createElement("td");
      emptyTd.colSpan = firstRow ? Math.max(1, firstRow.children.length) : 1;
      const box = document.createElement("div");
      box.className = "pi-empty-filter-box";
      const msg = document.createElement("span");
      msg.textContent = "Aucune date ne correspond aux filtres sélectionnés.";
      const rstBtn = document.createElement("button");
      rstBtn.type = "button";
      rstBtn.className = "pi-mini-btn";
      rstBtn.textContent = "Réinitialiser les filtres";
      rstBtn.addEventListener("click", resetColumnFilters);
      box.appendChild(msg);
      box.appendChild(rstBtn);
      emptyTd.appendChild(box);
      emptyTr.appendChild(emptyTd);
      tbody.appendChild(emptyTr);
    }

    const filterRow = table.querySelector("thead tr.pi-filter-row");
    if (filterRow) {
      filterRow.querySelectorAll("[data-col-filter]").forEach((ctrl) => {
        const isActive = Boolean(String(ctrl.value || "").trim());
        ctrl.classList.toggle("is-active", isActive);
      });
    }

    if (btnResetFilters) {
      const anyActive = hasAnyColumnFilter();
      btnResetFilters.classList.toggle("hidden", !anyActive);
      if (anyActive) {
        btnResetFilters.textContent = visibleCount + " / " + totalRows + " j · Réinitialiser";
      } else {
        btnResetFilters.textContent = "Réinitialiser les filtres";
      }
    }
  }

  function getStickyHeaderBottom(scrollEl) {
    const scrollTopEdge = scrollEl ? scrollEl.getBoundingClientRect().top : 0;
    const thead = planningMount.querySelector(".planning-table thead");
    if (thead) {
      let maxBottom = scrollTopEdge;
      thead.querySelectorAll("th").forEach((th) => {
        if (!th.classList.contains("col-hidden")) {
          const b = th.getBoundingClientRect().bottom;
          if (b > maxBottom) maxBottom = b;
        }
      });
      if (maxBottom > scrollTopEdge) return maxBottom;
      const r = thead.getBoundingClientRect();
      if (r.height > 0) return scrollTopEdge + r.height;
    }
    return scrollTopEdge;
  }

  function isValidScrollAnchor(anchor) {
    return Boolean(
      anchor
      && typeof anchor === "object"
      && typeof anchor.prevTop === "number"
      && Number.isFinite(anchor.prevTop)
      && anchor.prevTop >= 0
      && typeof anchor.prevLeft === "number"
      && Number.isFinite(anchor.prevLeft)
      && anchor.prevLeft >= 0
    );
  }

  function writeScrollAnchorToStorage(anchor) {
    if (!isValidScrollAnchor(anchor)) return;
    try {
      if (typeof window !== "undefined" && window.sessionStorage) {
        window.sessionStorage.setItem(SCROLL_STORAGE_KEY, JSON.stringify(anchor));
      }
    } catch (_) {}
  }

  function readScrollAnchorFromStorage() {
    try {
      if (typeof window !== "undefined" && window.sessionStorage) {
        const raw = window.sessionStorage.getItem(SCROLL_STORAGE_KEY);
        if (!raw) return null;
        const parsed = JSON.parse(raw);
        return isValidScrollAnchor(parsed) ? parsed : null;
      }
    } catch (_) {}
    return null;
  }

  function captureScrollAnchor() {
    const scrollEl = planningMount.querySelector(".planning-scroll");
    if (!scrollEl) return null;
    const headerBottom = getStickyHeaderBottom(scrollEl);
    let anchorDate = "";
    let anchorOffset = 0;
    const rows = planningMount.querySelectorAll(".planning-table tbody tr[data-date]:not(.pi-row-filtered)");
    for (const tr of rows) {
      const r = tr.getBoundingClientRect();
      if (r.height > 0 && r.bottom > headerBottom + 1) {
        anchorDate = tr.dataset.date || "";
        anchorOffset = r.top - headerBottom;
        break;
      }
    }
    return {
      prevTop: scrollEl.scrollTop,
      prevLeft: scrollEl.scrollLeft,
      anchorDate,
      anchorOffset,
    };
  }

  function persistCurrentScrollAnchor(opts) {
    const anchor = captureScrollAnchor();
    if (!isValidScrollAnchor(anchor)) return null;
    savedScrollAnchor = anchor;
    writeScrollAnchorToStorage(anchor);
    if (opts && opts.lockForSubmit) {
      pendingSubmitScrollAnchor = anchor;
    }
    return anchor;
  }

  function attachScrollPersistence(scrollEl) {
    if (!scrollEl || scrollEl.dataset.piScrollBound === "1") return;
    scrollEl.dataset.piScrollBound = "1";
    scrollEl.addEventListener("scroll", () => {
      if (isRestoringScroll) return;
      if (scrollPersistRafId && typeof cancelAnimationFrame === "function") {
        cancelAnimationFrame(scrollPersistRafId);
        scrollPersistRafId = null;
      }
      const persist = () => {
        scrollPersistRafId = null;
        if (isRestoringScroll || !planningMount.contains(scrollEl)) return;
        pendingSubmitScrollAnchor = null;
        persistCurrentScrollAnchor();
      };
      if (typeof requestAnimationFrame === "function") {
        scrollPersistRafId = requestAnimationFrame(persist);
      } else {
        persist();
      }
    }, { passive: true });
  }

  function restoreScrollAnchor(anchor) {
    const scrollEl = planningMount.querySelector(".planning-scroll");
    if (!scrollEl || !isValidScrollAnchor(anchor)) return;
    const maxLeft = Math.max(0, scrollEl.scrollWidth - scrollEl.clientWidth);
    const maxTop = Math.max(0, scrollEl.scrollHeight - scrollEl.clientHeight);
    scrollEl.scrollLeft = Math.max(0, Math.min(maxLeft, anchor.prevLeft));
    scrollEl.scrollTop = Math.max(0, Math.min(maxTop, anchor.prevTop));
    if (!anchor.anchorDate) return;
    const row = Array.from(planningMount.querySelectorAll(".planning-table tbody tr[data-date]:not(.pi-row-filtered)"))
      .find((tr) => tr.dataset.date === anchor.anchorDate);
    if (!row) return;
    const headerBottom = getStickyHeaderBottom(scrollEl);
    const rowRect = row.getBoundingClientRect();
    if (rowRect.height > 0) {
      const delta = (rowRect.top - headerBottom) - anchor.anchorOffset;
      if (Math.abs(delta) > 0.5) {
        scrollEl.scrollTop = Math.max(0, Math.min(maxTop, scrollEl.scrollTop + delta));
      }
    }
  }

  function getLocalTodayInfo() {
    const now = new Date();
    const y = now.getFullYear();
    const m = String(now.getMonth() + 1).padStart(2, "0");
    const d = String(now.getDate()).padStart(2, "0");
    return {
      iso: `${y}-${m}-${d}`,
      fr: `${d}/${m}/${y}`,
      year: y,
    };
  }

  function hideNavToast() {
    if (navToastTimerId) {
      clearTimeout(navToastTimerId);
      navToastTimerId = null;
    }
    navToastActionHandler = null;
    if (piNavToast) piNavToast.classList.add("hidden");
    if (piNavToastAction) {
      piNavToastAction.classList.add("hidden");
      piNavToastAction.textContent = "";
    }
  }

  function showNavToast(message, options) {
    if (!piNavToast || !piNavToastText) return;
    if (navToastTimerId) {
      clearTimeout(navToastTimerId);
      navToastTimerId = null;
    }
    const opts = options || {};
    piNavToastText.textContent = message;
    if (piNavToastAction) {
      if (opts.actionLabel && typeof opts.onAction === "function") {
        piNavToastAction.textContent = opts.actionLabel;
        navToastActionHandler = opts.onAction;
        piNavToastAction.classList.remove("hidden");
      } else {
        piNavToastAction.textContent = "";
        navToastActionHandler = null;
        piNavToastAction.classList.add("hidden");
      }
    }
    piNavToast.classList.remove("hidden");
    const duration = typeof opts.duration === "number" ? opts.duration : 6000;
    if (duration > 0) {
      navToastTimerId = setTimeout(() => {
        navToastTimerId = null;
        hideNavToast();
      }, duration);
    }
  }

  function flashPlanningRow(row) {
    if (!row) return;
    if (rowFlashTimerId) {
      clearTimeout(rowFlashTimerId);
      rowFlashTimerId = null;
    }
    if (lastFlashedRow && lastFlashedRow !== row) {
      lastFlashedRow.classList.remove("pi-row-flash");
    }
    row.classList.remove("pi-row-flash");
    void row.offsetWidth;
    row.classList.add("pi-row-flash");
    lastFlashedRow = row;
    rowFlashTimerId = setTimeout(() => {
      rowFlashTimerId = null;
      row.classList.remove("pi-row-flash");
      if (lastFlashedRow === row) lastFlashedRow = null;
    }, 1500);
  }

  function scrollRowBelowStickyHeader(row, opts) {
    const scrollEl = planningMount.querySelector(".planning-scroll");
    if (!scrollEl || !row) return false;
    const savedLeft = scrollEl.scrollLeft;
    const headerBottom = getStickyHeaderBottom(scrollEl);
    const rowRect = row.getBoundingClientRect();
    const margin = opts && typeof opts.margin === "number" ? opts.margin : 4;
    const delta = rowRect.top - (headerBottom + margin);
    const maxScroll = Math.max(0, scrollEl.scrollHeight - scrollEl.clientHeight);
    scrollEl.scrollTop = Math.max(0, Math.min(maxScroll, scrollEl.scrollTop + delta));
    scrollEl.scrollLeft = savedLeft;
    if (opts && opts.flash) {
      flashPlanningRow(row);
    }
    return true;
  }

  function getPlanningDateBounds(allRows) {
    if (!allRows || allRows.length === 0) return null;
    let minIso = "";
    let maxIso = "";
    for (const tr of allRows) {
      const iso = tr.dataset.date || "";
      if (!iso) continue;
      if (!minIso || iso < minIso) minIso = iso;
      if (!maxIso || iso > maxIso) maxIso = iso;
    }
    if (!minIso || !maxIso) return null;
    const minYear = minIso.slice(0, 4);
    const maxYear = maxIso.slice(0, 4);
    const label = minYear === maxYear ? ("planning " + minYear) : ("planning " + minYear + "-" + maxYear);
    return { minIso, maxIso, minYear, maxYear, label };
  }

  function navigateToToday(options) {
    const opts = options || {};
    const silent = Boolean(opts.silent);
    const allRows = Array.from(planningMount.querySelectorAll(".planning-table tbody tr[data-date]"));
    if (allRows.length === 0) return false;

    const bounds = getPlanningDateBounds(allRows);
    if (!bounds) return false;

    const today = getLocalTodayInfo();
    const visibleRows = allRows.filter((tr) => !tr.classList.contains("pi-row-filtered"));
    const todayRow = allRows.find((tr) => tr.dataset.date === today.iso) || null;

    if (todayRow && !todayRow.classList.contains("pi-row-filtered")) {
      if (!silent) hideNavToast();
      scrollRowBelowStickyHeader(todayRow, { flash: !silent });
      return true;
    }

    if (silent) return false;

    if (today.iso < bounds.minIso || today.iso > bounds.maxIso) {
      const isBefore = today.iso < bounds.minIso;
      if (visibleRows.length > 0) {
        const edgeRow = isBefore ? visibleRows[0] : visibleRows[visibleRows.length - 1];
        scrollRowBelowStickyHeader(edgeRow, { flash: true });
        showNavToast(
          "La date du jour (" + today.fr + ") est hors du " + bounds.label
            + (isBefore ? " — retour au début du planning." : " — retour à la fin du planning.")
        );
      } else {
        showNavToast(
          "La date du jour (" + today.fr + ") est hors du " + bounds.label
            + " et aucune ligne n'est visible avec les filtres actifs.",
          {
            actionLabel: "Réinitialiser les filtres",
            onAction: () => {
              resetColumnFilters();
              navigateToToday({ silent: false });
            },
          }
        );
      }
      return true;
    }

    if (visibleRows.length > 0) {
      const nearestRow = visibleRows.find((tr) => (tr.dataset.date || "") >= today.iso)
        || visibleRows[visibleRows.length - 1];
      scrollRowBelowStickyHeader(nearestRow, { flash: true });
      showNavToast(
        "La date du jour (" + today.fr + ") est masquée par un filtre actif — affichage de la date visible la plus proche.",
        {
          actionLabel: "Réinitialiser les filtres",
          onAction: () => {
            resetColumnFilters();
            navigateToToday({ silent: false });
          },
        }
      );
    } else {
      showNavToast(
        "La date du jour (" + today.fr + ") est masquée : aucune ligne ne correspond aux filtres actifs.",
        {
          actionLabel: "Réinitialiser les filtres",
          onAction: () => {
            resetColumnFilters();
            navigateToToday({ silent: false });
          },
        }
      );
    }
    return true;
  }

  function decorateEditableCells() {
    const readOnly = isReadOnlyViewer();
    const headers = planningMount.querySelectorAll("th.col-agent[data-agent]");
    for (const th of headers) {
      th.classList.toggle("col-self-header", !readOnly && Boolean(agentCtx.connectedAgent && th.dataset.agent === agentCtx.connectedAgent));
    }
    const cells = planningMount.querySelectorAll("td.col-agent[data-agent]");
    for (const td of cells) {
      const editable = !readOnly && Boolean(
        agentCtx.isManager
        || (agentCtx.connectedAgent && td.dataset.agent === agentCtx.connectedAgent)
      );
      td.classList.toggle("cell-editable", editable);
    }
    const opsCells = planningMount.querySelectorAll("td.col-ops[data-ops]");
    for (const td of opsCells) {
      td.classList.toggle("cell-ops-editable", !readOnly && Boolean(agentCtx.isManager));
    }
    refreshGridSelectionHighlight();
  }

  function renderPendingBadges() {
    planningMount.querySelectorAll(".pi-pending-wrap").forEach((el) => el.remove());
    if (isReadOnlyViewer()) return;
    const cellMap = new Map();
    planningMount.querySelectorAll("td.col-agent[data-date][data-agent]").forEach((td) => {
      cellMap.set(td.dataset.date + "|" + td.dataset.agent, td);
    });
    if (cellMap.size === 0) return;

    for (const r of demandesRows) {
      if (!r || !r.Agent) continue;
      if (r.Statut_Validation === "Refusée") continue;
      const motifRaw = String(r.Motif || r.Motif_Conge || r.Activite_Libre || "").trim();
      if (!motifRaw || motifRaw === CFG.caseVideCode || motifRaw === "Case vide (présence normale)") continue;
      if (!agentCtx.isManager && agentCtx.connectedAgent && r.Agent !== agentCtx.connectedAgent) continue;

      const isPending = r.Statut_Validation === "En attente";
      const isAnnul = r.Annulation_Demandee === true;
      if (!isPending && !isAnnul) continue;

      const dDeb = toDayNum(r.Date_Debut);
      if (dDeb === null) continue;
      const dFin = toDayNum(r.Date_Fin) ?? dDeb;
      const norm = normalizeMotifCode(motifRaw);
      const includeOff = Boolean(r.Inclure_WE_Feries) || MOTIFS_WE_AUTO.has(norm);
      const creneau = r.Creneau || "Journée entière";
      const suffix = creneau === "Matin uniquement"
        ? " (M)"
        : (creneau === "Après-midi uniquement" ? " (AM)" : "");

      for (let d = dDeb; d <= dFin; d++) {
        if (!includeOff && isWeOrHoliday(d, feriesMap)) continue;
        const iso = dayNumToIso(d);
        const td = cellMap.get(iso + "|" + r.Agent);
        if (!td) continue;

        let wrap = td.querySelector(".pi-pending-wrap");
        if (!wrap) {
          wrap = document.createElement("div");
          wrap.className = "pi-pending-wrap";
          td.appendChild(wrap);
        }
        const badge = document.createElement("span");
        if (isAnnul) {
          badge.className = "pi-annul-badge";
          badge.textContent = "Annul. ?" + suffix;
          badge.title = "Demande d'annulation en attente : " + motifRaw + " (" + creneau + ")";
        } else {
          badge.className = "pi-pending-badge";
          badge.textContent = motifRaw + " ?" + suffix;
          badge.title = "Demande en attente de validation : " + motifRaw + " (" + creneau + ")";
        }
        wrap.appendChild(badge);
      }
    }
  }

  function mountPlanningHtml(rawHtml) {
    if (!rawHtml || typeof rawHtml !== "string") return;
    lastRawHtml = rawHtml;

    if (scrollPersistRafId && typeof cancelAnimationFrame === "function") {
      cancelAnimationFrame(scrollPersistRafId);
      scrollPersistRafId = null;
    }

    let scrollAnchor = null;
    if (isValidScrollAnchor(pendingSubmitScrollAnchor)) {
      scrollAnchor = pendingSubmitScrollAnchor;
    } else if (hasInitialScrolled) {
      scrollAnchor = captureScrollAnchor() || savedScrollAnchor || readScrollAnchorFromStorage();
    } else {
      scrollAnchor = readScrollAnchorFromStorage();
    }
    isRestoringScroll = true;

    const activeEl = document.activeElement;
    let focusedFilter = null;
    if (activeEl && planningMount.contains(activeEl) && activeEl.dataset && activeEl.dataset.colFilter) {
      focusedFilter = {
        colFilter: activeEl.dataset.colFilter,
        selStart: typeof activeEl.selectionStart === "number" ? activeEl.selectionStart : null,
        selEnd: typeof activeEl.selectionEnd === "number" ? activeEl.selectionEnd : null,
      };
    }

    const doc = new DOMParser().parseFromString(rawHtml, "text/html");
    const styleTexts = [];
    doc.querySelectorAll("style").forEach((st) => {
      styleTexts.push(st.textContent || "");
      st.remove();
    });
    doc.querySelectorAll("script").forEach((sc) => sc.remove());
    if (styleTexts.length > 0) {
      planningBaseStyles.textContent = styleTexts.join("\n");
    }

    const wrap = doc.querySelector(".planning-wrap");
    planningMount.innerHTML = "";
    if (wrap) {
      planningMount.appendChild(document.importNode(wrap, true));
    } else {
      planningMount.innerHTML = doc.body ? doc.body.innerHTML : "";
    }
    if (planningLoading) {
      planningLoading.classList.add("hidden");
    }

    applyBrigadeFilter(activeBrigade);
    decorateEditableCells();
    renderPendingBadges();
    buildColumnFilterRow();
    applyColumnFilters();

    const newScroll = planningMount.querySelector(".planning-scroll");
    attachScrollPersistence(newScroll);
    if (isValidScrollAnchor(scrollAnchor)) {
      hasInitialScrolled = true;
      if (newScroll) {
        restoreScrollAnchor(scrollAnchor);
        let userInteracted = false;
        const onUserInteract = () => { userInteracted = true; };
        const interactEvents = ["wheel", "touchstart", "pointerdown", "keydown"];
        interactEvents.forEach((evt) => {
          newScroll.addEventListener(evt, onUserInteract, { passive: true, once: true });
        });
        const finalizeRestore = () => {
          interactEvents.forEach((evt) => {
            newScroll.removeEventListener(evt, onUserInteract);
          });
          if (!userInteracted && planningMount.contains(newScroll)) {
            restoreScrollAnchor(scrollAnchor);
          }
          const updatedAnchor = captureScrollAnchor() || scrollAnchor;
          savedScrollAnchor = updatedAnchor;
          writeScrollAnchorToStorage(updatedAnchor);
          pendingSubmitScrollAnchor = null;
          isRestoringScroll = false;
        };
        if (typeof requestAnimationFrame === "function") {
          requestAnimationFrame(finalizeRestore);
        } else {
          finalizeRestore();
        }
      } else {
        pendingSubmitScrollAnchor = null;
        isRestoringScroll = false;
      }
    } else {
      navigateToToday({ silent: true });
      hasInitialScrolled = true;
      savedScrollAnchor = captureScrollAnchor();
      writeScrollAnchorToStorage(savedScrollAnchor);
      pendingSubmitScrollAnchor = null;
      isRestoringScroll = false;
    }

    if (focusedFilter) {
      const selector = '[data-col-filter="' + focusedFilter.colFilter + '"]';
      const targetCtrl = planningMount.querySelector(selector);
      if (targetCtrl && typeof targetCtrl.focus === "function") {
        try {
          targetCtrl.focus({ preventScroll: true });
          if (focusedFilter.selStart !== null && typeof targetCtrl.setSelectionRange === "function") {
            targetCtrl.setSelectionRange(focusedFilter.selStart, focusedFilter.selEnd ?? focusedFilter.selStart);
          }
        } catch (_) {}
      }
    }
  }

  function setPickingRangeEnd(active) {
    pickingRangeEnd = Boolean(active);
    planningMount.classList.toggle("is-picking-range", pickingRangeEnd);
    const activeBtn = drawerMode === "event" ? btnEvPickRangeEnd : btnPickRangeEnd;
    const otherBtn = drawerMode === "event" ? btnPickRangeEnd : btnEvPickRangeEnd;
    if (otherBtn) {
      otherBtn.classList.remove("active");
      otherBtn.textContent = "Choisir la fin sur la grille";
    }
    if (activeBtn) {
      activeBtn.classList.toggle("active", pickingRangeEnd);
      activeBtn.textContent = pickingRangeEnd
        ? "Cliquez la date de fin sur la grille (Annuler)"
        : "Choisir la fin sur la grille";
    }
  }

  function refreshGridSelectionHighlight() {
    planningMount.querySelectorAll("td.cell-selected, td.cell-in-range").forEach((el) => {
      el.classList.remove("cell-selected", "cell-in-range");
    });
    if (!selectionState || !selectionState.startIso) return;
    const startIso = selectionState.startIso;
    const endIso = (selectionState.endIso && selectionState.endIso >= startIso) ? selectionState.endIso : startIso;
    const isRange = endIso > startIso;
    if (selectionState.mode === "event") {
      planningMount.querySelectorAll("td.col-ops[data-date]").forEach((td) => {
        const d = td.dataset.date;
        if (!d) return;
        if (d === startIso || d === endIso) td.classList.add("cell-selected");
        if (isRange && d >= startIso && d <= endIso) td.classList.add("cell-in-range");
      });
    } else if (selectionState.agent) {
      planningMount.querySelectorAll("td.col-agent[data-date][data-agent]").forEach((td) => {
        if (td.dataset.agent !== selectionState.agent) return;
        const d = td.dataset.date;
        if (!d) return;
        if (d === startIso || d === endIso) td.classList.add("cell-selected");
        if (isRange && d >= startIso && d <= endIso) td.classList.add("cell-in-range");
      });
    }
  }

  function setDrawerMode(mode) {
    drawerMode = mode === "event" ? "event" : "agent";
    agentDrawerView.classList.toggle("hidden", drawerMode !== "agent");
    eventDrawerView.classList.toggle("hidden", drawerMode !== "event");
  }

  function formatIsoRangeSubtitle(startIso, endIso, extraPrefix) {
    const p1 = parseDate2027(startIso);
    const p2 = endIso ? parseDate2027(endIso) : null;
    let dateTxt = "";
    if (p1 && !p1.error && p2 && !p2.error && p2.label !== p1.label) {
      dateTxt = "Du " + p1.label + " au " + p2.label;
    } else if (p1 && !p1.error) {
      dateTxt = p1.label;
    }
    if (extraPrefix && dateTxt) return extraPrefix + " — " + dateTxt;
    return extraPrefix || dateTxt || "";
  }

  function formatDayShortFr(dayNum) {
    if (dayNum === null || dayNum === undefined) return "-";
    return dayNumToFr(dayNum).slice(0, 5);
  }

  function formatRecordPeriode(r) {
    const d1 = toDayNum(r.Date_Debut);
    if (d1 === null) return "-";
    const d2 = toDayNum(r.Date_Fin);
    if (d2 !== null && d2 > d1) {
      return dayNumToFr(d1) + " → " + dayNumToFr(d2);
    }
    return dayNumToFr(d1);
  }

  function getSelectedPeriodBounds(debEl, finEl) {
    const p1 = parseDate2027(debEl.value);
    if (!p1 || p1.error) return null;
    const d1 = toDayNum(p1.ts);
    const p2 = finEl.value ? parseDate2027(finEl.value) : null;
    const d2 = (p2 && !p2.error && toDayNum(p2.ts) >= d1) ? toDayNum(p2.ts) : d1;
    return { debDay: d1, finDay: d2, startIso: debEl.value, endIso: d2 > d1 ? finEl.value : null };
  }

  function isCongesRowRecord(r) {
    const norm = normalizeMotifCode(r.Motif || r.Motif_Conge || r.Activite_Libre);
    const validationList = CFG.motifsValidation || CFG.congesValidation;
    return Boolean(
      r.Type_Demande === "Congé"
      || r.Type_Demande === "WE / Férié"
      || (norm && validationList.includes(norm))
    );
  }

  function getDemandsForPeriod(agent, debDay, finDay, includeCaseVide = false) {
    if (!agent || debDay === null) return [];
    const end = finDay !== null ? finDay : debDay;
    return demandesRows.filter((r) => {
      if (!r || r.Agent !== agent || r.Statut_Validation === "Refusée") return false;
      const motifRaw = String(r.Motif || r.Motif_Conge || r.Activite_Libre || "").trim();
      if (!motifRaw) return false;
      if (!includeCaseVide && (motifRaw === CFG.caseVideCode || motifRaw === "Case vide (présence normale)")) return false;
      const r1 = toDayNum(r.Date_Debut);
      if (r1 === null) return false;
      const r2 = toDayNum(r.Date_Fin) ?? r1;
      if (r2 < debDay || r1 > end) return false;
      const norm = normalizeMotifCode(motifRaw);
      const includeOff = Boolean(r.Inclure_WE_Feries) || MOTIFS_WE_AUTO.has(norm);
      if (includeOff) return true;
      const ovStart = Math.max(debDay, r1);
      const ovEnd = Math.min(end, r2);
      for (let d = ovStart; d <= ovEnd; d++) {
        if (!isWeOrHoliday(d, feriesMap)) return true;
      }
      return false;
    });
  }

  function preselectFreeCreneau(agent, isoDate) {
    const p = parseDate2027(isoDate);
    if (!p || p.error) {
      creneauSelect.value = "Journée entière";
      syncCreneauButtonsUI();
      return;
    }
    const dNum = toDayNum(p.ts);
    const matches = getDemandsForPeriod(agent, dNum, dNum);
    const hasFull = matches.some(r => !r.Creneau || r.Creneau === "Journée entière");
    const hasM = matches.some(r => r.Creneau === "Matin uniquement");
    const hasAm = matches.some(r => r.Creneau === "Après-midi uniquement");
    if (!hasFull && hasM && !hasAm) {
      creneauSelect.value = "Après-midi uniquement";
    } else if (!hasFull && !hasM && hasAm) {
      creneauSelect.value = "Matin uniquement";
    } else {
      creneauSelect.value = "Journée entière";
    }
    syncCreneauButtonsUI();
  }

  let presenceExcepCreneau = "Journée entière";

  function isCaseVideDemand(r) {
    if (!r) return false;
    const raw = String(r.Activite_Libre || r.Motif || "").trim();
    return raw === CFG.caseVideCode || raw === "Case vide (présence normale)";
  }

  function syncPresenceExcepCreneauUI() {
    if (!presenceExcepCreneauGroup) return;
    presenceExcepCreneauGroup.querySelectorAll(".creneau-btn[data-pe-creneau]").forEach((btn) => {
      const match = btn.dataset.peCreneau === presenceExcepCreneau;
      btn.classList.toggle("active", match);
      btn.setAttribute("aria-pressed", String(match));
    });
  }

  function closePresenceExcepPanel() {
    if (presenceExcepPanel) presenceExcepPanel.classList.add("hidden");
    if (presenceExcepComment) presenceExcepComment.value = "";
  }

  function getPresenceExceptionnelleContext(agent, bounds) {
    if (!agent || !bounds) {
      return { eligible: false, reasons: [], defaultCreneau: "Journée entière", hasJop: false, hasTp: false, hasCycle: false };
    }
    const reasons = [];
    const agRow = (agentCtx.agentRows || []).find((r) => r.Nom === agent) || null;
    let hasJop = false;
    let hasTp = false;
    let jopTpM = false;
    let jopTpAm = false;
    for (let d = bounds.debDay; d <= bounds.finDay; d++) {
      if (isJopOnSlot(agRow, d, "Journée entière")) {
        hasJop = true;
        if (isJopOnSlot(agRow, d, "Matin uniquement")) jopTpM = true;
        if (isJopOnSlot(agRow, d, "Après-midi uniquement")) jopTpAm = true;
      }
      if (isTpOnSlot(agRow, d, "Journée entière")) {
        hasTp = true;
        if (isTpOnSlot(agRow, d, "Matin uniquement")) jopTpM = true;
        if (isTpOnSlot(agRow, d, "Après-midi uniquement")) jopTpAm = true;
      }
    }
    if (hasJop && hasTp) reasons.push("JOP et temps partiel");
    else if (hasJop) reasons.push("Repos JOP");
    else if (hasTp) reasons.push("Temps partiel");

    const dayEvents = getEventsForPeriod(bounds.debDay, bounds.finDay);
    const hasApplicableEvent = dayEvents.some((ev) => {
      const ags = extractGristAgentsList(ev.Agents_Concernes);
      return Boolean(ev.Tout_Le_Service) || ags.includes("Tout le service") || ags.includes(agent);
    });
    if (hasApplicableEvent) reasons.push("Événement collectif");

    const items = getDemandsForPeriod(agent, bounds.debDay, bounds.finDay).filter((r) => !isCaseVideDemand(r));
    const hasMultiDayDemand = items.some((r) => {
      const rDeb = toDayNum(r.Date_Debut);
      const rFin = toDayNum(r.Date_Fin);
      return rDeb !== null && rFin !== null && rFin > rDeb;
    });
    if (hasMultiDayDemand) reasons.push("Plage individuelle multi-jours");

    const hasManagerValidated = Boolean(agentCtx.isManager) && items.some((r) => (r.Statut_Validation || "") === "Validée");
    if (hasManagerValidated && !hasMultiDayDemand) {
      reasons.push("Saisie validée (mode gestionnaire)");
    }

    let defaultCreneau = "Journée entière";
    if (bounds.debDay === bounds.finDay && (hasJop || hasTp) && !hasMultiDayDemand && !hasManagerValidated) {
      if (jopTpM && !jopTpAm) defaultCreneau = "Matin uniquement";
      else if (jopTpAm && !jopTpM) defaultCreneau = "Après-midi uniquement";
    }
    return {
      eligible: reasons.length > 0,
      reasons,
      defaultCreneau,
      hasJop,
      hasTp,
      hasCycle: hasJop || hasTp,
    };
  }

  function renderPresenceExceptionnelleSection() {
    if (!presenceExceptionnelleSection) return;
    const agent = getSelectedAgent();
    const bounds = getSelectedPeriodBounds(dateDebutInput, dateFinInput);
    const ctx = getPresenceExceptionnelleContext(agent, bounds);
    if (!ctx.eligible) {
      presenceExceptionnelleSection.classList.add("hidden");
      closePresenceExcepPanel();
      return;
    }
    presenceExceptionnelleSection.classList.remove("hidden");
    if (presenceExcepReason) {
      if (ctx.hasCycle) {
        if (ctx.hasJop && ctx.hasTp) {
          presenceExcepReason.textContent = "Repos JOP / temps partiel automatique : pour l'annuler ponctuellement et travailler ce créneau, déclarez-vous présent.";
        } else if (ctx.hasJop) {
          presenceExcepReason.textContent = "Repos JOP automatique : pour l'annuler ponctuellement et travailler ce créneau, déclarez-vous présent.";
        } else {
          presenceExcepReason.textContent = "Temps partiel automatique : pour l'annuler ponctuellement et travailler ce créneau, déclarez-vous présent.";
        }
      } else {
        presenceExcepReason.textContent = "Présence exceptionnelle possible : " + ctx.reasons.join(" • ");
      }
    }
    if (btnOpenPresenceExcep) {
      if (ctx.hasCycle) {
        if (ctx.hasJop && ctx.hasTp) {
          btnOpenPresenceExcep.textContent = "Annuler ce JOP / TP (déclarer présent)";
        } else if (ctx.hasJop) {
          btnOpenPresenceExcep.textContent = "Annuler ce JOP (déclarer présent)";
        } else {
          btnOpenPresenceExcep.textContent = "Annuler ce TP (déclarer présent)";
        }
      } else {
        btnOpenPresenceExcep.textContent = "Déclarer présent ce créneau";
      }
    }
    if (presenceExcepPanel && presenceExcepPanel.classList.contains("hidden")) {
      presenceExcepCreneau = ctx.defaultCreneau;
      syncPresenceExcepCreneauUI();
    }
  }

  function getAgentPapConflictReasons(agentNom, isoDate, dayNum) {
    const reasons = [];
    if (!agentNom || !isoDate) return reasons;
    const incompatibleSet = new Set([
      "TT_FLOT", "1/2 TT_FLOT", "JOP", "1/2 JOP", "REPOS", "JF",
      "RH", "1/2 RH", "RC", "1/2 RC", "REC", "1/2 REC", "RJOP", "1/2 RJOP", "RHN", "1/2 RHN", "JSOL",
      "CA", "1/2 CA", "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA", "FRAC", "1/2 FRAC", "CET",
      "RTT", "1/2 RTT", "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP", "TP", "1/2 TP",
    ]);
    for (const r of demandesRows) {
      if (r.Agent !== agentNom || r.Statut_Validation === "Refusée" || r.Motif === "Case vide") continue;
      const rDeb = toDayNum(r.Date_Debut);
      if (rDeb === null) continue;
      const rFin = toDayNum(r.Date_Fin) ?? rDeb;
      if (dayNum < rDeb || dayNum > rFin) continue;
      const mNorm = normalizeMotifCode(r.Motif);
      if (incompatibleSet.has(mNorm) || (mNorm && CFG.absentCodes && CFG.absentCodes.includes(mNorm))) {
        reasons.push(r.Motif + (r.Creneau && r.Creneau !== "Journée entière" ? " (" + r.Creneau + ")" : ""));
      }
    }
    if (reasons.length === 0 && planningMount) {
      const cells = planningMount.querySelectorAll('td.col-agent[data-date="' + isoDate + '"]');
      for (const td of cells) {
        if ((td.dataset.agent || "") === agentNom) {
          const txt = stripAccentsUpper(td.textContent || "");
          for (const code of incompatibleSet) {
            if (txt.includes(code)) {
              reasons.push(code);
              break;
            }
          }
          break;
        }
      }
    }
    return reasons;
  }

  function renderPapSection() {
    if (!papManagerSection) return;
    if (!Boolean(agentCtx.isManager)) {
      papManagerSection.classList.add("hidden");
      return;
    }
    const debIso = String(dateDebutInput.value || "").trim();
    const debParsed = parseDate2027(debIso);
    const debDay = (debParsed && !debParsed.error) ? toDayNum(debParsed.ts) : null;
    if (debDay === null) {
      papManagerSection.classList.add("hidden");
      return;
    }
    papManagerSection.classList.remove("hidden");

    const dayPapRows = papRows.filter(r => toDayNum(r.Date) === debDay);
    if (papCountBadge) {
      papCountBadge.textContent = dayPapRows.length + "/2";
    }
    if (papDayList) {
      if (dayPapRows.length === 0) {
        papDayList.innerHTML = '<div class="pi-exist-empty">Aucun agent désigné PAP pour cette journée.</div>';
      } else {
        papDayList.innerHTML = dayPapRows.map((pr) => {
          const agNom = String(pr.Agent || pr.Code_Agent || "").trim();
          const cReasons = getAgentPapConflictReasons(agNom, debIso, debDay);
          const confHtml = cReasons.length > 0
            ? '<span class="pi-pap-conflict" title="' + escapeHtml(cReasons.join(", ")) + '">⚠ PAP / conflit</span>'
            : "";
          return '<div class="pi-pap-item' + (cReasons.length > 0 ? " is-conflict" : "") + '">'
            + '<span><strong>' + escapeHtml(agNom) + '</strong>' + confHtml + '</span>'
            + '<button type="button" class="pi-pap-btn is-remove" data-pap-action="remove" data-pap-id="' + Number(pr.id) + '"' + (papActionBusy ? " disabled" : "") + '>Retirer</button>'
            + '</div>';
        }).join("");
      }
    }

    const selAgent = getSelectedAgent();
    if (papCurrentAgentActions) {
      if (!selAgent) {
        papCurrentAgentActions.innerHTML = '<span style="font-size:11.5px;color:#64748b;">Sélectionnez un agent pour le désigner PAP.</span>';
        if (papConflictWarn) papConflictWarn.classList.add("hidden");
      } else {
        const existingForAgent = dayPapRows.find(r => String(r.Agent || "").trim() === selAgent);
        if (existingForAgent) {
          papCurrentAgentActions.innerHTML =
            '<button type="button" class="pi-pap-btn is-remove" data-pap-action="remove-current" data-pap-id="' + Number(existingForAgent.id) + '"' + (papActionBusy ? " disabled" : "") + '>Retirer PAP (' + escapeHtml(selAgent) + ')</button>';
          if (papConflictWarn) papConflictWarn.classList.add("hidden");
        } else if (dayPapRows.length >= 2) {
          papCurrentAgentActions.innerHTML =
            '<button type="button" class="pi-pap-btn" disabled>Limite 2/2 atteinte</button>'
            + '<span style="font-size:11px;color:#64748b;">Retirez un agent ci-dessus pour désigner ' + escapeHtml(selAgent) + '.</span>';
          if (papConflictWarn) papConflictWarn.classList.add("hidden");
        } else {
          papCurrentAgentActions.innerHTML =
            '<button type="button" class="pi-pap-btn" data-pap-action="add-current"' + (papActionBusy ? " disabled" : "") + '>Désigner PAP (' + escapeHtml(selAgent) + ')</button>';
          const selConflicts = getAgentPapConflictReasons(selAgent, debIso, debDay);
          if (papConflictWarn) {
            if (selConflicts.length > 0) {
              papConflictWarn.textContent = "⚠ PAP / conflit détecté pour " + selAgent + " : " + selConflicts.join(", ") + " (présence sur place requise toute la journée).";
              papConflictWarn.classList.remove("hidden");
            } else {
              papConflictWarn.classList.add("hidden");
            }
          }
        }
      }
    }
  }

  function renderExistingDemands() {
    const agent = getSelectedAgent();
    const bounds = getSelectedPeriodBounds(dateDebutInput, dateFinInput);
    if (!agent || !bounds) {
      existingDemandsTitle.textContent = "Saisies enregistrées";
      existingDemandsList.innerHTML = '<div class="pi-exist-empty">Choisissez un agent et une date pour consulter les saisies existantes.</div>';
      renderPresenceExceptionnelleSection();
      renderPapSection();
      return;
    }
    existingDemandsTitle.textContent = bounds.finDay > bounds.debDay
      ? "Saisies sur la période"
      : "Saisies enregistrées ce jour";
    const items = getDemandsForPeriod(agent, bounds.debDay, bounds.finDay, true);
    if (items.length === 0) {
      const peCtx = getPresenceExceptionnelleContext(agent, bounds);
      existingDemandsList.innerHTML = peCtx.hasCycle
        ? '<div class="pi-exist-empty">Repos issu de votre rythme automatique (JOP / temps partiel) — aucune saisie manuelle à supprimer.</div>'
        : '<div class="pi-exist-empty">Aucune saisie personnelle enregistrée sur cette période.</div>';
      renderPresenceExceptionnelleSection();
      renderPapSection();
      return;
    }
    existingDemandsList.innerHTML = items.map((r) => {
      const isMask = isCaseVideDemand(r);
      const motifLbl = isMask ? "Présence exceptionnelle" : (r.Motif || r.Motif_Conge || r.Activite_Libre || "Saisie");
      const statut = r.Statut_Validation || "En attente";
      const statutCls = statut === "Validée" ? "is-ok" : "is-wait";
      const canModify = canAgentDeleteDemand(r, agentCtx);
      const canAskCancel = !canModify && statut === "Validée";
      const isManager = Boolean(agentCtx.isManager);
      const canArbitratePending = isManager && !isMask && statut === "En attente";
      const canArbitrateAnnul = isManager && !isMask && statut === "Validée" && r.Annulation_Demandee === true;
      const rDeb = toDayNum(r.Date_Debut);
      const rFin = toDayNum(r.Date_Fin) ?? rDeb;
      const isMultiDay = rDeb !== null && rFin !== null && rFin > rDeb;
      const multiDayWarnHtml = (isMultiDay && (canArbitratePending || canArbitrateAnnul))
        ? '<div class="pi-exist-multiday-warn">Demande multi-jours : la décision s\'applique à toute la plage du ' + escapeHtml(formatDayShortFr(rDeb)) + " au " + escapeHtml(formatDayShortFr(rFin)) + ".</div>"
        : "";
      const isBusy = arbitratingDemandId === r.id;
      const disabledAttr = isBusy ? " disabled" : "";
      let actionsHtml = "";
      if (confirmDeleteDemandId === r.id) {
        actionsHtml =
          '<div class="pi-exist-actions">' +
          '<button type="button" class="pi-mini-btn is-danger" data-exist-action="confirm-del" data-id="' + r.id + '"' + disabledAttr + '>Confirmer</button>' +
          '<button type="button" class="pi-mini-btn" data-exist-action="cancel-del" data-id="' + r.id + '"' + disabledAttr + '>Annuler</button>' +
          "</div>";
      } else if (refusingDemandId === r.id && (canArbitratePending || canArbitrateAnnul)) {
        const submitAction = refusingDemandAction === "confirm-annul" ? "submit-confirm-annul" : "submit-refuse";
        actionsHtml =
          '<div class="pi-exist-refus-box">' +
          '<input type="text" class="pi-exist-refus-input" data-refus-input-id="' + r.id + '" placeholder="Motif facultatif..." maxlength="240"' + disabledAttr + ">" +
          '<div class="pi-exist-actions">' +
          '<button type="button" class="pi-mini-btn is-danger" data-exist-action="' + submitAction + '" data-id="' + r.id + '"' + disabledAttr + '>Confirmer</button>' +
          '<button type="button" class="pi-mini-btn" data-exist-action="cancel-refuse" data-id="' + r.id + '"' + disabledAttr + '>Annuler</button>' +
          "</div>" +
          "</div>";
      } else {
        const btns = [];
        if (canArbitratePending) {
          btns.push('<button type="button" class="pi-mini-btn is-success" data-exist-action="arb-validate" data-id="' + r.id + '"' + disabledAttr + '>Valider</button>');
          btns.push('<button type="button" class="pi-mini-btn is-danger" data-exist-action="arb-ask-refuse" data-id="' + r.id + '"' + disabledAttr + '>Refuser</button>');
        } else if (canArbitrateAnnul) {
          btns.push('<button type="button" class="pi-mini-btn is-danger" data-exist-action="arb-ask-confirm-annul" data-id="' + r.id + '"' + disabledAttr + '>Confirmer l\'annulation</button>');
          btns.push('<button type="button" class="pi-mini-btn is-success" data-exist-action="arb-keep-leave" data-id="' + r.id + '"' + disabledAttr + '>Maintenir</button>');
        }
        if (canModify) {
          if (!isMask) {
            btns.push('<button type="button" class="pi-mini-btn" data-exist-action="edit" data-id="' + r.id + '"' + disabledAttr + '>Modifier</button>');
          }
          btns.push('<button type="button" class="pi-mini-btn is-danger" data-exist-action="ask-del" data-id="' + r.id + '"' + disabledAttr + '>Supprimer</button>');
        } else if (canAskCancel) {
          if (r.Annulation_Demandee) {
            btns.push('<button type="button" class="pi-mini-btn is-warn" data-exist-action="cancel-annul" data-id="' + r.id + '"' + disabledAttr + '>Retirer la demande d\'annulation</button>');
          } else {
            btns.push('<button type="button" class="pi-mini-btn is-warn" data-exist-action="ask-annul" data-id="' + r.id + '"' + disabledAttr + '>Demander l\'annulation</button>');
          }
        }
        if (btns.length > 0) {
          actionsHtml = '<div class="pi-exist-actions">' + btns.join("") + "</div>";
        }
      }
      return (
        '<div class="pi-exist-card" data-demand-id="' + r.id + '">' +
          '<div class="pi-exist-top">' +
            '<span class="pi-exist-motif">' + escapeHtml(motifLbl) + "</span>" +
            '<span class="pi-exist-badge ' + statutCls + '">' + escapeHtml(statut) + "</span>" +
            (r.Annulation_Demandee ? '<span class="pi-exist-badge is-annul">Annulation demandée</span>' : "") +
          "</div>" +
          '<div class="pi-exist-meta">' +
            escapeHtml(formatRecordPeriode(r) + " — " + (r.Creneau || "Journée entière")) +
            (r.Commentaire ? (" • " + escapeHtml(r.Commentaire)) : "") +
          "</div>" +
          multiDayWarnHtml +
          actionsHtml +
        "</div>"
      );
    }).join("");
    renderPresenceExceptionnelleSection();
    renderPapSection();
  }

  function startEditDemand(row) {
    if (isCaseVideDemand(row)) return;
    editingDemandId = row.id;
    confirmDeleteDemandId = null;
    refusingDemandId = null;
    refusingDemandAction = null;
    editDemandBanner.classList.remove("hidden");
    const r1 = toDayNum(row.Date_Debut);
    const r2 = toDayNum(row.Date_Fin);
    if (r1 !== null) dateDebutInput.value = dayNumToIso(r1);
    dateFinInput.value = (r2 !== null && r2 > r1) ? dayNumToIso(r2) : "";
    creneauSelect.value = row.Creneau || "Journée entière";
    syncCreneauButtonsUI();
    commentaireInput.value = row.Commentaire || "";
    inclureWeCheckbox.checked = Boolean(row.Inclure_WE_Feries);

    if (row.Motif_Conge) {
      setTab("conge");
      motifCongeSelect.value = row.Motif_Conge;
      activiteSelect.value = "";
      syncCongesTilesUI();
      syncActiviteTilesUI();
    } else {
      setTab("activite");
      activiteSelect.value = row.Activite_Libre || row.Motif || "";
      motifCongeSelect.value = "";
      syncActiviteTilesUI();
      syncCongesTilesUI();
    }
    selectionState = {
      mode: "agent",
      agent: row.Agent || getSelectedAgent(),
      startIso: dateDebutInput.value,
      endIso: dateFinInput.value || null,
    };
    refreshGridSelectionHighlight();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  }

  function cancelEditDemand() {
    editingDemandId = null;
    editDemandBanner.classList.add("hidden");
    updateFormConditionalUI();
  }

  function renderEvAgentsCheckboxes(selectedList) {
    const selectedSet = new Set(Array.isArray(selectedList) ? selectedList : []);
    evAgentsGrid.innerHTML = "";
    for (const nom of agentCtx.activeAgents) {
      const lbl = document.createElement("label");
      lbl.className = "check-row";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = nom;
      cb.className = "ev-agent-cb";
      cb.checked = selectedSet.has(nom);
      const span = document.createElement("span");
      span.textContent = nom;
      lbl.appendChild(cb);
      lbl.appendChild(span);
      evAgentsGrid.appendChild(lbl);
    }
  }

  function getEventsForPeriod(debDay, finDay) {
    if (debDay === null) return [];
    const end = finDay !== null ? finDay : debDay;
    return eventsRows.filter((r) => {
      if (!r) return false;
      const r1 = toDayNum(r.Date_Debut);
      if (r1 === null) return false;
      const r2 = toDayNum(r.Date_Fin) ?? r1;
      return r2 >= debDay && r1 <= end;
    });
  }

  function extractGristAgentsList(val) {
    if (!Array.isArray(val)) return [];
    return val.filter(x => x && x !== "L");
  }

  function formatEventLabel(ev) {
    const typeName = typesMap.get(String(ev.Type_Evenement)) || "";
    const intitule = String(ev.Intitule || "").trim();
    if (intitule && typeName && intitule.toUpperCase() !== typeName.toUpperCase()) {
      return typeName + " : " + intitule;
    }
    return intitule || typeName || "Opération collective";
  }

  function renderAgentDayEvents() {
    if (!agentDayEventsSection || !agentDayEventsList || !agentDayEventsTitle) return;
    const agent = getSelectedAgent();
    const bounds = getSelectedPeriodBounds(dateDebutInput, dateFinInput);
    if (!agent || !bounds) {
      agentDayEventsSection.classList.add("hidden");
      agentDayEventsList.innerHTML = "";
      return;
    }
    const items = getEventsForPeriod(bounds.debDay, bounds.finDay);
    if (items.length === 0) {
      agentDayEventsSection.classList.add("hidden");
      agentDayEventsList.innerHTML = "";
      renderPresenceExceptionnelleSection();
      return;
    }
    agentDayEventsSection.classList.remove("hidden");
    agentDayEventsTitle.textContent = bounds.finDay > bounds.debDay
      ? "Opérations collectives sur la période"
      : "Opérations collectives prévues ce jour";

    agentDayEventsList.innerHTML = items.map((ev) => {
      const ags = extractGristAgentsList(ev.Agents_Concernes);
      const isAllService = Boolean(ev.Tout_Le_Service) || ags.includes("Tout le service");
      const isJoined = !isAllService && ags.includes(agent);
      const evDeb = toDayNum(ev.Date_Debut);
      const evFin = toDayNum(ev.Date_Fin) ?? evDeb;
      const isMultiDay = evDeb !== null && evFin !== null && evFin > evDeb;
      const cible = isAllService
        ? "Tout le service"
        : (ags.length > 0 ? ags.join(", ") : "À préciser");

      let badgeHtml = "";
      if (isAllService) {
        badgeHtml = '<span class="pi-exist-badge is-ok">Tout le service</span>';
      } else if (isJoined) {
        badgeHtml = '<span class="pi-exist-badge is-ok">Inscrit</span>';
      }

      const multiNoteHtml = (isMultiDay && !isAllService && !isJoined)
        ? '<div class="pi-ops-join-note">Opération sur plusieurs jours : rejoindre vous inscrit sur toute sa période.</div>'
        : "";

      let actionsHtml = "";
      if (isAllService) {
        actionsHtml = '<div class="pi-ops-join-note">Vous êtes déjà inclus dans cette opération.</div>';
      } else if (isJoined) {
        actionsHtml =
          '<div class="pi-exist-actions">' +
          '<button type="button" class="pi-mini-btn is-danger" data-agent-ev-action="leave" data-id="' + ev.id + '">Me retirer</button>' +
          "</div>";
      } else {
        actionsHtml =
          '<div class="pi-exist-actions">' +
          '<button type="button" class="pi-mini-btn is-primary" data-agent-ev-action="join" data-id="' + ev.id + '">Rejoindre</button>' +
          "</div>";
      }

      return (
        '<div class="pi-exist-card" data-agent-event-id="' + ev.id + '">' +
          '<div class="pi-exist-top">' +
            '<span class="pi-exist-motif">' + escapeHtml(formatEventLabel(ev)) + "</span>" +
            badgeHtml +
          "</div>" +
          '<div class="pi-exist-meta">' +
            escapeHtml(formatRecordPeriode(ev) + " — " + (ev.Creneau || "Journée entière") + " • " + cible) +
          "</div>" +
          multiNoteHtml +
          actionsHtml +
        "</div>"
      );
    }).join("");
    renderPresenceExceptionnelleSection();
    renderPapSection();
  }

  async function inspectDemandesForEventJoin(agent, evDeb, evFin, evCreneau) {
    let rows = demandesRows;
    try {
      const rawDem = await grist.docApi.fetchTable("Demandes_Periodes");
      rows = tableToRows(rawDem);
      demandesRows = rows;
    } catch (e) {
      // Repli sur le cache local si la table ne peut être relue
    }
    const caseVideRows = [];
    const realConflicts = [];
    for (const r of rows) {
      if (r.Agent !== agent || r.Statut_Validation === "Refusée") continue;
      const rDeb = toDayNum(r.Date_Debut);
      if (rDeb === null) continue;
      const rFin = toDayNum(r.Date_Fin) ?? rDeb;
      if (rFin < evDeb || rDeb > evFin) continue;
      const rCreneau = r.Creneau || "Journée entière";
      if (!creneauxOverlap(rCreneau, evCreneau)) continue;
      const motifVal = String(r.Motif || r.Motif_Conge || r.Activite_Libre || "").trim();
      const isMaskRow = motifVal === CFG.caseVideCode || motifVal === "Case vide (présence normale)";
      const canDelete = canAgentDeleteDemand(r, agentCtx);
      if (isMaskRow) {
        if (canDelete) {
          caseVideRows.push({ row: r, rDeb, rFin, canDelete });
        }
      } else {
        realConflicts.push({ row: r, rDeb, rFin, canDelete });
      }
    }
    return {
      caseVideRows,
      realConflicts,
      hasBlocked: realConflicts.some(c => !c.canDelete),
      canReplaceAll: realConflicts.length > 0 && realConflicts.every(c => c.canDelete),
    };
  }

  function showEventJoinConflictBox(evRow, check) {
    const itemsHtml = check.realConflicts.map((c) => {
      const r = c.row;
      const d1 = dayNumToFr(c.rDeb);
      const d2 = dayNumToFr(c.rFin);
      const per = d2 !== d1 ? d1 + " → " + d2 : d1;
      const lbl = (r.Motif || r.Motif_Conge || r.Activite_Libre || "Saisie") +
        " (" + per + ", " + (r.Creneau || "Journée entière") + ", " + (r.Statut_Validation || "") + ")";
      return "<li>" + escapeHtml(lbl) + "</li>";
    }).join("");

    if (check.hasBlocked) {
      conflictBox.innerHTML =
        "<strong>Rattachement impossible à « " + escapeHtml(formatEventLabel(evRow)) + " » :</strong>" +
        '<ul class="conflict-list">' + itemsHtml + "</ul>" +
        '<p style="margin: 4px 0 8px;">Une absence validée verrouillée occupe ce créneau et reste prioritaire sur le planning.</p>' +
        '<div class="conflict-actions">' +
        '<button type="button" id="btnCancelConflict" class="btn-secondary">Fermer</button>' +
        "</div>";
      conflictBox.style.display = "block";
      document.getElementById("btnCancelConflict").addEventListener("click", clearConflictBox);
      return;
    }

    conflictBox.innerHTML =
      "<strong>Saisie individuelle déjà enregistrée sur ce créneau :</strong>" +
      '<ul class="conflict-list">' + itemsHtml + "</ul>" +
      '<p style="margin: 4px 0 8px;">Pour éviter un doublon ou un masquage, souhaitez-vous retirer la saisie individuelle et rejoindre l\'opération collective ?</p>' +
      '<div class="conflict-actions">' +
      '<button type="button" id="btnConfirmJoinReplace" class="btn-warn">Rejoindre et retirer la saisie existante</button>' +
      '<button type="button" id="btnCancelConflict" class="btn-secondary">Annuler</button>' +
      "</div>";
    conflictBox.style.display = "block";

    document.getElementById("btnConfirmJoinReplace").addEventListener("click", async () => {
      if (eventJoinBusy) return;
      await executeAgentEventMembershipChange(evRow.id, "join", { removeConflicts: true });
    });
    document.getElementById("btnCancelConflict").addEventListener("click", clearConflictBox);
  }

  async function executeAgentEventMembershipChange(evId, mode, options = {}) {
    const agent = getSelectedAgent();
    if (!agent) {
      showError("Veuillez sélectionner un agent.");
      return;
    }
    eventJoinBusy = true;
    showError(null);
    if (!options.removeConflicts) {
      clearConflictBox();
    }
    try {
      const rawEv = await grist.docApi.fetchTable("Evenements_Collectifs");
      eventsRows = tableToRows(rawEv);
      const freshEv = eventsRows.find(r => r.id === evId);
      if (!freshEv) {
        showError("Opération collective introuvable.");
        renderAgentDayEvents();
        return;
      }
      const freshAgents = extractGristAgentsList(freshEv.Agents_Concernes);
      if (Boolean(freshEv.Tout_Le_Service) || freshAgents.includes("Tout le service")) {
        showError("Cette opération concerne tout le service et ne peut pas être modifiée individuellement.");
        renderAgentDayEvents();
        return;
      }

      const evDeb = toDayNum(freshEv.Date_Debut);
      const evFin = toDayNum(freshEv.Date_Fin) ?? evDeb;
      const evCreneau = freshEv.Creneau || "Journée entière";
      const actions = [];

      if (mode === "join") {
        if (evDeb !== null && evFin !== null) {
          const check = await inspectDemandesForEventJoin(agent, evDeb, evFin, evCreneau);
          if (check.hasBlocked) {
            showEventJoinConflictBox(freshEv, check);
            return;
          }
          if (check.realConflicts.length > 0 && !options.removeConflicts) {
            showEventJoinConflictBox(freshEv, check);
            return;
          }
          for (const c of check.caseVideRows) {
            pushSlicedDemandActions(actions, c.row, c.rDeb, c.rFin, evDeb, evFin, evCreneau, agentCtx);
          }
          if (options.removeConflicts) {
            for (const c of check.realConflicts) {
              pushSlicedDemandActions(actions, c.row, c.rDeb, c.rFin, evDeb, evFin, evCreneau, agentCtx);
            }
          }
        }
        if (!freshAgents.includes(agent)) {
          actions.push(["UpdateRecord", "Evenements_Collectifs", freshEv.id, { Agents_Concernes: ["L", ...freshAgents, agent] }]);
        }
      } else if (mode === "leave") {
        const nextAgents = freshAgents.filter(a => a !== agent);
        if (nextAgents.length !== freshAgents.length) {
          actions.push(["UpdateRecord", "Evenements_Collectifs", freshEv.id, {
            Agents_Concernes: nextAgents.length > 0 ? ["L", ...nextAgents] : null,
          }]);
        }
      }

      if (actions.length > 0) {
        persistCurrentScrollAnchor({ lockForSubmit: true });
        await grist.docApi.applyUserActions(actions);
      }

      clearConflictBox();
      showError(null);
      renderRecap({
        agent,
        debutLabel: evDeb !== null ? dayNumToFr(evDeb) : formatRecordPeriode(freshEv),
        finLabel: (evDeb !== null && evFin !== null && evFin > evDeb) ? dayNumToFr(evFin) : null,
        creneau: evCreneau,
        motifDisplay: formatEventLabel(freshEv),
        commentaire: "",
        statut: mode === "join" ? "Rattaché à l'opération collective" : "Retiré de l'opération collective",
      });
      confirmBanner.classList.remove("hidden");

      await Promise.all([refreshEventsCache(), refreshDemandsCache(), refreshPlanningTable()]);
      pendingSubmitScrollAnchor = null;
      if (refreshTimerId) clearTimeout(refreshTimerId);
      refreshTimerId = setTimeout(() => {
        refreshEventsCache();
        refreshDemandsCache();
        refreshPlanningTable();
      }, 700);
    } catch (err) {
      pendingSubmitScrollAnchor = null;
      showError(formatGristError(err));
    } finally {
      eventJoinBusy = false;
    }
  }

  function renderExistingEvents() {
    const bounds = getSelectedPeriodBounds(evDateDebutInput, evDateFinInput);
    if (!bounds) {
      existingEventsTitle.textContent = "Opérations / Réunions";
      existingEventsList.innerHTML = '<div class="pi-exist-empty">Sélectionnez une date pour voir les événements.</div>';
      return;
    }
    existingEventsTitle.textContent = bounds.finDay > bounds.debDay
      ? "Opérations sur la période"
      : "Opérations / Réunions ce jour";
    const items = getEventsForPeriod(bounds.debDay, bounds.finDay);
    if (items.length === 0) {
      existingEventsList.innerHTML = '<div class="pi-exist-empty">Aucun événement collectif prévu sur cette période.</div>';
      return;
    }
    existingEventsList.innerHTML = items.map((ev) => {
      const typeName = typesMap.get(String(ev.Type_Evenement)) || "Événement";
      const ags = extractGristAgentsList(ev.Agents_Concernes);
      const cible = ev.Tout_Le_Service
        ? "Tout le service"
        : (ags.length > 0 ? ags.join(", ") : "À préciser");
      let actionsHtml = "";
      if (confirmDeleteEventId === ev.id) {
        actionsHtml =
          '<div class="pi-exist-actions">' +
          '<button type="button" class="pi-mini-btn is-danger" data-ev-action="ev-confirm-del" data-id="' + ev.id + '">Confirmer</button>' +
          '<button type="button" class="pi-mini-btn" data-ev-action="ev-cancel-del" data-id="' + ev.id + '">Annuler</button>' +
          "</div>";
      } else {
        actionsHtml =
          '<div class="pi-exist-actions">' +
          '<button type="button" class="pi-mini-btn" data-ev-action="ev-edit" data-id="' + ev.id + '">Modifier</button>' +
          '<button type="button" class="pi-mini-btn is-danger" data-ev-action="ev-ask-del" data-id="' + ev.id + '">Supprimer</button>' +
          "</div>";
      }
      return (
        '<div class="pi-exist-card" data-event-id="' + ev.id + '">' +
          '<div class="pi-exist-top">' +
            '<span class="pi-exist-motif">' + escapeHtml(typeName + (ev.Intitule ? (" : " + ev.Intitule) : "")) + "</span>" +
          "</div>" +
          '<div class="pi-exist-meta">' +
            escapeHtml(formatRecordPeriode(ev) + " — " + (ev.Creneau || "Journée entière") + " • " + cible) +
          "</div>" +
          actionsHtml +
        "</div>"
      );
    }).join("");
  }

  function startEditEvent(evRow) {
    editingEventId = evRow.id;
    confirmDeleteEventId = null;
    editEventBanner.classList.remove("hidden");
    evTypeSelect.value = evRow.Type_Evenement !== undefined && evRow.Type_Evenement !== null
      ? String(evRow.Type_Evenement)
      : "";
    evIntituleInput.value = evRow.Intitule || "";
    const r1 = toDayNum(evRow.Date_Debut);
    const r2 = toDayNum(evRow.Date_Fin);
    if (r1 !== null) evDateDebutInput.value = dayNumToIso(r1);
    evDateFinInput.value = (r2 !== null && r2 > r1) ? dayNumToIso(r2) : "";
    evCreneauSelect.value = evRow.Creneau || "Journée entière";
    evToutLeServiceCheckbox.checked = Boolean(evRow.Tout_Le_Service);
    renderEvAgentsCheckboxes(extractGristAgentsList(evRow.Agents_Concernes));
    evAgentsGrid.classList.toggle("disabled", evToutLeServiceCheckbox.checked);
    btnSubmitEvent.textContent = "Enregistrer les modifications";
    selectionState = {
      mode: "event",
      agent: null,
      startIso: evDateDebutInput.value,
      endIso: evDateFinInput.value || null,
    };
    refreshGridSelectionHighlight();
    showError(null);
  }

  function cancelEditEvent() {
    editingEventId = null;
    editEventBanner.classList.add("hidden");
    btnSubmitEvent.textContent = "Enregistrer l'événement";
  }

  function setDrawerOpenState(isOpen) {
    const open = Boolean(isOpen);
    saisieDrawer.classList.toggle("open", open);
    saisieDrawer.setAttribute("aria-hidden", open ? "false" : "true");
    if (piShell) {
      piShell.classList.toggle("drawer-open", open);
    }
  }

  /** Décale horizontalement la grille si la colonne cible est masquée par le tiroir ou les colonnes figées. */
  function ensureAgentColumnVisible(target) {
    const scrollEl = planningMount.querySelector(".planning-scroll");
    if (!scrollEl) return;

    let targetEl = null;
    if (target && target.nodeType === 1) {
      targetEl = target.classList.contains("col-hidden") ? null : target;
    } else if (typeof target === "string" && target.trim()) {
      targetEl = Array.from(planningMount.querySelectorAll("th.col-agent"))
        .find((th) => th.dataset.agent === target && !th.classList.contains("col-hidden")) || null;
    }
    if (!targetEl) return;

    let stickyWidth = 0;
    ["th.col-date", "th.col-eff", "th.col-ops"].forEach((sel) => {
      const hdr = planningMount.querySelector(sel);
      if (hdr && !hdr.classList.contains("col-hidden")) {
        stickyWidth += hdr.offsetWidth || 0;
      }
    });

    const scrollRect = scrollEl.getBoundingClientRect();
    const cellRect = targetEl.getBoundingClientRect();
    if (!scrollRect.width || !cellRect.width) return;

    const cellLeft = (cellRect.left - scrollRect.left) + scrollEl.scrollLeft;
    const cellRight = cellLeft + cellRect.width;
    const visibleLeft = scrollEl.scrollLeft + stickyWidth;
    const visibleRight = scrollEl.scrollLeft + scrollEl.clientWidth;
    const margin = 16;

    let nextScrollLeft = null;
    if (cellRight > visibleRight - 4) {
      nextScrollLeft = cellRight - scrollEl.clientWidth + margin;
    } else if (cellLeft < visibleLeft + 4) {
      nextScrollLeft = cellLeft - stickyWidth - margin;
    }

    if (nextScrollLeft !== null) {
      const maxScroll = Math.max(0, scrollEl.scrollWidth - scrollEl.clientWidth);
      const clamped = Math.max(0, Math.min(maxScroll, Math.round(nextScrollLeft)));
      if (Math.abs(clamped - scrollEl.scrollLeft) > 1) {
        scrollEl.scrollLeft = clamped;
      }
    }
  }

  function openDrawerForCell(td) {
    if (isReadOnlyViewer()) return;
    const isoDate = td.dataset.date || "";
    const agentName = td.dataset.agent || "";
    setDrawerMode("agent");
    cancelEditDemand();
    closePresenceExcepPanel();
    confirmDeleteDemandId = null;
    refusingDemandId = null;
    refusingDemandAction = null;
    selectionState = { mode: "agent", agent: agentName, startIso: isoDate, endIso: null };
    refreshGridSelectionHighlight();

    applyAgentField(agentName);
    if (isoDate) {
      dateDebutInput.value = isoDate;
      dateFinInput.value = "";
    }
    const effectiveAgent = getSelectedAgent() || agentName;
    preselectFreeCreneau(effectiveAgent, isoDate);

    const parsed = parseDate2027(isoDate);
    drawerTitle.textContent = (parsed && !parsed.error)
      ? ("Saisie du " + parsed.label)
      : "Nouvelle saisie";
    drawerSubtitle.textContent = effectiveAgent || "Renseignez les champs de votre saisie.";

    clearConflictBox();
    showError(null);
    confirmBanner.classList.add("hidden");
    renderAgentDayEvents();
    renderExistingDemands();
    renderPapSection();
    updateFormConditionalUI();

    setDrawerOpenState(true);
    ensureAgentColumnVisible(td);
  }

  function openDrawerForOpsCell(td) {
    if (isReadOnlyViewer() || !agentCtx.isManager) return;
    const isoDate = td.dataset.date || "";
    setDrawerMode("event");
    cancelEditEvent();
    confirmDeleteEventId = null;
    eventForm.reset();
    evCreneauSelect.value = "Journée entière";
    evToutLeServiceCheckbox.checked = false;
    renderEvAgentsCheckboxes([]);
    evAgentsGrid.classList.remove("disabled");
    if (isoDate) {
      evDateDebutInput.value = isoDate;
      evDateFinInput.value = "";
    }
    selectionState = { mode: "event", agent: null, startIso: isoDate, endIso: null };
    refreshGridSelectionHighlight();

    const parsed = parseDate2027(isoDate);
    drawerTitle.textContent = (parsed && !parsed.error)
      ? ("Opérations du " + parsed.label)
      : "Opérations / Réunions";
    drawerSubtitle.textContent = "Événements collectifs (Gestionnaire)";

    clearConflictBox();
    showError(null);
    confirmBanner.classList.add("hidden");
    renderExistingEvents();

    setDrawerOpenState(true);
  }

  function openDrawerGeneric() {
    if (isReadOnlyViewer()) return;
    setDrawerMode("agent");
    cancelEditDemand();
    closePresenceExcepPanel();
    confirmDeleteDemandId = null;
    refusingDemandId = null;
    refusingDemandAction = null;
    selectionState = null;
    refreshGridSelectionHighlight();
    applyAgentField(getSelectedAgent() || agentCtx.connectedAgent || "");
    drawerTitle.textContent = "Nouvelle saisie";
    drawerSubtitle.textContent = getSelectedAgent() || "Sélectionnez un agent, une période et un motif.";
    clearConflictBox();
    showError(null);
    confirmBanner.classList.add("hidden");
    renderAgentDayEvents();
    renderExistingDemands();
    renderPapSection();
    updateFormConditionalUI();

    setDrawerOpenState(true);
    const currentAgent = getSelectedAgent();
    if (currentAgent) {
      ensureAgentColumnVisible(currentAgent);
    }
  }

  function closeDrawer() {
    setPickingRangeEnd(false);
    setDrawerOpenState(false);
    selectionState = null;
    refreshGridSelectionHighlight();
  }

  function syncCongesTilesUI() {
    const val = motifCongeSelect.value;
    congeTilesGrid.querySelectorAll(".motif-tile").forEach((btn) => {
      const match = btn.dataset.motif === val;
      btn.classList.toggle("selected", match);
      btn.setAttribute("aria-pressed", String(match));
    });
  }

  function syncActiviteTilesUI() {
    const val = activiteSelect.value;
    activiteTilesGrid.querySelectorAll(".motif-tile").forEach((btn) => {
      const match = btn.dataset.activite === val;
      btn.classList.toggle("selected", match);
      btn.setAttribute("aria-pressed", String(match));
    });
  }

  function syncCreneauButtonsUI() {
    const val = creneauSelect.value || "Journée entière";
    creneauGroup.querySelectorAll(".creneau-btn").forEach((btn) => {
      const match = btn.dataset.creneau === val;
      btn.classList.toggle("selected", match);
      btn.setAttribute("aria-pressed", String(match));
    });
  }

  function applyActiviteFilter() {
    const q = stripAccentsUpper(activiteFilterInput.value);
    let visibleTotal = 0;
    activiteTilesGrid.querySelectorAll(".famille-group").forEach((grp) => {
      let visibleInGroup = 0;
      grp.querySelectorAll(".tile-act").forEach((btn) => {
        const hay = btn.dataset.search || stripAccentsUpper(btn.textContent);
        const match = !q || hay.includes(q);
        btn.classList.toggle("hidden", !match);
        if (match) visibleInGroup++;
      });
      grp.classList.toggle("hidden", visibleInGroup === 0);
      visibleTotal += visibleInGroup;
    });
    let emptyMsg = activiteTilesGrid.querySelector(".empty-filter-msg");
    if (visibleTotal === 0) {
      if (!emptyMsg) {
        emptyMsg = document.createElement("div");
        emptyMsg.className = "empty-filter-msg";
        emptyMsg.textContent = "Aucune activité correspondante.";
        activiteTilesGrid.appendChild(emptyMsg);
      }
    } else if (emptyMsg) {
      emptyMsg.remove();
    }
  }

  function rebuildActiviteTilesFromSelect() {
    const familles = new Map([
      ["Missions et terrain", []],
      ["Réunions et formations", []],
      ["Astreintes et week-ends", []],
    ]);
    for (const opt of Array.from(activiteSelect.options)) {
      const val = String(opt.value || "").trim();
      const nom = String(opt.textContent || "").trim();
      if (!val || val === "Case vide" || !nom) continue;
      const fam = classifyActiviteFamily(nom);
      familles.get(fam).push({ val, nom });
    }
    activiteTilesGrid.innerHTML = "";
    for (const [famName, items] of familles.entries()) {
      if (items.length === 0) continue;
      const grp = document.createElement("div");
      grp.className = "famille-group";
      grp.dataset.famille = famName;
      const titleEl = document.createElement("div");
      titleEl.className = "famille-title";
      titleEl.textContent = famName;
      grp.appendChild(titleEl);
      const grid = document.createElement("div");
      grid.className = "tiles-grid";
      for (const item of items) {
        const c = getTileColors(item.val === "FORM" ? "FORM" : item.nom);
        const btn = document.createElement("button");
        btn.type = "button";
        btn.className = "motif-tile tile-act";
        btn.dataset.activite = item.val;
        btn.dataset.search = stripAccentsUpper(item.nom);
        btn.setAttribute("aria-pressed", "false");
        btn.style.setProperty("--tile-bg", c.bg);
        btn.style.setProperty("--tile-fg", c.fg);
        btn.style.setProperty("--tile-bd", c.bd);
        const dot = document.createElement("span");
        dot.className = "tile-dot";
        const lbl = document.createElement("span");
        lbl.className = "tile-label";
        lbl.textContent = item.nom;
        btn.appendChild(dot);
        btn.appendChild(lbl);
        grid.appendChild(btn);
      }
      grp.appendChild(grid);
      activiteTilesGrid.appendChild(grp);
    }
    syncActiviteTilesUI();
    applyActiviteFilter();
  }

  async function refreshDemandsCache() {
    try {
      const rawDem = await grist.docApi.fetchTable("Demandes_Periodes");
      demandesRows = tableToRows(rawDem);
      renderPendingBadges();
      if (drawerMode === "agent" && saisieDrawer.classList.contains("open")) {
        renderAgentDayEvents();
        renderExistingDemands();
      }
    } catch (e) {
      // Conservation du cache courant si la lecture est restreinte
    }
  }

  async function refreshEventsCache() {
    try {
      const rawEv = await grist.docApi.fetchTable("Evenements_Collectifs");
      eventsRows = tableToRows(rawEv);
      if (drawerMode === "event" && saisieDrawer.classList.contains("open")) {
        renderExistingEvents();
      } else if (drawerMode === "agent" && saisieDrawer.classList.contains("open")) {
        renderAgentDayEvents();
      }
    } catch (e) {
      // Conservation du cache courant si la lecture est restreinte
    }
  }

  async function refreshPapCache() {
    try {
      const rawPap = await grist.docApi.fetchTable("Permanences_PAP");
      papRows = tableToRows(rawPap);
      if (drawerMode === "agent" && saisieDrawer.classList.contains("open")) {
        renderPapSection();
      }
    } catch (e) {
      // Conservation du cache courant si la lecture est restreinte
    }
  }

  async function refreshPlanningTable() {
    try {
      const rawPlan = await grist.docApi.fetchTable("Planning_HTML");
      const rows = tableToRows(rawPlan);
      const html = rows.length > 0 ? extractPlanningHtml(rows[0]) : "";
      if (html && html !== lastRawHtml) {
        mountPlanningHtml(html);
      }
    } catch (e) {
      // Ignorer si indisponible
    }
  }

  function detectLocalConflicts(agent, debDay, finDay, creneau, newMotif) {
    const end = finDay !== null ? finDay : debDay;
    const newNorm = normalizeMotifCode(newMotif);
    const conflicts = [];
    for (const r of demandesRows) {
      if (editingDemandId !== null && r.id === editingDemandId) continue;
      if (r.Agent !== agent || r.Statut_Validation === "Refusée" || r.Motif === "Case vide") continue;
      const rDeb = toDayNum(r.Date_Debut);
      if (rDeb === null) continue;
      const rFin = toDayNum(r.Date_Fin) ?? rDeb;
      if (rFin < debDay || rDeb > end) continue;
      const rCreneau = r.Creneau || "Journée entière";
      if (!creneauxOverlap(rCreneau, creneau)) continue;
      if (newNorm && normalizeMotifCode(r.Motif) === newNorm && rDeb <= debDay && rFin >= end && creneauCovers(rCreneau, creneau)) {
        return { strictDuplicate: r, conflicts: [{ row: r, rDeb, rFin, canDelete: false }], canReplaceAll: false };
      }
      conflicts.push({ row: r, rDeb, rFin, canDelete: canAgentDeleteDemand(r, agentCtx) });
    }
    return {
      strictDuplicate: null,
      conflicts,
      canReplaceAll: conflicts.length > 0 && conflicts.every(c => c.canDelete),
    };
  }

  function formatHalfDaysFr(halfCount) {
    if (halfCount === 0) return "0 jour";
    if (halfCount === 1) return "0,5 jour (1 demi-journée)";
    const days = halfCount / 2;
    const str = Number.isInteger(days) ? String(days) : String(days).replace(".", ",");
    return str + (days > 1 ? " jours" : " jour");
  }

  function getSelectedDisplayLabel() {
    const sel = currentTab === "conge" ? motifCongeSelect : activiteSelect;
    const opt = sel.options[sel.selectedIndex];
    return opt && opt.value ? opt.textContent : sel.value;
  }

  function isThirdPartyTarget(targetAgent) {
    const targetName = String(targetAgent !== undefined ? targetAgent : getSelectedAgent() || "").trim();
    if (!targetName) return false;
    const rows = agentCtx.agentRows || [];
    const connectedName = String(agentCtx.connectedAgent || "").trim().toLowerCase();
    const connectedRow = rows.find(r => r.Est_Connecte === true)
      || (connectedName ? rows.find(r => String(r.Nom || "").trim().toLowerCase() === connectedName) : null);
    const targetRow = rows.find(r => String(r.Nom || "").trim().toLowerCase() === targetName.toLowerCase()) || null;
    const connectedEmail = String((connectedRow && connectedRow.Email) || "").trim().toLowerCase();
    const targetEmail = String((targetRow && targetRow.Email) || "").trim().toLowerCase();
    if (connectedEmail && targetEmail) {
      return connectedEmail !== targetEmail;
    }
    if (connectedName) {
      return connectedName !== targetName.toLowerCase();
    }
    return false;
  }

  function computeStatusLabel(motifConge, activiteLibre, targetAgent) {
    const val = normalizeMotifCode(motifConge) || normalizeMotifCode(activiteLibre);
    if (!val) return "En attente";
    const weList = CFG.weFeriesValidation || [];
    if (weList.includes(val)) {
      return (agentCtx.isManager && isThirdPartyTarget(targetAgent))
        ? "Validée automatiquement (saisie gestionnaire)"
        : "En attente d'arbitrage";
    }
    if (!CFG.congesValidation.includes(val)) return "Validée automatiquement";
    return agentCtx.validationCongesActive === false
      ? "Validée automatiquement (saisie prévisionnelle)"
      : "En attente de validation";
  }

  function renderLiveSummary() {
    const agent = getSelectedAgent();
    const debParsed = parseDate2027(dateDebutInput.value);
    const finParsed = dateFinInput.value ? parseDate2027(dateFinInput.value) : null;
    const creneau = creneauSelect.value || "Journée entière";
    const rawMotif = currentTab === "conge"
      ? motifCongeSelect.value.trim()
      : activiteSelect.value.trim();

    if (!agent || !debParsed || debParsed.error || (finParsed && finParsed.error) || !rawMotif) {
      summaryEmpty.classList.remove("hidden");
      summaryBody.classList.add("hidden");
      summaryBody.innerHTML = "";
      liveConflictAlert.classList.add("hidden");
      liveConflictAlert.classList.remove("is-blocking");
      liveConflictAlert.innerHTML = "";
      return;
    }

    const debDay = toDayNum(debParsed.ts);
    const finDay = finParsed ? toDayNum(finParsed.ts) : debDay;
    if (finDay < debDay) {
      summaryEmpty.textContent = "La date de fin est antérieure à la date de début.";
      summaryEmpty.classList.remove("hidden");
      summaryBody.classList.add("hidden");
      liveConflictAlert.classList.add("hidden");
      return;
    }
    summaryEmpty.textContent = "Sélectionnez un agent, une période et un motif pour afficher l'aperçu.";

    const periode = finParsed && finParsed.label !== debParsed.label
      ? debParsed.label + " au " + finParsed.label
      : debParsed.label;
    const isMulti = finDay > debDay;
    const normMotif = normalizeMotifCode(rawMotif);
    const agRow = (agentCtx.agentRows || []).find(r => r.Nom === agent) || null;
    const colors = getTileColors(rawMotif);
    const displayLbl = getSelectedDisplayLabel();

    let countDisplay = "";
    const notes = [];
    let alertHtml = "";
    let alertBlocking = false;

    if (currentTab === "conge" && Boolean(rawMotif) && rawMotif !== CFG.caseVideCode && enableRecurrence.checked) {
      const freq = recurrenceFreq ? recurrenceFreq.value : "weekly";
      const selectedDows = dowCheckboxes.filter(cb => cb.checked).map(cb => Number(cb.value));
      const plan = planRecurrenceDates({
        agent, debDay, finDay, freq, selectedDows, creneau,
        agentCtx, feriesMap, demRows: demandesRows, planRows: [], evRows: eventsRows,
      });
      const mult = creneau === "Journée entière" ? 2 : 1;
      const includedEvCount = plan.eventConflicts.filter(evc => includedEventDays.has(evc.day)).length;
      const totalDays = plan.readyDates.length + includedEvCount;
      const freqLbl = RECURRENCE_FREQ_LABELS[freq] || "Récurrence";
      countDisplay = (freq === "weekly" && selectedDows.length === 0)
        ? "Choisissez au moins 1 jour"
        : (totalDays + " date(s) — " + formatHalfDaysFr(totalDays * mult));
      notes.push("Fréquence : " + freqLbl + ".");
      if (plan.skipped.feries.length > 0) notes.push(plan.skipped.feries.length + " jour(s) férié(s) ignoré(s).");
      if (plan.skipped.jop.length > 0) notes.push(plan.skipped.jop.length + " jour(s) JOP préservé(s).");
      if (plan.skipped.tp.length > 0) notes.push(plan.skipped.tp.length + " jour(s) temps partiel préservé(s).");
      if (plan.skipped.existants.length > 0) notes.push(plan.skipped.existants.length + " jour(s) déjà saisi(s) ignoré(s).");
      if (plan.eventConflicts.length > 0) {
        const skippedEv = plan.eventConflicts.length - includedEvCount;
        alertHtml = "<strong>Opérations collectives détectées :</strong> " + plan.eventConflicts.length + " date(s) concernée(s) (" + includedEvCount + " maintenue(s), " + skippedEv + " ignorée(s)). Ajustez les cases dans le bloc récurrence.";
      }
    } else {
      const includeOff = inclureWeCheckbox.checked || MOTIFS_WE_AUTO.has(normMotif);
      const preserveCycle = currentTab === "conge" && isMulti && ["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA"].includes(normMotif);
      let posedHalf = 0;
      let weExcluded = 0;
      const feriesExcluded = [];
      let jopHalf = 0;
      let tpHalf = 0;
      const slots = creneau === "Journée entière" ? ["Matin uniquement", "Après-midi uniquement"] : [creneau];

      for (let d = debDay; d <= finDay; d++) {
        const wd = dayNumWeekday(d);
        const isWe = wd === 0 || wd === 6;
        const ferieName = feriesMap.get(dayNumToIso(d)) || "";
        if (!includeOff) {
          if (isWe) { weExcluded++; continue; }
          if (ferieName) { feriesExcluded.push(ferieName); continue; }
        }
        for (const sl of slots) {
          if (preserveCycle) {
            if (isJopOnSlot(agRow, d, sl)) { jopHalf++; continue; }
            if (isTpOnSlot(agRow, d, sl)) { tpHalf++; continue; }
          }
          posedHalf++;
        }
      }
      countDisplay = formatHalfDaysFr(posedHalf);
      if (weExcluded > 0) notes.push(weExcluded + " jour(s) de week-end exclu(s).");
      if (feriesExcluded.length > 0) notes.push("Férié(s) exclu(s) : " + feriesExcluded.join(", ") + ".");
      if (jopHalf > 0) notes.push(formatHalfDaysFr(jopHalf) + " de repos JOP préservé(s).");
      if (tpHalf > 0) notes.push(formatHalfDaysFr(tpHalf) + " de temps partiel préservé(s).");

      const localCheck = detectLocalConflicts(agent, debDay, finDay, creneau, rawMotif);
      if (localCheck.strictDuplicate) {
        alertBlocking = true;
        const rDup = localCheck.strictDuplicate;
        alertHtml = "<strong>Doublon détecté :</strong> une saisie identique (" + escapeHtml(rDup.Motif || rawMotif) + ") existe déjà.";
      } else if (localCheck.conflicts.length > 0) {
        const labels = localCheck.conflicts.map(c => escapeHtml(c.row.Motif || "Saisie"));
        if (localCheck.canReplaceAll) {
          alertHtml = "<strong>Chevauchement détecté :</strong> " + labels.join(", ") + ". Remplacement proposé à l'envoi.";
        } else {
          alertBlocking = true;
          alertHtml = "<strong>Absence validée existante :</strong> " + labels.join(", ") + ".";
        }
      }
    }

    const statutLabel = computeStatusLabel(
      currentTab === "conge" ? rawMotif : "",
      currentTab === "conge" ? "" : rawMotif,
      agent
    );
    const isWait = statutLabel.startsWith("En attente");

    summaryEmpty.classList.add("hidden");
    summaryBody.classList.remove("hidden");
    summaryBody.innerHTML =
      '<div class="summary-pill" style="background:' + escapeHtml(colors.bg) + ';color:' + escapeHtml(colors.fg) + ';border-color:' + escapeHtml(colors.bd) + ';">' +
        escapeHtml(displayLbl) +
      "</div>" +
      '<div class="summary-rows">' +
        '<div class="summary-row"><span class="summary-k">Agent</span><span class="summary-v">' + escapeHtml(agent) + "</span></div>" +
        '<div class="summary-row"><span class="summary-k">Période</span><span class="summary-v">' + escapeHtml(periode + " (" + creneau + ")") + "</span></div>" +
        '<div class="summary-row"><span class="summary-k">Volume</span><span class="summary-v">' + escapeHtml(countDisplay) + "</span></div>" +
        '<div class="summary-row"><span class="summary-k">Statut</span><span class="summary-v ' + (isWait ? "status-wait" : "status-ok") + '">' + escapeHtml(statutLabel) + "</span></div>" +
      "</div>" +
      (notes.length > 0
        ? '<div class="summary-notes">' + notes.map(n => "<div>" + escapeHtml(n) + "</div>").join("") + "</div>"
        : "");

    if (alertHtml) {
      liveConflictAlert.innerHTML = alertHtml;
      liveConflictAlert.classList.toggle("is-blocking", alertBlocking);
      liveConflictAlert.classList.remove("hidden");
    } else {
      liveConflictAlert.classList.add("hidden");
      liveConflictAlert.classList.remove("is-blocking");
      liveConflictAlert.innerHTML = "";
    }
  }

  function updateFormConditionalUI() {
    const debParsed = parseDate2027(dateDebutInput.value);
    const finParsed = parseDate2027(dateFinInput.value);
    const debDay = (debParsed && !debParsed.error) ? toDayNum(debParsed.ts) : null;
    const finDay = (finParsed && !finParsed.error) ? toDayNum(finParsed.ts) : null;

    const rawMotif = currentTab === "conge"
      ? motifCongeSelect.value.trim()
      : activiteSelect.value.trim();
    const normMotif = normalizeMotifCode(rawMotif);
    const hasWeOrJf = debDay !== null && periodHasWeOrHoliday(debDay, finDay, feriesMap);

    if (MOTIFS_WE_AUTO.has(normMotif)) {
      inclureWeBox.classList.add("hidden");
      inclureWeCheckbox.checked = false;
      hintWeAuto.classList.toggle("hidden", !hasWeOrJf);
    } else if (!hasWeOrJf || MOTIFS_SANS_INCLURE_WE.has(normMotif)) {
      inclureWeBox.classList.add("hidden");
      inclureWeCheckbox.checked = false;
      hintWeAuto.classList.add("hidden");
    } else {
      inclureWeBox.classList.remove("hidden");
      hintWeAuto.classList.add("hidden");
    }

    const showRecurrence = currentTab === "conge"
      && Boolean(motifCongeSelect.value)
      && motifCongeSelect.value !== CFG.caseVideCode;
    if (hintMultiJopTp) {
      const showPreservHint = currentTab === "conge"
        && !enableRecurrence.checked
        && debDay !== null && finDay !== null && finDay > debDay
        && ["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA"].includes(normMotif);
      hintMultiJopTp.classList.toggle("hidden", !showPreservHint);
    }
    recurrenceBox.classList.toggle("hidden", !showRecurrence);
    if (!showRecurrence) {
      enableRecurrence.checked = false;
      recurrenceDaysBox.classList.add("hidden");
      recurrencePreview.textContent = "";
      if (recurrenceEventsBox) {
        recurrenceEventsBox.classList.add("hidden");
        recurrenceEventsBox.innerHTML = "";
      }
    } else {
      recurrenceDaysBox.classList.toggle("hidden", !enableRecurrence.checked);
      if (enableRecurrence.checked) {
        if (!dateFinInput.value) {
          dateFinInput.value = detectDefaultYearEndIso(dateDebutInput.value, feriesMap);
        }
        const freq = recurrenceFreq ? recurrenceFreq.value : "weekly";
        if (recurrenceWeekdaysRow) {
          recurrenceWeekdaysRow.classList.toggle("hidden", freq !== "weekly");
        }
        if (freq === "weekly" && debDay !== null && dowCheckboxes.every(cb => !cb.checked)) {
          const wd = dayNumWeekday(debDay);
          const matchCb = dowCheckboxes.find(cb => Number(cb.value) === wd);
          if (matchCb) matchCb.checked = true;
        }
        const effFinParsed = parseDate2027(dateFinInput.value);
        const effFinDay = (effFinParsed && !effFinParsed.error) ? toDayNum(effFinParsed.ts) : debDay;
        const selectedDows = dowCheckboxes.filter(cb => cb.checked).map(cb => Number(cb.value));
        if (debDay === null) {
          recurrencePreview.textContent = "Choisissez le premier jour à poser ci-dessous.";
          if (recurrenceEventsBox) {
            recurrenceEventsBox.classList.add("hidden");
            recurrenceEventsBox.innerHTML = "";
          }
        } else if (freq === "weekly" && selectedDows.length === 0) {
          recurrencePreview.textContent = "Cochez au moins un jour de la semaine.";
          if (recurrenceEventsBox) {
            recurrenceEventsBox.classList.add("hidden");
            recurrenceEventsBox.innerHTML = "";
          }
        } else {
          const agent = getSelectedAgent();
          const creneau = creneauSelect.value || "Journée entière";
          const plan = planRecurrenceDates({
            agent, debDay, finDay: effFinDay, freq, selectedDows, creneau,
            agentCtx, feriesMap, demRows: demandesRows, planRows: [], evRows: eventsRows,
          });
          const validEvDays = new Set(plan.eventConflicts.map(e => e.day));
          includedEventDays = new Set(Array.from(includedEventDays).filter(d => validEvDays.has(d)));
          const totalReady = plan.readyDates.length + includedEventDays.size;
          const motifCode = motifCongeSelect.value.trim();
          recurrencePreview.textContent = totalReady + " date(s) de " + motifCode + " à créer (fériés, JOP, TP et saisies existantes ignorés).";
          if (recurrenceEventsBox) {
            if (plan.eventConflicts.length > 0) {
              recurrenceEventsBox.classList.remove("hidden");
              recurrenceEventsBox.innerHTML =
                '<div class="rec-events-title">Opérations collectives sur cette série — cochez les dates où poser malgré tout :</div>' +
                plan.eventConflicts.map(evc => {
                  const checked = includedEventDays.has(evc.day) ? " checked" : "";
                  return (
                    '<label class="rec-event-item">' +
                      '<input type="checkbox" class="rec-ev-cb" data-day="' + evc.day + '"' + checked + '>' +
                      '<span><strong>' + escapeHtml(evc.fr) + '</strong> — ' + escapeHtml(evc.label) + '</span>' +
                    '</label>'
                  );
                }).join("");
              recurrenceEventsBox.querySelectorAll(".rec-ev-cb").forEach((cb) => {
                cb.addEventListener("change", () => {
                  const dVal = Number(cb.getAttribute("data-day"));
                  if (cb.checked) includedEventDays.add(dVal);
                  else includedEventDays.delete(dVal);
                  updateFormConditionalUI();
                });
              });
            } else {
              recurrenceEventsBox.classList.add("hidden");
              recurrenceEventsBox.innerHTML = "";
            }
          }
        }
      } else {
        recurrencePreview.textContent = "";
        if (recurrenceEventsBox) {
          recurrenceEventsBox.classList.add("hidden");
          recurrenceEventsBox.innerHTML = "";
        }
      }
    }

    btnSubmit.textContent = editingDemandId !== null
      ? "Enregistrer les modifications"
      : "Enregistrer";
    renderLiveSummary();
  }

  function setTab(tab) {
    currentTab = tab === "activite" ? "activite" : "conge";
    const isC = currentTab === "conge";
    const isA = currentTab === "activite";
    tabConge.classList.toggle("active", isC);
    tabActivite.classList.toggle("active", isA);
    tabConge.setAttribute("aria-selected", String(isC));
    tabActivite.setAttribute("aria-selected", String(isA));
    panelConge.classList.toggle("hidden", !isC);
    panelActivite.classList.toggle("hidden", !isA);
    commentaireInput.placeholder = isA
      ? "Détail de l'activité (lieu, dossier, objet...)..."
      : "Précision facultative...";
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  }

  function renderRecap(data) {
    const isWait = data.statut.startsWith("En attente");
    const periode = data.finLabel && data.finLabel !== data.debutLabel
      ? data.debutLabel + " au " + data.finLabel
      : data.debutLabel;
    let extraRows = "";
    if (data.recurrenceSummary) {
      const rs = data.recurrenceSummary;
      const unitLbl = data.creneau === "Journée entière" ? " journée(s)" : " demi-journée(s)";
      extraRows += '<div class="recap-row"><span class="recap-k">Dates créées</span><span class="recap-v">' + escapeHtml(String(rs.createdCount) + unitLbl) + "</span></div>";
      if (rs.skipped.feries.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Fériés ignorés</span><span class="recap-v">' + escapeHtml(rs.skipped.feries.join(", ")) + "</span></div>";
      }
      if (rs.skipped.jop.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">JOP préservés</span><span class="recap-v">' + escapeHtml(rs.skipped.jop.join(", ")) + "</span></div>";
      }
      if (rs.skipped.tp && rs.skipped.tp.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Temps partiel préservé</span><span class="recap-v">' + escapeHtml(rs.skipped.tp.join(", ")) + "</span></div>";
      }
      if (rs.skipped.existants.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Déjà saisis</span><span class="recap-v">' + escapeHtml(rs.skipped.existants.join(", ")) + "</span></div>";
      }
      if (rs.skipped.evenements.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Événements</span><span class="recap-v">' + escapeHtml(rs.skipped.evenements.join(", ")) + "</span></div>";
      }
    }
    recapBox.innerHTML =
      '<div class="recap-row"><span class="recap-k">Agent</span><span class="recap-v">' + escapeHtml(data.agent) + "</span></div>" +
      '<div class="recap-row"><span class="recap-k">Période</span><span class="recap-v">' + escapeHtml(periode + " (" + data.creneau + ")") + "</span></div>" +
      '<div class="recap-row"><span class="recap-k">Saisie</span><span class="recap-v">' + escapeHtml(data.motifDisplay) + "</span></div>" +
      extraRows +
      (data.commentaire
        ? '<div class="recap-row"><span class="recap-k">Précisions</span><span class="recap-v">' + escapeHtml(data.commentaire) + "</span></div>"
        : "") +
      '<div class="recap-row"><span class="recap-k">Statut</span><span class="recap-v ' + (isWait ? "status-wait" : "status-ok") + '">' + escapeHtml(data.statut) + "</span></div>";
  }

  async function submitActionsAndShowRecap(actions, recapData) {
    const keptAgent = getSelectedAgent();
    persistCurrentScrollAnchor({ lockForSubmit: true });
    try {
      await grist.docApi.applyUserActions(actions);
    } catch (err) {
      pendingSubmitScrollAnchor = null;
      throw err;
    }
    cancelEditDemand();
    closePresenceExcepPanel();
    clearConflictBox();
    showError(null);
    if (confirmTitle) {
      confirmTitle.textContent = recapData.confirmTitle || "Enregistrement effectué avec succès.";
    }
    renderRecap(recapData);
    confirmBanner.classList.remove("hidden");

    commentaireInput.value = "";
    creneauSelect.value = "Journée entière";
    motifCongeSelect.value = "";
    activiteSelect.value = "";
    enableRecurrence.checked = false;
    if (recurrenceFreq) recurrenceFreq.value = "weekly";
    includedEventDays = new Set();
    dowCheckboxes.forEach((cb) => { cb.checked = false; });
    inclureWeCheckbox.checked = false;
    if (!agentSelect.classList.contains("hidden") && keptAgent) {
      agentSelect.value = keptAgent;
    }

    syncCongesTilesUI();
    syncActiviteTilesUI();
    syncCreneauButtonsUI();
    updateFormConditionalUI();

    await Promise.all([refreshDemandsCache(), refreshPlanningTable()]);
    pendingSubmitScrollAnchor = null;
    if (refreshTimerId) clearTimeout(refreshTimerId);
    refreshTimerId = setTimeout(() => {
      refreshDemandsCache();
      refreshPlanningTable();
    }, 700);
  }

  function showConflictChoiceBox(payload) {
    pendingConflictPayload = payload;
    const itemsHtml = payload.conflicts.map(c => {
      const r = c.row;
      const d1 = dayNumToFr(c.rDeb);
      const d2 = dayNumToFr(c.rFin);
      const per = d2 !== d1 ? d1 + " → " + d2 : d1;
      const lbl = (r.Motif || "Saisie") + " (" + per + ", " + (r.Creneau || "Journée entière") + ", " + (r.Statut_Validation || "") + ")";
      return "<li>" + escapeHtml(lbl) + "</li>";
    }).join("");

    conflictBox.innerHTML =
      "<strong>Chevauchement détecté avec une saisie existante :</strong>" +
      '<ul class="conflict-list">' + itemsHtml + "</ul>" +
      (!payload.canReplaceAll
        ? '<p style="margin: 4px 0 8px;">Une ou plusieurs de ces absences sont déjà validées et ne peuvent pas être remplacées directement.</p>'
        : "") +
      '<div class="conflict-actions">' +
      (payload.canReplaceAll ? '<button type="button" id="btnReplaceConflict" class="btn-warn">Remplacer la saisie existante</button>' : "") +
      '<button type="button" id="btnCancelConflict" class="btn-secondary">Annuler</button>' +
      "</div>";
    conflictBox.style.display = "block";

    const btnReplace = document.getElementById("btnReplaceConflict");
    if (btnReplace) {
      btnReplace.addEventListener("click", async () => {
        if (!pendingConflictPayload) return;
        const p = pendingConflictPayload;
        btnSubmit.disabled = true;
        btnReplace.disabled = true;
        try {
          const acts = buildReplaceConflictActions(p.conflicts, p.debDay, p.finDay, p.creneau, p.newFields, agentCtx);
          await submitActionsAndShowRecap(acts, p.recapData);
        } catch (err) {
          showError(formatGristError(err));
        } finally {
          btnSubmit.disabled = false;
          btnReplace.disabled = false;
        }
      });
    }
    document.getElementById("btnCancelConflict").addEventListener("click", clearConflictBox);
  }

  filterButtons.forEach((btn) => {
    btn.addEventListener("click", () => {
      applyBrigadeFilter(btn.getAttribute("data-filter") || "all");
    });
  });

  selectMonth.addEventListener("change", () => {
    const val = selectMonth.value;
    if (!val) return;
    let target = planningMount.querySelector('[data-month-target="' + val + '"]:not(.pi-row-filtered)');
    if (!target) {
      const prefix = val.replace(/^month-/, "") + "-";
      target = planningMount.querySelector('tbody tr[data-date^="' + prefix + '"]:not(.pi-row-filtered)');
    }
    if (target && typeof target.scrollIntoView === "function") {
      target.scrollIntoView({ behavior: "smooth", block: "start" });
    }
  });

  btnToday.addEventListener("click", () => {
    navigateToToday({ silent: false });
    persistCurrentScrollAnchor();
  });

  if (piNavToastAction) {
    piNavToastAction.addEventListener("click", () => {
      const fn = navToastActionHandler;
      hideNavToast();
      if (typeof fn === "function") fn();
    });
  }

  if (piNavToastClose) {
    piNavToastClose.addEventListener("click", hideNavToast);
  }

  if (btnResetFilters) {
    btnResetFilters.addEventListener("click", resetColumnFilters);
  }

  btnRefresh.addEventListener("click", async () => {
    if (isReadOnlyViewer()) {
      await refreshPlanningTable();
      return;
    }
    await Promise.all([refreshDemandsCache(), refreshEventsCache(), refreshPlanningTable()]);
  });

  btnOpenDrawer.addEventListener("click", openDrawerGeneric);
  btnCloseDrawer.addEventListener("click", closeDrawer);
  btnCloseConfirm.addEventListener("click", () => confirmBanner.classList.add("hidden"));

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && saisieDrawer.classList.contains("open")) {
      closeDrawer();
    }
  });

  planningMount.addEventListener("mousedown", (ev) => {
    if (!ev.shiftKey && !pickingRangeEnd) return;
    if (ev.target.closest("td.col-agent.cell-editable, td.col-ops.cell-ops-editable")) {
      ev.preventDefault();
    }
  });

  planningMount.addEventListener("click", (ev) => {
    if (isReadOnlyViewer()) return;
    const sel = window.getSelection ? String(window.getSelection() || "") : "";
    if (!ev.shiftKey && !pickingRangeEnd && sel.trim().length > 0) return;
    const tdAgent = ev.target.closest("td.col-agent.cell-editable");
    if (tdAgent) {
      const clickedIso = tdAgent.dataset.date || "";
      const clickedAgent = tdAgent.dataset.agent || "";
      const canExtend = saisieDrawer.classList.contains("open")
        && drawerMode === "agent"
        && (ev.shiftKey || pickingRangeEnd)
        && selectionState
        && selectionState.mode === "agent"
        && selectionState.agent === clickedAgent
        && selectionState.startIso
        && clickedIso;
      if (canExtend) {
        const s = clickedIso < selectionState.startIso ? clickedIso : selectionState.startIso;
        const e = clickedIso < selectionState.startIso ? selectionState.startIso : clickedIso;
        dateDebutInput.value = s;
        dateFinInput.value = s === e ? "" : e;
        selectionState = { mode: "agent", agent: clickedAgent, startIso: s, endIso: s === e ? null : e };
        setPickingRangeEnd(false);
        if (window.getSelection) {
          try { window.getSelection().removeAllRanges(); } catch (_) {}
        }
        refreshGridSelectionHighlight();
        drawerSubtitle.textContent = formatIsoRangeSubtitle(s, s === e ? null : e, getSelectedAgent() || clickedAgent);
        renderAgentDayEvents();
        renderExistingDemands();
        clearConflictBox();
        showError(null);
        updateFormConditionalUI();
        return;
      }
      setPickingRangeEnd(false);
      openDrawerForCell(tdAgent);
      return;
    }
    const tdOps = ev.target.closest("td.col-ops.cell-ops-editable");
    if (tdOps && agentCtx.isManager) {
      const clickedIso = tdOps.dataset.date || "";
      const canExtendOps = saisieDrawer.classList.contains("open")
        && drawerMode === "event"
        && (ev.shiftKey || pickingRangeEnd)
        && selectionState
        && selectionState.mode === "event"
        && selectionState.startIso
        && clickedIso;
      if (canExtendOps) {
        const s = clickedIso < selectionState.startIso ? clickedIso : selectionState.startIso;
        const e = clickedIso < selectionState.startIso ? selectionState.startIso : clickedIso;
        evDateDebutInput.value = s;
        evDateFinInput.value = s === e ? "" : e;
        selectionState = { mode: "event", agent: null, startIso: s, endIso: s === e ? null : e };
        setPickingRangeEnd(false);
        if (window.getSelection) {
          try { window.getSelection().removeAllRanges(); } catch (_) {}
        }
        refreshGridSelectionHighlight();
        drawerSubtitle.textContent = formatIsoRangeSubtitle(s, s === e ? null : e, "Événements collectifs");
        renderExistingEvents();
        showError(null);
        return;
      }
      setPickingRangeEnd(false);
      openDrawerForOpsCell(tdOps);
    }
  });

  btnPickRangeEnd.addEventListener("click", () => {
    if (!selectionState || selectionState.mode !== "agent") {
      const agent = getSelectedAgent();
      if (dateDebutInput.value && agent) {
        selectionState = { mode: "agent", agent, startIso: dateDebutInput.value, endIso: dateFinInput.value || null };
      } else {
        showError("Sélectionnez d'abord une date de début sur la grille ou dans le champ.");
        return;
      }
    }
    setPickingRangeEnd(!pickingRangeEnd);
  });

  btnEvPickRangeEnd.addEventListener("click", () => {
    if (!selectionState || selectionState.mode !== "event") {
      if (evDateDebutInput.value) {
        selectionState = { mode: "event", agent: null, startIso: evDateDebutInput.value, endIso: evDateFinInput.value || null };
      } else {
        showError("Sélectionnez d'abord une date de début.");
        return;
      }
    }
    setPickingRangeEnd(!pickingRangeEnd);
  });

  btnCancelEditDemand.addEventListener("click", () => {
    cancelEditDemand();
    showError(null);
    clearConflictBox();
  });

  btnCancelEditEvent.addEventListener("click", () => {
    cancelEditEvent();
    showError(null);
  });

  if (papManagerSection) {
    papManagerSection.addEventListener("click", async (ev) => {
      const btn = ev.target.closest("button[data-pap-action]");
      if (!btn || papActionBusy || !Boolean(agentCtx.isManager)) return;
      const action = btn.dataset.papAction;
      const debIso = String(dateDebutInput.value || "").trim();
      const debParsed = parseDate2027(debIso);
      const debDay = (debParsed && !debParsed.error) ? toDayNum(debParsed.ts) : null;
      if (debDay === null) return;

      papActionBusy = true;
      btn.disabled = true;
      showError(null);
      try {
        if (action === "add-current") {
          const selAgent = getSelectedAgent();
          if (!selAgent) return;
          const dayPapRows = papRows.filter(r => toDayNum(r.Date) === debDay);
          if (dayPapRows.length >= 2) {
            showError("Limite atteinte : 2 agents PAP maximum par journée.");
            return;
          }
          if (dayPapRows.some(r => String(r.Agent || "").trim() === selAgent)) {
            showError(selAgent + " est déjà désigné PAP sur cette journée.");
            return;
          }
          const agRow = (agentCtx.agentRows || []).find(a => a && a.Nom === selAgent);
          const agCode = agRow && agRow.Code ? String(agRow.Code) : "";
          const fields = {
            Date: debParsed.ts,
            Agent: selAgent,
            Code_Agent: agCode,
            Commentaire: "",
            Designe_Par: agentCtx.connectedAgent || "",
            Date_Saisie: Math.floor(Date.now() / 1000),
          };
          persistCurrentScrollAnchor({ lockForSubmit: true });
          await grist.docApi.applyUserActions([["AddRecord", "Permanences_PAP", null, fields]]);
          await Promise.all([refreshPapCache(), refreshPlanningTable()]);
          pendingSubmitScrollAnchor = null;
          if (refreshTimerId) clearTimeout(refreshTimerId);
          refreshTimerId = setTimeout(() => {
            refreshPapCache();
            refreshPlanningTable();
          }, 700);
          if (confirmTitle) {
            confirmTitle.textContent = "PAP désigné pour le " + debParsed.label + ".";
          }
          renderRecap({
            agent: selAgent,
            debutLabel: debParsed.label,
            finLabel: null,
            creneau: "Journée entière",
            motifDisplay: "Prêt à partir (PAP)",
            commentaire: "",
            statut: "Désigné PAP",
          });
          confirmBanner.classList.remove("hidden");
        } else if (action === "remove" || action === "remove-current") {
          const papId = Number(btn.dataset.papId);
          if (!papId) return;
          const removedRow = papRows.find(r => Number(r.id) === papId);
          const removedAgent = removedRow
            ? String(removedRow.Agent || removedRow.Code_Agent || "").trim()
            : (getSelectedAgent() || "-");
          persistCurrentScrollAnchor({ lockForSubmit: true });
          await grist.docApi.applyUserActions([["RemoveRecord", "Permanences_PAP", papId]]);
          await Promise.all([refreshPapCache(), refreshPlanningTable()]);
          pendingSubmitScrollAnchor = null;
          if (refreshTimerId) clearTimeout(refreshTimerId);
          refreshTimerId = setTimeout(() => {
            refreshPapCache();
            refreshPlanningTable();
          }, 700);
          if (confirmTitle) {
            confirmTitle.textContent = "Désignation PAP retirée pour le " + debParsed.label + ".";
          }
          renderRecap({
            agent: removedAgent || "-",
            debutLabel: debParsed.label,
            finLabel: null,
            creneau: "Journée entière",
            motifDisplay: "Prêt à partir (PAP)",
            commentaire: "",
            statut: "Retiré",
          });
          confirmBanner.classList.remove("hidden");
        }
      } catch (err) {
        pendingSubmitScrollAnchor = null;
        showError("Impossible de mettre à jour le PAP : " + formatGristError(err));
      } finally {
        papActionBusy = false;
        renderPapSection();
      }
    });
  }

  existingDemandsList.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("button[data-exist-action]");
    if (!btn) return;
    const action = btn.dataset.existAction;
    const rid = Number(btn.dataset.id);
    const row = demandesRows.find(r => r.id === rid);
    if (!row) return;

    showError(null);
    clearConflictBox();
    if (action === "edit") {
      startEditDemand(row);
      return;
    }
    if (action === "ask-del") {
      confirmDeleteDemandId = rid;
      refusingDemandId = null;
      refusingDemandAction = null;
      renderExistingDemands();
      return;
    }
    if (action === "cancel-del") {
      confirmDeleteDemandId = null;
      renderExistingDemands();
      return;
    }
    if (action === "arb-ask-refuse" || action === "arb-ask-confirm-annul") {
      if (!agentCtx.isManager || arbitratingDemandId !== null) return;
      confirmDeleteDemandId = null;
      refusingDemandId = rid;
      refusingDemandAction = action === "arb-ask-confirm-annul" ? "confirm-annul" : "refuse";
      renderExistingDemands();
      const inp = existingDemandsList.querySelector('input[data-refus-input-id="' + rid + '"]');
      if (inp) inp.focus();
      return;
    }
    if (action === "cancel-refuse") {
      refusingDemandId = null;
      refusingDemandAction = null;
      renderExistingDemands();
      return;
    }
    if (action === "arb-validate" || action === "submit-refuse" || action === "submit-confirm-annul" || action === "arb-keep-leave") {
      if (!agentCtx.isManager || arbitratingDemandId !== null) return;
      const inp = existingDemandsList.querySelector('input[data-refus-input-id="' + rid + '"]');
      const motifText = inp ? String(inp.value || "").trim() : "";
      let newFields;
      let recapStatut;
      let confirmTitleText;
      if (action === "arb-validate") {
        newFields = { Statut_Validation: "Validée", Motif_Refus: "", Annulation_Demandee: false };
        recapStatut = "Validée";
        confirmTitleText = "Demande validée avec succès.";
      } else if (action === "submit-refuse") {
        newFields = { Statut_Validation: "Refusée", Motif_Refus: motifText, Annulation_Demandee: false };
        recapStatut = "Refusée";
        confirmTitleText = "Demande refusée.";
      } else if (action === "submit-confirm-annul") {
        newFields = {
          Statut_Validation: "Refusée",
          Annulation_Demandee: false,
          Motif_Refus: motifText || "Annulation confirmée à la demande de l'agent",
        };
        recapStatut = "Annulation confirmée";
        confirmTitleText = "Annulation confirmée.";
      } else {
        newFields = { Annulation_Demandee: false };
        recapStatut = "Congé maintenu";
        confirmTitleText = "Demande maintenue (annulation refusée).";
      }

      arbitratingDemandId = rid;
      renderExistingDemands();
      try {
        persistCurrentScrollAnchor({ lockForSubmit: true });
        await grist.docApi.applyUserActions([["UpdateRecord", "Demandes_Periodes", rid, newFields]]);
        refusingDemandId = null;
        refusingDemandAction = null;
        if (editingDemandId === rid) cancelEditDemand();
        if (confirmTitle) {
          confirmTitle.textContent = confirmTitleText;
        }
        renderRecap({
          agent: row.Agent,
          debutLabel: formatRecordPeriode(row),
          finLabel: null,
          creneau: row.Creneau || "Journée entière",
          motifDisplay: row.Motif || row.Motif_Conge || row.Activite_Libre || "Saisie",
          commentaire: motifText ? ("Motif : " + motifText) : "",
          statut: recapStatut,
        });
        confirmBanner.classList.remove("hidden");
        await Promise.all([refreshDemandsCache(), refreshPlanningTable()]);
        pendingSubmitScrollAnchor = null;
        if (refreshTimerId) clearTimeout(refreshTimerId);
        refreshTimerId = setTimeout(() => {
          refreshDemandsCache();
          refreshPlanningTable();
        }, 700);
      } catch (err) {
        pendingSubmitScrollAnchor = null;
        showError(formatGristError(err));
      } finally {
        arbitratingDemandId = null;
        renderExistingDemands();
      }
      return;
    }
    if (action === "confirm-del") {
      btn.disabled = true;
      try {
        persistCurrentScrollAnchor({ lockForSubmit: true });
        await grist.docApi.applyUserActions([["RemoveRecord", "Demandes_Periodes", rid]]);
        confirmDeleteDemandId = null;
        if (editingDemandId === rid) cancelEditDemand();
        renderRecap({
          agent: row.Agent,
          debutLabel: formatRecordPeriode(row),
          finLabel: null,
          creneau: row.Creneau || "Journée entière",
          motifDisplay: (row.Motif || row.Motif_Conge || row.Activite_Libre || "Saisie") + " (supprimée)",
          commentaire: "",
          statut: "Supprimée",
        });
        confirmBanner.classList.remove("hidden");
        await Promise.all([refreshDemandsCache(), refreshPlanningTable()]);
        pendingSubmitScrollAnchor = null;
        if (refreshTimerId) clearTimeout(refreshTimerId);
        refreshTimerId = setTimeout(() => {
          refreshDemandsCache();
          refreshPlanningTable();
        }, 700);
      } catch (err) {
        pendingSubmitScrollAnchor = null;
        showError(formatGristError(err));
      }
      return;
    }
    if (action === "ask-annul" || action === "cancel-annul") {
      btn.disabled = true;
      const nextVal = action === "ask-annul";
      try {
        persistCurrentScrollAnchor({ lockForSubmit: true });
        await grist.docApi.applyUserActions([["UpdateRecord", "Demandes_Periodes", rid, { Annulation_Demandee: nextVal }]]);
        renderRecap({
          agent: row.Agent,
          debutLabel: formatRecordPeriode(row),
          finLabel: null,
          creneau: row.Creneau || "Journée entière",
          motifDisplay: row.Motif || row.Motif_Conge || row.Activite_Libre || "Saisie",
          commentaire: "",
          statut: nextVal ? "En attente d'annulation" : "Validée (annulation retirée)",
        });
        confirmBanner.classList.remove("hidden");
        await Promise.all([refreshDemandsCache(), refreshPlanningTable()]);
        pendingSubmitScrollAnchor = null;
        if (refreshTimerId) clearTimeout(refreshTimerId);
        refreshTimerId = setTimeout(() => {
          refreshDemandsCache();
          refreshPlanningTable();
        }, 700);
      } catch (err) {
        pendingSubmitScrollAnchor = null;
        showError(formatGristError(err));
      }
    }
  });

  agentDayEventsList.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("button[data-agent-ev-action]");
    if (!btn || eventJoinBusy) return;
    const action = btn.dataset.agentEvAction;
    const evId = Number(btn.dataset.id);
    if (!evId || (action !== "join" && action !== "leave")) return;
    btn.disabled = true;
    try {
      await executeAgentEventMembershipChange(evId, action);
    } finally {
      if (btn.isConnected) btn.disabled = false;
    }
  });

  existingEventsList.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("button[data-ev-action]");
    if (!btn) return;
    const action = btn.dataset.evAction;
    const evId = Number(btn.dataset.id);
    const evRow = eventsRows.find(r => r.id === evId);
    if (!evRow) return;

    showError(null);
    if (action === "ev-edit") {
      startEditEvent(evRow);
      return;
    }
    if (action === "ev-ask-del") {
      confirmDeleteEventId = evId;
      renderExistingEvents();
      return;
    }
    if (action === "ev-cancel-del") {
      confirmDeleteEventId = null;
      renderExistingEvents();
      return;
    }
    if (action === "ev-confirm-del") {
      btn.disabled = true;
      try {
        persistCurrentScrollAnchor({ lockForSubmit: true });
        await grist.docApi.applyUserActions([["RemoveRecord", "Evenements_Collectifs", evId]]);
        confirmDeleteEventId = null;
        if (editingEventId === evId) cancelEditEvent();
        renderRecap({
          agent: evRow.Tout_Le_Service ? "Tout le service" : (extractGristAgentsList(evRow.Agents_Concernes).join(", ") || "Événement"),
          debutLabel: formatRecordPeriode(evRow),
          finLabel: null,
          creneau: evRow.Creneau || "Journée entière",
          motifDisplay: (evRow.Intitule || typesMap.get(String(evRow.Type_Evenement)) || "Événement") + " (supprimé)",
          commentaire: "",
          statut: "Supprimé",
        });
        confirmBanner.classList.remove("hidden");
        await Promise.all([refreshEventsCache(), refreshPlanningTable()]);
        pendingSubmitScrollAnchor = null;
        if (refreshTimerId) clearTimeout(refreshTimerId);
        refreshTimerId = setTimeout(() => {
          refreshEventsCache();
          refreshPlanningTable();
        }, 700);
      } catch (err) {
        pendingSubmitScrollAnchor = null;
        showError(formatGristError(err));
      }
    }
  });

  evToutLeServiceCheckbox.addEventListener("change", () => {
    evAgentsGrid.classList.toggle("disabled", evToutLeServiceCheckbox.checked);
  });

  [evDateDebutInput, evDateFinInput].forEach((el) => {
    const syncEvPeriod = () => {
      if (drawerMode === "event") {
        selectionState = evDateDebutInput.value
          ? { mode: "event", agent: null, startIso: evDateDebutInput.value, endIso: evDateFinInput.value || null }
          : null;
        refreshGridSelectionHighlight();
        renderExistingEvents();
      }
    };
    el.addEventListener("input", syncEvPeriod);
    el.addEventListener("change", () => { showError(null); syncEvPeriod(); });
  });

  eventForm.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    showError(null);
    if (!agentCtx.isManager) {
      showError("Action réservée aux gestionnaires.");
      return;
    }
    const typeId = Number(evTypeSelect.value);
    if (!evTypeSelect.value || isNaN(typeId)) {
      showError("Veuillez sélectionner un type d'événement.");
      return;
    }
    const intitule = evIntituleInput.value.trim();
    if (!intitule) {
      showError("Veuillez saisir un intitulé ou une description.");
      return;
    }
    const deb = parseDate2027(evDateDebutInput.value);
    if (!deb) {
      showError("Veuillez renseigner une date de début en 2027.");
      return;
    }
    if (deb.error) {
      showError(deb.error);
      return;
    }
    let fin = null;
    if (evDateFinInput.value) {
      fin = parseDate2027(evDateFinInput.value);
      if (fin.error) {
        showError(fin.error);
        return;
      }
      if (fin.ts < deb.ts) {
        showError("La date de fin ne peut pas être antérieure à la date de début.");
        return;
      }
    }
    const creneau = evCreneauSelect.value || "Journée entière";
    const allService = evToutLeServiceCheckbox.checked;
    const selectedAgents = allService
      ? []
      : Array.from(evAgentsGrid.querySelectorAll(".ev-agent-cb:checked")).map(cb => cb.value);

    const fields = {
      Type_Evenement: typeId,
      Intitule: intitule,
      Date_Debut: deb.ts,
      Date_Fin: fin ? fin.ts : null,
      Creneau: creneau,
      Tout_Le_Service: allService,
      Agents_Concernes: selectedAgents.length > 0 ? ["L", ...selectedAgents] : null,
    };

    const wasEditingId = editingEventId;
    btnSubmitEvent.disabled = true;
    btnSubmitEvent.textContent = "Enregistrement...";
    try {
      const action = wasEditingId !== null
        ? ["UpdateRecord", "Evenements_Collectifs", wasEditingId, fields]
        : ["AddRecord", "Evenements_Collectifs", null, fields];
      persistCurrentScrollAnchor({ lockForSubmit: true });
      await grist.docApi.applyUserActions([action]);
      cancelEditEvent();
      evIntituleInput.value = "";
      evCreneauSelect.value = "Journée entière";
      evToutLeServiceCheckbox.checked = false;
      renderEvAgentsCheckboxes([]);
      evAgentsGrid.classList.remove("disabled");

      const typeLabel = typesMap.get(String(typeId)) || "Événement";
      renderRecap({
        agent: allService ? "Tout le service" : (selectedAgents.length > 0 ? selectedAgents.join(", ") : "Non précisé"),
        debutLabel: deb.label,
        finLabel: fin ? fin.label : null,
        creneau,
        motifDisplay: typeLabel + " : " + intitule,
        commentaire: "",
        statut: wasEditingId !== null ? "Événement modifié" : "Événement enregistré",
      });
      confirmBanner.classList.remove("hidden");

      await Promise.all([refreshEventsCache(), refreshPlanningTable()]);
      pendingSubmitScrollAnchor = null;
      if (refreshTimerId) clearTimeout(refreshTimerId);
      refreshTimerId = setTimeout(() => {
        refreshEventsCache();
        refreshPlanningTable();
      }, 700);
    } catch (err) {
      pendingSubmitScrollAnchor = null;
      showError(formatGristError(err));
    } finally {
      btnSubmitEvent.disabled = false;
      btnSubmitEvent.textContent = editingEventId !== null ? "Enregistrer les modifications" : "Enregistrer l'événement";
    }
  });

  tabConge.addEventListener("click", () => setTab("conge"));
  tabActivite.addEventListener("click", () => setTab("activite"));

  if (btnOpenPresenceExcep) {
    btnOpenPresenceExcep.addEventListener("click", () => {
      if (!presenceExcepPanel) return;
      const willOpen = presenceExcepPanel.classList.contains("hidden");
      presenceExcepPanel.classList.toggle("hidden", !willOpen);
      if (willOpen) {
        const agent = getSelectedAgent();
        const bounds = getSelectedPeriodBounds(dateDebutInput, dateFinInput);
        const ctx = getPresenceExceptionnelleContext(agent, bounds);
        presenceExcepCreneau = ctx.defaultCreneau;
        syncPresenceExcepCreneauUI();
        clearConflictBox();
        showError(null);
      }
    });
  }
  if (presenceExcepCreneauGroup) {
    presenceExcepCreneauGroup.addEventListener("click", (ev) => {
      const btn = ev.target.closest(".creneau-btn[data-pe-creneau]");
      if (!btn) return;
      presenceExcepCreneau = btn.dataset.peCreneau;
      syncPresenceExcepCreneauUI();
    });
  }
  if (btnCancelPresenceExcep) {
    btnCancelPresenceExcep.addEventListener("click", () => {
      closePresenceExcepPanel();
    });
  }
  if (btnSubmitPresenceExcep) {
    btnSubmitPresenceExcep.addEventListener("click", async () => {
      clearConflictBox();
      showError(null);
      const agent = getSelectedAgent();
      if (!agent) {
        showError("Veuillez sélectionner un agent.");
        return;
      }
      const deb = parseDate2027(dateDebutInput.value);
      if (!deb || deb.error) {
        showError((deb && deb.error) || "Veuillez renseigner une date de début valide.");
        return;
      }
      let fin = null;
      if (dateFinInput.value) {
        fin = parseDate2027(dateFinInput.value);
        if (fin.error) {
          showError(fin.error);
          return;
        }
        if (fin.ts < deb.ts) {
          showError("La date de fin ne peut pas être antérieure à la date de début.");
          return;
        }
      }
      const creneau = presenceExcepCreneau || "Journée entière";
      const commentaire = presenceExcepComment ? presenceExcepComment.value.trim() : "";
      btnSubmitPresenceExcep.disabled = true;
      btnSubmitPresenceExcep.textContent = "Enregistrement...";
      try {
        const actions = await buildCaseVideActions(
          agent,
          deb.ts,
          fin ? fin.ts : null,
          creneau,
          false,
          commentaire,
          agentCtx,
          feriesMap
        );
        await submitActionsAndShowRecap(actions, {
          agent,
          debutLabel: deb.label,
          finLabel: fin ? fin.label : null,
          creneau,
          motifDisplay: "Présence exceptionnelle (retour à présent)",
          commentaire,
          statut: "Validée automatiquement",
          confirmTitle: "Présence exceptionnelle enregistrée sur ce créneau.",
        });
      } catch (err) {
        showError(formatGristError(err));
      } finally {
        btnSubmitPresenceExcep.disabled = false;
        btnSubmitPresenceExcep.textContent = "Confirmer la présence";
      }
    });
  }

  congeTilesGrid.addEventListener("click", (ev) => {
    const btn = ev.target.closest(".motif-tile[data-motif]");
    if (!btn) return;
    motifCongeSelect.value = btn.dataset.motif;
    syncCongesTilesUI();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });

  activiteTilesGrid.addEventListener("click", (ev) => {
    const btn = ev.target.closest(".motif-tile[data-activite]");
    if (!btn) return;
    activiteSelect.value = btn.dataset.activite;
    syncActiviteTilesUI();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });

  creneauGroup.addEventListener("click", (ev) => {
    const btn = ev.target.closest(".creneau-btn[data-creneau]");
    if (!btn) return;
    creneauSelect.value = btn.dataset.creneau;
    syncCreneauButtonsUI();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });

  activiteFilterInput.addEventListener("input", applyActiviteFilter);
  agentSelect.addEventListener("change", () => {
    const ag = getSelectedAgent();
    drawerSubtitle.textContent = ag || "Sélectionnez un agent.";
    if (drawerMode === "agent") {
      selectionState = (dateDebutInput.value && ag)
        ? { mode: "agent", agent: ag, startIso: dateDebutInput.value, endIso: dateFinInput.value || null }
        : null;
      refreshGridSelectionHighlight();
      renderAgentDayEvents();
      renderExistingDemands();
    }
    if (saisieDrawer.classList.contains("open") && drawerMode === "agent" && ag) {
      ensureAgentColumnVisible(ag);
    }
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });
  [dateDebutInput, dateFinInput].forEach((el) => {
    const syncAgentPeriod = () => {
      if (drawerMode === "agent") {
        const ag = getSelectedAgent();
        selectionState = (dateDebutInput.value && ag)
          ? { mode: "agent", agent: ag, startIso: dateDebutInput.value, endIso: dateFinInput.value || null }
          : null;
        refreshGridSelectionHighlight();
        renderAgentDayEvents();
        renderExistingDemands();
      }
      clearConflictBox();
      updateFormConditionalUI();
    };
    el.addEventListener("input", syncAgentPeriod);
    el.addEventListener("change", () => { showError(null); syncAgentPeriod(); });
  });
  [enableRecurrence, recurrenceFreq, inclureWeCheckbox, ...dowCheckboxes].forEach((el) => {
    if (!el) return;
    el.addEventListener("change", () => { clearConflictBox(); showError(null); updateFormConditionalUI(); });
  });

  drawerForm.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    clearConflictBox();
    showError(null);

    const agent = getSelectedAgent();
    if (!agent) {
      showError("Veuillez sélectionner un agent.");
      return;
    }
    const deb = parseDate2027(dateDebutInput.value);
    if (!deb) {
      showError("Veuillez renseigner une date de début en 2027.");
      return;
    }
    if (deb.error) {
      showError(deb.error);
      return;
    }
    const finRaw = dateFinInput.value;
    let fin = null;
    if (finRaw) {
      fin = parseDate2027(finRaw);
      if (fin.error) {
        showError(fin.error);
        return;
      }
      if (fin.ts < deb.ts) {
        showError("La date de fin ne peut pas être antérieure à la date de début.");
        return;
      }
    }

    const creneau = creneauSelect.value || "Journée entière";
    let motifConge = "";
    let activiteLibre = "";
    let isCaseVide = false;
    if (currentTab === "conge") {
      motifConge = motifCongeSelect.value.trim();
      if (!motifConge) {
        showError("Veuillez choisir un motif dans la liste.");
        return;
      }
      isCaseVide = motifConge === CFG.caseVideCode;
    } else if (currentTab === "activite") {
      activiteLibre = activiteSelect.value.trim();
      if (!activiteLibre) {
        showError("Veuillez choisir une activité dans la liste.");
        return;
      }
      isCaseVide = activiteLibre === CFG.caseVideCode;
    } else {
      isCaseVide = true;
    }

    const inclureWe = inclureWeCheckbox.checked;
    const commentaire = commentaireInput.value.trim();
    if (isCaseVide) {
      motifConge = "";
      activiteLibre = CFG.caseVideCode;
    }

    const debDay = toDayNum(deb.ts);
    const finDay = fin ? toDayNum(fin.ts) : debDay;
    const normMotif = normalizeMotifCode(motifConge || activiteLibre);
    const isRecurrenceMode = currentTab === "conge"
      && Boolean(motifConge)
      && motifConge !== CFG.caseVideCode
      && enableRecurrence.checked;

    if (isRecurrenceMode) {
      const freq = recurrenceFreq ? recurrenceFreq.value : "weekly";
      const selectedDows = dowCheckboxes.filter(cb => cb.checked).map(cb => Number(cb.value));
      if (freq === "weekly" && selectedDows.length === 0) {
        showError("Veuillez cocher au moins un jour de la semaine pour la récurrence.");
        return;
      }
      const effFinIso = dateFinInput.value || detectDefaultYearEndIso(dateDebutInput.value, feriesMap);
      const effFin = fin || parseDate2027(effFinIso);
      const effFinDay = (effFin && !effFin.error) ? toDayNum(effFin.ts) : finDay;
      btnSubmit.disabled = true;
      btnSubmit.textContent = "Enregistrement...";
      try {
        const recRes = await buildRecurrenceActions(
          agent, debDay, effFinDay, selectedDows, creneau, motifConge, commentaire, agentCtx, feriesMap,
          { freq, includedEventDays: Array.from(includedEventDays) }
        );
        if (recRes.actions.length === 0) {
          const details = [];
          if (recRes.skipped.feries.length) details.push(recRes.skipped.feries.length + " férié(s)");
          if (recRes.skipped.jop.length) details.push(recRes.skipped.jop.length + " JOP");
          if (recRes.skipped.tp && recRes.skipped.tp.length) details.push(recRes.skipped.tp.length + " TP");
          if (recRes.skipped.existants.length) details.push(recRes.skipped.existants.length + " déjà saisi(s)");
          if (recRes.skipped.evenements.length) details.push(recRes.skipped.evenements.length + " événement(s)");
          showError("Aucune date disponible pour " + motifConge + " sur cette période" + (details.length ? " (" + details.join(", ") + ")" : "") + ".");
          return;
        }
        const freqLbl = RECURRENCE_FREQ_LABELS[freq] || "récurrence";
        await submitActionsAndShowRecap(recRes.actions, {
          agent,
          debutLabel: deb.label,
          finLabel: effFin ? effFin.label : deb.label,
          creneau,
          motifDisplay: motifConge + " (" + freqLbl.toLowerCase() + ")",
          commentaire,
          statut: computeStatusLabel(motifConge, "", agent),
          recurrenceSummary: {
            createdCount: recRes.createdDates.length,
            skipped: recRes.skipped,
          },
        });
      } catch (err) {
        showError(formatGristError(err));
      } finally {
        btnSubmit.disabled = false;
        btnSubmit.textContent = "Enregistrer";
      }
      return;
    }

    if (!isCaseVide && !inclureWe && !MOTIFS_WE_AUTO.has(normMotif)) {
      const offCheck = periodAllWeOrHoliday(debDay, finDay, feriesMap);
      if (offCheck.allOff) {
        const detail = offCheck.holidayNames.length ? " (" + offCheck.holidayNames.join(", ") + ")" : "";
        showError("La période sélectionnée ne couvre que des week-ends ou jours fériés" + detail + ".");
        return;
      }
    }

    const newFields = {
      Agent: agent,
      Date_Debut: deb.ts,
      Date_Fin: fin ? fin.ts : null,
      Creneau: creneau,
      Motif_Conge: motifConge,
      Activite_Libre: activiteLibre,
      Inclure_WE_Feries: inclureWe,
      Commentaire: commentaire,
    };
    const recapData = {
      agent,
      debutLabel: deb.label,
      finLabel: fin ? fin.label : null,
      creneau,
      motifDisplay: isCaseVide ? "Présence exceptionnelle (retour à présent)" : (motifConge || activiteLibre),
      commentaire,
      statut: computeStatusLabel(motifConge, activiteLibre, agent),
    };

    btnSubmit.disabled = true;
    btnSubmit.textContent = "Vérification...";
    try {
      if (editingDemandId !== null) {
        const editId = editingDemandId;
        const editingRow = demandesRows.find(r => r.id === editId);
        if (!editingRow) {
          showError("La saisie en cours d'édition est introuvable.");
          return;
        }
        await refreshDemandsCache();
        if (!isCaseVide) {
          const overlap = demandesRows.find((r) => {
            if (r.id === editId || r.Agent !== editingRow.Agent || r.Statut_Validation === "Refusée" || r.Motif === CFG.caseVideCode) return false;
            const rDeb = toDayNum(r.Date_Debut);
            if (rDeb === null) return false;
            const rFin = toDayNum(r.Date_Fin) ?? rDeb;
            if (rFin < debDay || rDeb > finDay) return false;
            return creneauxOverlap(r.Creneau || "Journée entière", creneau);
          });
          if (overlap) {
            showError(
              "Cette période chevauche une autre saisie (" +
              (overlap.Motif || overlap.Motif_Conge || overlap.Activite_Libre || "Saisie") +
              ", " + formatRecordPeriode(overlap) + ")."
            );
            return;
          }
        }
        const commonFields = {
          Date_Debut: deb.ts,
          Date_Fin: fin ? fin.ts : null,
          Creneau: creneau,
          Motif_Conge: motifConge,
          Activite_Libre: activiteLibre,
          Inclure_WE_Feries: inclureWe,
          Commentaire: commentaire,
        };
        const wasConge = isCongesRowRecord(editingRow);
        const validationList = CFG.motifsValidation || CFG.congesValidation;
        const isNowConge = Boolean(normMotif && validationList.includes(normMotif));
        let editActions;
        if (wasConge !== isNowConge) {
          const cloned = Object.assign({ Agent: editingRow.Agent }, commonFields);
          if (editingRow.Date_de_saisie) cloned.Date_de_saisie = editingRow.Date_de_saisie;
          if (editingRow.Auteur_de_la_saisie) cloned.Auteur_de_la_saisie = editingRow.Auteur_de_la_saisie;
          editActions = [
            ["RemoveRecord", "Demandes_Periodes", editId],
            ["AddRecord", "Demandes_Periodes", null, cloned],
          ];
        } else {
          editActions = [["UpdateRecord", "Demandes_Periodes", editId, commonFields]];
        }
        btnSubmit.textContent = "Enregistrement...";
        await submitActionsAndShowRecap(editActions, recapData);
        return;
      }

      if (!isCaseVide) {
        const check = await inspectDemandesConflicts(agent, debDay, finDay, creneau, motifConge || activiteLibre, agentCtx);
        if (check.strictDuplicate) {
          const rDup = check.strictDuplicate;
          const dupDeb = dayNumToFr(toDayNum(rDup.Date_Debut));
          showError("Doublon détecté : une saisie identique (" + (rDup.Motif || recapData.motifDisplay) + " le " + dupDeb + ") existe déjà.");
          return;
        }
        if (check.conflicts.length > 0) {
          showConflictChoiceBox({
            conflicts: check.conflicts,
            canReplaceAll: check.canReplaceAll,
            debDay,
            finDay,
            creneau,
            newFields,
            recapData,
          });
          return;
        }
      }
      btnSubmit.textContent = "Enregistrement...";
      const actions = isCaseVide
        ? await buildCaseVideActions(agent, deb.ts, fin ? fin.ts : null, creneau, inclureWe, commentaire, agentCtx, feriesMap)
        : [["AddRecord", "Demandes_Periodes", null, newFields]];
      await submitActionsAndShowRecap(actions, recapData);
    } catch (err) {
      showError(formatGristError(err));
    } finally {
      btnSubmit.disabled = false;
      btnSubmit.textContent = editingDemandId !== null
        ? "Enregistrer les modifications"
        : "Enregistrer";
    }
  });

  grist.onRecords((records) => {
    if (!Array.isArray(records) || records.length === 0) return;
    const html = extractPlanningHtml(records[0]);
    if (html && html !== lastRawHtml) {
      mountPlanningHtml(html);
      if (!isReadOnlyViewer()) {
        refreshDemandsCache();
        refreshEventsCache();
        refreshPapCache();
      }
    }
  });

  (async function init() {
    const [ctx, feries, loadedTypes, loadedEvTypes, rawDem, rawEv, rawPap, rawPlan] = await Promise.all([
      loadAgentContext(CFG.fallbackAgents).catch(() => ({
        activeAgents: (CFG.fallbackAgents || []).slice(),
        connectedAgent: null,
        isManager: false,
        agentRows: [],
        validationCongesActive: true,
      })),
      loadFeries2027().catch(() => new Map()),
      refreshTypesSelect(activiteSelect, "-- Sélectionnez une activité --", false, false).catch(() => null),
      refreshTypesSelect(evTypeSelect, "-- Sélectionnez un type --", true, false).catch(() => null),
      grist.docApi.fetchTable("Demandes_Periodes").catch(() => null),
      grist.docApi.fetchTable("Evenements_Collectifs").catch(() => null),
      grist.docApi.fetchTable("Permanences_PAP").catch(() => null),
      grist.docApi.fetchTable("Planning_HTML").catch(() => null),
      loadPlanningYear().catch(() => null),
    ]);
    agentCtx = ctx;
    feriesMap = feries;
    if (loadedEvTypes) {
      typesMap = loadedEvTypes;
    }
    if (rawDem) {
      demandesRows = tableToRows(rawDem);
    }
    if (rawEv) {
      eventsRows = tableToRows(rawEv);
    }
    if (rawPap) {
      papRows = tableToRows(rawPap);
    }
    if (loadedTypes) {
      rebuildActiviteTilesFromSelect();
    }
    if (hintCongeLibre) {
      hintCongeLibre.classList.toggle("hidden", agentCtx.validationCongesActive !== false);
    }
    updateContextBadge();
    applyAgentField();
    renderEvAgentsCheckboxes([]);
    syncCongesTilesUI();
    syncActiviteTilesUI();
    syncCreneauButtonsUI();
    updateFormConditionalUI();

    if (rawPlan) {
      const planRows = tableToRows(rawPlan);
      const initialHtml = planRows.length > 0 ? extractPlanningHtml(planRows[0]) : "";
      if (initialHtml && initialHtml !== lastRawHtml) {
        mountPlanningHtml(initialHtml);
      }
    }
    decorateEditableCells();
    renderPendingBadges();
  })();
})();
"""
    js_code = (
        js_template
        .replace("__CFG_JSON__", cfg_json)
        .replace("__COMMON_JS_HELPERS__", COMMON_JS_HELPERS.strip())
    )
    return {
        "_html": html_doc,
        "_js": js_code.strip(),
    }
