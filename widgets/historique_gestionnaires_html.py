# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML gestionnaire '🗂️ Historique des saisies' branché sur Acces_Gestionnaires."""

import html
import json

from widgets.formulaire_html import (
    CASE_VIDE_CODE,
    COMMON_JS_HELPERS,
    CRENEAUX_CHOICES,
    DEFAULT_AGENTS_CHOICES,
    MOTIFS_CONGES_OPTIONS,
    _construire_options_types,
    construire_options_custom_widget,
)

HISTORIQUE_CSS = """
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
.hg-wrap {
  max-width: 1360px;
  margin: 0 auto;
  padding: 12px 14px 20px;
}
.hg-header {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 11px 15px;
  margin-bottom: 10px;
}
.hg-title-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 9px;
}
.hg-title {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
}
.hg-pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  color: #1d4ed8;
}
.hg-pill-warn {
  background: #fef2f2;
  border-color: #fecaca;
  color: #b91c1c;
}
.hg-head-actions {
  display: flex;
  flex-wrap: wrap;
  gap: 8px;
}
.hg-filters {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 9px 12px;
  margin-bottom: 10px;
}
.hg-input, .hg-select {
  padding: 6px 9px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  background: #ffffff;
  color: #0f172a;
}
.hg-search {
  flex: 1 1 220px;
  min-width: 190px;
}
.hg-check {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  padding: 5px 10px;
  background: #f8fafc;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  cursor: pointer;
}
.hg-check input { width: auto; margin: 0; cursor: pointer; }
.hg-btn {
  border: 1px solid #cbd5e1;
  background: #ffffff;
  color: #1e293b;
  border-radius: 6px;
  padding: 6px 11px;
  font-family: inherit;
  font-size: 12px;
  font-weight: 600;
  cursor: pointer;
}
.hg-btn:hover:not(:disabled) { background: #f1f5f9; }
.hg-btn:disabled { opacity: 0.5; cursor: not-allowed; }
.hg-btn-primary {
  background: #1d4ed8;
  border-color: #1d4ed8;
  color: #ffffff;
}
.hg-btn-primary:hover:not(:disabled) { background: #1e40af; }
.hg-btn-danger {
  background: #fef2f2;
  border-color: #fecaca;
  color: #b91c1c;
}
.hg-btn-danger:hover:not(:disabled) { background: #fee2e2; }
.hg-banner {
  display: none;
  border-radius: 8px;
  padding: 8px 12px;
  margin-bottom: 10px;
  font-size: 12.5px;
  font-weight: 600;
}
.hg-banner-ok { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; }
.hg-banner-err { background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; }
.hg-table-wrap {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  overflow-x: auto;
}
.hg-table {
  width: 100%;
  border-collapse: collapse;
  font-size: 12.5px;
}
.hg-table th {
  text-align: left;
  padding: 9px 10px;
  background: #f8fafc;
  border-bottom: 1px solid #cbd5e1;
  font-size: 11.5px;
  font-weight: 700;
  color: #334155;
  white-space: nowrap;
}
.hg-th-sort {
  cursor: pointer;
  user-select: none;
}
.hg-th-sort:hover { background: #f1f5f9; }
.hg-th-sort.is-sorted {
  background: #eff6ff;
  color: #1d4ed8;
}
.hg-sort-ind {
  display: inline-block;
  margin-left: 4px;
  font-size: 10.5px;
  color: #94a3b8;
}
.hg-th-sort.is-sorted .hg-sort-ind {
  color: #1d4ed8;
}
.hg-table td {
  padding: 8px 10px;
  border-bottom: 1px solid #e2e8f0;
  vertical-align: top;
}
.hg-table tr:hover td { background: #f8fafc; }
.hg-row-overlap td { background: #fffbeb; }
.hg-col-sel {
  width: 36px;
  min-width: 36px;
  text-align: center;
}
.hg-table th.hg-col-sel,
.hg-table td.hg-col-sel {
  text-align: center;
  padding: 8px 6px;
  vertical-align: middle;
}
.hg-col-sel input[type="checkbox"] {
  width: auto;
  margin: 0;
  cursor: pointer;
  vertical-align: middle;
}
.hg-row-selected td { background: #eff6ff; }
.hg-table tr.hg-row-selected:hover td { background: #dbeafe; }
.hg-row-overlap.hg-row-selected td { background: #fef3c7; }
.hg-bulk-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 10px;
  padding: 8px 12px;
  margin-bottom: 10px;
}
.hg-bulk-info {
  font-size: 12.5px;
  font-weight: 700;
  color: #1e40af;
}
.hg-bulk-actions {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.hg-bulk-summary {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 10px;
  font-size: 12.5px;
  color: #1e293b;
}
.hg-bulk-summary-line {
  margin-bottom: 4px;
}
.hg-bulk-summary-line:last-child {
  margin-bottom: 0;
}
.hg-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}
.hg-b-val { background: #dcfce7; color: #166534; }
.hg-b-att { background: #fef9c3; color: #854d0e; }
.hg-b-ref { background: #fee2e2; color: #991b1b; }
.hg-b-ov { background: #fee2e2; color: #b91c1c; border: 1px solid #fca5a5; }
.hg-b-annul { background: #f3e8ff; color: #6b21a8; }
.hg-actions-cell {
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  white-space: nowrap;
}
.hg-confirm {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  background: #fef2f2;
  border: 1px solid #fecaca;
  padding: 3px 6px;
  border-radius: 6px;
  font-size: 11.5px;
  color: #991b1b;
  font-weight: 600;
}
.hg-pagination {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 10px 14px;
  background: #ffffff;
  border-top: 1px solid #e2e8f0;
  font-size: 12px;
  color: #475569;
}
.hg-modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  display: none;
  align-items: center;
  justify-content: center;
  padding: 12px;
  z-index: 200;
}
.hg-modal-backdrop.open { display: flex; }
.hg-modal {
  background: #ffffff;
  border-radius: 10px;
  max-width: 520px;
  width: 100%;
  max-height: 92vh;
  overflow: auto;
  padding: 16px;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.25);
}
.hg-modal h2 { margin: 0 0 10px; font-size: 15px; font-weight: 700; }
.hg-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.hg-field { margin-bottom: 9px; }
.hg-field label { display: block; font-size: 12px; font-weight: 600; color: #334155; margin-bottom: 3px; }
.hg-field input[type="date"],
.hg-field select,
.hg-field textarea {
  width: 100%;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  color: #0f172a;
  background: #ffffff;
}
.hg-tabs { display: flex; gap: 6px; margin-bottom: 8px; }
.hg-tab {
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
.hg-tab.active { background: #eff6ff; border-color: #2563eb; color: #1d4ed8; }
.hg-modal-err {
  display: none;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  border-radius: 6px;
  padding: 7px 9px;
  font-size: 12px;
  margin-bottom: 9px;
}
.hg-modal-foot { display: flex; justify-content: flex-end; gap: 8px; margin-top: 10px; }
.hidden { display: none !important; }
@media (max-width: 768px) {
  .hg-grid-2 { grid-template-columns: 1fr; }
  .hg-filters { flex-direction: column; align-items: stretch; }
}
"""


def generer_widget_historique_gestionnaires(agents_choices=None):
    """Génère le widget gestionnaire plein écran '🗂️ Historique des saisies'."""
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

    body_html = f"""  <div class="hg-wrap">
    <div class="hg-header">
      <div class="hg-title-row">
        <h1 class="hg-title">🗂️ Historique des saisies</h1>
        <span class="hg-pill" id="hgCountBadge">0 saisie</span>
        <span class="hg-pill hg-pill-warn hidden" id="hgOverlapBadge">0 chevauchement</span>
      </div>
      <div class="hg-head-actions">
        <button type="button" class="hg-btn" id="btnExportCsv">Exporter CSV</button>
        <button type="button" class="hg-btn hg-btn-primary" id="btnRefreshHist">Actualiser</button>
      </div>
    </div>

    <div class="hg-filters" id="hgFilters">
      <input type="search" class="hg-input hg-search" id="histSearch" placeholder="Rechercher un agent, un auteur, un motif, une précision...">
      <select class="hg-select" id="histAgentFilter" aria-label="Filtrer par agent">
        <option value="">Tous les agents</option>
      </select>
      <select class="hg-select" id="histTypeFilter" aria-label="Filtrer par type">
        <option value="">Tous types</option>
        <option value="Congé">Congé</option>
        <option value="Activité">Activité</option>
      </select>
      <select class="hg-select" id="histStatutFilter" aria-label="Filtrer par statut">
        <option value="">Tous statuts</option>
        <option value="En attente">En attente</option>
        <option value="Validée">Validée</option>
        <option value="Refusée">Refusée</option>
      </select>
      <label class="hg-check">
        <input type="checkbox" id="histOverlapOnly">
        <span>Chevauchements uniquement</span>
      </label>
    </div>

    <div id="hgBulkBar" class="hg-bulk-bar hidden" role="region" aria-label="Actions sur la sélection">
      <span class="hg-bulk-info" id="hgBulkCount">0 saisie(s) sélectionnée(s)</span>
      <div class="hg-bulk-actions">
        <button type="button" class="hg-btn" id="btnBulkClear">Tout désélectionner</button>
        <button type="button" class="hg-btn hg-btn-danger" id="btnBulkDelete">Supprimer la sélection (0)</button>
      </div>
    </div>

    <div id="hgBanner" class="hg-banner" role="status"></div>

    <div class="hg-table-wrap">
      <table class="hg-table">
        <thead>
          <tr>
            <th class="hg-col-sel"><input type="checkbox" id="hgSelectAll" aria-label="Tout sélectionner dans les résultats filtrés"></th>
            <th class="hg-th-sort" data-sort="dateSaisie" aria-sort="descending">Date de saisie <span class="hg-sort-ind" aria-hidden="true">↕</span></th>
            <th>Auteur</th>
            <th class="hg-th-sort" data-sort="agent" aria-sort="none">Agent <span class="hg-sort-ind" aria-hidden="true">↕</span></th>
            <th>Type</th>
            <th class="hg-th-sort" data-sort="dateDebut" aria-sort="none">Période <span class="hg-sort-ind" aria-hidden="true">↕</span></th>
            <th>Créneau</th>
            <th>Motif ou activité</th>
            <th class="hg-th-sort" data-sort="statut" aria-sort="none">Statut <span class="hg-sort-ind" aria-hidden="true">↕</span></th>
            <th>Précisions</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="hgTbody">
          <tr><td colspan="11" style="text-align:center;color:#64748b;padding:20px;">Chargement de l'historique...</td></tr>
        </tbody>
      </table>
      <div class="hg-pagination" id="hgPagination">
        <span id="hgPageInfo">Page 1 sur 1</span>
        <div style="display:flex;gap:6px;">
          <button type="button" class="hg-btn" id="btnPrevPage">Précédent</button>
          <button type="button" class="hg-btn" id="btnNextPage">Suivant</button>
        </div>
      </div>
    </div>
  </div>

  <div id="hgEditBackdrop" class="hg-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="hgEditTitle">
    <div class="hg-modal">
      <h2 id="hgEditTitle">Modifier une saisie</h2>
      <div id="hgModalErr" class="hg-modal-err" role="alert"></div>
      <form id="hgEditForm" novalidate>
        <div class="hg-field">
          <label for="hgEditAgent">Agent</label>
          <select id="hgEditAgent" required></select>
        </div>
        <div class="hg-grid-2">
          <div class="hg-field">
            <label for="hgEditDebut">Date début</label>
            <input type="date" id="hgEditDebut" min="2027-01-01" max="2027-12-31" required>
          </div>
          <div class="hg-field">
            <label for="hgEditFin">Date fin</label>
            <input type="date" id="hgEditFin" min="2027-01-01" max="2027-12-31">
          </div>
        </div>
        <div class="hg-grid-2">
          <div class="hg-field">
            <label for="hgEditCreneau">Créneau</label>
            <select id="hgEditCreneau">
{creneaux_opts}
            </select>
          </div>
          <div class="hg-field">
            <label for="hgEditStatut">Statut de validation</label>
            <select id="hgEditStatut">
              <option value="En attente">En attente</option>
              <option value="Validée">Validée</option>
              <option value="Refusée">Refusée</option>
            </select>
          </div>
        </div>
        <div class="hg-tabs">
          <button type="button" class="hg-tab active" id="hgTabConge">Congé ou télétravail</button>
          <button type="button" class="hg-tab" id="hgTabActivite">Activité ou mission</button>
        </div>
        <div class="hg-field" id="hgPanelConge">
          <label for="hgEditMotifConge">Motif</label>
          <select id="hgEditMotifConge">
            <option value="">-- Sélectionnez un motif --</option>
{motifs_opts}
          </select>
        </div>
        <div class="hg-field hidden" id="hgPanelActivite">
          <label for="hgEditActiviteLibre">Activité</label>
          <select id="hgEditActiviteLibre">
            <option value="">-- Sélectionnez une activité --</option>
{activites_opts}
          </select>
        </div>
        <div class="hg-field">
          <label style="display:flex;align-items:center;gap:6px;cursor:pointer;">
            <input type="checkbox" id="hgEditInclureWe" style="width:auto;">
            <span>Inclure les week-ends et jours fériés</span>
          </label>
        </div>
        <div class="hg-field">
          <label for="hgEditCommentaire">Précisions</label>
          <textarea id="hgEditCommentaire" rows="2"></textarea>
        </div>
        <div class="hg-field">
          <label for="hgEditMotifRefus">Motif de refus</label>
          <input type="text" id="hgEditMotifRefus" class="hg-input" style="width:100%;">
        </div>
        <div class="hg-modal-foot">
          <button type="button" class="hg-btn" id="hgBtnCancel">Annuler</button>
          <button type="submit" class="hg-btn hg-btn-primary" id="hgBtnSave">Enregistrer</button>
        </div>
      </form>
    </div>
  </div>

  <div id="hgBulkBackdrop" class="hg-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="hgBulkTitle">
    <div class="hg-modal">
      <h2 id="hgBulkTitle">Confirmer la suppression en lot</h2>
      <div id="hgBulkModalErr" class="hg-modal-err" role="alert"></div>
      <div id="hgBulkSummary" class="hg-bulk-summary"></div>
      <div class="hg-modal-foot">
        <button type="button" class="hg-btn" id="hgBulkBtnCancel">Annuler</button>
        <button type="button" class="hg-btn hg-btn-danger" id="hgBulkBtnConfirm">Confirmer la suppression</button>
      </div>
    </div>
  </div>"""

    html_doc = (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "  <title>Historique des saisies</title>\n"
        '  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>\n'
        f"  <style>{HISTORIQUE_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_html}\n"
        "</body>\n"
        "</html>"
    )

    cfg_json = json.dumps(
        {
            "fallbackAgents": agents,
            "caseVideCode": CASE_VIDE_CODE,
            "pageSize": 50,
        },
        ensure_ascii=False,
    )

    js_body = r"""
(function() {
  grist.ready({ requiredAccess: "full" });

  let accessDenied = false;
  let allDemands = [];
  let activeAgents = CFG.fallbackAgents.slice();
  let overlapIds = new Set();
  let sortKey = "dateSaisie";
  let sortDir = -1;
  let currentPage = 1;
  let confirmDeleteId = null;
  let editingRow = null;
  let editTab = "conge";
  let selectedIds = new Set();
  let lastCheckedId = null;
  let bulkDeleting = false;
  let lastFilteredRows = [];

  const hgCountBadgeEl = document.getElementById("hgCountBadge");
  const hgOverlapBadgeEl = document.getElementById("hgOverlapBadge");
  const btnExportCsvEl = document.getElementById("btnExportCsv");
  const btnRefreshHistEl = document.getElementById("btnRefreshHist");
  const histSearchEl = document.getElementById("histSearch");
  const histAgentFilterEl = document.getElementById("histAgentFilter");
  const histTypeFilterEl = document.getElementById("histTypeFilter");
  const histStatutFilterEl = document.getElementById("histStatutFilter");
  const histOverlapOnlyEl = document.getElementById("histOverlapOnly");
  const hgBulkBarEl = document.getElementById("hgBulkBar");
  const hgBulkCountEl = document.getElementById("hgBulkCount");
  const btnBulkClearEl = document.getElementById("btnBulkClear");
  const btnBulkDeleteEl = document.getElementById("btnBulkDelete");
  const hgSelectAllEl = document.getElementById("hgSelectAll");
  const hgBannerEl = document.getElementById("hgBanner");
  const hgTbodyEl = document.getElementById("hgTbody");
  const hgPageInfoEl = document.getElementById("hgPageInfo");
  const btnPrevPageEl = document.getElementById("btnPrevPage");
  const btnNextPageEl = document.getElementById("btnNextPage");
  const sortHeaders = Array.from(document.querySelectorAll(".hg-th-sort"));

  const hgEditBackdropEl = document.getElementById("hgEditBackdrop");
  const hgModalErrEl = document.getElementById("hgModalErr");
  const hgEditFormEl = document.getElementById("hgEditForm");
  const hgEditAgentEl = document.getElementById("hgEditAgent");
  const hgEditDebutEl = document.getElementById("hgEditDebut");
  const hgEditFinEl = document.getElementById("hgEditFin");
  const hgEditCreneauEl = document.getElementById("hgEditCreneau");
  const hgEditStatutEl = document.getElementById("hgEditStatut");
  const hgTabCongeEl = document.getElementById("hgTabConge");
  const hgTabActiviteEl = document.getElementById("hgTabActivite");
  const hgPanelCongeEl = document.getElementById("hgPanelConge");
  const hgPanelActiviteEl = document.getElementById("hgPanelActivite");
  const hgEditMotifCongeEl = document.getElementById("hgEditMotifConge");
  const hgEditActiviteLibreEl = document.getElementById("hgEditActiviteLibre");
  const hgEditInclureWeEl = document.getElementById("hgEditInclureWe");
  const hgEditCommentaireEl = document.getElementById("hgEditCommentaire");
  const hgEditMotifRefusEl = document.getElementById("hgEditMotifRefus");
  const hgBtnCancelEl = document.getElementById("hgBtnCancel");
  const hgBtnSaveEl = document.getElementById("hgBtnSave");
  const hgBulkBackdropEl = document.getElementById("hgBulkBackdrop");
  const hgBulkModalErrEl = document.getElementById("hgBulkModalErr");
  const hgBulkSummaryEl = document.getElementById("hgBulkSummary");
  const hgBulkBtnCancelEl = document.getElementById("hgBulkBtnCancel");
  const hgBulkBtnConfirmEl = document.getElementById("hgBulkBtnConfirm");

  function showBanner(msg, isError) {
    if (!msg) {
      hgBannerEl.style.display = "none";
      hgBannerEl.textContent = "";
      return;
    }
    hgBannerEl.textContent = msg;
    hgBannerEl.className = "hg-banner " + (isError ? "hg-banner-err" : "hg-banner-ok");
    hgBannerEl.style.display = "block";
  }

  function showModalError(msg) {
    if (!msg) {
      hgModalErrEl.style.display = "none";
      hgModalErrEl.textContent = "";
      return;
    }
    hgModalErrEl.textContent = msg;
    hgModalErrEl.style.display = "block";
  }

  function showBulkModalError(msg) {
    if (!msg) {
      hgBulkModalErrEl.style.display = "none";
      hgBulkModalErrEl.textContent = "";
      return;
    }
    hgBulkModalErrEl.textContent = msg;
    hgBulkModalErrEl.style.display = "block";
  }

  function pruneSelection(filteredRows) {
    const visibleIds = new Set(filteredRows.map(r => Number(r.id)));
    for (const id of Array.from(selectedIds)) {
      if (!visibleIds.has(id)) selectedIds.delete(id);
    }
    if (lastCheckedId !== null && !visibleIds.has(Number(lastCheckedId))) {
      lastCheckedId = null;
    }
  }

  function syncSelectionUi(filteredRows) {
    const rows = Array.isArray(filteredRows) ? filteredRows : lastFilteredRows;
    const totalFiltered = rows.length;
    let selectedVisible = 0;
    for (const r of rows) {
      if (selectedIds.has(Number(r.id))) selectedVisible += 1;
    }
    const selCount = selectedIds.size;

    hgSelectAllEl.disabled = totalFiltered === 0 || bulkDeleting;
    hgSelectAllEl.checked = totalFiltered > 0 && selectedVisible === totalFiltered;
    hgSelectAllEl.indeterminate = selectedVisible > 0 && selectedVisible < totalFiltered;

    hgBulkBarEl.classList.toggle("hidden", selCount === 0);
    hgBulkCountEl.textContent = selCount + " saisie(s) sélectionnée(s)";
    btnBulkDeleteEl.textContent = "Supprimer la sélection (" + selCount + ")";
    btnBulkClearEl.disabled = bulkDeleting;
    btnBulkDeleteEl.disabled = selCount === 0 || bulkDeleting;
  }

  function syncVisibleRowCheckboxes() {
    const boxes = hgTbodyEl.querySelectorAll("input.hg-row-cb[data-id]");
    boxes.forEach((cb) => {
      const id = Number(cb.getAttribute("data-id"));
      const checked = selectedIds.has(id);
      cb.checked = checked;
      const tr = cb.closest("tr");
      if (tr) tr.classList.toggle("hg-row-selected", checked);
    });
  }

  function formatDateTimeFr(val) {
    if (typeof val !== "number" || Number.isNaN(val)) return "-";
    const ms = val > 1e11 ? val : val * 1000;
    const d = new Date(ms);
    try {
      return new Intl.DateTimeFormat("fr-FR", {
        timeZone: "Europe/Paris",
        day: "2-digit",
        month: "2-digit",
        year: "numeric",
        hour: "2-digit",
        minute: "2-digit",
      }).format(d);
    } catch (e) {
      return d.toISOString().slice(0, 16).replace("T", " ");
    }
  }

  function formatPeriode(r) {
    const d1 = toDayNum(r.Date_Debut);
    const d2 = toDayNum(r.Date_Fin);
    if (d1 === null) return "-";
    const s1 = dayNumToFr(d1);
    return (d2 !== null && d2 !== d1) ? (s1 + " → " + dayNumToFr(d2)) : s1;
  }

  function computeOverlapIds(rows) {
    const byAgent = new Map();
    const res = new Set();
    for (const r of rows) {
      if (!r || !r.Agent || r.Statut_Validation === "Refusée") continue;
      if (r.Motif === CFG.caseVideCode || r.Motif_Conge === CFG.caseVideCode || r.Activite_Libre === CFG.caseVideCode) continue;
      const d1 = toDayNum(r.Date_Debut);
      if (d1 === null) continue;
      const d2 = toDayNum(r.Date_Fin) ?? d1;
      if (!byAgent.has(r.Agent)) byAgent.set(r.Agent, []);
      byAgent.get(r.Agent).push({ id: r.id, d1, d2, creneau: r.Creneau || "Journée entière" });
    }
    for (const items of byAgent.values()) {
      for (let i = 0; i < items.length; i++) {
        for (let j = i + 1; j < items.length; j++) {
          const a = items[i];
          const b = items[j];
          if (a.d2 >= b.d1 && a.d1 <= b.d2 && creneauxOverlap(a.creneau, b.creneau)) {
            res.add(a.id);
            res.add(b.id);
          }
        }
      }
    }
    return res;
  }

  function getFilteredSortedRows() {
    const q = (histSearchEl.value || "").trim().toLowerCase();
    const fAg = histAgentFilterEl.value;
    const fType = histTypeFilterEl.value;
    const fStat = histStatutFilterEl.value;
    const onlyOv = Boolean(histOverlapOnlyEl.checked);

    const out = allDemands.filter((r) => {
      if (fAg && r.Agent !== fAg) return false;
      if (fType && r.Type_Demande !== fType) return false;
      if (fStat && r.Statut_Validation !== fStat) return false;
      if (onlyOv && !overlapIds.has(r.id)) return false;
      if (q) {
        const hay = [
          r.Agent,
          r.Auteur_de_la_saisie,
          r.Motif,
          r.Motif_Conge,
          r.Activite_Libre,
          r.Commentaire,
          r.Motif_Refus,
          formatPeriode(r),
        ].join(" ").toLowerCase();
        if (!hay.includes(q)) return false;
      }
      return true;
    });

    out.sort((a, b) => {
      let cmp = 0;
      if (sortKey === "agent") {
        cmp = String(a.Agent || "").localeCompare(String(b.Agent || ""), "fr");
      } else if (sortKey === "dateDebut") {
        const aDeb = toDayNum(a.Date_Debut) || 0;
        const bDeb = toDayNum(b.Date_Debut) || 0;
        const aFin = toDayNum(a.Date_Fin) ?? aDeb;
        const bFin = toDayNum(b.Date_Fin) ?? bDeb;
        cmp = (aDeb - bDeb) || (aFin - bFin);
      } else if (sortKey === "statut") {
        cmp = String(a.Statut_Validation || "").localeCompare(String(b.Statut_Validation || ""), "fr");
      } else {
        cmp = (Number(a.Date_de_saisie ?? a.Date_Saisie ?? 0) || 0) - (Number(b.Date_de_saisie ?? b.Date_Saisie ?? 0) || 0);
      }
      return cmp !== 0 ? cmp * sortDir : (b.id - a.id);
    });
    return out;
  }

  function updateSortIndicators() {
    sortHeaders.forEach((th) => {
      const k = th.getAttribute("data-sort") || "dateSaisie";
      const active = k === sortKey;
      th.classList.toggle("is-sorted", active);
      th.setAttribute("aria-sort", active ? (sortDir > 0 ? "ascending" : "descending") : "none");
      const ind = th.querySelector(".hg-sort-ind");
      if (ind) {
        ind.textContent = active ? (sortDir > 0 ? "▲" : "▼") : "↕";
      }
    });
  }

  function renderTable() {
    updateSortIndicators();
    if (accessDenied) {
      selectedIds.clear();
      lastCheckedId = null;
      lastFilteredRows = [];
      syncSelectionUi([]);
      hgCountBadgeEl.textContent = "Accès restreint";
      hgOverlapBadgeEl.classList.add("hidden");
      hgTbodyEl.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#991b1b;padding:24px;font-weight:700;">Accès réservé aux gestionnaires.</td></tr>';
      return;
    }

    const rows = getFilteredSortedRows();
    lastFilteredRows = rows;
    pruneSelection(rows);
    syncSelectionUi(rows);
    hgCountBadgeEl.textContent = rows.length + " saisie" + (rows.length > 1 ? "s" : "");
    hgOverlapBadgeEl.textContent = overlapIds.size + " en chevauchement";
    hgOverlapBadgeEl.classList.toggle("hidden", overlapIds.size === 0);

    const totalPages = Math.max(1, Math.ceil(rows.length / CFG.pageSize));
    if (currentPage > totalPages) currentPage = totalPages;
    if (currentPage < 1) currentPage = 1;
    hgPageInfoEl.textContent = "Page " + currentPage + " sur " + totalPages + " (" + rows.length + " ligne" + (rows.length > 1 ? "s" : "") + ")";
    btnPrevPageEl.disabled = currentPage <= 1;
    btnNextPageEl.disabled = currentPage >= totalPages;

    const startIdx = (currentPage - 1) * CFG.pageSize;
    const pageRows = rows.slice(startIdx, startIdx + CFG.pageSize);
    if (pageRows.length === 0) {
      hgTbodyEl.innerHTML = '<tr><td colspan="11" style="text-align:center;color:#64748b;padding:20px;">Aucune saisie ne correspond aux filtres sélectionnés.</td></tr>';
      return;
    }

    hgTbodyEl.innerHTML = pageRows.map((r) => {
      const rid = Number(r.id);
      const isSelected = selectedIds.has(rid);
      const hasOv = overlapIds.has(r.id);
      const statut = r.Statut_Validation || "En attente";
      const stCls = statut === "Validée" ? "hg-b-val" : (statut === "Refusée" ? "hg-b-ref" : "hg-b-att");
      const motif = r.Motif || r.Motif_Conge || r.Activite_Libre || "-";
      const notes = [r.Commentaire ? String(r.Commentaire) : "", r.Motif_Refus ? "Refus : " + r.Motif_Refus : ""].filter(Boolean).join(" | ");
      const actHtml = confirmDeleteId === r.id
        ? '<div class="hg-confirm"><span>Supprimer ?</span>' +
          '<button type="button" class="hg-btn hg-btn-danger" data-act="confirm-del" data-id="' + r.id + '">Confirmer</button>' +
          '<button type="button" class="hg-btn" data-act="cancel-del" data-id="' + r.id + '">Annuler</button></div>'
        : '<div class="hg-actions-cell">' +
          '<button type="button" class="hg-btn" data-act="edit" data-id="' + r.id + '">Modifier</button>' +
          '<button type="button" class="hg-btn hg-btn-danger" data-act="ask-del" data-id="' + r.id + '">Supprimer</button>' +
          "</div>";

      const rowCls = [hasOv ? "hg-row-overlap" : "", isSelected ? "hg-row-selected" : ""].filter(Boolean).join(" ");

      return (
        '<tr class="' + rowCls + '">' +
          '<td class="hg-col-sel"><input type="checkbox" class="hg-row-cb" data-id="' + rid + '" aria-label="Sélectionner la saisie ' + rid + '"' + (isSelected ? " checked" : "") + "></td>" +
          "<td>" + escapeHtml(formatDateTimeFr(r.Date_de_saisie)) + "</td>" +
          "<td>" + escapeHtml(r.Auteur_de_la_saisie || "-") + "</td>" +
          "<td><strong>" + escapeHtml(r.Agent || "-") + "</strong></td>" +
          "<td>" + escapeHtml(r.Type_Demande || "-") + "</td>" +
          "<td>" + escapeHtml(formatPeriode(r)) + "</td>" +
          "<td>" + escapeHtml(r.Creneau || "Journée entière") + "</td>" +
          "<td><strong>" + escapeHtml(motif) + "</strong>" + (hasOv ? ' <span class="hg-badge hg-b-ov">Chevauchement</span>' : "") + "</td>" +
          '<td><span class="hg-badge ' + stCls + '">' + escapeHtml(statut) + "</span>" + (r.Annulation_Demandee ? ' <span class="hg-badge hg-b-annul">Annulation</span>' : "") + "</td>" +
          "<td>" + escapeHtml(notes || "-") + "</td>" +
          "<td>" + actHtml + "</td>" +
        "</tr>"
      );
    }).join("");
  }

  function populateAgentSelects() {
    const names = new Set(activeAgents);
    allDemands.forEach((r) => { if (r.Agent) names.add(r.Agent); });
    const sorted = Array.from(names).sort((a, b) => a.localeCompare(b, "fr"));

    const prevFilter = histAgentFilterEl.value;
    histAgentFilterEl.innerHTML = '<option value="">Tous les agents</option>';
    hgEditAgentEl.innerHTML = "";
    for (const nom of sorted) {
      const o1 = document.createElement("option");
      o1.value = nom;
      o1.textContent = nom;
      histAgentFilterEl.appendChild(o1);
      const o2 = document.createElement("option");
      o2.value = nom;
      o2.textContent = nom;
      hgEditAgentEl.appendChild(o2);
    }
    if (prevFilter && names.has(prevFilter)) histAgentFilterEl.value = prevFilter;
  }

  function setEditTab(tab) {
    editTab = tab;
    const isC = tab === "conge";
    hgTabCongeEl.classList.toggle("active", isC);
    hgTabActiviteEl.classList.toggle("active", !isC);
    hgPanelCongeEl.classList.toggle("hidden", !isC);
    hgPanelActiviteEl.classList.toggle("hidden", isC);
  }

  function openEditModal(r) {
    editingRow = r;
    showModalError(null);
    hgEditAgentEl.value = r.Agent || activeAgents[0] || "";
    const d1 = toDayNum(r.Date_Debut);
    const d2 = toDayNum(r.Date_Fin);
    hgEditDebutEl.value = d1 !== null ? dayNumToIso(d1) : "";
    hgEditFinEl.value = (d2 !== null && d2 !== d1) ? dayNumToIso(d2) : "";
    hgEditCreneauEl.value = r.Creneau || "Journée entière";
    hgEditStatutEl.value = r.Statut_Validation || "En attente";
    hgEditInclureWeEl.checked = Boolean(r.Inclure_WE_Feries);
    hgEditCommentaireEl.value = r.Commentaire || "";
    hgEditMotifRefusEl.value = r.Motif_Refus || "";

    if (r.Motif_Conge) {
      setEditTab("conge");
      hgEditMotifCongeEl.value = r.Motif_Conge;
      hgEditActiviteLibreEl.value = "";
    } else {
      setEditTab("activite");
      hgEditActiviteLibreEl.value = r.Activite_Libre || "";
      hgEditMotifCongeEl.value = "";
    }
    hgEditBackdropEl.classList.add("open");
  }

  function closeEditModal() {
    editingRow = null;
    hgEditBackdropEl.classList.remove("open");
    showModalError(null);
  }

  function openBulkConfirmModal() {
    const selectedRows = lastFilteredRows.filter(r => selectedIds.has(Number(r.id)));
    if (selectedRows.length === 0) return;

    const agentsSet = new Set();
    let minDay = null;
    let maxDay = null;
    for (const r of selectedRows) {
      if (r.Agent) agentsSet.add(String(r.Agent));
      const d1 = toDayNum(r.Date_Debut);
      const d2 = toDayNum(r.Date_Fin) ?? d1;
      if (d1 !== null) {
        if (minDay === null || d1 < minDay) minDay = d1;
        if (maxDay === null || d1 > maxDay) maxDay = d1;
      }
      if (d2 !== null) {
        if (minDay === null || d2 < minDay) minDay = d2;
        if (maxDay === null || d2 > maxDay) maxDay = d2;
      }
    }

    const agentsList = Array.from(agentsSet).sort((a, b) => a.localeCompare(b, "fr"));
    const agentsText = agentsList.length > 0 ? agentsList.join(", ") : "-";
    const datesText = minDay === null
      ? "-"
      : (minDay === maxDay ? dayNumToFr(minDay) : (dayNumToFr(minDay) + " → " + dayNumToFr(maxDay)));

    hgBulkSummaryEl.innerHTML =
      '<div class="hg-bulk-summary-line"><strong>Nombre de saisies :</strong> ' + selectedRows.length + "</div>" +
      '<div class="hg-bulk-summary-line"><strong>Agent(s) concerné(s) :</strong> ' + escapeHtml(agentsText) + "</div>" +
      '<div class="hg-bulk-summary-line"><strong>Dates extrêmes :</strong> ' + escapeHtml(datesText) + "</div>";

    showBulkModalError(null);
    hgBulkBtnCancelEl.disabled = false;
    hgBulkBtnConfirmEl.disabled = false;
    hgBulkBackdropEl.classList.add("open");
  }

  function closeBulkConfirmModal(force) {
    if (bulkDeleting && !force) return;
    hgBulkBackdropEl.classList.remove("open");
    showBulkModalError(null);
  }

  function exportCsv() {
    const rows = getFilteredSortedRows();
    const esc = (v) => '"' + String(v ?? "").replace(/"/g, '""') + '"';
    const lines = [
      ["ID", "Date de saisie", "Auteur", "Agent", "Type", "Date début", "Date fin", "Créneau", "Motif", "Statut", "Chevauchement", "Commentaire", "Motif de refus"].map(esc).join(";"),
    ];
    for (const r of rows) {
      const d1 = toDayNum(r.Date_Debut);
      const d2 = toDayNum(r.Date_Fin);
      lines.push([
        r.id,
        formatDateTimeFr(r.Date_de_saisie),
        r.Auteur_de_la_saisie || "",
        r.Agent || "",
        r.Type_Demande || "",
        d1 !== null ? dayNumToFr(d1) : "",
        d2 !== null ? dayNumToFr(d2) : "",
        r.Creneau || "",
        r.Motif || r.Motif_Conge || r.Activite_Libre || "",
        r.Statut_Validation || "",
        overlapIds.has(r.id) ? "Oui" : "Non",
        r.Commentaire || "",
        r.Motif_Refus || "",
      ].map(esc).join(";"));
    }
    const blob = new Blob(["\uFEFF" + lines.join("\r\n")], { type: "text/csv;charset=utf-8;" });
    const url = URL.createObjectURL(blob);
    const a = document.createElement("a");
    a.href = url;
    a.download = "historique_saisies_2027.csv";
    document.body.appendChild(a);
    a.click();
    document.body.removeChild(a);
    setTimeout(() => URL.revokeObjectURL(url), 500);
  }

  async function loadData() {
    try {
      await grist.docApi.fetchTable("Acces_Gestionnaires");
      accessDenied = false;
    } catch (err) {
      accessDenied = true;
      renderTable();
      return;
    }

    try {
      const [ctx, rawDem] = await Promise.all([
        loadAgentContext(CFG.fallbackAgents),
        grist.docApi.fetchTable("Demandes_Periodes"),
      ]);
      if (ctx.activeAgents && ctx.activeAgents.length > 0) activeAgents = ctx.activeAgents;
      allDemands = tableToRows(rawDem);
      overlapIds = computeOverlapIds(allDemands);
      populateAgentSelects();
      renderTable();
    } catch (err) {
      showBanner(formatGristError(err), true);
    }
  }

  hgTbodyEl.addEventListener("click", async (ev) => {
    const cb = ev.target.closest("input.hg-row-cb");
    if (cb) {
      const rid = Number(cb.getAttribute("data-id"));
      const checked = Boolean(cb.checked);
      if (ev.shiftKey && lastCheckedId !== null) {
        const idxA = lastFilteredRows.findIndex(r => Number(r.id) === Number(lastCheckedId));
        const idxB = lastFilteredRows.findIndex(r => Number(r.id) === rid);
        if (idxA !== -1 && idxB !== -1) {
          const lo = Math.min(idxA, idxB);
          const hi = Math.max(idxA, idxB);
          for (let i = lo; i <= hi; i += 1) {
            const id = Number(lastFilteredRows[i].id);
            if (checked) selectedIds.add(id);
            else selectedIds.delete(id);
          }
        } else if (checked) {
          selectedIds.add(rid);
        } else {
          selectedIds.delete(rid);
        }
      } else if (checked) {
        selectedIds.add(rid);
      } else {
        selectedIds.delete(rid);
      }
      lastCheckedId = rid;
      syncVisibleRowCheckboxes();
      syncSelectionUi(lastFilteredRows);
      return;
    }

    const btn = ev.target.closest("button[data-act]");
    if (!btn) return;
    const act = btn.getAttribute("data-act");
    const rid = Number(btn.getAttribute("data-id"));
    const row = allDemands.find(r => r.id === rid);
    if (!row) return;

    showBanner(null, false);
    if (act === "edit") {
      openEditModal(row);
      return;
    }
    if (act === "ask-del") {
      confirmDeleteId = rid;
      renderTable();
      return;
    }
    if (act === "cancel-del") {
      confirmDeleteId = null;
      renderTable();
      return;
    }
    if (act === "confirm-del") {
      btn.disabled = true;
      try {
        await grist.docApi.applyUserActions([["RemoveRecord", "Demandes_Periodes", rid]]);
        confirmDeleteId = null;
        selectedIds.delete(Number(rid));
        if (lastCheckedId === Number(rid)) lastCheckedId = null;
        await loadData();
        showBanner("Saisie supprimée.", false);
      } catch (err) {
        showBanner(formatGristError(err), true);
      }
    }
  });

  hgSelectAllEl.addEventListener("change", () => {
    const checked = Boolean(hgSelectAllEl.checked);
    for (const r of lastFilteredRows) {
      const id = Number(r.id);
      if (checked) selectedIds.add(id);
      else selectedIds.delete(id);
    }
    lastCheckedId = null;
    syncVisibleRowCheckboxes();
    syncSelectionUi(lastFilteredRows);
  });

  btnBulkClearEl.addEventListener("click", () => {
    selectedIds.clear();
    lastCheckedId = null;
    syncVisibleRowCheckboxes();
    syncSelectionUi(lastFilteredRows);
  });

  btnBulkDeleteEl.addEventListener("click", () => {
    showBanner(null, false);
    openBulkConfirmModal();
  });

  hgBulkBtnCancelEl.addEventListener("click", () => closeBulkConfirmModal(false));

  hgBulkBackdropEl.addEventListener("click", (ev) => {
    if (ev.target === hgBulkBackdropEl) closeBulkConfirmModal(false);
  });

  document.addEventListener("keydown", (ev) => {
    if (ev.key === "Escape" && hgBulkBackdropEl.classList.contains("open")) {
      closeBulkConfirmModal(false);
    }
  });

  hgBulkBtnConfirmEl.addEventListener("click", async () => {
    if (bulkDeleting) return;
    const ids = Array.from(
      new Set(
        lastFilteredRows
          .filter(r => selectedIds.has(Number(r.id)))
          .map(r => Number(r.id))
          .filter(n => Number.isInteger(n) && n > 0)
      )
    );
    if (ids.length === 0) return;

    bulkDeleting = true;
    showBulkModalError(null);
    hgBulkBtnCancelEl.disabled = true;
    hgBulkBtnConfirmEl.disabled = true;
    syncSelectionUi(lastFilteredRows);
    try {
      await grist.docApi.applyUserActions([["BulkRemoveRecord", "Demandes_Periodes", ids]]);
      selectedIds.clear();
      lastCheckedId = null;
      confirmDeleteId = null;
      closeBulkConfirmModal(true);
      await loadData();
      showBanner(ids.length + " saisie" + (ids.length > 1 ? "s" : "") + " supprimée" + (ids.length > 1 ? "s" : "") + ".", false);
    } catch (err) {
      showBulkModalError(formatGristError(err));
    } finally {
      bulkDeleting = false;
      hgBulkBtnCancelEl.disabled = false;
      hgBulkBtnConfirmEl.disabled = false;
      syncSelectionUi(lastFilteredRows);
    }
  });

  sortHeaders.forEach((th) => {
    th.addEventListener("click", () => {
      const k = th.getAttribute("data-sort") || "dateSaisie";
      if (sortKey === k) sortDir *= -1;
      else { sortKey = k; sortDir = k === "agent" || k === "statut" ? 1 : -1; }
      lastCheckedId = null;
      currentPage = 1;
      renderTable();
    });
  });

  [histSearchEl, histAgentFilterEl, histTypeFilterEl, histStatutFilterEl, histOverlapOnlyEl].forEach((el) => {
    el.addEventListener("input", () => { currentPage = 1; renderTable(); });
    el.addEventListener("change", () => { currentPage = 1; renderTable(); });
  });

  btnPrevPageEl.addEventListener("click", () => { currentPage = Math.max(1, currentPage - 1); renderTable(); });
  btnNextPageEl.addEventListener("click", () => { currentPage += 1; renderTable(); });
  btnRefreshHistEl.addEventListener("click", () => loadData());
  btnExportCsvEl.addEventListener("click", exportCsv);
  hgTabCongeEl.addEventListener("click", () => setEditTab("conge"));
  hgTabActiviteEl.addEventListener("click", () => setEditTab("activite"));
  hgBtnCancelEl.addEventListener("click", closeEditModal);

  hgEditFormEl.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    if (!editingRow) return;
    showModalError(null);

    const deb = parseDate2027(hgEditDebutEl.value);
    if (!deb || deb.error) {
      showModalError(deb && deb.error ? deb.error : "Date de début invalide.");
      return;
    }
    let fin = null;
    if (hgEditFinEl.value) {
      fin = parseDate2027(hgEditFinEl.value);
      if (fin.error) { showModalError(fin.error); return; }
      if (fin.ts < deb.ts) { showModalError("La date de fin précède la date de début."); return; }
    }
    const motifConge = editTab === "conge" ? hgEditMotifCongeEl.value.trim() : "";
    const activiteLibre = editTab === "activite" ? hgEditActiviteLibreEl.value.trim() : "";
    if (!motifConge && !activiteLibre) {
      showModalError("Sélectionnez un motif ou une activité.");
      return;
    }

    hgBtnSaveEl.disabled = true;
    try {
      await grist.docApi.applyUserActions([[
        "UpdateRecord",
        "Demandes_Periodes",
        editingRow.id,
        {
          Agent: hgEditAgentEl.value,
          Date_Debut: deb.ts,
          Date_Fin: fin ? fin.ts : null,
          Creneau: hgEditCreneauEl.value || "Journée entière",
          Motif_Conge: motifConge,
          Activite_Libre: activiteLibre,
          Statut_Validation: hgEditStatutEl.value,
          Inclure_WE_Feries: Boolean(hgEditInclureWeEl.checked),
          Commentaire: hgEditCommentaireEl.value.trim(),
          Motif_Refus: hgEditMotifRefusEl.value.trim(),
        },
      ]]);
      closeEditModal();
      await loadData();
      showBanner("Saisie mise à jour.", false);
    } catch (err) {
      showModalError(formatGristError(err));
    } finally {
      hgBtnSaveEl.disabled = false;
    }
  });

  if (typeof grist.onRecords === "function") {
    grist.onRecords(() => {
      loadData();
    });
  }

  refreshTypesSelect(hgEditActiviteLibreEl, "-- Sélectionnez une activité --", false);
  updateSortIndicators();
  loadData();
})();
"""

    js_code = f"const CFG = {cfg_json};\n{COMMON_JS_HELPERS}\n{js_body}".strip()
    return {
        "_html": html_doc,
        "_js": js_code,
    }


__all__ = [
    "construire_options_custom_widget",
    "generer_widget_historique_gestionnaires",
]
