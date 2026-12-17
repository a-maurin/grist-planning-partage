# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML guidé 'Mes saisies 2027' (Mon espace)."""

import html
import json

from widgets.formulaire_html import (
    CASE_VIDE_CODE,
    COMMON_JS_HELPERS,
    CONGES_NECESSITANT_VALIDATION,
    CRENEAUX_CHOICES,
    DEFAULT_AGENTS_CHOICES,
    MOTIFS_CONGES_OPTIONS,
    MOTIFS_NECESSITANT_VALIDATION,
    WE_FERIES_NECESSITANT_VALIDATION,
    _construire_options_types,
    construire_options_custom_widget,
)

MES_SAISIES_CSS = """
*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: #f8fafc;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Helvetica, Arial, sans-serif;
  font-size: 13px;
  line-height: 1.4;
}
.ms-wrap {
  max-width: 1120px;
  margin: 0 auto;
  padding: 10px 12px 18px;
}
.ms-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 10px 14px;
  margin-bottom: 10px;
}
.ms-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.ms-title {
  margin: 0;
  font-size: 15px;
  font-weight: 700;
  color: #0f172a;
}
.ms-count {
  display: inline-flex;
  align-items: center;
  padding: 2px 9px;
  border-radius: 999px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1d4ed8;
  font-size: 11.5px;
  font-weight: 700;
}
.ms-agent-picker {
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}
.ms-agent-picker label {
  font-size: 12px;
  font-weight: 600;
  color: #475569;
}
.ms-agent-picker select {
  padding: 5px 9px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  background: #ffffff;
  color: #0f172a;
}
.ms-toolbar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  margin-bottom: 10px;
}
.ms-pills {
  display: flex;
  flex-wrap: wrap;
  gap: 6px;
}
.ms-pill {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #334155;
  border-radius: 999px;
  padding: 5px 11px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.ms-pill:hover { background: #f1f5f9; }
.ms-pill.active {
  background: #1d4ed8;
  border-color: #1d4ed8;
  color: #ffffff;
}
.ms-search {
  min-width: 180px;
  flex: 1 1 200px;
  max-width: 300px;
  padding: 6px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 7px;
  font-family: inherit;
  font-size: 12.5px;
  background: #ffffff;
  color: #0f172a;
}
.ms-toolbar-tools {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
  flex: 1 1 320px;
  justify-content: flex-end;
}
.ms-sort-select {
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 7px;
  font-family: inherit;
  font-size: 12.5px;
  font-weight: 600;
  background: #ffffff;
  color: #0f172a;
  cursor: pointer;
  max-width: 100%;
}
.ms-banner {
  display: none;
  border-radius: 7px;
  padding: 8px 11px;
  margin-bottom: 10px;
  font-size: 12.5px;
  font-weight: 600;
}
.ms-banner-ok {
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
}
.ms-banner-err {
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
}
.ms-list {
  display: flex;
  flex-direction: column;
  gap: 8px;
}
.ms-empty {
  background: #ffffff;
  border: 1px dashed #cbd5e1;
  border-radius: 10px;
  padding: 20px;
  text-align: center;
  color: #64748b;
  font-size: 13px;
}
.ms-card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  padding: 10px 13px;
  display: flex;
  flex-wrap: wrap;
  align-items: flex-start;
  justify-content: space-between;
  gap: 10px;
}
.ms-card-main {
  flex: 1 1 320px;
  min-width: 0;
}
.ms-card-top {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 7px;
  margin-bottom: 4px;
}
.ms-dates {
  font-weight: 700;
  color: #0f172a;
  font-size: 13px;
}
.ms-slot {
  font-size: 11.5px;
  color: #475569;
  font-weight: 600;
}
.ms-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
}
.ms-b-motif { background: #e0f2fe; color: #0369a1; }
.ms-b-type-c { background: #fef3c7; color: #92400e; }
.ms-b-type-we { background: #d3f9d8; color: #2b8a3e; }
.ms-b-type-a { background: #dcfce7; color: #166534; }
.ms-b-val { background: #dcfce7; color: #166534; }
.ms-b-att { background: #fef9c3; color: #854d0e; }
.ms-b-ref { background: #fee2e2; color: #991b1b; }
.ms-b-annul { background: #fff7ed; color: #c2410c; border: 1px solid #fdba74; }
.ms-meta {
  font-size: 12px;
  color: #475569;
}
.ms-meta-saisie {
  font-size: 11.5px;
  color: #64748b;
}
.ms-refus {
  margin-top: 4px;
  font-size: 12px;
  color: #991b1b;
  background: #fef2f2;
  border-radius: 5px;
  padding: 4px 8px;
}
.ms-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 6px;
}
.ms-btn {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #1e293b;
  border-radius: 6px;
  padding: 5px 10px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.ms-btn:hover:not(:disabled) { background: #f1f5f9; }
.ms-btn:disabled { opacity: 0.55; cursor: not-allowed; }
.ms-btn-primary {
  background: #2563eb;
  border-color: #2563eb;
  color: #ffffff;
}
.ms-btn-primary:hover:not(:disabled) { background: #1d4ed8; }
.ms-btn-warn {
  background: #fff7ed;
  border-color: #fdba74;
  color: #c2410c;
}
.ms-btn-danger {
  background: #fef2f2;
  border-color: #fecaca;
  color: #b91c1c;
}
.ms-btn-danger:hover:not(:disabled) { background: #fee2e2; }
.ms-confirm-bar {
  display: flex;
  align-items: center;
  flex-wrap: wrap;
  gap: 6px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  border-radius: 6px;
  padding: 5px 8px;
  font-size: 12px;
  color: #991b1b;
  font-weight: 600;
}
.ms-modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  display: none;
  align-items: center;
  justify-content: center;
  padding: 12px;
  z-index: 200;
}
.ms-modal-backdrop.open { display: flex; }
.ms-modal {
  background: #ffffff;
  border-radius: 10px;
  max-width: 480px;
  width: 100%;
  max-height: 92vh;
  overflow: auto;
  padding: 16px;
  box-shadow: 0 10px 30px rgba(15, 23, 42, 0.25);
}
.ms-modal h2 {
  margin: 0 0 10px;
  font-size: 15px;
  font-weight: 700;
}
.ms-grid-2 {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
.ms-field {
  margin-bottom: 9px;
}
.ms-field label {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  margin-bottom: 3px;
}
.ms-field input[type="date"],
.ms-field select,
.ms-field textarea {
  width: 100%;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  color: #0f172a;
  background: #ffffff;
}
.ms-tabs {
  display: flex;
  gap: 6px;
  margin-bottom: 8px;
}
.ms-tab {
  flex: 1;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  background: #f8fafc;
  color: #334155;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.ms-tab.active {
  background: #eff6ff;
  border-color: #2563eb;
  color: #1d4ed8;
}
.ms-modal-err {
  display: none;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  border-radius: 6px;
  padding: 7px 9px;
  font-size: 12px;
  margin-bottom: 9px;
}
.ms-modal-foot {
  display: flex;
  justify-content: flex-end;
  gap: 8px;
  margin-top: 10px;
}
.hidden { display: none !important; }
@media (max-width: 600px) {
  .ms-grid-2 { grid-template-columns: 1fr; }
  .ms-card { flex-direction: column; }
  .ms-actions { width: 100%; }
}
"""


def generer_widget_mes_saisies(agents_choices=None):
    """Génère le widget HTML guidé '📋 Mes saisies 2027' branché sur Demandes_Periodes."""
    agents = list(agents_choices or DEFAULT_AGENTS_CHOICES)
    creneaux_opts = "\n".join(
        f'            <option value="{html.escape(c, quote=True)}">{html.escape(c)}</option>'
        for c in CRENEAUX_CHOICES
    )
    motifs_opts = "\n".join(
        f'            <option value="{html.escape(code, quote=True)}">{html.escape(lbl)}</option>'
        for code, lbl in MOTIFS_CONGES_OPTIONS
    )
    activites_opts = _construire_options_types(use_id_value=False)

    body_html = f"""  <div class="ms-wrap">
    <div class="ms-header">
      <div class="ms-title-row">
        <h1 class="ms-title">📋 Mes saisies 2027</h1>
        <span class="ms-count" id="msCount">0 saisie</span>
      </div>
      <div class="ms-agent-picker hidden" id="msAgentPicker">
        <label for="agentFilterSelect">Agent affiché</label>
        <select id="agentFilterSelect"></select>
      </div>
    </div>

    <div class="ms-toolbar">
      <div class="ms-pills" id="msPills" role="tablist">
        <button type="button" class="ms-pill active" data-filter="all">Tout</button>
        <button type="button" class="ms-pill" data-filter="conge">Congés</button>
        <button type="button" class="ms-pill" data-filter="activite">Activités</button>
        <button type="button" class="ms-pill" data-filter="attente">En attente</button>
        <button type="button" class="ms-pill" data-filter="refuse">Refusées</button>
      </div>
      <div class="ms-toolbar-tools">
        <button type="button" class="ms-btn ms-btn-danger hidden" id="btnBulkDeleteJtel">Supprimer en lot</button>
        <select class="ms-sort-select" id="msSortSelect" aria-label="Trier les saisies">
          <option value="date_desc">Tri : Date décroissante (déc. → janv.)</option>
          <option value="date_asc">Tri : Date croissante (janv. → déc.)</option>
          <option value="saisie_desc">Tri : Dernières saisies enregistrées</option>
          <option value="saisie_asc">Tri : Premières saisies enregistrées</option>
          <option value="statut">Tri : Statut (en attente d'abord)</option>
          <option value="motif_asc">Tri : Motif (A → Z)</option>
        </select>
        <input type="search" class="ms-search" id="msSearch" placeholder="Rechercher un motif, une précision ou une date...">
      </div>
    </div>

    <div id="msBanner" class="ms-banner" role="status"></div>
    <div id="msList" class="ms-list">
      <div class="ms-empty">Chargement de vos saisies...</div>
    </div>
  </div>

  <div id="editModalBackdrop" class="ms-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="editModalTitle">
    <div class="ms-modal">
      <h2 id="editModalTitle">Modifier la saisie</h2>
      <div id="editModalErr" class="ms-modal-err" role="alert"></div>
      <form id="editModalForm" novalidate>
        <div class="ms-grid-2">
          <div class="ms-field">
            <label for="editDebut">Date début</label>
            <input type="date" id="editDebut" min="2027-01-01" max="2027-12-31" required>
          </div>
          <div class="ms-field">
            <label for="editFin">Date fin</label>
            <input type="date" id="editFin" min="2027-01-01" max="2027-12-31">
          </div>
        </div>
        <div class="ms-field">
          <label for="editCreneau">Créneau</label>
          <select id="editCreneau">
{creneaux_opts}
          </select>
        </div>
        <div class="ms-tabs">
          <button type="button" class="ms-tab active" id="editTabConge">Congé ou télétravail</button>
          <button type="button" class="ms-tab" id="editTabActivite">Activité ou mission</button>
        </div>
        <div class="ms-field" id="editPanelConge">
          <label for="editMotifConge">Motif</label>
          <select id="editMotifConge">
            <option value="">-- Sélectionnez un motif --</option>
{motifs_opts}
          </select>
        </div>
        <div class="ms-field hidden" id="editPanelActivite">
          <label for="editActiviteLibre">Activité</label>
          <select id="editActiviteLibre">
            <option value="">-- Sélectionnez une activité --</option>
{activites_opts}
          </select>
        </div>
        <div class="ms-field hidden" id="editWeWrap">
          <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
            <input type="checkbox" id="editInclureWe" style="width:auto;">
            <span>Inclure les week-ends et jours fériés</span>
          </label>
        </div>
        <div class="ms-field">
          <label for="editCommentaire">Précisions</label>
          <textarea id="editCommentaire" rows="2" placeholder="Précision facultative..."></textarea>
        </div>
        <div class="ms-modal-foot">
          <button type="button" class="ms-btn" id="btnCancelEdit">Annuler</button>
          <button type="submit" class="ms-btn ms-btn-primary" id="btnSaveEdit">Enregistrer</button>
        </div>
      </form>
    </div>
  </div>

  <div id="bulkJtelModalBackdrop" class="ms-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="bulkJtelModalTitle">
    <div class="ms-modal">
      <h2 id="bulkJtelModalTitle">Supprimer des saisies en lot</h2>
      <div id="bulkJtelModalErr" class="ms-modal-err" role="alert"></div>
      <div class="ms-field">
        <label for="bulkDeleteMotif">Motif</label>
        <select id="bulkDeleteMotif">
          <option value="all">Tous les motifs (congés, absences, télétravail, TP)</option>
        </select>
      </div>
      <div class="ms-grid-2">
        <div class="ms-field">
          <label for="bulkJtelFromDate">À partir du</label>
          <input type="date" id="bulkJtelFromDate" required>
        </div>
        <div class="ms-field">
          <label for="bulkJtelDow">Jour de la semaine</label>
          <select id="bulkJtelDow">
            <option value="all">Tous les jours</option>
            <option value="1">Lundi uniquement</option>
            <option value="2">Mardi uniquement</option>
            <option value="3">Mercredi uniquement</option>
            <option value="4">Jeudi uniquement</option>
            <option value="5">Vendredi uniquement</option>
          </select>
        </div>
      </div>
      <div id="bulkJtelPreview" style="margin:8px 0 12px;padding:8px 10px;border-radius:6px;background:#f8fafc;border:1px solid #e2e8f0;font-size:12px;color:#334155;max-height:160px;overflow-y:auto;"></div>
      <div class="ms-modal-foot">
        <button type="button" class="ms-btn" id="btnCancelBulkJtel">Annuler</button>
        <button type="button" class="ms-btn ms-btn-danger" id="btnConfirmBulkJtel">Supprimer en lot</button>
      </div>
    </div>
  </div>"""

    html_doc = (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "  <title>Mes saisies 2027</title>\n"
        '  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>\n'
        f"  <style>{MES_SAISIES_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_html}\n"
        "</body>\n"
        "</html>"
    )

    cfg_json = json.dumps(
        {
            "fallbackAgents": agents,
            "congesValidation": CONGES_NECESSITANT_VALIDATION,
            "weFeriesValidation": WE_FERIES_NECESSITANT_VALIDATION,
            "motifsValidation": MOTIFS_NECESSITANT_VALIDATION,
            "caseVideCode": CASE_VIDE_CODE,
        },
        ensure_ascii=False,
    )

    js_body = r"""
(function() {
  grist.ready({ requiredAccess: "full" });

  let agentCtx = {
    activeAgents: CFG.fallbackAgents,
    connectedAgent: null,
    isManager: false,
    agentRows: [],
    validationCongesActive: true,
  };
  let feriesMap = new Map(DEFAULT_FERIES_2027);
  let allDemands = [];
  const SORT_STORAGE_KEY = "planning_mes_saisies_sort";
  const VALID_SORTS = new Set(["date_desc", "date_asc", "saisie_desc", "saisie_asc", "statut", "motif_asc"]);

  let activeFilter = "all";
  let selectedAgentFilter = "";
  let searchQuery = "";
  let sortMode = "date_desc";
  let confirmDeleteId = null;
  let editingRow = null;
  let editTab = "conge";
  let agentPickerInitialized = false;

  const SYNC_CHANNEL = "planning_mon_espace_agent_sync";
  const SYNC_STORAGE_KEY = "planning_mon_espace_agent_sync_msg";
  let pendingSyncAgentNom = null;
  let lastHandledSyncKey = "";
  let syncChannel = null;

  const msCountEl = document.getElementById("msCount");
  const msAgentPickerEl = document.getElementById("msAgentPicker");
  const agentFilterSelectEl = document.getElementById("agentFilterSelect");
  const msSortSelectEl = document.getElementById("msSortSelect");
  const msSearchEl = document.getElementById("msSearch");
  const msBannerEl = document.getElementById("msBanner");
  const msListEl = document.getElementById("msList");
  const pillEls = Array.from(document.querySelectorAll(".ms-pill"));

  try {
    const savedSort = window.localStorage.getItem(SORT_STORAGE_KEY);
    if (savedSort && VALID_SORTS.has(savedSort)) {
      sortMode = savedSort;
    }
  } catch (e) {}
  msSortSelectEl.value = sortMode;

  const modalBackdropEl = document.getElementById("editModalBackdrop");
  const editModalErrEl = document.getElementById("editModalErr");
  const editModalFormEl = document.getElementById("editModalForm");
  const editDebutEl = document.getElementById("editDebut");
  const editFinEl = document.getElementById("editFin");
  const editCreneauEl = document.getElementById("editCreneau");
  const editTabCongeEl = document.getElementById("editTabConge");
  const editTabActiviteEl = document.getElementById("editTabActivite");
  const editPanelCongeEl = document.getElementById("editPanelConge");
  const editPanelActiviteEl = document.getElementById("editPanelActivite");
  const editMotifCongeEl = document.getElementById("editMotifConge");
  const editActiviteLibreEl = document.getElementById("editActiviteLibre");
  const editWeWrapEl = document.getElementById("editWeWrap");
  const editInclureWeEl = document.getElementById("editInclureWe");
  const editCommentaireEl = document.getElementById("editCommentaire");
  const btnCancelEditEl = document.getElementById("btnCancelEdit");
  const btnSaveEditEl = document.getElementById("btnSaveEdit");

  function showBanner(msg, isError) {
    if (!msg) {
      msBannerEl.style.display = "none";
      msBannerEl.textContent = "";
      return;
    }
    msBannerEl.textContent = msg;
    msBannerEl.className = "ms-banner " + (isError ? "ms-banner-err" : "ms-banner-ok");
    msBannerEl.style.display = "block";
  }

  function showModalError(msg) {
    if (!msg) {
      editModalErrEl.style.display = "none";
      editModalErrEl.textContent = "";
      return;
    }
    editModalErrEl.textContent = msg;
    editModalErrEl.style.display = "block";
  }

  function formatPeriode(r) {
    const d1 = toDayNum(r.Date_Debut);
    const d2 = toDayNum(r.Date_Fin);
    if (d1 === null) return "Date non renseignée";
    const s1 = dayNumToFr(d1);
    if (d2 !== null && d2 !== d1) {
      return "Du " + s1 + " au " + dayNumToFr(d2);
    }
    return "Le " + s1;
  }

  function getMotifLabel(r) {
    if (r.Motif === CFG.caseVideCode || r.Activite_Libre === CFG.caseVideCode || r.Motif_Conge === CFG.caseVideCode) {
      return "Effacement (retour à présent)";
    }
    return r.Motif || r.Motif_Conge || r.Activite_Libre || "Saisie";
  }

  function parseSaisieTs(r) {
    if (!r) return 0;
    let raw = r.Date_de_saisie ?? r.Date_Saisie;
    if (raw === null || raw === undefined || raw === "" || raw === 0) return 0;
    if (Array.isArray(raw) && (raw[0] === "D" || raw[0] === "d")) raw = raw[1];
    if (typeof raw === "number" && Number.isFinite(raw) && raw > 0) {
      return raw > 1e11 ? raw : raw * 1000;
    }
    if (typeof raw === "string") {
      const s = raw.trim();
      if (!s) return 0;
      if (/^\d+(\.\d+)?$/.test(s)) {
        const n = Number(s);
        if (Number.isFinite(n) && n > 0) return n > 1e11 ? n : n * 1000;
        return 0;
      }
      const parsed = Date.parse(s);
      return Number.isFinite(parsed) && parsed > 0 ? parsed : 0;
    }
    return 0;
  }

  function formatDateTimeFr(ms) {
    if (!ms || !Number.isFinite(ms)) return "";
    const d = new Date(ms);
    if (Number.isNaN(d.getTime())) return "";
    try {
      const dStr = new Intl.DateTimeFormat("fr-FR", {
        timeZone: "Europe/Paris",
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
      }).format(d);
      const tStr = new Intl.DateTimeFormat("fr-FR", {
        timeZone: "Europe/Paris",
        hour: "2-digit",
        minute: "2-digit",
      }).format(d);
      return dStr + " à " + tStr;
    } catch (e) {
      return d.toISOString().slice(0, 16).replace("T", " à ");
    }
  }

  function compareRows(a, b) {
    const aDeb = toDayNum(a.Date_Debut) || 0;
    const bDeb = toDayNum(b.Date_Debut) || 0;
    const aFin = toDayNum(a.Date_Fin) ?? aDeb;
    const bFin = toDayNum(b.Date_Fin) ?? bDeb;

    if (sortMode === "date_asc") {
      return (aDeb - bDeb) || (aFin - bFin) || (a.id - b.id);
    }
    if (sortMode === "saisie_desc") {
      return (parseSaisieTs(b) - parseSaisieTs(a)) || (b.id - a.id);
    }
    if (sortMode === "saisie_asc") {
      const sa = parseSaisieTs(a);
      const sb = parseSaisieTs(b);
      if (sa !== sb) {
        if (sa > 0 && sb > 0) return sa - sb;
        return sa > 0 ? -1 : 1;
      }
      return a.id - b.id;
    }
    if (sortMode === "statut") {
      const rank = (r) => {
        const st = r.Statut_Validation || "En attente";
        if (st === "En attente") return 0;
        if (st === "Validée") return 1;
        if (st === "Refusée") return 2;
        return 3;
      };
      const rc = rank(a) - rank(b);
      if (rc !== 0) return rc;
      return (aDeb - bDeb) || (a.id - b.id);
    }
    if (sortMode === "motif_asc") {
      const mc = String(getMotifLabel(a)).localeCompare(String(getMotifLabel(b)), "fr", { sensitivity: "base" });
      if (mc !== 0) return mc;
      return (aDeb - bDeb) || (a.id - b.id);
    }
    return (bDeb - aDeb) || (bFin - aFin) || (b.id - a.id);
  }

  function isCongesRow(r) {
    if (r.Type_Demande === "Congé") return true;
    const mc = normalizeMotifCode(r.Motif_Conge);
    return Boolean(mc && CFG.congesValidation.includes(mc));
  }

  function isWeFerieRow(r) {
    if (r.Type_Demande === "WE / Férié") return true;
    const norm = normalizeMotifCode(r.Motif || r.Activite_Libre || r.Motif_Conge);
    const weList = CFG.weFeriesValidation || [];
    return Boolean(norm && weList.includes(norm));
  }

  function isValidationRequiredRow(r) {
    return isCongesRow(r) || isWeFerieRow(r);
  }

  function statusClass(st) {
    if (st === "Validée") return "ms-b-val";
    if (st === "Refusée") return "ms-b-ref";
    return "ms-b-att";
  }

  function initAgentPicker() {
    if (!agentCtx.isManager || agentCtx.activeAgents.length <= 1) {
      msAgentPickerEl.classList.add("hidden");
      selectedAgentFilter = agentCtx.connectedAgent || (agentCtx.activeAgents[0] || "");
      return;
    }
    msAgentPickerEl.classList.remove("hidden");
    const prev = agentPickerInitialized ? agentFilterSelectEl.value : "";
    agentFilterSelectEl.innerHTML = "";
    const optAll = document.createElement("option");
    optAll.value = "__ALL__";
    optAll.textContent = "Tous les agents";
    agentFilterSelectEl.appendChild(optAll);
    for (const nom of agentCtx.activeAgents) {
      const opt = document.createElement("option");
      opt.value = nom;
      opt.textContent = nom;
      agentFilterSelectEl.appendChild(opt);
    }
    if (pendingSyncAgentNom && Array.from(agentFilterSelectEl.options).some(o => o.value === pendingSyncAgentNom)) {
      agentFilterSelectEl.value = pendingSyncAgentNom;
      pendingSyncAgentNom = null;
    } else if (prev && Array.from(agentFilterSelectEl.options).some(o => o.value === prev)) {
      agentFilterSelectEl.value = prev;
    } else if (agentCtx.connectedAgent && agentCtx.activeAgents.includes(agentCtx.connectedAgent)) {
      agentFilterSelectEl.value = agentCtx.connectedAgent;
    } else {
      agentFilterSelectEl.value = agentCtx.activeAgents[0] || "__ALL__";
    }
    selectedAgentFilter = agentFilterSelectEl.value;
    agentPickerInitialized = true;
  }

  function broadcastAgentToSemainier(agentNom) {
    if (!agentCtx.isManager || !agentNom || agentNom === "__ALL__") return;
    const payload = { source: "mes_saisies", agentNom, ts: Date.now() };
    lastHandledSyncKey = payload.source + "|" + payload.agentNom + "|" + payload.ts;
    try {
      if (syncChannel) {
        syncChannel.postMessage(payload);
      } else if (typeof BroadcastChannel === "function") {
        const chTmp = new BroadcastChannel(SYNC_CHANNEL);
        chTmp.postMessage(payload);
        chTmp.close();
      }
    } catch (e) {}
    try {
      if (window.localStorage) {
        window.localStorage.setItem(SYNC_STORAGE_KEY, JSON.stringify(payload));
      }
    } catch (e) {}
  }

  function applyIncomingSemainierSync(msg) {
    if (!msg || msg.source !== "semainier" || !msg.agentNom) return;
    const syncKey = msg.source + "|" + msg.agentNom + "|" + (msg.ts || "");
    if (lastHandledSyncKey === syncKey) return;
    lastHandledSyncKey = syncKey;
    if (!agentPickerInitialized) {
      pendingSyncAgentNom = msg.agentNom;
      return;
    }
    if (!agentCtx.isManager) return;
    const hasOpt = Array.from(agentFilterSelectEl.options).some(o => o.value === msg.agentNom);
    if (hasOpt && selectedAgentFilter !== msg.agentNom) {
      agentFilterSelectEl.value = msg.agentNom;
      selectedAgentFilter = msg.agentNom;
      renderList();
    }
  }

  try {
    if (typeof BroadcastChannel === "function") {
      syncChannel = new BroadcastChannel(SYNC_CHANNEL);
      syncChannel.onmessage = (ev) => {
        applyIncomingSemainierSync(ev && ev.data ? ev.data : null);
      };
    }
  } catch (e) {}

  try {
    window.addEventListener("storage", (ev) => {
      if (!ev || ev.key !== SYNC_STORAGE_KEY || !ev.newValue) return;
      try {
        applyIncomingSemainierSync(JSON.parse(ev.newValue));
      } catch (err) {}
    });
  } catch (e) {}

  function filteredRows() {
    const q = searchQuery.trim().toLowerCase();
    return allDemands
      .filter((r) => {
        if (!r || !r.Date_Debut) return false;
        if (!agentCtx.isManager && agentCtx.connectedAgent && r.Agent !== agentCtx.connectedAgent) return false;
        if (agentCtx.isManager && selectedAgentFilter && selectedAgentFilter !== "__ALL__" && r.Agent !== selectedAgentFilter) {
          return false;
        }
        if (activeFilter === "conge" && !isCongesRow(r)) return false;
        if (activeFilter === "activite" && isCongesRow(r)) return false;
        if (activeFilter === "attente" && r.Statut_Validation !== "En attente") return false;
        if (activeFilter === "refuse" && r.Statut_Validation !== "Refusée") return false;
        if (q) {
          const hay = [
            r.Agent,
            r.Motif,
            r.Motif_Conge,
            r.Activite_Libre,
            r.Commentaire,
            r.Statut_Validation,
            formatPeriode(r),
          ].join(" ").toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .slice()
      .sort(compareRows);
  }

  function setEditTab(tab) {
    editTab = tab;
    const isC = tab === "conge";
    editTabCongeEl.classList.toggle("active", isC);
    editTabActiviteEl.classList.toggle("active", !isC);
    editPanelCongeEl.classList.toggle("hidden", !isC);
    editPanelActiviteEl.classList.toggle("hidden", isC);
    updateEditWeVisibility();
  }

  function updateEditWeVisibility() {
    const deb = parseDate2027(editDebutEl.value);
    const fin = parseDate2027(editFinEl.value);
    const debDay = (deb && !deb.error) ? toDayNum(deb.ts) : null;
    const finDay = (fin && !fin.error) ? toDayNum(fin.ts) : null;
    const rawMotif = editTab === "conge" ? editMotifCongeEl.value.trim() : editActiviteLibreEl.value.trim();
    const normMotif = normalizeMotifCode(rawMotif);
    const hasWe = debDay !== null && periodHasWeOrHoliday(debDay, finDay, feriesMap);
    const showWe = hasWe && !MOTIFS_WE_AUTO.has(normMotif) && !MOTIFS_SANS_INCLURE_WE.has(normMotif);
    editWeWrapEl.classList.toggle("hidden", !showWe);
    if (!showWe) editInclureWeEl.checked = false;
  }

  function openEditModal(r) {
    editingRow = r;
    showModalError(null);
    const d1 = toDayNum(r.Date_Debut);
    const d2 = toDayNum(r.Date_Fin);
    editDebutEl.value = d1 !== null ? dayNumToIso(d1) : "";
    editFinEl.value = (d2 !== null && d2 !== d1) ? dayNumToIso(d2) : "";
    editCreneauEl.value = r.Creneau || "Journée entière";
    editCommentaireEl.value = r.Commentaire || "";
    editInclureWeEl.checked = Boolean(r.Inclure_WE_Feries);

    if (r.Motif_Conge) {
      setEditTab("conge");
      editMotifCongeEl.value = r.Motif_Conge;
      editActiviteLibreEl.value = "";
    } else {
      setEditTab("activite");
      editActiviteLibreEl.value = r.Activite_Libre || "";
      editMotifCongeEl.value = "";
    }
    updateEditWeVisibility();
    modalBackdropEl.classList.add("open");
  }

  function closeEditModal() {
    editingRow = null;
    modalBackdropEl.classList.remove("open");
    showModalError(null);
  }

  const BULK_DELETABLE_MOTIFS = new Set(["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "TT_FLOT", "ASA", "MO", "CM", "CPAT", "ADOP", "TP"]);

  function getDeletableJtelRows(fromDay, dowFilter, motifFilter) {
    const targetAgent = selectedAgentFilter && selectedAgentFilter !== "__ALL__"
      ? selectedAgentFilter
      : (!agentCtx.isManager ? agentCtx.connectedAgent : "");
    const motifFilterNorm = motifFilter && motifFilter !== "all" ? normalizeMotifCode(motifFilter) : "";
    return allDemands.filter((r) => {
      if (targetAgent && r.Agent !== targetAgent) return false;
      const motifNorm = normalizeMotifCode(r.Motif || r.Motif_Conge || "");
      if (!BULK_DELETABLE_MOTIFS.has(motifNorm)) return false;
      if (motifFilterNorm && motifNorm !== motifFilterNorm) return false;
      if (r.Statut_Validation === "Refusée") return false;
      if (!canAgentDeleteDemand(r, agentCtx)) return false;
      const d1 = toDayNum(r.Date_Debut);
      if (d1 === null) return false;
      if (fromDay !== null && d1 < fromDay) return false;
      if (dowFilter && dowFilter !== "all" && dayNumWeekday(d1) !== Number(dowFilter)) return false;
      return true;
    }).sort((a, b) => (toDayNum(a.Date_Debut) || 0) - (toDayNum(b.Date_Debut) || 0));
  }

  function updateBulkJtelButton() {
    const btn = document.getElementById("btnBulkDeleteJtel");
    if (!btn) return;
    const canShow = getDeletableJtelRows(null, "all", "all").length > 0;
    btn.classList.toggle("hidden", !canShow);
  }

  function renderBulkJtelPreview() {
    const motifSelect = document.getElementById("bulkDeleteMotif");
    const fromInput = document.getElementById("bulkJtelFromDate");
    const dowSelect = document.getElementById("bulkJtelDow");
    const previewEl = document.getElementById("bulkJtelPreview");
    const confirmBtn = document.getElementById("btnConfirmBulkJtel");
    if (!fromInput || !previewEl || !confirmBtn) return;

    const motifVal = motifSelect ? motifSelect.value : "all";
    const fromDay = fromInput.value ? toDayNum(fromInput.value) : null;
    const dowVal = dowSelect ? dowSelect.value : "all";
    const matches = getDeletableJtelRows(fromDay, dowVal, motifVal);

    if (matches.length === 0) {
      previewEl.textContent = "Aucune saisie" + (motifVal !== "all" ? (" de " + motifVal) : "") + " supprimable trouvée à partir de cette date.";
      confirmBtn.disabled = true;
      return;
    }
    confirmBtn.disabled = false;
    const datesPreview = matches.slice(0, 18).map(r => formatPeriode(r) + (motifVal === "all" ? " (" + getMotifLabel(r) + ")" : "")).join(", ");
    const more = matches.length > 18 ? " (et " + (matches.length - 18) + " autre(s))" : "";
    previewEl.innerHTML =
      "<strong>" + matches.length + " saisie(s)" + (motifVal !== "all" ? (" de " + escapeHtml(motifVal)) : "") + "</strong> seront supprimées définitivement : " +
      escapeHtml(datesPreview + more) + ".";
  }

  function openBulkJtelModal() {
    const backdrop = document.getElementById("bulkJtelModalBackdrop");
    const motifSelect = document.getElementById("bulkDeleteMotif");
    const fromInput = document.getElementById("bulkJtelFromDate");
    const dowSelect = document.getElementById("bulkJtelDow");
    const errEl = document.getElementById("bulkJtelModalErr");
    if (!backdrop || !fromInput) return;
    if (errEl) {
      errEl.textContent = "";
      errEl.classList.remove("visible");
    }
    const allDeletable = getDeletableJtelRows(null, "all", "all");
    if (motifSelect) {
      const distinctMotifs = Array.from(
        new Set(allDeletable.map(r => normalizeMotifCode(r.Motif || r.Motif_Conge || "")).filter(Boolean))
      ).sort((a, b) => a.localeCompare(b, "fr"));
      motifSelect.innerHTML = '<option value="all">Tous les motifs (congés, absences, télétravail, TP)</option>'
        + distinctMotifs.map(m => '<option value="' + escapeHtml(m) + '">' + escapeHtml(m) + "</option>").join("");
      motifSelect.value = "all";
    }
    const todayDay = Math.floor(Date.now() / 86400000);
    const firstDay = allDeletable.length > 0 ? toDayNum(allDeletable[0].Date_Debut) : null;
    const defaultDay = (firstDay !== null && todayDay < firstDay) ? firstDay : todayDay;
    fromInput.value = dayNumToIso(defaultDay);
    if (dowSelect) dowSelect.value = "all";
    renderBulkJtelPreview();
    backdrop.classList.add("open");
  }

  function closeBulkJtelModal() {
    const backdrop = document.getElementById("bulkJtelModalBackdrop");
    if (backdrop) backdrop.classList.remove("open");
  }

  function renderList() {
    updateBulkJtelButton();
    const rows = filteredRows();
    msCountEl.textContent = rows.length + " saisie" + (rows.length > 1 ? "s" : "");
    if (rows.length === 0) {
      msListEl.innerHTML = '<div class="ms-empty">Aucune saisie ne correspond à votre sélection.</div>';
      return;
    }

    const showSaisieDate = sortMode === "saisie_desc" || sortMode === "saisie_asc";

    msListEl.innerHTML = rows.map((r) => {
      const motifLbl = getMotifLabel(r);
      const saisieFr = showSaisieDate ? formatDateTimeFr(parseSaisieTs(r)) : "";
      const typeLbl = isCongesRow(r) ? "Congé" : (isWeFerieRow(r) ? "WE / Férié" : "Activité");
      const typeCls = isCongesRow(r) ? "ms-b-type-c" : (isWeFerieRow(r) ? "ms-b-type-we" : "ms-b-type-a");
      const statut = r.Statut_Validation || "En attente";
      const showAgent = agentCtx.isManager && (selectedAgentFilter === "__ALL__" || !selectedAgentFilter);
      const canModify = canAgentDeleteDemand(r, agentCtx);
      const canAskCancel = !canModify && statut === "Validée";

      let actionHtml = "";
      if (confirmDeleteId === r.id) {
        actionHtml =
          '<div class="ms-confirm-bar">' +
          "<span>Supprimer cette saisie ?</span>" +
          '<button type="button" class="ms-btn ms-btn-danger" data-action="confirm-del" data-id="' + r.id + '">Confirmer</button>' +
          '<button type="button" class="ms-btn" data-action="cancel-del" data-id="' + r.id + '">Annuler</button>' +
          "</div>";
      } else {
        const btns = [];
        if (canModify) {
          btns.push('<button type="button" class="ms-btn" data-action="edit" data-id="' + r.id + '">Modifier</button>');
          btns.push('<button type="button" class="ms-btn ms-btn-danger" data-action="ask-del" data-id="' + r.id + '">Supprimer</button>');
        } else if (canAskCancel) {
          if (r.Annulation_Demandee) {
            btns.push('<button type="button" class="ms-btn ms-btn-warn" data-action="cancel-annul" data-id="' + r.id + '">Retirer ma demande d\'annulation</button>');
          } else {
            btns.push('<button type="button" class="ms-btn ms-btn-warn" data-action="ask-annul" data-id="' + r.id + '">Demander l\'annulation</button>');
          }
        }
        actionHtml = '<div class="ms-actions">' + btns.join("") + "</div>";
      }

      return (
        '<article class="ms-card" data-row-id="' + r.id + '">' +
          '<div class="ms-card-main">' +
            '<div class="ms-card-top">' +
              (showAgent ? '<span class="ms-badge ms-b-motif">' + escapeHtml(r.Agent) + "</span>" : "") +
              '<span class="ms-dates">' + escapeHtml(formatPeriode(r)) + "</span>" +
              '<span class="ms-slot">' + escapeHtml(r.Creneau || "Journée entière") + "</span>" +
              '<span class="ms-badge ms-b-motif">' + escapeHtml(motifLbl) + "</span>" +
              '<span class="ms-badge ' + typeCls + '">' + escapeHtml(typeLbl) + "</span>" +
              '<span class="ms-badge ' + statusClass(statut) + '">' + escapeHtml(statut) + "</span>" +
              (r.Annulation_Demandee ? '<span class="ms-badge ms-b-annul">Annulation demandée</span>' : "") +
            "</div>" +
            (r.Commentaire ? '<div class="ms-meta">Précisions : ' + escapeHtml(r.Commentaire) + "</div>" : "") +
            (saisieFr ? '<div class="ms-meta ms-meta-saisie">Enregistrée le ' + escapeHtml(saisieFr) + "</div>" : "") +
            (r.Motif_Refus ? '<div class="ms-refus">Motif du refus : ' + escapeHtml(r.Motif_Refus) + "</div>" : "") +
          "</div>" +
          actionHtml +
        "</article>"
      );
    }).join("");
  }

  async function reloadDemands() {
    try {
      const rawDem = await grist.docApi.fetchTable("Demandes_Periodes");
      allDemands = tableToRows(rawDem);
      renderList();
    } catch (err) {
      showBanner(formatGristError(err), true);
    }
  }

  msListEl.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("button[data-action]");
    if (!btn) return;
    const action = btn.getAttribute("data-action");
    const rid = Number(btn.getAttribute("data-id"));
    const row = allDemands.find(r => r.id === rid);
    if (!row) return;

    showBanner(null, false);
    if (action === "edit") {
      openEditModal(row);
      return;
    }
    if (action === "ask-del") {
      confirmDeleteId = rid;
      renderList();
      return;
    }
    if (action === "cancel-del") {
      confirmDeleteId = null;
      renderList();
      return;
    }
    if (action === "confirm-del") {
      btn.disabled = true;
      try {
        await grist.docApi.applyUserActions([["RemoveRecord", "Demandes_Periodes", rid]]);
        confirmDeleteId = null;
        await reloadDemands();
        showBanner("La saisie a bien été supprimée.", false);
      } catch (err) {
        showBanner(formatGristError(err), true);
      }
      return;
    }
    if (action === "ask-annul" || action === "cancel-annul") {
      btn.disabled = true;
      const nextVal = action === "ask-annul";
      try {
        await grist.docApi.applyUserActions([["UpdateRecord", "Demandes_Periodes", rid, { Annulation_Demandee: nextVal }]]);
        await reloadDemands();
        showBanner(
          nextVal
            ? "Votre demande d'annulation a été transmise aux gestionnaires."
            : "Votre demande d'annulation a été retirée.",
          false
        );
      } catch (err) {
        showBanner(formatGristError(err), true);
      }
    }
  });

  pillEls.forEach((pill) => {
    pill.addEventListener("click", () => {
      activeFilter = pill.getAttribute("data-filter") || "all";
      pillEls.forEach(p => p.classList.toggle("active", p === pill));
      renderList();
    });
  });

  msSortSelectEl.addEventListener("change", () => {
    const nextSort = msSortSelectEl.value;
    sortMode = VALID_SORTS.has(nextSort) ? nextSort : "date_desc";
    try {
      window.localStorage.setItem(SORT_STORAGE_KEY, sortMode);
    } catch (e) {}
    renderList();
  });

  msSearchEl.addEventListener("input", () => {
    searchQuery = msSearchEl.value || "";
    renderList();
  });

  agentFilterSelectEl.addEventListener("change", () => {
    selectedAgentFilter = agentFilterSelectEl.value || "__ALL__";
    renderList();
    broadcastAgentToSemainier(selectedAgentFilter);
  });

  editTabCongeEl.addEventListener("click", () => setEditTab("conge"));
  editTabActiviteEl.addEventListener("click", () => setEditTab("activite"));
  [editDebutEl, editFinEl, editMotifCongeEl, editActiviteLibreEl].forEach((el) => {
    el.addEventListener("change", updateEditWeVisibility);
  });
  btnCancelEditEl.addEventListener("click", closeEditModal);

  const btnBulkDeleteJtelEl = document.getElementById("btnBulkDeleteJtel");
  const bulkDeleteMotifEl = document.getElementById("bulkDeleteMotif");
  const bulkJtelFromDateEl = document.getElementById("bulkJtelFromDate");
  const bulkJtelDowEl = document.getElementById("bulkJtelDow");
  const btnCancelBulkJtelEl = document.getElementById("btnCancelBulkJtel");
  const btnConfirmBulkJtelEl = document.getElementById("btnConfirmBulkJtel");
  const bulkJtelModalErrEl = document.getElementById("bulkJtelModalErr");

  if (btnBulkDeleteJtelEl) btnBulkDeleteJtelEl.addEventListener("click", openBulkJtelModal);
  if (btnCancelBulkJtelEl) btnCancelBulkJtelEl.addEventListener("click", closeBulkJtelModal);
  if (bulkDeleteMotifEl) bulkDeleteMotifEl.addEventListener("change", renderBulkJtelPreview);
  if (bulkJtelFromDateEl) bulkJtelFromDateEl.addEventListener("change", renderBulkJtelPreview);
  if (bulkJtelDowEl) bulkJtelDowEl.addEventListener("change", renderBulkJtelPreview);
  if (btnConfirmBulkJtelEl) {
    btnConfirmBulkJtelEl.addEventListener("click", async () => {
      const motifVal = bulkDeleteMotifEl ? bulkDeleteMotifEl.value : "all";
      const fromDay = bulkJtelFromDateEl && bulkJtelFromDateEl.value ? toDayNum(bulkJtelFromDateEl.value) : null;
      const dowVal = bulkJtelDowEl ? bulkJtelDowEl.value : "all";
      const matches = getDeletableJtelRows(fromDay, dowVal, motifVal);
      if (matches.length === 0) return;
      btnConfirmBulkJtelEl.disabled = true;
      try {
        const ids = matches.map(r => r.id);
        await grist.docApi.applyUserActions([["BulkRemoveRecord", "Demandes_Periodes", ids]]);
        closeBulkJtelModal();
        await reloadDemands();
        const labelMotif = motifVal !== "all" ? (" " + motifVal) : " saisie(s)";
        showBanner(ids.length + labelMotif + " supprimée(s) en lot.", false);
      } catch (err) {
        if (bulkJtelModalErrEl) {
          bulkJtelModalErrEl.textContent = formatGristError(err);
          bulkJtelModalErrEl.classList.add("visible");
        }
      } finally {
        btnConfirmBulkJtelEl.disabled = false;
      }
    });
  }

  editModalFormEl.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (!editingRow) return;
    showModalError(null);

    const deb = parseDate2027(editDebutEl.value);
    if (!deb || deb.error) {
      showModalError(deb && deb.error ? deb.error : "Veuillez saisir une date de début en 2027.");
      return;
    }
    let fin = null;
    if (editFinEl.value) {
      fin = parseDate2027(editFinEl.value);
      if (fin.error) {
        showModalError(fin.error);
        return;
      }
      if (fin.ts < deb.ts) {
        showModalError("La date de fin ne peut pas être antérieure à la date de début.");
        return;
      }
    }

    const motifConge = editTab === "conge" ? editMotifCongeEl.value.trim() : "";
    const activiteLibre = editTab === "activite" ? editActiviteLibreEl.value.trim() : "";
    if (!motifConge && !activiteLibre) {
      showModalError("Veuillez sélectionner un motif ou une activité.");
      return;
    }

    const debDay = toDayNum(deb.ts);
    const finDay = fin ? toDayNum(fin.ts) : debDay;
    const creneau = editCreneauEl.value || "Journée entière";
    const inclureWe = !editWeWrapEl.classList.contains("hidden") && editInclureWeEl.checked;
    const normMotif = normalizeMotifCode(motifConge || activiteLibre);
    if (motifConge !== CFG.caseVideCode && activiteLibre !== CFG.caseVideCode && !inclureWe && !MOTIFS_WE_AUTO.has(normMotif)) {
      const offCheck = periodAllWeOrHoliday(debDay, finDay, feriesMap);
      if (offCheck.allOff) {
        showModalError("La période ne couvre que des week-ends ou jours fériés.");
        return;
      }
    }

    // Contrôle anti-chevauchement avec les autres saisies du même agent
    if (motifConge !== CFG.caseVideCode && activiteLibre !== CFG.caseVideCode) {
      const overlap = allDemands.find((r) => {
        if (r.id === editingRow.id || r.Agent !== editingRow.Agent || r.Statut_Validation === "Refusée" || r.Motif === CFG.caseVideCode) return false;
        const rDeb = toDayNum(r.Date_Debut);
        if (rDeb === null) return false;
        const rFin = toDayNum(r.Date_Fin) ?? rDeb;
        if (rFin < debDay || rDeb > finDay) return false;
        return creneauxOverlap(r.Creneau || "Journée entière", creneau);
      });
      if (overlap) {
        showModalError(
          "Cette période chevauche une autre saisie (" +
          (overlap.Motif || overlap.Motif_Conge || overlap.Activite_Libre) +
          ", " + formatPeriode(overlap) + "). Supprimez ou ajustez l'autre saisie avant d'enregistrer."
        );
        return;
      }
    }

    btnSaveEditEl.disabled = true;
    try {
      const commonFields = {
        Date_Debut: deb.ts,
        Date_Fin: fin ? fin.ts : null,
        Creneau: creneau,
        Motif_Conge: motifConge,
        Activite_Libre: activiteLibre,
        Inclure_WE_Feries: inclureWe,
        Commentaire: editCommentaireEl.value.trim(),
      };
      const wasValidationRequired = isValidationRequiredRow(editingRow);
      const targetNorm = normalizeMotifCode(motifConge || activiteLibre);
      const validationList = CFG.motifsValidation || CFG.congesValidation;
      const isNowValidationRequired = Boolean(targetNorm && validationList.includes(targetNorm));
      let actions;
      if (wasValidationRequired !== isNowValidationRequired) {
        const newFields = Object.assign({ Agent: editingRow.Agent }, commonFields);
        if (editingRow.Date_de_saisie) {
          newFields.Date_de_saisie = editingRow.Date_de_saisie;
        }
        if (editingRow.Auteur_de_la_saisie) {
          newFields.Auteur_de_la_saisie = editingRow.Auteur_de_la_saisie;
        }
        actions = [
          ["RemoveRecord", "Demandes_Periodes", editingRow.id],
          ["AddRecord", "Demandes_Periodes", null, newFields],
        ];
      } else {
        actions = [["UpdateRecord", "Demandes_Periodes", editingRow.id, commonFields]];
      }
      await grist.docApi.applyUserActions(actions);
      closeEditModal();
      await reloadDemands();
      showBanner("La saisie a été modifiée avec succès.", false);
    } catch (err) {
      showModalError(formatGristError(err));
    } finally {
      btnSaveEditEl.disabled = false;
    }
  });

  if (typeof grist.onRecords === "function") {
    grist.onRecords(() => {
      reloadDemands();
    });
  }

  (async function init() {
    const [ctx, feries] = await Promise.all([
      loadAgentContext(CFG.fallbackAgents),
      loadFeries2027(),
      refreshTypesSelect(editActiviteLibreEl, "-- Sélectionnez une activité --", false),
    ]);
    agentCtx = ctx;
    feriesMap = feries;
    initAgentPicker();
    await reloadDemands();
  })();
})();
"""

    js_code = f"const CFG = {cfg_json};\n{COMMON_JS_HELPERS}\n{js_body}".strip()
    return {
        "_html": html_doc,
        "_js": js_code,
    }


__all__ = [
    "construire_options_custom_widget",
    "generer_widget_mes_saisies",
]
