# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur des formulaires HTML compacts intégrés dans Grist via Custom Widget Builder."""

import html
import json
import unicodedata

CUSTOM_WIDGET_BUILDER_URL = "https://gristlabs.github.io/grist-widget/custom-widget-builder/index.html"

from config import AGENTS_INITIAUX, PLANNING_ANNEE, SERVICE_NOM

DEFAULT_AGENTS_CHOICES = [a["Nom"] for a in AGENTS_INITIAUX]

CRENEAUX_CHOICES = [
    "Journée entière",
    "Matin uniquement",
    "Après-midi uniquement",
]

CASE_VIDE_CODE = "Case vide"
CASE_VIDE_LABEL = "Présence exceptionnelle — Revenir à présent"

MOTIFS_CONGES_OPTIONS = [
    (CASE_VIDE_CODE, CASE_VIDE_LABEL),
    ("CA", "CA — Congés annuels"),
    ("CAEX", "CAEX — Report exceptionnel CA"),
    ("CAMA", "CAMA — Congé annuel Report Maladie"),
    ("FRAC", "FRAC — CA-FRAC"),
    ("CET", "CET — Congés sur CET"),
    ("RTT", "RTT — RTT"),
    ("RH", "RH — Repos hebdomadaire"),
    ("JOP", "JOP — Jour d'Option"),
    ("RC", "RC — Repos compensateur"),
    ("REC", "REC — Récupération sur crédit heures"),
    ("RJOP", "RJOP — Récupération Jour Option Férié"),
    ("RHN", "RHN — Récupération heures de nuit"),
    ("JSOL", "JSOL — Journée de solidarité"),
    ("TT_FLOT", "TT_FLOT — Télétravail Flottant (validé d'office)"),
    ("ASA", "ASA — Autorisation Spéciale d'Absence"),
    ("MO", "MO — Maladie ordinaire"),
    ("CM", "CM — Congé maternité"),
    ("CPAT", "CPAT — Congé paternité"),
    ("ADOP", "ADOP — Congé d'adoption"),
    ("TP", "TP — Temps partiel"),
]

CONGES_NECESSITANT_VALIDATION = [
    "CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA", "MO", "CM", "CPAT", "ADOP", "TP",
]

WE_FERIES_NECESSITANT_VALIDATION = [
    "ST", "DT", "JFT",
]

MOTIFS_NECESSITANT_VALIDATION = CONGES_NECESSITANT_VALIDATION + WE_FERIES_NECESSITANT_VALIDATION

DEFAULT_TYPES_EVENEMENTS = [
    {"id": 1, "Nom": "Réunion de service"},
    {"id": 2, "Nom": "RCM"},
    {"id": 3, "Nom": "Police"},
    {"id": 4, "Nom": "Séminaire"},
    {"id": 5, "Nom": "Formation"},
    {"id": 6, "Nom": "Autre"},
    {"id": 7, "Nom": "Pêche électrique"},
    {"id": 8, "Nom": "TIP"},
    {"id": 9, "Nom": "AAMT"},
    {"id": 10, "Nom": "Carhyce"},
    {"id": 11, "Nom": "Pêche plan d'eau"},
    {"id": 12, "Nom": "Connaissance"},
    {"id": 13, "Nom": "Réunion"},
    {"id": 14, "Nom": "Avis technique"},
    {"id": 16, "Nom": "ST"},
    {"id": 17, "Nom": "DT"},
    {"id": 18, "Nom": "ASEN"},
    {"id": 19, "Nom": "ASIE"},
    {"id": 20, "Nom": "JFT"},
]

GROUPE_TRAVAIL_WE_FERIE = {"ST": 0, "DT": 1, "JFT": 2}

PRIORITE_ACTIVITES = {
    "POLICE": 0,
    "CONNAISSANCE": 1,
    "AVIS TECHNIQUE": 2,
    "AAMT": 3,
    "AUTRE": 4,
}

ORDRE_REUNIONS_FORMATIONS = {
    "REUNION": 0,
    "REUNION DE SERVICE": 1,
    "RCM": 2,
    "SEMINAIRE": 3,
    "FORMATION": 4,
    "FORM": 4,
}

ACTIVITE_FAMILLES_ORDRE = (
    "Missions et terrain",
    "Réunions et formations",
    "Astreintes et week-ends",
)

DEMANDE_TILE_COLORS = {
    "CA": {"bg": "#f3d9fa", "fg": "#70208a", "bd": "#d8b4fe"},
    "CAEX": {"bg": "#f3d9fa", "fg": "#70208a", "bd": "#d8b4fe"},
    "CAMA": {"bg": "#f3d9fa", "fg": "#70208a", "bd": "#d8b4fe"},
    "FRAC": {"bg": "#f3d9fa", "fg": "#70208a", "bd": "#d8b4fe"},
    "CET": {"bg": "#f3d9fa", "fg": "#70208a", "bd": "#d8b4fe"},
    "RTT": {"bg": "#f3d9fa", "fg": "#70208a", "bd": "#d8b4fe"},
    "RH": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "JOP": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "RC": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "REC": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "RJOP": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "RHN": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "JSOL": {"bg": "#ffe8cc", "fg": "#c2410c", "bd": "#fdba74"},
    "TT_FLOT": {"bg": "#c5f6fa", "fg": "#0e7490", "bd": "#67e8f9"},
    "ASA": {"bg": "#fce4ec", "fg": "#ad1457", "bd": "#f9a8d4"},
    "MO": {"bg": "#ffebee", "fg": "#b71c1c", "bd": "#fca5a5"},
    "CM": {"bg": "#ffebee", "fg": "#b71c1c", "bd": "#fca5a5"},
    "CPAT": {"bg": "#ffebee", "fg": "#b71c1c", "bd": "#fca5a5"},
    "ADOP": {"bg": "#ffebee", "fg": "#b71c1c", "bd": "#fca5a5"},
    "TP": {"bg": "#f1f5f9", "fg": "#334155", "bd": "#cbd5e1"},
    "FORM": {"bg": "#e8eaf6", "fg": "#283593", "bd": "#c5cae9"},
    "FORMATION": {"bg": "#e8eaf6", "fg": "#283593", "bd": "#c5cae9"},
    "ST": {"bg": "#d3f9d8", "fg": "#2b8a3e", "bd": "#8ce99a"},
    "DT": {"bg": "#d3f9d8", "fg": "#2b8a3e", "bd": "#8ce99a"},
    "JFT": {"bg": "#d3f9d8", "fg": "#2b8a3e", "bd": "#8ce99a"},
    "ASEN": {"bg": "#fff3bf", "fg": "#b45309", "bd": "#fcd34d"},
    "ASIE": {"bg": "#fff3bf", "fg": "#b45309", "bd": "#fcd34d"},
    "REUNION": {"bg": "#e9ecef", "fg": "#495057", "bd": "#ced4da"},
    "REUNION DE SERVICE": {"bg": "#e9ecef", "fg": "#495057", "bd": "#ced4da"},
    "RCM": {"bg": "#e9ecef", "fg": "#495057", "bd": "#ced4da"},
    "SEMINAIRE": {"bg": "#e9ecef", "fg": "#495057", "bd": "#ced4da"},
    "AUTRE": {"bg": "#f1f5f9", "fg": "#475569", "bd": "#cbd5e1"},
}
DEFAULT_ACTIVITE_COLOR = {"bg": "#e0f2fe", "fg": "#0369a1", "bd": "#7dd3fc"}


def _normaliser_sans_accents(texte):
    """Normalise une chaîne en majuscules sans accents pour les correspondances de famille et couleur."""
    nfd = unicodedata.normalize("NFD", str(texte or "").strip())
    return "".join(c for c in nfd if unicodedata.category(c) != "Mn").upper()


def _get_demande_tile_colors(code_ou_nom):
    """Retourne les couleurs de tuile (bg, fg, bd) alignées sur le planning."""
    key = _normaliser_sans_accents(code_ou_nom)
    if key in DEMANDE_TILE_COLORS:
        return DEMANDE_TILE_COLORS[key]
    if "REUNION" in key or "SEMINAIRE" in key or "FORMATION" in key:
        return DEMANDE_TILE_COLORS["REUNION"]
    return DEFAULT_ACTIVITE_COLOR


def _classer_activite_famille(nom):
    """Classe un type d'activité dans l'une des trois familles ergonomiques du formulaire."""
    key = _normaliser_sans_accents(nom)
    if key in ("ST", "DT", "JFT", "ASEN", "ASIE"):
        return "Astreintes et week-ends"
    if (
        key in ("FORM", "FORMATION", "RCM", "SEMINAIRE", "REUNION", "REUNION DE SERVICE")
        or "REUNION" in key
        or "FORMATION" in key
        or "SEMINAIRE" in key
    ):
        return "Réunions et formations"
    return "Missions et terrain"


def _construire_tuiles_conges():
    """Construit les tuiles cliquables de congés et télétravail (hors Case vide)."""
    tiles = []
    for code, label in MOTIFS_CONGES_OPTIONS:
        if code == CASE_VIDE_CODE:
            continue
        colors = _get_demande_tile_colors(code)
        if " — " in label:
            short_code, desc = label.split(" — ", 1)
        else:
            short_code, desc = code, label
        tiles.append(
            f'<button type="button" class="motif-tile" data-motif="{html.escape(code, quote=True)}" '
            f'aria-pressed="false" style="--tile-bg:{colors["bg"]};--tile-fg:{colors["fg"]};--tile-bd:{colors["bd"]};">'
            f'<span class="tile-badge">{html.escape(short_code)}</span>'
            f'<span class="tile-label">{html.escape(desc)}</span>'
            f"</button>"
        )
    return "\n".join(tiles)


def _construire_tuiles_activites(types_list=None):
    """Construit les tuiles cliquables d'activités regroupées en trois familles."""
    sorted_types = trier_types_evenements(types_list or DEFAULT_TYPES_EVENEMENTS)
    familles = {fam: [] for fam in ACTIVITE_FAMILLES_ORDRE}
    for t in sorted_types:
        nom = str(t.get("Nom") or "").strip()
        if not nom:
            continue
        val = "FORM" if nom.casefold() == "formation" else nom
        fam = _classer_activite_famille(nom)
        colors = _get_demande_tile_colors(val if val == "FORM" else nom)
        familles[fam].append((val, nom, colors))

    familles["Réunions et formations"].sort(
        key=lambda item: (
            ORDRE_REUNIONS_FORMATIONS.get(_normaliser_sans_accents(item[1]), 999),
            _normaliser_sans_accents(item[1]).lower(),
            item[1].casefold(),
        )
    )

    sections = []
    for fam in ACTIVITE_FAMILLES_ORDRE:
        items = familles.get(fam) or []
        if not items:
            continue
        btns = "\n".join(
            f'<button type="button" class="motif-tile tile-act" data-activite="{html.escape(val, quote=True)}" '
            f'data-search="{html.escape(_normaliser_sans_accents(nom), quote=True)}" '
            f'aria-pressed="false" style="--tile-bg:{c["bg"]};--tile-fg:{c["fg"]};--tile-bd:{c["bd"]};">'
            f'<span class="tile-dot"></span>'
            f'<span class="tile-label">{html.escape(nom)}</span>'
            f"</button>"
            for val, nom, c in items
        )
        sections.append(
            f'<div class="famille-group" data-famille="{html.escape(fam, quote=True)}">'
            f'<div class="famille-title">{html.escape(fam)}</div>'
            f'<div class="tiles-grid tiles-grid-famille">{btns}</div>'
            f"</div>"
        )
    return "\n".join(sections)


def trier_types_evenements(types_list):
    """Trie les types d'événements en plaçant les activités prioritaires en tête, puis le reste par ordre alphabétique (regroupement ST, DT, JFT)."""
    def _cle(item):
        nom = str(item.get("Nom") or "").strip()
        norm_upper = _normaliser_sans_accents(nom)
        rang_prio = PRIORITE_ACTIVITES.get(norm_upper)
        if rang_prio is not None:
            return (0, rang_prio, "", -1, nom.casefold())
        rang_groupe = GROUPE_TRAVAIL_WE_FERIE.get(norm_upper, -1)
        cle_alpha = "st" if rang_groupe >= 0 else norm_upper.lower()
        return (1, 0, cle_alpha, rang_groupe, nom.casefold())

    return sorted(types_list, key=_cle)


def _construire_options_types(types_list=None, use_id_value=False, include_case_vide=True):
    """Construit les balises <option> triées pour les types d'événements ou d'activités."""
    sorted_types = trier_types_evenements(types_list or DEFAULT_TYPES_EVENEMENTS)
    lines = []
    if not use_id_value and include_case_vide:
        lines.append(
            f'              <option value="{html.escape(CASE_VIDE_CODE, quote=True)}">'
            f"{html.escape(CASE_VIDE_LABEL)}</option>"
        )
    for t in sorted_types:
        nom = str(t.get("Nom") or "").strip()
        if not nom:
            continue
        val = str(t["id"]) if use_id_value else ("FORM" if nom.casefold() == "formation" else nom)
        lines.append(f'              <option value="{html.escape(val, quote=True)}">{html.escape(nom)}</option>')
    return "\n".join(lines)

FORM_COMPACT_CSS = """
* { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: #f8fafc;
  color: #1e293b;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  font-size: 12.5px;
  line-height: 1.35;
}
.wrap {
  max-width: 520px;
  margin: 0 auto;
  padding: 8px;
}
.card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 11px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.header {
  margin-bottom: 8px;
  padding-bottom: 6px;
  border-bottom: 1px solid #f1f5f9;
}
.header h1 {
  margin: 0 0 2px 0;
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}
.header p {
  margin: 0;
  font-size: 11px;
  color: #64748b;
}
.block {
  margin-bottom: 8px;
}
.field {
  margin-bottom: 6px;
}
.field:last-child {
  margin-bottom: 0;
}
label.lbl {
  display: block;
  font-size: 11.5px;
  font-weight: 600;
  color: #334155;
  margin-bottom: 3px;
}
.req {
  color: #dc2626;
}
.hint {
  display: block;
  font-size: 10.5px;
  color: #64748b;
  margin-top: 2px;
}
input[type="text"],
input[type="date"],
select,
textarea {
  width: 100%;
  padding: 5px 7px;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  font-family: inherit;
  font-size: 12.5px;
  color: #0f172a;
  background: #ffffff;
}
input:focus, select:focus, textarea:focus {
  outline: none;
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
}
textarea {
  resize: vertical;
  min-height: 44px;
}
.grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 6px;
}
@media (max-width: 380px) {
  .wrap { padding: 5px; }
  .card { padding: 8px; }
  .grid-2 { grid-template-columns: 1fr; }
  .tabs { flex-direction: column; }
  .conflict-actions { flex-direction: column; }
}
.agent-locked {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 5px 8px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 5px;
  font-weight: 600;
  color: #1e3a8a;
  font-size: 12.5px;
}
.agent-badge {
  font-size: 10px;
  font-weight: 600;
  color: #1d4ed8;
  background: #dbeafe;
  padding: 1px 5px;
  border-radius: 4px;
}
.tabs {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 4px;
  background: #f1f5f9;
  padding: 3px;
  border-radius: 6px;
  margin-bottom: 6px;
}
.tab-btn {
  border: none;
  background: transparent;
  padding: 5px 6px;
  border-radius: 4px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  color: #475569;
  cursor: pointer;
  transition: background 0.15s, color 0.15s;
}
.tab-btn.active {
  background: #ffffff;
  color: #1d4ed8;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.08);
}
.check-row {
  display: flex;
  align-items: center;
  gap: 6px;
  font-size: 11.5px;
  color: #334155;
  cursor: pointer;
  user-select: none;
}
.check-row input[type="checkbox"] {
  width: 14px;
  height: 14px;
  margin: 0;
  accent-color: #2563eb;
}
.agents-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 3px 6px;
  max-height: 148px;
  overflow-y: auto;
  padding: 6px;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  background: #f8fafc;
}
@media (max-width: 280px) {
  .agents-grid { grid-template-columns: 1fr; }
}
.agents-grid.disabled {
  opacity: 0.45;
  pointer-events: none;
}
.error-box {
  display: none;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  border-radius: 5px;
  padding: 6px 8px;
  font-size: 11.5px;
  margin-bottom: 8px;
}
.btn-primary {
  width: 100%;
  padding: 8px 12px;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}
.btn-primary:hover:not(:disabled) {
  background: #1d4ed8;
}
.btn-primary:disabled {
  opacity: 0.6;
  cursor: not-allowed;
}
.success-box {
  display: none;
  text-align: center;
  padding: 12px 6px 4px;
}
.success-icon {
  width: 40px;
  height: 40px;
  margin: 0 auto 8px;
  border-radius: 50%;
  background: #dcfce7;
  color: #16a34a;
  display: flex;
  align-items: center;
  justify-content: center;
}
.success-title {
  margin: 0 0 8px;
  font-size: 14px;
  font-weight: 700;
  color: #0f172a;
}
.recap {
  text-align: left;
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 7px 9px;
  margin-bottom: 10px;
  font-size: 11.5px;
}
.recap-row {
  display: flex;
  justify-content: space-between;
  gap: 8px;
  padding: 2px 0;
  border-bottom: 1px dashed #e2e8f0;
}
.recap-row:last-child {
  border-bottom: none;
}
.recap-k {
  color: #64748b;
  flex-shrink: 0;
}
.recap-v {
  color: #0f172a;
  font-weight: 600;
  text-align: right;
  word-break: break-word;
}
.status-wait { color: #b45309; }
.status-ok { color: #15803d; }
.hidden { display: none !important; }
.conflict-box {
  display: none;
  background: #fffbeb;
  border: 1px solid #fcd34d;
  color: #92400e;
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 11.5px;
  margin-bottom: 8px;
}
.conflict-box strong { display: block; margin-bottom: 4px; color: #78350f; }
.conflict-list { margin: 4px 0 8px 16px; padding: 0; }
.conflict-list li { margin: 2px 0; }
.conflict-actions { display: flex; flex-wrap: wrap; gap: 6px; }
.btn-warn {
  flex: 1 1 auto;
  padding: 6px 10px;
  background: #d97706;
  color: #ffffff;
  border: none;
  border-radius: 6px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-warn:hover:not(:disabled) { background: #b45309; }
.btn-secondary {
  flex: 1 1 auto;
  padding: 6px 10px;
  background: #e2e8f0;
  color: #1e293b;
  border: none;
  border-radius: 6px;
  font-family: inherit;
  font-size: 11.5px;
  font-weight: 600;
  cursor: pointer;
}
.btn-secondary:hover:not(:disabled) { background: #cbd5e1; }
.recurrence-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 7px 9px;
  margin-top: 6px;
}
.rec-freq-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  margin-top: 6px;
}
.rec-freq-row label {
  font-size: 11.5px;
  font-weight: 600;
  color: #475569;
}
.rec-freq-row select {
  padding: 4px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  font-size: 12px;
  background: #ffffff;
  color: #0f172a;
}
.rec-events-box {
  margin-top: 7px;
  padding: 7px 9px;
  border-radius: 6px;
  background: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  font-size: 11.5px;
}
.rec-events-title {
  font-weight: 700;
  margin-bottom: 4px;
}
.rec-event-item {
  display: flex;
  align-items: center;
  gap: 6px;
  margin-top: 3px;
  cursor: pointer;
}
.rec-event-item input {
  margin: 0;
  cursor: pointer;
}
.weekdays-row {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  margin-top: 6px;
}
.weekday-pill {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 7px;
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  font-size: 11px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
}
.weekday-pill input { width: auto; margin: 0; cursor: pointer; }
"""

MINI_CALENDAR_CSS = """
.dates-toolbar {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 5px;
  margin-top: 4px;
  flex-wrap: wrap;
}
.btn-toggle-cal {
  display: inline-flex;
  align-items: center;
  gap: 4px;
  padding: 3px 8px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 5px;
  color: #1d4ed8;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.btn-clear-dates {
  padding: 3px 8px;
  background: #f1f5f9;
  border: 1px solid #cbd5e1;
  border-radius: 5px;
  color: #475569;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  cursor: pointer;
}
.mini-cal-wrap {
  display: none;
  margin-top: 5px;
  border: 1px solid #e2e8f0;
  border-radius: 7px;
  background: #f8fafc;
  padding: 6px;
}
.mini-cal-wrap.cal-open {
  display: block;
}
.mini-cal-head {
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 4px;
  margin-bottom: 4px;
}
.cal-nav-btn {
  width: 24px;
  height: 24px;
  border: 1px solid #cbd5e1;
  background: #ffffff;
  border-radius: 5px;
  font-size: 13px;
  font-weight: 700;
  color: #334155;
  cursor: pointer;
  display: inline-flex;
  align-items: center;
  justify-content: center;
}
.cal-nav-btn:disabled {
  opacity: 0.4;
  cursor: not-allowed;
}
#calMonthSelect {
  flex: 1;
  padding: 3px 5px;
  font-size: 11.5px;
  font-weight: 600;
}
.cal-weekdays,
.mini-cal-grid {
  display: grid;
  grid-template-columns: repeat(7, minmax(0, 1fr));
  gap: 2px;
}
.cal-weekdays {
  margin-bottom: 2px;
  text-align: center;
  font-size: 9.5px;
  font-weight: 700;
  color: #64748b;
}
.cal-empty {
  height: 25px;
}
.cal-day {
  position: relative;
  height: 25px;
  border: 1px solid #e2e8f0;
  background: #ffffff;
  border-radius: 4px;
  font-family: inherit;
  font-size: 11px;
  font-weight: 600;
  color: #0f172a;
  cursor: pointer;
  display: flex;
  flex-direction: column;
  align-items: center;
  justify-content: center;
  padding: 0;
  transition: border-color 0.1s, background-color 0.1s;
}
.cal-day:disabled {
  cursor: default;
}
.cal-day:not(:disabled):hover {
  border-color: #2563eb;
}
.cal-day.cal-we {
  background: #f1f5f9;
  color: #64748b;
}
.cal-day.cal-ferie {
  background: #fef2f2;
  color: #b91c1c;
  border-color: #fecaca;
}
.cal-day.cal-has-cycle:not(.cal-start):not(.cal-end) {
  border-style: dashed;
  border-color: #f59e0b;
}
.cal-day.cal-has-entry:not(.cal-start):not(.cal-end):not(.cal-in-range) {
  background: #eef2ff;
  border-color: #a5b4fc;
}
.cal-day.cal-in-range {
  background: #dbeafe;
  border-color: #93c5fd;
  color: #1e3a8a;
}
.cal-day.cal-start,
.cal-day.cal-end {
  background: #2563eb;
  border-color: #1d4ed8;
  color: #ffffff;
  font-weight: 700;
}
.cal-dots {
  display: flex;
  gap: 2px;
  height: 3px;
  margin-top: 1px;
}
.cal-dot {
  width: 3.5px;
  height: 3.5px;
  border-radius: 50%;
}
.dot-ferie { background: #dc2626; }
.dot-cycle { background: #d97706; }
.dot-entry { background: #2563eb; }
.cal-start .cal-dot,
.cal-end .cal-dot {
  background: #ffffff;
}
.cal-legend {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
  margin-top: 4px;
  padding-top: 4px;
  border-top: 1px dashed #e2e8f0;
  font-size: 9.5px;
  color: #475569;
}
.cal-leg-item {
  display: inline-flex;
  align-items: center;
  gap: 4px;
}
@media (max-width: 380px) {
  .cal-empty, .cal-day { height: 24px; }
  .cal-day { font-size: 10.5px; }
}
@media (min-width: 760px) {
  .cal-empty, .cal-day { height: 29px; }
  .cal-day { font-size: 11.5px; }
}
"""

DEMANDE_MODERN_CSS = MINI_CALENDAR_CSS + """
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
.wrap-demande {
  max-width: 560px;
}
.card-demande {
  padding: 10px 12px;
}
.demande-layout {
  display: grid;
  grid-template-columns: 1fr;
  gap: 10px;
}
.form-col, .summary-col {
  min-width: 0;
}
.tabs-3 {
  display: grid;
  grid-template-columns: repeat(3, minmax(0, 1fr));
  gap: 4px;
  background: #f1f5f9;
  padding: 3px;
  border-radius: 7px;
  margin-bottom: 8px;
}
.tab-btn-effacer.active {
  color: #b91c1c;
  background: #fff1f2;
  box-shadow: 0 1px 2px rgba(185, 28, 28, 0.14);
}
.effacer-box {
  background: #fff7ed;
  border: 1px solid #fed7aa;
  border-radius: 7px;
  padding: 8px 10px;
  color: #7c2d12;
  font-size: 11.5px;
  line-height: 1.4;
}
.effacer-box strong {
  display: block;
  margin-bottom: 3px;
  color: #9a3412;
  font-size: 12px;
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
  max-height: 230px;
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
  font-size: 11.5px;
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
  padding: 10px 11px;
  margin-bottom: 8px;
}
.summary-title {
  margin: 0 0 7px;
  font-size: 12.5px;
  font-weight: 700;
  color: #0f172a;
}
.summary-empty {
  margin: 0;
  font-size: 11.5px;
  color: #64748b;
  line-height: 1.45;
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
  margin-bottom: 7px;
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
  margin: 7px 0 0;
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
  border-color: #bbf7d0;
}
.btn-effacer {
  background: #c2410c;
}
.btn-effacer:hover:not(:disabled) {
  background: #9a3412;
}
@media (min-width: 760px) {
  .wrap-demande {
    max-width: 1040px;
    padding: 14px 16px;
  }
  .card-demande {
    padding: 14px 16px;
    border-radius: 10px;
  }
  .demande-layout {
    grid-template-columns: minmax(0, 1.4fr) minmax(275px, 0.9fr);
    gap: 14px;
    align-items: start;
  }
  .summary-col {
    position: sticky;
    top: 10px;
  }
  .tiles-grid {
    grid-template-columns: repeat(3, minmax(0, 1fr));
    gap: 6px;
  }
  .activite-tiles-scroll {
    max-height: none;
    overflow-y: visible;
  }
}
@media (max-width: 380px) {
  .tabs-3 { grid-template-columns: 1fr; }
  .tiles-grid { grid-template-columns: 1fr; }
  .creneau-group { grid-template-columns: 1fr; }
}
"""

COMMON_JS_HELPERS = r"""
function tableToRows(tableData) {
  if (!tableData || !Array.isArray(tableData.id)) return [];
  const keys = Object.keys(tableData);
  const rows = [];
  for (let i = 0; i < tableData.id.length; i++) {
    const row = {};
    for (const k of keys) {
      row[k] = tableData[k][i];
    }
    rows.push(row);
  }
  return rows;
}

function escapeHtml(str) {
  return String(str ?? "")
    .replace(/&/g, "&amp;")
    .replace(/</g, "&lt;")
    .replace(/>/g, "&gt;")
    .replace(/"/g, "&quot;");
}

function parseDate2027(dateStr) {
  if (!dateStr) return null;
  const parts = String(dateStr).split("-").map(Number);
  if (parts.length !== 3 || parts.some(isNaN)) return { error: "Format de date invalide." };
  const [y, m, d] = parts;
  if (y !== 2027) return { error: "Les saisies sont autorisées uniquement pour l'année 2027." };
  const utcMs = Date.UTC(y, m - 1, d);
  const dt = new Date(utcMs);
  if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) {
    return { error: "Date calendaire invalide." };
  }
  return { ts: utcMs / 1000, label: String(d).padStart(2, "0") + "/" + String(m).padStart(2, "0") + "/2027" };
}

function showError(msg) {
  const box = document.getElementById("errorBox");
  if (!msg) {
    box.style.display = "none";
    box.textContent = "";
    return;
  }
  box.textContent = msg;
  box.style.display = "block";
}

function formatGristError(err) {
  const raw = (err && (err.message || String(err))) || "Erreur inconnue";
  if (raw.includes("Access") || raw.includes("Blocked")) {
    return "Enregistrement refusé par les droits d'accès Grist (" + raw + ").";
  }
  return "Échec de l'enregistrement : " + raw;
}

const DEFAULT_FERIES_2027 = new Map([
  ["2027-01-01", "Jour de l'An"],
  ["2027-03-29", "Lundi de Pâques"],
  ["2027-05-01", "Fête du Travail"],
  ["2027-05-06", "Ascension"],
  ["2027-05-08", "Victoire 1945"],
  ["2027-05-17", "Lundi de Pentecôte"],
  ["2027-07-14", "Fête Nationale"],
  ["2027-08-15", "Assomption"],
  ["2027-11-01", "Toussaint"],
  ["2027-11-11", "Armistice 1918"],
  ["2027-12-25", "Noël"],
]);

const MOTIFS_SANS_INCLURE_WE = new Set(["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "JOP", "REC", "RJOP", "RHN", "JSOL", "TT_FLOT", "TP", "ASA"]);
const MOTIFS_WE_AUTO = new Set(["ST", "DT", "JFT", "ASEN", "ASIE"]);
const JOURS_FR = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"];

function normalizeMotifCode(motif) {
  return String(motif || "").toUpperCase().replace(/1\/2/g, "").trim().replace(/\s+/g, " ");
}

function toDayNum(ts) {
  if (typeof ts === "number" && !Number.isNaN(ts)) {
    return Math.floor((ts + 10800) / 86400);
  }
  if (typeof ts === "string") {
    const m = ts.match(/^(\d{4})-(\d{2})-(\d{2})/);
    if (m) {
      return Math.floor(Date.UTC(Number(m[1]), Number(m[2]) - 1, Number(m[3])) / 86400000);
    }
  }
  return null;
}

function dayNumToIso(dayNum) {
  return new Date(dayNum * 86400000).toISOString().slice(0, 10);
}

function dayNumToFr(dayNum) {
  const iso = dayNumToIso(dayNum);
  return iso.slice(8, 10) + "/" + iso.slice(5, 7) + "/" + iso.slice(0, 4);
}

function dayNumWeekday(dayNum) {
  return new Date(dayNum * 86400000).getUTCDay();
}

let _refUiCachePromise = null;
async function loadReferentielUiJson() {
  if (!_refUiCachePromise) {
    _refUiCachePromise = (async () => {
      try {
        const raw = await grist.docApi.fetchTable("Planning_HTML");
        const rows = tableToRows(raw);
        if (rows.length > 0 && typeof rows[0].Referentiel_UI_JSON === "string" && rows[0].Referentiel_UI_JSON) {
          const parsed = JSON.parse(rows[0].Referentiel_UI_JSON);
          if (parsed && typeof parsed === "object") return parsed;
        }
      } catch (e) {}
      return null;
    })();
  }
  return _refUiCachePromise;
}

async function loadFeries2027() {
  const map = new Map(DEFAULT_FERIES_2027);
  try {
    const refUi = await loadReferentielUiJson();
    if (refUi && Array.isArray(refUi.feries) && refUi.feries.length > 0) {
      map.clear();
      for (const item of refUi.feries) {
        if (Array.isArray(item) && item[0]) {
          map.set(String(item[0]), String(item[1] || "Jour férié"));
        }
      }
      return map;
    }
  } catch (e) {}
  try {
    const raw = await grist.docApi.fetchTable("Jours_Feries");
    const rows = tableToRows(raw);
    for (const r of rows) {
      const d = toDayNum(r.Date);
      if (d !== null) {
        map.set(dayNumToIso(d), String(r.Nom || r.Libelle || "Jour férié"));
      }
    }
  } catch (e) {
    // Conservation du référentiel 2027 intégré
  }
  return map;
}

function isWeOrHoliday(dayNum, feriesMap) {
  const wd = dayNumWeekday(dayNum);
  return wd === 0 || wd === 6 || Boolean(feriesMap && feriesMap.has(dayNumToIso(dayNum)));
}

function periodHasWeOrHoliday(debDay, finDay, feriesMap) {
  if (debDay === null) return false;
  const end = finDay !== null ? finDay : debDay;
  for (let d = debDay; d <= end; d++) {
    if (isWeOrHoliday(d, feriesMap)) return true;
  }
  return false;
}

function periodAllWeOrHoliday(debDay, finDay, feriesMap) {
  const holidayNames = [];
  if (debDay === null) return { allOff: false, holidayNames };
  const end = finDay !== null ? finDay : debDay;
  for (let d = debDay; d <= end; d++) {
    if (!isWeOrHoliday(d, feriesMap)) return { allOff: false, holidayNames };
    const hName = feriesMap ? feriesMap.get(dayNumToIso(d)) : null;
    if (hName && !holidayNames.includes(hName)) holidayNames.push(hName);
  }
  return { allOff: true, holidayNames };
}

function creneauxOverlap(c1, c2) {
  const a = c1 || "Journée entière";
  const b = c2 || "Journée entière";
  return a === "Journée entière" || b === "Journée entière" || a === b;
}

function creneauCovers(outerC, innerC) {
  const o = outerC || "Journée entière";
  const i = innerC || "Journée entière";
  return o === "Journée entière" || o === i;
}

function canAgentDeleteDemand(r, agentCtx) {
  const canDeletePrevisionnel = agentCtx.validationCongesActive === false
    && r.Type_Demande !== "WE / Férié"
    && r.Statut_Validation === "Validée"
    && r.Decide_par === "Saisie prévisionnelle";
  return Boolean(
    agentCtx.isManager
    || r.Statut_Validation === "En attente"
    || r.Type_Demande === "Activité"
    || canDeletePrevisionnel
  );
}

function isJopOnSlot(agRow, dayNum, creneau) {
  if (!agRow) return false;
  const rythme = agRow.Rythme_Actif || "5 jours (temps plein classique)";
  const jourNom = JOURS_FR[dayNumWeekday(dayNum)];
  if (rythme === "4 jours (1 repos par semaine)") {
    return jourNom === agRow.Jour_JOP_Actif;
  }
  if (rythme === "4,5 jours (1/2 repos par semaine)") {
    if (jourNom !== agRow.Jour_JOP_Actif) return false;
    const demi = agRow.Demi_Jour_JOP_Actif || "Après-midi";
    if (demi === "Journée entière") return true;
    if (demi === "Matin") return creneau !== "Après-midi uniquement";
    if (demi === "Après-midi" || demi === "ApresMidi") return creneau !== "Matin uniquement";
    return false;
  }
  if (rythme === "4,5 jours (1 repos toutes les deux semaines)") {
    const refDay = toDayNum(agRow.Date_Premier_JOP_Actif);
    return refDay !== null && (dayNum - refDay) % 14 === 0;
  }
  return false;
}

function isTpOnSlot(agRow, dayNum, creneau) {
  if (!agRow) return false;
  const q = String(agRow.Quotite_Travail || "").trim();
  if (!q || q === "100 %") return false;
  let tpSlots = [];
  try {
    const raw = agRow.TP_Jours_Actif;
    if (Array.isArray(raw)) tpSlots = raw;
    else if (typeof raw === "string" && raw.trim().startsWith("[")) tpSlots = JSON.parse(raw);
  } catch (e) {
    tpSlots = [];
  }
  if (!Array.isArray(tpSlots) || tpSlots.length === 0) return false;
  const wd = dayNumWeekday(dayNum);
  if (wd === 0 || wd === 6) return false;
  const jourFr = JOURS_FR[wd];
  const hasM = tpSlots.includes(jourFr + "_M");
  const hasAm = tpSlots.includes(jourFr + "_AM");
  if (creneau === "Matin uniquement") return hasM;
  if (creneau === "Après-midi uniquement") return hasAm;
  return hasM || hasAm;
}

async function inspectDemandesConflicts(agent, debDay, finDay, creneau, newMotif, agentCtx) {
  const end = finDay !== null ? finDay : debDay;
  const newNorm = normalizeMotifCode(newMotif);
  try {
    const rawDem = await grist.docApi.fetchTable("Demandes_Periodes");
    const demRows = tableToRows(rawDem);
    const conflicts = [];
    for (const r of demRows) {
      if (r.Agent !== agent || r.Statut_Validation === "Refusée" || r.Motif === "Case vide") continue;
      const rDeb = toDayNum(r.Date_Debut);
      if (rDeb === null) continue;
      const rFin = toDayNum(r.Date_Fin) ?? rDeb;
      if (rFin < debDay || rDeb > end) continue;
      const rCreneau = r.Creneau || "Journée entière";
      if (!creneauxOverlap(rCreneau, creneau)) continue;
      if (normalizeMotifCode(r.Motif) === newNorm && rDeb <= debDay && rFin >= end && creneauCovers(rCreneau, creneau)) {
        return { strictDuplicate: r, conflicts: [{ row: r, rDeb, rFin, canDelete: false }], canReplaceAll: false };
      }
      conflicts.push({ row: r, rDeb, rFin, canDelete: canAgentDeleteDemand(r, agentCtx) });
    }
    return {
      strictDuplicate: null,
      conflicts,
      canReplaceAll: conflicts.length > 0 && conflicts.every(c => c.canDelete),
    };
  } catch (e) {
    return { strictDuplicate: null, conflicts: [], canReplaceAll: false };
  }
}

function cloneDemandSlice(r, dStart, dEnd, cSlot, agentCtx) {
  const fields = {
    Agent: r.Agent,
    Date_Debut: dStart * 86400,
    Date_Fin: dEnd > dStart ? dEnd * 86400 : null,
    Creneau: cSlot,
    Motif_Conge: r.Motif_Conge || "",
    Activite_Libre: r.Activite_Libre || "",
    Inclure_WE_Feries: Boolean(r.Inclure_WE_Feries),
    Commentaire: r.Commentaire || "",
  };
  if (agentCtx && agentCtx.isManager && r.Statut_Validation) {
    fields.Statut_Validation = r.Statut_Validation;
  }
  return ["AddRecord", "Demandes_Periodes", null, fields];
}

function pushSlicedDemandActions(actions, r, rDeb, rFin, debDay, endDay, creneau, agentCtx) {
  const rCreneau = r.Creneau || "Journée entière";
  actions.push(["RemoveRecord", "Demandes_Periodes", r.id]);
  if (rDeb < debDay) {
    actions.push(cloneDemandSlice(r, rDeb, debDay - 1, rCreneau, agentCtx));
  }
  const ovDeb = Math.max(rDeb, debDay);
  const ovFin = Math.min(rFin, endDay);
  if (creneau !== "Journée entière" && rCreneau === "Journée entière" && ovDeb <= ovFin) {
    const compCreneau = creneau === "Matin uniquement" ? "Après-midi uniquement" : "Matin uniquement";
    actions.push(cloneDemandSlice(r, ovDeb, ovFin, compCreneau, agentCtx));
  }
  if (rFin > endDay) {
    actions.push(cloneDemandSlice(r, endDay + 1, rFin, rCreneau, agentCtx));
  }
}

function buildReplaceConflictActions(conflicts, debDay, finDay, creneau, newFields, agentCtx) {
  const end = finDay !== null ? finDay : debDay;
  const actions = [];
  for (const c of conflicts) {
    pushSlicedDemandActions(actions, c.row, c.rDeb, c.rFin, debDay, end, creneau, agentCtx);
  }
  actions.push(["AddRecord", "Demandes_Periodes", null, newFields]);
  return actions;
}

const RECURRENCE_FREQ_LABELS = {
  weekly: "Chaque semaine",
  biweekly: "Toutes les 2 semaines (quinzaine)",
  triweekly: "Toutes les 3 semaines",
  quadweekly: "Toutes les 4 semaines",
};

let _cachedPlanningYear = null;
async function loadPlanningYear() {
  if (_cachedPlanningYear) return _cachedPlanningYear;
  try {
    const rawPlan = await grist.docApi.fetchTable("Planning");
    const dates = rawPlan && Array.isArray(rawPlan.Date) ? rawPlan.Date : [];
    for (const v of dates) {
      const d = toDayNum(v);
      if (d !== null) {
        _cachedPlanningYear = dayNumToIso(d).slice(0, 4);
        return _cachedPlanningYear;
      }
    }
  } catch (e) {}
  return null;
}

function detectDefaultYearEndIso(debIso, feriesMap, planningYear) {
  if (planningYear && /^\d{4}$/.test(String(planningYear))) {
    return String(planningYear) + "-12-31";
  }
  if (_cachedPlanningYear && /^\d{4}$/.test(String(_cachedPlanningYear))) {
    return String(_cachedPlanningYear) + "-12-31";
  }
  if (typeof debIso === "string") {
    const m = debIso.match(/^(\d{4})-\d{2}-\d{2}$/);
    if (m) return m[1] + "-12-31";
  }
  if (feriesMap && typeof feriesMap.keys === "function") {
    for (const k of feriesMap.keys()) {
      const m = String(k).match(/^(\d{4})-\d{2}-\d{2}$/);
      if (m) return m[1] + "-12-31";
    }
  }
  return "";
}

function collectCandidateDays(debDay, finDay, freq, selectedDows) {
  const days = [];
  if (debDay === null || finDay === null || finDay < debDay) return days;
  const f = freq || "weekly";
  if (f === "biweekly" || f === "triweekly" || f === "quadweekly") {
    const step = f === "biweekly" ? 14 : (f === "triweekly" ? 21 : 28);
    for (let d = debDay; d <= finDay; d += step) {
      const wd = dayNumWeekday(d);
      if (wd !== 0 && wd !== 6) days.push(d);
    }
    return days;
  }
  const dows = Array.isArray(selectedDows) ? selectedDows : [];
  if (dows.length === 0) return days;
  for (let d = debDay; d <= finDay; d++) {
    const wd = dayNumWeekday(d);
    if (wd !== 0 && wd !== 6 && dows.includes(wd)) days.push(d);
  }
  return days;
}

function eventConcernsAgentOnSlot(ev, agentNom, agCode, dayNum, creneau) {
  if (!ev) return false;
  const d1 = toDayNum(ev.Date_Debut);
  if (d1 === null) return false;
  const d2 = toDayNum(ev.Date_Fin) ?? d1;
  if (dayNum < d1 || dayNum > d2) return false;
  if (!creneauxOverlap(ev.Creneau || "Journée entière", creneau)) return false;
  if (ev.Tout_Le_Service) return true;
  const raw = ev.Agents_Concernes;
  const list = Array.isArray(raw)
    ? (raw[0] === "L" ? raw.slice(1) : raw)
    : (typeof raw === "string" && raw ? raw.split(",").map(s => s.trim()) : []);
  return list.includes("Tout le service")
    || (agentNom && list.includes(agentNom))
    || (agCode && list.includes(agCode));
}

function planRecurrenceDates(params) {
  const {
    agent, debDay, finDay, freq, selectedDows, creneau,
    agentCtx, feriesMap, demRows, planRows, evRows,
  } = params;
  const agRow = ((agentCtx && agentCtx.agentRows) || []).find(r => r.Nom === agent);
  const agCode = agRow ? agRow.Code : null;

  const existingDemands = [];
  for (const r of (demRows || [])) {
    if (r.Agent !== agent || r.Statut_Validation === "Refusée" || r.Motif === "Case vide") continue;
    const d1 = toDayNum(r.Date_Debut);
    if (d1 === null) continue;
    existingDemands.push({ d1, d2: toDayNum(r.Date_Fin) ?? d1, creneau: r.Creneau || "Journée entière" });
  }

  const planByDay = new Map();
  for (const p of (planRows || [])) {
    const d = toDayNum(p.Date);
    if (d !== null) planByDay.set(d, p);
  }

  const readyDates = [];
  const eventConflicts = [];
  const skipped = { feries: [], jop: [], tp: [], existants: [], evenements: [] };
  const neutralCells = new Set(["", "Repos", "REPOS", "RH", "1/2 RH", "JF", "JOP", "1/2 JOP", "TP", "1/2 TP"]);

  const candidates = collectCandidateDays(debDay, finDay, freq, selectedDows);
  for (const d of candidates) {
    const fr = dayNumToFr(d);
    const pRow = planByDay.get(d);

    if ((feriesMap && feriesMap.has(dayNumToIso(d))) || (pRow && pRow.Est_Ferie)) {
      skipped.feries.push(fr);
      continue;
    }
    if (existingDemands.some(ex => ex.d1 <= d && d <= ex.d2 && creneauxOverlap(ex.creneau, creneau))) {
      skipped.existants.push(fr);
      continue;
    }

    let cellM = "";
    let cellAM = "";
    if (pRow && agCode) {
      if (Object.prototype.hasOwnProperty.call(pRow, agCode + "_Matin")) {
        cellM = String(pRow[agCode + "_Matin"] || "").trim();
        cellAM = String(pRow[agCode + "_ApresMidi"] || "").trim();
      } else if (pRow.Etat_Agents) {
        try {
          const parsed = JSON.parse(pRow.Etat_Agents);
          const pair = parsed[agCode] || ["", ""];
          cellM = String(pair[0] || "").trim();
          cellAM = String(pair[1] || "").trim();
        } catch (e) {}
      }
    }
    const targetCells = creneau === "Matin uniquement"
      ? [cellM]
      : (creneau === "Après-midi uniquement" ? [cellAM] : [cellM, cellAM]);

    if (isJopOnSlot(agRow, d, creneau) || targetCells.some(v => v === "JOP" || v === "1/2 JOP")) {
      skipped.jop.push(fr);
      continue;
    }
    if (isTpOnSlot(agRow, d, creneau) || targetCells.some(v => v === "TP" || v === "1/2 TP")) {
      skipped.tp.push(fr);
      continue;
    }

    const matchingEvs = (evRows || []).filter(ev => eventConcernsAgentOnSlot(ev, agent, agCode, d, creneau));
    if (matchingEvs.length > 0) {
      const label = matchingEvs.map(ev => String(ev.Intitule || ev.Type_Evenement || "Opération collective").trim()).join(" / ");
      eventConflicts.push({ day: d, fr, label });
      continue;
    }

    const evCell = targetCells.find(v => !neutralCells.has(v));
    if (evCell) {
      eventConflicts.push({ day: d, fr, label: evCell });
      continue;
    }

    readyDates.push({ day: d, fr });
  }
  return { readyDates, eventConflicts, skipped };
}

async function buildRecurrenceActions(agent, debDay, finDay, selectedDows, creneau, motifConge, commentaire, agentCtx, feriesMap, options) {
  const opts = options || {};
  const freq = opts.freq || "weekly";
  const includedEvSet = new Set(
    Array.isArray(opts.includedEventDays)
      ? opts.includedEventDays.map(Number)
      : (opts.includedEventDays instanceof Set ? Array.from(opts.includedEventDays, Number) : [])
  );

  const [rawDem, rawPlan, rawEv] = await Promise.all([
    grist.docApi.fetchTable("Demandes_Periodes"),
    grist.docApi.fetchTable("Planning").catch(() => null),
    grist.docApi.fetchTable("Evenements_Collectifs").catch(() => null),
  ]);
  const demRows = tableToRows(rawDem);
  const planRows = rawPlan ? tableToRows(rawPlan) : [];
  const evRows = rawEv ? tableToRows(rawEv) : [];

  const plan = planRecurrenceDates({
    agent, debDay, finDay, freq, selectedDows, creneau,
    agentCtx, feriesMap, demRows, planRows, evRows,
  });

  const finalDates = [];
  for (const item of plan.readyDates) finalDates.push(item);
  for (const evc of plan.eventConflicts) {
    if (includedEvSet.has(evc.day)) {
      finalDates.push({ day: evc.day, fr: evc.fr });
    } else {
      plan.skipped.evenements.push(evc.fr + " (" + evc.label + ")");
    }
  }
  finalDates.sort((a, b) => a.day - b.day);

  const actions = [];
  const createdDates = finalDates.map(item => item.fr);
  if (finalDates.length > 0) {
    const n = finalDates.length;
    actions.push([
      "BulkAddRecord",
      "Demandes_Periodes",
      new Array(n).fill(null),
      {
        Agent: new Array(n).fill(agent),
        Date_Debut: finalDates.map(item => item.day * 86400),
        Date_Fin: new Array(n).fill(null),
        Creneau: new Array(n).fill(creneau),
        Motif_Conge: new Array(n).fill(motifConge),
        Activite_Libre: new Array(n).fill(""),
        Inclure_WE_Feries: new Array(n).fill(false),
        Commentaire: new Array(n).fill(commentaire),
      },
    ]);
  }
  return { actions, createdDates, skipped: plan.skipped };
}

async function loadAgentContext(fallbackAgents) {
  let activeAgents = fallbackAgents.slice();
  let connectedAgent = null;
  let isManager = false;
  let agentRows = [];
  let validationCongesActive = true;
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
      const refRow = flagged.length === 1 ? flagged[0] : rows[0];
      const rawValAct = refRow
        ? (typeof refRow.Validation_Conges_Active === "boolean"
            ? refRow.Validation_Conges_Active
            : refRow.Validation_conges_active)
        : undefined;
      if (typeof rawValAct === "boolean") {
        validationCongesActive = rawValAct;
      }
    }
  } catch (e) {
    // Repli silencieux si la table Agents est restreinte
  }
  return { activeAgents, connectedAgent, isManager, agentRows, validationCongesActive };
}

function sortTypesEvenements(rows) {
  const prioOrder = {
    "POLICE": 0,
    "CONNAISSANCE": 1,
    "AVIS TECHNIQUE": 2,
    "AAMT": 3,
    "AUTRE": 4,
  };
  const weGroup = { ST: 0, DT: 1, JFT: 2 };
  const normUpper = (nom) =>
    String(nom || "").trim().normalize("NFD").replace(/[\u0300-\u036f]/g, "").toUpperCase();
  const sortKey = (nom) => {
    const up = normUpper(nom);
    return Object.prototype.hasOwnProperty.call(weGroup, up) ? "ST" : nom;
  };
  return rows
    .filter(r => r && String(r.Nom || "").trim())
    .slice()
    .sort((a, b) => {
      const na = String(a.Nom).trim();
      const nb = String(b.Nom).trim();
      const ua = normUpper(na);
      const ub = normUpper(nb);
      const pa = Object.prototype.hasOwnProperty.call(prioOrder, ua) ? prioOrder[ua] : 999;
      const pb = Object.prototype.hasOwnProperty.call(prioOrder, ub) ? prioOrder[ub] : 999;
      if (pa !== pb) return pa - pb;
      const ka = sortKey(na);
      const kb = sortKey(nb);
      const cmp = ka.localeCompare(kb, "fr", { sensitivity: "base" });
      if (cmp !== 0) return cmp;
      const ga = weGroup[ua];
      const gb = weGroup[ub];
      if (ga !== undefined && gb !== undefined) return ga - gb;
      return na.localeCompare(nb, "fr", { sensitivity: "base" });
    });
}

async function refreshTypesSelect(selectEl, placeholder, useIdValue, includeCaseVide = true) {
  try {
    let rawRows = [];
    const refUi = await loadReferentielUiJson();
    if (refUi && Array.isArray(refUi.types_evenements) && refUi.types_evenements.length > 0) {
      rawRows = refUi.types_evenements;
    } else {
      const rawTypes = await grist.docApi.fetchTable("Types_Evenements");
      rawRows = tableToRows(rawTypes);
    }
    const rows = sortTypesEvenements(rawRows);
    if (rows.length === 0) return null;
    const prevValue = selectEl.value;
    selectEl.innerHTML = "";
    const emptyOpt = document.createElement("option");
    emptyOpt.value = "";
    emptyOpt.textContent = placeholder;
    selectEl.appendChild(emptyOpt);
    const seen = new Set();
    const map = new Map();
    if (!useIdValue && includeCaseVide !== false) {
      const clearOpt = document.createElement("option");
      clearOpt.value = "Case vide";
      clearOpt.textContent = "Présence exceptionnelle — Revenir à présent";
      selectEl.appendChild(clearOpt);
      seen.add("Case vide");
      map.set("Case vide", "Case vide");
    }
    for (const r of rows) {
      const nom = String(r.Nom).trim();
      const val = useIdValue ? String(r.id) : (nom.toLowerCase() === "formation" ? "FORM" : nom);
      if (!useIdValue && seen.has(nom)) continue;
      seen.add(nom);
      map.set(val, nom);
      const opt = document.createElement("option");
      opt.value = val;
      opt.textContent = nom;
      selectEl.appendChild(opt);
    }
    if (prevValue && map.has(prevValue)) {
      selectEl.value = prevValue;
    }
    return map;
  } catch (e) {
    // Conservation des types par défaut
    return null;
  }
}

async function buildCaseVideActions(agent, debTs, finTs, creneau, inclureWe, commentaire, agentCtx, feriesMap) {
  const toDay = (v) => (typeof v === "number" && !Number.isNaN(v)) ? Math.floor(v / 86400) : null;
  const debDay = toDay(debTs);
  const finDay = toDay(finTs) ?? debDay;
  const actions = [];
  let removedOrSlicedRealDemand = false;
  let hasUnmodifiableRemaining = false;
  let inspectionOk = false;

  try {
    const rawDem = await grist.docApi.fetchTable("Demandes_Periodes");
    const demRows = tableToRows(rawDem);
    for (const r of demRows) {
      if (r.Agent !== agent || r.Statut_Validation === "Refusée") continue;
      const rDeb = toDay(r.Date_Debut);
      if (rDeb === null) continue;
      const rFin = toDay(r.Date_Fin) ?? rDeb;
      if (rFin < debDay || rDeb > finDay) continue;

      const rCreneau = r.Creneau || "Journée entière";
      if (!creneauxOverlap(rCreneau, creneau)) continue;

      const motifVal = String(r.Motif || r.Activite_Libre || "").trim();
      const isMaskRow = motifVal === "Case vide" || motifVal === "Case vide (présence normale)";
      if (canAgentDeleteDemand(r, agentCtx)) {
        pushSlicedDemandActions(actions, r, rDeb, rFin, debDay, finDay, creneau, agentCtx);
        if (!isMaskRow) {
          removedOrSlicedRealDemand = true;
        }
      } else if (!isMaskRow) {
        hasUnmodifiableRemaining = true;
      }
    }
    inspectionOk = true;
  } catch (e) {
    inspectionOk = false;
  }

  const addMask = !inspectionOk || hasUnmodifiableRemaining || !removedOrSlicedRealDemand;
  if (addMask) {
    actions.push([
      "AddRecord",
      "Demandes_Periodes",
      null,
      {
        Agent: agent,
        Date_Debut: debTs,
        Date_Fin: finTs,
        Creneau: creneau,
        Motif_Conge: "",
        Activite_Libre: "Case vide",
        Inclure_WE_Feries: inclureWe,
        Commentaire: commentaire,
      }
    ]);
  }
  return actions;
}

function createMiniCalendarController(opts) {
  const {
    dateDebutInput,
    dateFinInput,
    btnToggleCal,
    btnClearDates,
    miniCalWrap,
    calPrevMonth,
    calMonthSelect,
    calNextMonth,
    miniCalGrid,
    getFeriesMap,
    getDayMeta,
    isReadOnly,
    onDatesChanged,
  } = opts;

  let calMonth = (new Date().getFullYear() === 2027) ? new Date().getMonth() : 0;
  let calOpen = true;

  function render() {
    const readOnly = Boolean(isReadOnly && isReadOnly());
    const feriesMap = getFeriesMap() || DEFAULT_FERIES_2027;
    calMonthSelect.value = String(calMonth);
    calPrevMonth.disabled = readOnly || calMonth <= 0;
    calNextMonth.disabled = readOnly || calMonth >= 11;

    const debParsed = parseDate2027(dateDebutInput.value);
    const finParsed = parseDate2027(dateFinInput.value);
    const selStart = (debParsed && !debParsed.error) ? toDayNum(debParsed.ts) : null;
    const selEndRaw = (finParsed && !finParsed.error) ? toDayNum(finParsed.ts) : null;
    const selEnd = (selStart !== null && selEndRaw !== null && selEndRaw >= selStart) ? selEndRaw : selStart;

    const firstDayNum = Math.floor(Date.UTC(2027, calMonth, 1) / 86400000);
    const daysInMonth = new Date(Date.UTC(2027, calMonth + 1, 0)).getUTCDate();
    const leadingBlanks = (new Date(Date.UTC(2027, calMonth, 1)).getUTCDay() + 6) % 7;

    miniCalGrid.innerHTML = "";
    for (let i = 0; i < leadingBlanks; i++) {
      const blank = document.createElement("div");
      blank.className = "cal-empty";
      miniCalGrid.appendChild(blank);
    }

    for (let day = 1; day <= daysInMonth; day++) {
      const dNum = firstDayNum + day - 1;
      const iso = dayNumToIso(dNum);
      const wd = dayNumWeekday(dNum);
      const isWe = wd === 0 || wd === 6;
      const ferieName = feriesMap.get(iso) || "";
      const meta = (getDayMeta && getDayMeta(dNum, iso, isWe, ferieName)) || {};
      const hasCycle = Boolean(meta.hasCycle);
      const hasEntry = Boolean(meta.hasEntry);
      const extraTips = Array.isArray(meta.tips) ? meta.tips : [];

      const btn = document.createElement("button");
      btn.type = "button";
      btn.className = "cal-day";
      btn.dataset.iso = iso;
      btn.disabled = readOnly;
      if (isWe) btn.classList.add("cal-we");
      if (ferieName) btn.classList.add("cal-ferie");
      if (hasCycle) btn.classList.add("cal-has-cycle");
      if (hasEntry) btn.classList.add("cal-has-entry");
      if (selStart !== null) {
        if (dNum === selStart) btn.classList.add("cal-start");
        if (dNum === selEnd) btn.classList.add("cal-end");
        if (dNum > selStart && dNum < selEnd) btn.classList.add("cal-in-range");
      }

      const tips = [dayNumToFr(dNum)];
      if (ferieName) tips.push(ferieName);
      for (const t of extraTips) {
        if (t) tips.push(t);
      }
      btn.title = tips.join(" — ");

      const numSpan = document.createElement("span");
      numSpan.className = "cal-num";
      numSpan.textContent = String(day);
      btn.appendChild(numSpan);

      const dots = document.createElement("span");
      dots.className = "cal-dots";
      const dotClasses = [];
      if (ferieName) dotClasses.push("dot-ferie");
      if (hasCycle) dotClasses.push("dot-cycle");
      if (hasEntry) dotClasses.push("dot-entry");
      for (const cls of dotClasses) {
        const d = document.createElement("span");
        d.className = "cal-dot " + cls;
        dots.appendChild(d);
      }
      btn.appendChild(dots);
      miniCalGrid.appendChild(btn);
    }

    btnClearDates.classList.toggle("hidden", readOnly || (!dateDebutInput.value && !dateFinInput.value));
  }

  btnToggleCal.addEventListener("click", () => {
    calOpen = !calOpen;
    miniCalWrap.classList.toggle("cal-open", calOpen);
    btnToggleCal.textContent = calOpen ? "Masquer le calendrier" : "Ouvrir le calendrier";
    btnToggleCal.setAttribute("aria-expanded", String(calOpen));
  });

  btnClearDates.addEventListener("click", () => {
    if (isReadOnly && isReadOnly()) return;
    dateDebutInput.value = "";
    dateFinInput.value = "";
    render();
    if (onDatesChanged) onDatesChanged({ cleared: true });
  });

  calPrevMonth.addEventListener("click", () => {
    if (calMonth > 0) {
      calMonth--;
      render();
    }
  });

  calNextMonth.addEventListener("click", () => {
    if (calMonth < 11) {
      calMonth++;
      render();
    }
  });

  calMonthSelect.addEventListener("change", () => {
    calMonth = Number(calMonthSelect.value) || 0;
    render();
  });

  miniCalGrid.addEventListener("click", (ev) => {
    if (isReadOnly && isReadOnly()) return;
    const btn = ev.target.closest(".cal-day[data-iso]");
    if (!btn) return;
    const clickedIso = btn.dataset.iso;
    const curDeb = dateDebutInput.value;
    const curFin = dateFinInput.value;
    if (!curDeb || (curDeb && curFin)) {
      dateDebutInput.value = clickedIso;
      dateFinInput.value = "";
    } else if (clickedIso === curDeb) {
      dateFinInput.value = "";
    } else if (clickedIso < curDeb) {
      dateFinInput.value = curDeb;
      dateDebutInput.value = clickedIso;
    } else {
      dateFinInput.value = clickedIso;
    }
    render();
    if (onDatesChanged) onDatesChanged({ fromGrid: true });
  });

  function syncFromInputs(isChangeEvent) {
    const parsed = parseDate2027(dateDebutInput.value);
    if (parsed && !parsed.error && dateDebutInput.value.length === 10) {
      calMonth = Math.max(0, Math.min(11, Number(dateDebutInput.value.slice(5, 7)) - 1));
    }
    render();
    if (onDatesChanged) onDatesChanged({ fromInput: true, clearError: Boolean(isChangeEvent) });
  }

  [dateDebutInput, dateFinInput].forEach((el) => {
    el.addEventListener("input", () => syncFromInputs(false));
    el.addEventListener("change", () => syncFromInputs(true));
  });

  return {
    render,
  };
}
"""

SUCCESS_VIEW_HTML = """
    <div id="successView" class="success-box">
      <div class="success-icon" aria-hidden="true">
        <svg width="22" height="22" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2.5" stroke-linecap="round" stroke-linejoin="round">
          <polyline points="20 6 9 17 4 12"></polyline>
        </svg>
      </div>
      <h2 class="success-title">Enregistrement effectué avec succès.</h2>
      <div id="recapBox" class="recap"></div>
      <button type="button" id="btnNewEntry" class="btn-primary">Soumettre une nouvelle saisie</button>
    </div>
"""


_MOIS_2027_NOMS = (
    "Janvier 2027", "Février 2027", "Mars 2027", "Avril 2027",
    "Mai 2027", "Juin 2027", "Juillet 2027", "Août 2027",
    "Septembre 2027", "Octobre 2027", "Novembre 2027", "Décembre 2027",
)


def _construire_bloc_mini_calendrier_html(legend_items, indent="                "):
    """Construit le bloc HTML partagé du mini-calendrier (ouvert par défaut, masquable)."""
    mois_opts = "\n".join(
        f'{indent}      <option value="{idx}">{nom}</option>'
        for idx, nom in enumerate(_MOIS_2027_NOMS)
    )
    legend_html = "\n".join(
        f'{indent}    <span class="cal-leg-item"><span class="cal-dot {html.escape(dot_cls, quote=True)}"></span>{html.escape(label)}</span>'
        for dot_cls, label in legend_items
    )
    return (
        f'{indent}<div class="dates-toolbar">\n'
        f'{indent}  <span class="hint" style="margin-top:0;">Un clic pour 1 jour, deux clics pour une plage.</span>\n'
        f'{indent}  <div style="display:flex; gap:5px; align-items:center;">\n'
        f'{indent}    <button type="button" id="btnToggleCal" class="btn-toggle-cal" aria-expanded="true">Masquer le calendrier</button>\n'
        f'{indent}    <button type="button" id="btnClearDates" class="btn-clear-dates hidden">Effacer dates</button>\n'
        f'{indent}  </div>\n'
        f'{indent}</div>\n'
        f'{indent}<div id="miniCalWrap" class="mini-cal-wrap cal-open">\n'
        f'{indent}  <div class="mini-cal-head">\n'
        f'{indent}    <button type="button" id="calPrevMonth" class="cal-nav-btn" aria-label="Mois précédent">&lsaquo;</button>\n'
        f'{indent}    <select id="calMonthSelect" aria-label="Mois affiché en 2027">\n'
        f'{mois_opts}\n'
        f'{indent}    </select>\n'
        f'{indent}    <button type="button" id="calNextMonth" class="cal-nav-btn" aria-label="Mois suivant">&rsaquo;</button>\n'
        f'{indent}  </div>\n'
        f'{indent}  <div class="cal-weekdays" aria-hidden="true">\n'
        f'{indent}    <span>Lun</span><span>Mar</span><span>Mer</span><span>Jeu</span><span>Ven</span><span>Sam</span><span>Dim</span>\n'
        f'{indent}  </div>\n'
        f'{indent}  <div id="miniCalGrid" class="mini-cal-grid"></div>\n'
        f'{indent}  <div class="cal-legend">\n'
        f'{legend_html}\n'
        f'{indent}  </div>\n'
        f'{indent}</div>'
    )


def _wrap_html_doc(title, body_inner, extra_css="", wrap_class="wrap", card_class="card"):
    """Enveloppe un corps de formulaire dans un document HTML autonome pour Custom Widget Builder."""
    style_css = FORM_COMPACT_CSS + ("\n" + extra_css if extra_css else "")
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{title}</title>\n"
        '  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>\n'
        f"  <style>{style_css}</style>\n"
        "</head>\n"
        "<body>\n"
        f'  <div class="{wrap_class}">\n'
        f'    <div class="{card_class}">\n'
        f"{body_inner}\n"
        "    </div>\n"
        "  </div>\n"
        "</body>\n"
        "</html>"
    )


def generer_widget_formulaire_demande(mode="agent", agents_choices=None):
    """Génère le code HTML et JS du formulaire de déclaration (mode 'agent' ou 'tiers')."""
    if mode not in ("agent", "tiers"):
        raise ValueError(f"Mode de formulaire non reconnu : {mode}")

    agents = list(agents_choices or DEFAULT_AGENTS_CHOICES)
    is_tiers = mode == "tiers"
    title = "Saisie pour un tiers (Gestionnaires)" if is_tiers else "Déclarer une activité ou un congé"
    subtitle = (
        "Enregistrement d'un congé ou d'une activité au nom d'un agent pour 2027."
        if is_tiers
        else "Saisie des congés, télétravail, formations ou missions pour 2027."
    )

    creneaux_opts = "\n".join(
        f'              <option value="{html.escape(c, quote=True)}">{html.escape(c)}</option>'
        for c in CRENEAUX_CHOICES
    )
    creneaux_btns = "\n".join(
        f'              <button type="button" class="creneau-btn{" selected" if c == "Journée entière" else ""}" '
        f'data-creneau="{html.escape(c, quote=True)}" aria-pressed="{"true" if c == "Journée entière" else "false"}">'
        f'{html.escape("Matin" if c == "Matin uniquement" else ("Après-midi" if c == "Après-midi uniquement" else c))}</button>'
        for c in CRENEAUX_CHOICES
    )
    motifs_opts = "\n".join(
        f'              <option value="{html.escape(code, quote=True)}">{html.escape(label)}</option>'
        for code, label in MOTIFS_CONGES_OPTIONS
        if code != CASE_VIDE_CODE
    )
    conges_tiles = _construire_tuiles_conges()
    activites_opts = _construire_options_types(use_id_value=False, include_case_vide=False)
    activites_tiles = _construire_tuiles_activites()

    mini_cal_html = _construire_bloc_mini_calendrier_html([
        ("dot-ferie", "Férié"),
        ("dot-cycle", "JOP ou TP"),
        ("dot-entry", "Déjà saisi"),
    ], indent="                ")

    body_html = f"""      <div id="formView">
        <div class="header">
          <h1>{title}</h1>
          <p>{subtitle}</p>
        </div>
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
        <form id="mainForm" novalidate>
          <div class="demande-layout">
            <div class="form-col">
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
                <div class="tabs tabs-3" role="tablist">
                  <button type="button" class="tab-btn active" id="tabConge" role="tab" aria-selected="true">Congé et télétravail</button>
                  <button type="button" class="tab-btn" id="tabActivite" role="tab" aria-selected="false">Activité et mission</button>
                  <button type="button" class="tab-btn tab-btn-effacer" id="tabEffacer" role="tab" aria-selected="false">Présence exceptionnelle</button>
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
                <div id="panelEffacer" class="field hidden">
                  <div class="effacer-box">
                    <strong>Présence exceptionnelle (revenir à présent)</strong>
                    <span>Uniquement pour déclarer une présence sur un JOP ou un temps partiel, ne pas participer à un événement collectif ou libérer un jour dans une plage multi-jours. Pour retirer une saisie simple, cliquez dessus dans le Planning partagé puis sur Supprimer.</span>
                  </div>
                </div>
                <div id="recurrenceWrap" class="recurrence-box hidden">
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
                <div id="inclureWeWrap" class="field hidden" style="margin-top: 6px;">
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
                    <label class="lbl" id="dateDebutLabel" for="dateDebut">Date début</label>
                    <input type="date" id="dateDebut" min="2027-01-01" max="2027-12-31" required>
                  </div>
                  <div class="field">
                    <label class="lbl" for="dateFin">Date fin</label>
                    <input type="date" id="dateFin" min="2027-01-01" max="2027-12-31">
                  </div>
                </div>
{mini_cal_html}
                <div class="field" style="margin-top: 8px;">
                  <label class="lbl" for="creneau">Créneau</label>
                  <select id="creneau" name="Creneau" class="sr-only" tabindex="-1">
{creneaux_opts}
                  </select>
                  <div id="creneauGroup" class="creneau-group" role="group" aria-label="Créneau horaire">
{creneaux_btns}
                  </div>
                </div>
              </div>

              <div class="block" style="margin-bottom: 0;">
                <div class="field">
                  <label class="lbl" for="commentaire">Précisions</label>
                  <textarea id="commentaire" placeholder="Précision facultative..."></textarea>
                </div>
              </div>
            </div>

            <div class="summary-col">
              <div id="liveSummaryCard" class="summary-card">
                <h2 class="summary-title">Synthèse avant enregistrement</h2>
                <p id="summaryEmpty" class="summary-empty">Sélectionnez un agent, une période et un motif pour afficher l'aperçu avant enregistrement.</p>
                <div id="summaryBody" class="hidden"></div>
                <div id="liveConflictAlert" class="live-conflict-alert hidden" role="status"></div>
              </div>
              <div id="errorBox" class="error-box" role="alert"></div>
              <div id="conflictBox" class="conflict-box" role="alert"></div>
              <button type="submit" id="btnSubmit" class="btn-primary">Enregistrer</button>
            </div>
          </div>
        </form>
      </div>"""

    cfg_json = json.dumps({
        "isTiers": is_tiers,
        "fallbackAgents": agents,
        "congesValidation": CONGES_NECESSITANT_VALIDATION,
        "weFeriesValidation": WE_FERIES_NECESSITANT_VALIDATION,
        "motifsValidation": MOTIFS_NECESSITANT_VALIDATION,
        "tileColors": DEMANDE_TILE_COLORS,
        "defaultActiviteColor": DEFAULT_ACTIVITE_COLOR,
    }, ensure_ascii=False)

    js_template = r"""
const CFG = __CFG_JSON__;
__COMMON_JS_HELPERS__

(function() {
  grist.ready({ requiredAccess: "full" });

  let activeTab = "conge";
  let agentCtx = { activeAgents: CFG.fallbackAgents, connectedAgent: null, isManager: CFG.isTiers, validationCongesActive: true, agentRows: [] };
  let feriesMap = new Map(DEFAULT_FERIES_2027);
  let allDemandsRows = [];
  let allEventsRows = [];
  let includedEventDays = new Set();
  let pendingConflictPayload = null;

  const confirmBanner = document.getElementById("confirmBanner");
  const btnCloseConfirm = document.getElementById("btnCloseConfirm");
  const mainForm = document.getElementById("mainForm");
  const agentSelect = document.getElementById("agentSelect");
  const agentLockedBox = document.getElementById("agentLockedBox");
  const agentLockedName = document.getElementById("agentLockedName");
  const dateDebutLabel = document.getElementById("dateDebutLabel");
  const dateDebutInput = document.getElementById("dateDebut");
  const dateFinInput = document.getElementById("dateFin");
  const btnToggleCal = document.getElementById("btnToggleCal");
  const btnClearDates = document.getElementById("btnClearDates");
  const miniCalWrap = document.getElementById("miniCalWrap");
  const calPrevMonth = document.getElementById("calPrevMonth");
  const calMonthSelect = document.getElementById("calMonthSelect");
  const calNextMonth = document.getElementById("calNextMonth");
  const miniCalGrid = document.getElementById("miniCalGrid");
  const creneauSelect = document.getElementById("creneau");
  const creneauGroup = document.getElementById("creneauGroup");
  const tabConge = document.getElementById("tabConge");
  const tabActivite = document.getElementById("tabActivite");
  const tabEffacer = document.getElementById("tabEffacer");
  const panelConge = document.getElementById("panelConge");
  const panelActivite = document.getElementById("panelActivite");
  const panelEffacer = document.getElementById("panelEffacer");
  const motifCongeSelect = document.getElementById("motifConge");
  const congeTilesGrid = document.getElementById("congeTilesGrid");
  const hintCongeLibre = document.getElementById("hintCongeLibre");
  const hintMultiJopTp = document.getElementById("hintMultiJopTp");
  const activiteSelect = document.getElementById("activiteLibre");
  const activiteFilterInput = document.getElementById("activiteFilter");
  const activiteTilesGrid = document.getElementById("activiteTilesGrid");
  const recurrenceWrap = document.getElementById("recurrenceWrap");
  const enableRecurrence = document.getElementById("enableRecurrence");
  const recurrenceDaysBox = document.getElementById("recurrenceDaysBox");
  const recurrenceFreq = document.getElementById("recurrenceFreq");
  const recurrenceWeekdaysRow = document.getElementById("recurrenceWeekdaysRow");
  const recurrencePreview = document.getElementById("recurrencePreview");
  const recurrenceEventsBox = document.getElementById("recurrenceEventsBox");
  const dowCheckboxes = Array.from(document.querySelectorAll(".rec-dow"));
  const inclureWeWrap = document.getElementById("inclureWeWrap");
  const inclureWeCheckbox = document.getElementById("inclureWe");
  const hintWeAuto = document.getElementById("hintWeAuto");
  const summaryEmpty = document.getElementById("summaryEmpty");
  const summaryBody = document.getElementById("summaryBody");
  const liveConflictAlert = document.getElementById("liveConflictAlert");
  const conflictBox = document.getElementById("conflictBox");
  const commentaireInput = document.getElementById("commentaire");
  const btnSubmit = document.getElementById("btnSubmit");
  const recapBox = document.getElementById("recapBox");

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

  function getSelectedAgent() {
    return (!agentSelect.classList.contains("hidden"))
      ? agentSelect.value
      : (agentCtx.connectedAgent || agentSelect.value);
  }

  function clearConflictBox() {
    pendingConflictPayload = null;
    conflictBox.style.display = "none";
    conflictBox.innerHTML = "";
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
      if (famName === "Réunions et formations") {
        const rfOrder = {
          "REUNION": 0,
          "REUNION DE SERVICE": 1,
          "RCM": 2,
          "SEMINAIRE": 3,
          "FORMATION": 4,
          "FORM": 4,
        };
        items.sort((a, b) => {
          const ka = stripAccentsUpper(a.nom);
          const kb = stripAccentsUpper(b.nom);
          const ra = Object.prototype.hasOwnProperty.call(rfOrder, ka) ? rfOrder[ka] : 999;
          const rb = Object.prototype.hasOwnProperty.call(rfOrder, kb) ? rfOrder[kb] : 999;
          if (ra !== rb) return ra - rb;
          return a.nom.localeCompare(b.nom, "fr", { sensitivity: "base" });
        });
      }
      const grp = document.createElement("div");
      grp.className = "famille-group";
      grp.dataset.famille = famName;
      const titleEl = document.createElement("div");
      titleEl.className = "famille-title";
      titleEl.textContent = famName;
      grp.appendChild(titleEl);
      const grid = document.createElement("div");
      grid.className = "tiles-grid tiles-grid-famille";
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
      allDemandsRows = tableToRows(rawDem);
    } catch (e) {
      // Conserver le cache courant si lecture indisponible
    }
  }

  function detectLocalConflicts(agent, debDay, finDay, creneau, newMotif) {
    const end = finDay !== null ? finDay : debDay;
    const newNorm = normalizeMotifCode(newMotif);
    const conflicts = [];
    for (const r of allDemandsRows) {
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

  const miniCal = createMiniCalendarController({
    dateDebutInput,
    dateFinInput,
    btnToggleCal,
    btnClearDates,
    miniCalWrap,
    calPrevMonth,
    calMonthSelect,
    calNextMonth,
    miniCalGrid,
    getFeriesMap: () => feriesMap,
    getDayMeta: (dNum, iso, isWe, ferieName) => {
      const agent = getSelectedAgent();
      const agRow = (agentCtx.agentRows || []).find(r => r.Nom === agent) || null;
      const hasCycle = !isWe && !ferieName && (
        isJopOnSlot(agRow, dNum, "Journée entière") || isTpOnSlot(agRow, dNum, "Journée entière")
      );
      const entries = agent
        ? allDemandsRows.filter((r) => {
            if (r.Agent !== agent || r.Statut_Validation === "Refusée" || r.Motif === "Case vide") return false;
            const r1 = toDayNum(r.Date_Debut);
            if (r1 === null) return false;
            const r2 = toDayNum(r.Date_Fin) ?? r1;
            return r1 <= dNum && dNum <= r2;
          })
        : [];
      const tips = [];
      if (hasCycle) tips.push("JOP ou temps partiel");
      if (entries.length > 0) {
        tips.push(entries.map(e => (e.Motif || "Saisie") + " (" + (e.Statut_Validation || "") + ")").join(", "));
      }
      return { hasCycle, hasEntry: entries.length > 0, tips };
    },
    isReadOnly: () => false,
    onDatesChanged: (info) => {
      clearConflictBox();
      if (!info || !info.fromInput || info.clearError) {
        showError(null);
      }
      updateFormConditionalUI();
    },
  });

  function renderMiniCalendar() {
    miniCal.render();
  }

  function formatHalfDaysFr(halfCount) {
    if (halfCount === 0) return "0 jour";
    if (halfCount === 1) return "0,5 jour (1 demi-journée)";
    const days = halfCount / 2;
    const str = Number.isInteger(days) ? String(days) : String(days).replace(".", ",");
    return str + (days > 1 ? " jours" : " jour");
  }

  function getSelectedDisplayLabel() {
    if (activeTab === "effacer") return "Présence exceptionnelle (revenir à présent)";
    const sel = activeTab === "conge" ? motifCongeSelect : activiteSelect;
    const opt = sel.options[sel.selectedIndex];
    return opt && opt.value ? opt.textContent : sel.value;
  }

  function renderLiveSummary() {
    const agent = getSelectedAgent();
    const debParsed = parseDate2027(dateDebutInput.value);
    const finParsed = dateFinInput.value ? parseDate2027(dateFinInput.value) : null;
    const creneau = creneauSelect.value || "Journée entière";
    const rawMotif = activeTab === "conge"
      ? motifCongeSelect.value.trim()
      : (activeTab === "activite" ? activiteSelect.value.trim() : "Case vide");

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
    summaryEmpty.textContent = "Sélectionnez un agent, une période et un motif pour afficher l'aperçu avant enregistrement.";

    const periode = finParsed && finParsed.label !== debParsed.label
      ? debParsed.label + " au " + finParsed.label
      : debParsed.label;
    const isMulti = finDay > debDay;
    const normMotif = normalizeMotifCode(rawMotif);
    const agRow = (agentCtx.agentRows || []).find(r => r.Nom === agent) || null;
    const colors = activeTab === "effacer"
      ? { bg: "#fff7ed", fg: "#9a3412", bd: "#fed7aa" }
      : getTileColors(rawMotif);
    const displayLbl = getSelectedDisplayLabel();

    let countDisplay = "";
    const notes = [];
    let alertHtml = "";
    let alertBlocking = false;

    if (activeTab === "effacer") {
      const ov = allDemandsRows.filter((r) => {
        if (r.Agent !== agent || r.Statut_Validation === "Refusée") return false;
        const r1 = toDayNum(r.Date_Debut);
        if (r1 === null) return false;
        const r2 = toDayNum(r.Date_Fin) ?? r1;
        return r2 >= debDay && r1 <= finDay && creneauxOverlap(r.Creneau, creneau);
      });
      const deletable = ov.filter((r) => {
        const r1 = toDayNum(r.Date_Debut);
        const r2 = toDayNum(r.Date_Fin) ?? r1;
        return r1 >= debDay && r2 <= finDay && (creneau === "Journée entière" || (r.Creneau || "Journée entière") === creneau) && canAgentDeleteDemand(r, agentCtx);
      });
      let targetDays = 0;
      for (let d = debDay; d <= finDay; d++) {
        if (!inclureWeCheckbox.checked && isWeOrHoliday(d, feriesMap)) continue;
        targetDays++;
      }
      countDisplay = formatHalfDaysFr(targetDays * (creneau === "Journée entière" ? 2 : 1));
      if (deletable.length > 0) {
        notes.push(deletable.length + " saisie(s) modifiable(s) seront supprimée(s).");
      } else if (ov.length === 0) {
        notes.push("Aucune saisie personnelle trouvée : retour au statut présent (ou maintien hors cycle).");
      }
      const protectedOv = ov.length - deletable.length;
      if (protectedOv > 0) {
        alertHtml = "<strong>Attention :</strong> " + protectedOv + " saisie(s) déjà validée(s) ou partiellement couverte(s) ne seront pas supprimées directement (un masque retour à présent sera appliqué).";
      }
    } else if (activeTab === "conge" && Boolean(rawMotif) && rawMotif !== "Case vide" && enableRecurrence.checked) {
      const freq = recurrenceFreq ? recurrenceFreq.value : "weekly";
      const selectedDows = dowCheckboxes.filter(cb => cb.checked).map(cb => Number(cb.value));
      const plan = planRecurrenceDates({
        agent, debDay, finDay, freq, selectedDows, creneau,
        agentCtx, feriesMap, demRows: allDemandsRows, planRows: [], evRows: allEventsRows,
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
      const preserveCycle = activeTab === "conge" && isMulti && ["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA"].includes(normMotif);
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
      if (posedHalf === 0 && !includeOff && (weExcluded > 0 || feriesExcluded.length > 0)) {
        alertBlocking = true;
        alertHtml = "<strong>Période non ouvrée :</strong> seuls des week-ends ou jours fériés figurent sur cette plage.";
      } else if (localCheck.strictDuplicate) {
        alertBlocking = true;
        const rDup = localCheck.strictDuplicate;
        alertHtml = "<strong>Doublon détecté :</strong> une saisie identique (" + escapeHtml(rDup.Motif || rawMotif) + ") existe déjà sur cette période.";
      } else if (localCheck.conflicts.length > 0) {
        const labels = localCheck.conflicts.map((c) => {
          const d1 = dayNumToFr(c.rDeb);
          const d2 = dayNumToFr(c.rFin);
          return escapeHtml((c.row.Motif || "Saisie") + " (" + (d2 !== d1 ? d1 + " → " + d2 : d1) + ")");
        });
        if (localCheck.canReplaceAll) {
          alertHtml = "<strong>Chevauchement détecté :</strong> " + labels.join(", ") + ". Vous pourrez remplacer cette saisie au clic sur Enregistrer.";
        } else {
          alertBlocking = true;
          alertHtml = "<strong>Absence validée existante :</strong> " + labels.join(", ") + ". Passez par « Mon espace » pour demander son annulation.";
        }
      }
    }

    const statutLabel = computeStatusLabel(
      activeTab === "conge" ? rawMotif : "",
      activeTab === "conge" ? "" : rawMotif,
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
        '<div class="summary-row"><span class="summary-k">' + (activeTab === "effacer" ? "Volume ciblé" : "Volume réel posé") + '</span><span class="summary-v">' + escapeHtml(countDisplay) + "</span></div>" +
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

    const rawMotif = activeTab === "conge"
      ? motifCongeSelect.value.trim()
      : (activeTab === "activite" ? activiteSelect.value.trim() : "Case vide");
    const normMotif = normalizeMotifCode(rawMotif);
    const hasWeOrJf = debDay !== null && periodHasWeOrHoliday(debDay, finDay, feriesMap);

    if (MOTIFS_WE_AUTO.has(normMotif)) {
      inclureWeWrap.classList.add("hidden");
      inclureWeCheckbox.checked = false;
      hintWeAuto.classList.toggle("hidden", !hasWeOrJf);
    } else if (!hasWeOrJf || MOTIFS_SANS_INCLURE_WE.has(normMotif)) {
      inclureWeWrap.classList.add("hidden");
      inclureWeCheckbox.checked = false;
      hintWeAuto.classList.add("hidden");
    } else {
      inclureWeWrap.classList.remove("hidden");
      hintWeAuto.classList.add("hidden");
    }

    const showRecurrence = activeTab === "conge"
      && Boolean(motifCongeSelect.value)
      && motifCongeSelect.value !== "Case vide";
    if (hintMultiJopTp) {
      const showPreservHint = activeTab === "conge"
        && !enableRecurrence.checked
        && debDay !== null && finDay !== null && finDay > debDay
        && ["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA"].includes(normMotif);
      hintMultiJopTp.classList.toggle("hidden", !showPreservHint);
    }
    recurrenceWrap.classList.toggle("hidden", !showRecurrence);
    if (dateDebutLabel) {
      dateDebutLabel.textContent = (showRecurrence && enableRecurrence.checked) ? "Premier jour à poser" : "Date début";
    }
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
          recurrencePreview.textContent = "Choisissez le premier jour à poser dans le champ ci-dessous.";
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
            agentCtx, feriesMap, demRows: allDemandsRows, planRows: [], evRows: allEventsRows,
          });
          const validEvDays = new Set(plan.eventConflicts.map(e => e.day));
          includedEventDays = new Set(Array.from(includedEventDays).filter(d => validEvDays.has(d)));
          const includedCount = includedEventDays.size;
          const totalReady = plan.readyDates.length + includedCount;
          const motifCode = motifCongeSelect.value.trim();
          recurrencePreview.textContent = totalReady + " date(s) de " + motifCode + " à créer (fériés, JOP, TP et saisies existantes ignorés automatiquement).";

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

    btnSubmit.textContent = activeTab === "effacer" ? "Enregistrer la présence" : "Enregistrer";
    btnSubmit.classList.toggle("btn-effacer", activeTab === "effacer");
    renderLiveSummary();
  }

  function setTab(tab) {
    activeTab = tab;
    const isC = tab === "conge";
    const isA = tab === "activite";
    const isE = tab === "effacer";
    tabConge.classList.toggle("active", isC);
    tabActivite.classList.toggle("active", isA);
    tabEffacer.classList.toggle("active", isE);
    tabConge.setAttribute("aria-selected", String(isC));
    tabActivite.setAttribute("aria-selected", String(isA));
    tabEffacer.setAttribute("aria-selected", String(isE));
    panelConge.classList.toggle("hidden", !isC);
    panelActivite.classList.toggle("hidden", !isA);
    panelEffacer.classList.toggle("hidden", !isE);
    commentaireInput.placeholder = isA
      ? "Détail de l'activité (lieu, dossier, objet...)..."
      : (isE ? "Motif facultatif (permanence, renfort...)..." : "Précision facultative...");
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  }

  tabConge.addEventListener("click", () => setTab("conge"));
  tabActivite.addEventListener("click", () => setTab("activite"));
  tabEffacer.addEventListener("click", () => setTab("effacer"));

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

  btnCloseConfirm.addEventListener("click", () => {
    confirmBanner.classList.add("hidden");
  });

  agentSelect.addEventListener("change", () => {
    clearConflictBox();
    showError(null);
    renderMiniCalendar();
    updateFormConditionalUI();
  });

  creneauSelect.addEventListener("change", () => {
    syncCreneauButtonsUI();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });

  motifCongeSelect.addEventListener("change", () => {
    syncCongesTilesUI();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });

  activiteSelect.addEventListener("change", () => {
    syncActiviteTilesUI();
    clearConflictBox();
    showError(null);
    updateFormConditionalUI();
  });

  [enableRecurrence, recurrenceFreq, inclureWeCheckbox, ...dowCheckboxes].forEach((el) => {
    if (!el) return;
    el.addEventListener("change", () => {
      clearConflictBox();
      showError(null);
      updateFormConditionalUI();
    });
  });

  function applyAgentField() {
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

    if (!CFG.isTiers && agentCtx.connectedAgent && !agentCtx.isManager) {
      agentSelect.value = agentCtx.connectedAgent;
      agentSelect.classList.add("hidden");
      agentLockedName.textContent = agentCtx.connectedAgent;
      agentLockedBox.classList.remove("hidden");
    } else {
      agentLockedBox.classList.add("hidden");
      agentSelect.classList.remove("hidden");
      if (!CFG.isTiers && agentCtx.connectedAgent) {
        agentSelect.value = agentCtx.connectedAgent;
      } else {
        agentSelect.value = "";
      }
    }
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

  function renderRecap(data) {
    const isWait = data.statut.startsWith("En attente");
    const periode = data.finLabel && data.finLabel !== data.debutLabel
      ? data.debutLabel + " au " + data.finLabel
      : data.debutLabel;
    let extraRows = "";
    if (data.recurrenceSummary) {
      const rs = data.recurrenceSummary;
      const unitLbl = data.creneau === "Journée entière" ? " journée(s)" : " demi-journée(s)";
      extraRows += '<div class="recap-row"><span class="recap-k">Dates créées</span><span class="recap-v">' + escapeHtml(String(rs.createdCount) + unitLbl) + '</span></div>';
      if (rs.skipped.feries.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Fériés ignorés</span><span class="recap-v">' + escapeHtml(rs.skipped.feries.join(", ")) + '</span></div>';
      }
      if (rs.skipped.jop.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">JOP préservés</span><span class="recap-v">' + escapeHtml(rs.skipped.jop.join(", ")) + '</span></div>';
      }
      if (rs.skipped.tp && rs.skipped.tp.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Temps partiel préservé</span><span class="recap-v">' + escapeHtml(rs.skipped.tp.join(", ")) + '</span></div>';
      }
      if (rs.skipped.existants.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Déjà saisis</span><span class="recap-v">' + escapeHtml(rs.skipped.existants.join(", ")) + '</span></div>';
      }
      if (rs.skipped.evenements.length) {
        extraRows += '<div class="recap-row"><span class="recap-k">Événements</span><span class="recap-v">' + escapeHtml(rs.skipped.evenements.join(", ")) + '</span></div>';
      }
    }
    recapBox.innerHTML =
      '<div class="recap-row"><span class="recap-k">Agent</span><span class="recap-v">' + escapeHtml(data.agent) + '</span></div>' +
      '<div class="recap-row"><span class="recap-k">Période</span><span class="recap-v">' + escapeHtml(periode + " (" + data.creneau + ")") + '</span></div>' +
      '<div class="recap-row"><span class="recap-k">Saisie</span><span class="recap-v">' + escapeHtml(data.motifDisplay) + '</span></div>' +
      extraRows +
      (data.commentaire
        ? '<div class="recap-row"><span class="recap-k">Précisions</span><span class="recap-v">' + escapeHtml(data.commentaire) + '</span></div>'
        : '') +
      '<div class="recap-row"><span class="recap-k">Statut</span><span class="recap-v ' + (isWait ? "status-wait" : "status-ok") + '">' + escapeHtml(data.statut) + '</span></div>';
  }

  async function submitActionsAndShowRecap(actions, recapData) {
    const keptAgent = getSelectedAgent();
    await grist.docApi.applyUserActions(actions);
    clearConflictBox();
    showError(null);
    renderRecap(recapData);
    confirmBanner.classList.remove("hidden");

    dateDebutInput.value = "";
    dateFinInput.value = "";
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

    await refreshDemandsCache();
    syncCongesTilesUI();
    syncActiviteTilesUI();
    syncCreneauButtonsUI();
    renderMiniCalendar();
    updateFormConditionalUI();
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
        ? '<p style="margin: 4px 0 8px;">Une ou plusieurs de ces absences sont déjà validées et ne peuvent pas être remplacées directement. Passez par « Mon espace » (bloc « Mes saisies 2027 ») pour demander leur annulation au préalable.</p>'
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

  mainForm.addEventListener("submit", async (ev) => {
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
    if (activeTab === "conge") {
      motifConge = motifCongeSelect.value.trim();
      if (!motifConge) {
        showError("Veuillez choisir un motif dans la liste.");
        return;
      }
      isCaseVide = motifConge === "Case vide";
    } else if (activeTab === "activite") {
      activiteLibre = activiteSelect.value.trim();
      if (!activiteLibre) {
        showError("Veuillez choisir une activité dans la liste.");
        return;
      }
      isCaseVide = activiteLibre === "Case vide";
    } else {
      isCaseVide = true;
    }

    const inclureWe = inclureWeCheckbox.checked;
    const commentaire = commentaireInput.value.trim();
    if (isCaseVide) {
      motifConge = "";
      activiteLibre = "Case vide";
    }

    const debDay = toDayNum(deb.ts);
    const finDay = fin ? toDayNum(fin.ts) : debDay;
    const normMotif = normalizeMotifCode(motifConge || activiteLibre);
    const isRecurrenceMode = activeTab === "conge"
      && Boolean(motifConge)
      && motifConge !== "Case vide"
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
        btnSubmit.textContent = activeTab === "effacer" ? "Enregistrer la présence" : "Enregistrer";
      }
      return;
    }

    if (!isCaseVide && !inclureWe && !MOTIFS_WE_AUTO.has(normMotif)) {
      const offCheck = periodAllWeOrHoliday(debDay, finDay, feriesMap);
      if (offCheck.allOff) {
        const detail = offCheck.holidayNames.length
          ? " (" + offCheck.holidayNames.join(", ") + ")"
          : "";
        showError("La période sélectionnée ne couvre que des week-ends ou jours fériés" + detail + ". Utilisez un code adapté (ST, DT, JFT) ou cochez l'inclusion si applicable.");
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
      motifDisplay: isCaseVide ? "Présence exceptionnelle (revenir à présent)" : (motifConge || activiteLibre),
      commentaire,
      statut: computeStatusLabel(motifConge, activiteLibre, agent),
    };

    btnSubmit.disabled = true;
    btnSubmit.textContent = "Vérification...";
    try {
      if (!isCaseVide) {
        const check = await inspectDemandesConflicts(agent, debDay, finDay, creneau, motifConge || activiteLibre, agentCtx);
        if (check.strictDuplicate) {
          const rDup = check.strictDuplicate;
          const dupDeb = dayNumToFr(toDayNum(rDup.Date_Debut));
          showError("Doublon détecté : une saisie identique (" + (rDup.Motif || recapData.motifDisplay) + " le " + dupDeb + ") existe déjà sur cette période.");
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
      btnSubmit.textContent = activeTab === "effacer" ? "Effacer sur cette période" : "Enregistrer";
    }
  });

  (async function init() {
    const [ctx, feries, loadedTypes, rawDem, rawEv] = await Promise.all([
      loadAgentContext(CFG.fallbackAgents),
      loadFeries2027(),
      refreshTypesSelect(activiteSelect, "-- Sélectionnez une activité --", false, false),
      grist.docApi.fetchTable("Demandes_Periodes").catch(() => null),
      grist.docApi.fetchTable("Evenements_Collectifs").catch(() => null),
      loadPlanningYear(),
    ]);
    agentCtx = ctx;
    feriesMap = feries;
    if (rawDem) {
      allDemandsRows = tableToRows(rawDem);
    }
    if (rawEv) {
      allEventsRows = tableToRows(rawEv);
    }
    if (loadedTypes) {
      rebuildActiviteTilesFromSelect();
    }
    if (hintCongeLibre) {
      hintCongeLibre.classList.toggle("hidden", agentCtx.validationCongesActive !== false);
    }
    applyAgentField();
    syncCongesTilesUI();
    syncActiviteTilesUI();
    syncCreneauButtonsUI();
    renderMiniCalendar();
    updateFormConditionalUI();
  })();
})();
"""
    js_code = (
        js_template
        .replace("__CFG_JSON__", cfg_json)
        .replace("__COMMON_JS_HELPERS__", COMMON_JS_HELPERS.strip())
    )
    return {
        "_html": _wrap_html_doc(
            title,
            body_html,
            extra_css=DEMANDE_MODERN_CSS,
            wrap_class="wrap wrap-demande",
            card_class="card card-demande",
        ),
        "_js": js_code.strip(),
    }


def generer_widget_formulaire_evenement(agents_choices=None):
    """Génère le code HTML et JS du formulaire d'événements collectifs (Evenements_Collectifs)."""
    agents = list(agents_choices or DEFAULT_AGENTS_CHOICES)
    creneaux_opts = "\n".join(
        f'              <option value="{c}">{c}</option>' for c in CRENEAUX_CHOICES
    )
    types_opts = _construire_options_types(use_id_value=True)
    mini_cal_html = _construire_bloc_mini_calendrier_html([
        ("dot-ferie", "Férié"),
        ("dot-entry", "Événement déjà planifié"),
    ], indent="            ")

    body_html = f"""      <div id="formView">
        <div class="header">
          <h1>Enregistrer un événement</h1>
          <p>Caractéristiques de l'opération et agents mobilisés pour 2027.</p>
        </div>
        <div id="managerOnlyBanner" class="error-box" style="display:none; background:#fff7ed; color:#9a3412; border-color:#fed7aa;">Réservé aux gestionnaires (consultation seule).</div>
        <div id="errorBox" class="error-box" role="alert"></div>
        <form id="eventForm" novalidate>
          <div class="block">
            <div class="field">
              <label class="lbl" for="typeEvenement">Type d'événement <span class="req">*</span></label>
              <select id="typeEvenement" required>
                <option value="">-- Sélectionnez un type --</option>
{types_opts}
              </select>
            </div>
            <div class="field">
              <label class="lbl" for="intitule">Intitulé / Description <span class="req">*</span></label>
              <input type="text" id="intitule" placeholder="Ex : Opération contrôle eau secteur Nord" required>
            </div>
          </div>

          <div class="block">
            <div class="grid-2">
              <div class="field">
                <label class="lbl" for="dateDebut">Date de début <span class="req">*</span></label>
                <input type="date" id="dateDebut" min="2027-01-01" max="2027-12-31" required>
              </div>
              <div class="field">
                <label class="lbl" for="dateFin">Date de fin</label>
                <input type="date" id="dateFin" min="2027-01-01" max="2027-12-31">
              </div>
            </div>
{mini_cal_html}
            <div class="field" style="margin-top: 6px;">
              <label class="lbl" for="creneau">Créneau horaire</label>
              <select id="creneau">
{creneaux_opts}
              </select>
            </div>
          </div>

          <div class="block">
            <label class="lbl">Mobilisation des agents</label>
            <div class="field">
              <label class="check-row">
                <input type="checkbox" id="toutLeService">
                <span>Tout le service concerné</span>
              </label>
            </div>
            <div id="agentsGrid" class="agents-grid"></div>
          </div>

          <button type="submit" id="btnSubmit" class="btn-primary">Enregistrer</button>
        </form>
      </div>
{SUCCESS_VIEW_HTML}"""

    cfg_json = json.dumps({
        "fallbackAgents": agents,
        "fallbackTypes": DEFAULT_TYPES_EVENEMENTS,
    }, ensure_ascii=False)

    js_template = r"""
const CFG = __CFG_JSON__;
__COMMON_JS_HELPERS__

(function() {
  grist.ready({ requiredAccess: "full" });

  let activeAgents = CFG.fallbackAgents.slice();
  let typesMap = new Map(CFG.fallbackTypes.map(t => [String(t.id), t.Nom]));
  let feriesMap = new Map(DEFAULT_FERIES_2027);
  let allEventsRows = [];
  let isReadOnly = false;

  const formView = document.getElementById("formView");
  const successView = document.getElementById("successView");
  const eventForm = document.getElementById("eventForm");
  const typeSelect = document.getElementById("typeEvenement");
  const dateDebutInput = document.getElementById("dateDebut");
  const dateFinInput = document.getElementById("dateFin");
  const btnToggleCal = document.getElementById("btnToggleCal");
  const btnClearDates = document.getElementById("btnClearDates");
  const miniCalWrap = document.getElementById("miniCalWrap");
  const calPrevMonth = document.getElementById("calPrevMonth");
  const calMonthSelect = document.getElementById("calMonthSelect");
  const calNextMonth = document.getElementById("calNextMonth");
  const miniCalGrid = document.getElementById("miniCalGrid");
  const toutLeService = document.getElementById("toutLeService");
  const agentsGrid = document.getElementById("agentsGrid");
  const btnSubmit = document.getElementById("btnSubmit");
  const btnNewEntry = document.getElementById("btnNewEntry");
  const recapBox = document.getElementById("recapBox");

  const miniCal = createMiniCalendarController({
    dateDebutInput,
    dateFinInput,
    btnToggleCal,
    btnClearDates,
    miniCalWrap,
    calPrevMonth,
    calMonthSelect,
    calNextMonth,
    miniCalGrid,
    getFeriesMap: () => feriesMap,
    getDayMeta: (dNum) => {
      const dayEvents = allEventsRows.filter((r) => {
        const r1 = toDayNum(r.Date_Debut);
        if (r1 === null) return false;
        const r2 = toDayNum(r.Date_Fin) ?? r1;
        return r1 <= dNum && dNum <= r2;
      });
      if (dayEvents.length === 0) return null;
      return {
        hasEntry: true,
        tips: [dayEvents.map((e) => {
          const lbl = e.Intitule || typesMap.get(String(e.Type_Evenement)) || "Événement";
          return lbl + (e.Creneau && e.Creneau !== "Journée entière" ? " (" + e.Creneau + ")" : "");
        }).join(", ")],
      };
    },
    isReadOnly: () => isReadOnly,
    onDatesChanged: () => {
      showError(null);
    },
  });

  function renderMiniCalendar() {
    miniCal.render();
  }

  function renderAgentsCheckboxes(list) {
    agentsGrid.innerHTML = "";
    for (const nom of list) {
      const lbl = document.createElement("label");
      lbl.className = "check-row";
      const cb = document.createElement("input");
      cb.type = "checkbox";
      cb.value = nom;
      cb.className = "agent-cb";
      const span = document.createElement("span");
      span.textContent = nom;
      lbl.appendChild(cb);
      lbl.appendChild(span);
      agentsGrid.appendChild(lbl);
    }
  }

  toutLeService.addEventListener("change", () => {
    agentsGrid.classList.toggle("disabled", toutLeService.checked);
  });

  function renderRecap(data) {
    const periode = data.finLabel && data.finLabel !== data.debutLabel
      ? data.debutLabel + " au " + data.finLabel
      : data.debutLabel;
    recapBox.innerHTML =
      '<div class="recap-row"><span class="recap-k">Type</span><span class="recap-v">' + escapeHtml(data.typeLabel) + '</span></div>' +
      '<div class="recap-row"><span class="recap-k">Intitulé</span><span class="recap-v">' + escapeHtml(data.intitule) + '</span></div>' +
      '<div class="recap-row"><span class="recap-k">Période</span><span class="recap-v">' + escapeHtml(periode + " (" + data.creneau + ")") + '</span></div>' +
      '<div class="recap-row"><span class="recap-k">Agents</span><span class="recap-v">' + escapeHtml(data.mobilisation) + '</span></div>';
  }

  function resetForm() {
    eventForm.reset();
    document.getElementById("creneau").value = "Journée entière";
    agentsGrid.classList.remove("disabled");
    showError(null);
    renderMiniCalendar();
    successView.style.display = "none";
    formView.style.display = "block";
    typeSelect.focus();
  }

  btnNewEntry.addEventListener("click", resetForm);

  eventForm.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    showError(null);

    const typeId = Number(typeSelect.value);
    if (!typeSelect.value || isNaN(typeId)) {
      showError("Veuillez sélectionner un type d'événement.");
      return;
    }

    const intitule = document.getElementById("intitule").value.trim();
    if (!intitule) {
      showError("Veuillez saisir un intitulé ou une description.");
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

    const creneau = document.getElementById("creneau").value || "Journée entière";
    const allService = toutLeService.checked;
    const selectedAgents = allService
      ? []
      : Array.from(document.querySelectorAll(".agent-cb:checked")).map(cb => cb.value);

    btnSubmit.disabled = true;
    btnSubmit.textContent = "Enregistrement...";
    try {
      await grist.docApi.applyUserActions([[
        "AddRecord",
        "Evenements_Collectifs",
        null,
        {
          Type_Evenement: typeId,
          Intitule: intitule,
          Date_Debut: deb.ts,
          Date_Fin: fin ? fin.ts : null,
          Creneau: creneau,
          Tout_Le_Service: allService,
          Agents_Concernes: selectedAgents.length > 0 ? ["L", ...selectedAgents] : null,
        }
      ]]);
      const rawEv = await grist.docApi.fetchTable("Evenements_Collectifs").catch(() => null);
      if (rawEv) {
        allEventsRows = tableToRows(rawEv);
      }
      renderRecap({
        typeLabel: typesMap.get(String(typeId)) || "Événement",
        intitule,
        debutLabel: deb.label,
        finLabel: fin ? fin.label : null,
        creneau,
        mobilisation: allService
          ? "Tout le service"
          : (selectedAgents.length > 0 ? selectedAgents.length + " agent(s)" : "Non précisé"),
      });
      formView.style.display = "none";
      successView.style.display = "block";
    } catch (err) {
      showError(formatGristError(err));
    } finally {
      btnSubmit.disabled = false;
      btnSubmit.textContent = "Enregistrer";
    }
  });

  (async function init() {
    renderAgentsCheckboxes(activeAgents);
    const [ctx, feries, rawEv, loadedMap] = await Promise.all([
      loadAgentContext(CFG.fallbackAgents),
      loadFeries2027(),
      grist.docApi.fetchTable("Evenements_Collectifs").catch(() => null),
      refreshTypesSelect(typeSelect, "-- Sélectionnez un type --", true),
    ]);
    if (ctx.activeAgents && ctx.activeAgents.length > 0) {
      activeAgents = ctx.activeAgents;
      renderAgentsCheckboxes(activeAgents);
    }
    feriesMap = feries;
    if (rawEv) {
      allEventsRows = tableToRows(rawEv);
    }
    if (loadedMap) {
      typesMap = loadedMap;
    }
    isReadOnly = !ctx.isManager;
    renderMiniCalendar();
    const managerOnlyBanner = document.getElementById("managerOnlyBanner");
    if (!ctx.isManager) {
      if (managerOnlyBanner) {
        managerOnlyBanner.style.display = "block";
      }
      Array.from(eventForm.elements).forEach((el) => {
        el.disabled = true;
      });
      btnSubmit.style.display = "none";
      return;
    }
  })();
})();
"""
    js_code = (
        js_template
        .replace("__CFG_JSON__", cfg_json)
        .replace("__COMMON_JS_HELPERS__", COMMON_JS_HELPERS.strip())
    )
    return {
        "_html": _wrap_html_doc(
            "Enregistrer un événement ou une opération",
            body_html,
            extra_css=MINI_CALENDAR_CSS,
        ),
        "_js": js_code.strip(),
    }


def generer_widget_formulaire_tiers(agents_choices=None):
    """Raccourci pour générer le formulaire de saisie pour un tiers (mode gestionnaire)."""
    return generer_widget_formulaire_demande(mode="tiers", agents_choices=agents_choices)


def construire_options_custom_widget(widget_spec):
    """Construit la chaîne JSON de options._grist_Views_section pour Custom Widget Builder."""
    return json.dumps({
        "customView": json.dumps({
            "mode": "url",
            "url": CUSTOM_WIDGET_BUILDER_URL,
            "access": "full",
            "widgetOptions": {
                "_html": widget_spec["_html"],
                "_js": widget_spec["_js"],
            },
        }, ensure_ascii=False)
    }, ensure_ascii=False)
