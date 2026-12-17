# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML interactif pour la page 'Mon rythme de travail'."""

import json

from widgets.formulaire_html import (
    COMMON_JS_HELPERS,
    DEFAULT_AGENTS_CHOICES,
    construire_options_custom_widget,
)

RYTHMES_INFOS = [
    (
        "5 jours (temps plein classique)",
        "Semaine complète du lundi au vendredi, sans jour de repos fixe en semaine.",
    ),
    (
        "4,5 jours (1/2 repos par semaine)",
        "Quatre jours et demi par semaine avec une demi-journée de repos fixe.",
    ),
    (
        "4,5 jours (1 repos toutes les deux semaines)",
        "Alternance entre semaine à 5 jours et semaine à 4 jours (un repos par quinzaine).",
    ),
    (
        "4 jours (1 repos par semaine)",
        "Semaine de quatre jours avec un jour de repos fixe chaque semaine.",
    ),
]

JOURS_SEMAINE = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
CRENEAUX_DEMI_REPOS = ["Matin", "Après-midi"]
QUOTITES_CHOICES = ["100 %", "90 %", "80 %", "70 %", "60 %", "50 %"]


RYTHME_CSS = """
*, *::before, *::after { box-sizing: border-box; }
html, body {
  margin: 0;
  padding: 0;
  background: #f1f5f9;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, "Helvetica Neue", Arial, sans-serif;
  font-size: 13px;
  line-height: 1.45;
}
.page {
  max-width: 960px;
  margin: 0 auto;
  padding: 14px;
}
.profile-bar {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 12px 16px;
  margin-bottom: 12px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.profile-id {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 8px;
}
.profile-name {
  margin: 0;
  font-size: 16px;
  font-weight: 700;
  color: #0f172a;
}
.pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 600;
  background: #e2e8f0;
  color: #334155;
}
.pill-imp { background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; }
.pill-q-100 { background: #ecfdf5; color: #047857; border: 1px solid #a7f3d0; }
.pill-q-mid { background: #eff6ff; color: #1d4ed8; border: 1px solid #bfdbfe; }
.pill-q-low { background: #fff7ed; color: #c2410c; border: 1px solid #fed7aa; }
.pill-q-50 { background: #fdf2f8; color: #be185d; border: 1px solid #fbcfe8; }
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
  min-width: 220px;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  background: #ffffff;
  color: #0f172a;
}
.layout-grid {
  display: grid;
  grid-template-columns: 1fr 1.2fr;
  gap: 12px;
  align-items: start;
}
@media (max-width: 740px) {
  .layout-grid { grid-template-columns: 1fr; }
}
.card {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 15px 16px;
  box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
}
.card-active {
  border-top: 3px solid #2563eb;
}
.card-demande {
  border-top: 3px solid #0ea5e9;
}
.card-title {
  margin: 0 0 3px;
  font-size: 14.5px;
  font-weight: 700;
  color: #0f172a;
}
.card-sub {
  margin: 0 0 12px;
  font-size: 12px;
  color: #64748b;
}
.active-highlight {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 11px 12px;
  margin-bottom: 12px;
}
.active-rythme-name {
  font-size: 14px;
  font-weight: 700;
  color: #1e3a8a;
  margin-bottom: 3px;
}
.active-rythme-desc {
  font-size: 12px;
  color: #475569;
}
.kv-list {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.kv-row {
  display: flex;
  justify-content: space-between;
  align-items: center;
  gap: 10px;
  padding: 6px 0;
  border-bottom: 1px dashed #e2e8f0;
  font-size: 12.5px;
}
.kv-row:last-child { border-bottom: none; }
.kv-k { color: #64748b; }
.kv-v { font-weight: 600; color: #0f172a; text-align: right; }
.info-note {
  margin-top: 12px;
  padding: 8px 10px;
  background: #f8fafc;
  border-left: 3px solid #94a3b8;
  border-radius: 4px;
  font-size: 11.5px;
  color: #475569;
}
.status-banner {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  padding: 9px 11px;
  border-radius: 8px;
  margin-bottom: 12px;
  border: 1px solid #e2e8f0;
  background: #f8fafc;
}
.status-banner.status-valide { background: #f0fdf4; border-color: #bbf7d0; }
.status-banner.status-attente { background: #fffbeb; border-color: #fde68a; }
.status-banner.status-refuse { background: #fef2f2; border-color: #fecaca; }
.status-pill {
  display: inline-flex;
  align-items: center;
  padding: 2px 9px;
  border-radius: 999px;
  font-size: 11.5px;
  font-weight: 700;
}
.status-valide .status-pill { background: #dcfce7; color: #166534; }
.status-attente .status-pill { background: #fef3c7; color: #92400e; }
.status-refuse .status-pill { background: #fee2e2; color: #991b1b; }
.status-meta {
  font-size: 11.5px;
  color: #475569;
}
.section-lbl {
  display: block;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  margin-bottom: 6px;
}
.rythme-options {
  display: flex;
  flex-direction: column;
  gap: 6px;
  margin-bottom: 12px;
}
.rythme-option {
  display: flex;
  align-items: flex-start;
  gap: 9px;
  padding: 9px 10px;
  border: 1px solid #cbd5e1;
  border-radius: 8px;
  background: #ffffff;
  cursor: pointer;
  transition: border-color 0.15s, background 0.15s, box-shadow 0.15s;
}
.rythme-option:hover {
  border-color: #93c5fd;
  background: #f8fafc;
}
.rythme-option.selected {
  border-color: #2563eb;
  background: #eff6ff;
  box-shadow: 0 0 0 1px #2563eb;
}
.rythme-option input[type="radio"] {
  margin: 2px 0 0;
  accent-color: #2563eb;
  flex-shrink: 0;
}
.rythme-opt-title {
  display: block;
  font-size: 12.5px;
  font-weight: 600;
  color: #0f172a;
}
.rythme-opt-desc {
  display: block;
  font-size: 11.5px;
  color: #64748b;
  margin-top: 1px;
}
.cond-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 12px;
}
.cond-grid {
  display: grid;
  grid-template-columns: 1fr 1fr;
  gap: 8px;
}
@media (max-width: 480px) {
  .cond-grid { grid-template-columns: 1fr; }
}
.field {
  margin-bottom: 6px;
}
.field:last-child { margin-bottom: 0; }
.field label {
  display: block;
  font-size: 11.5px;
  font-weight: 600;
  color: #334155;
  margin-bottom: 3px;
}
.field select,
.field input[type="date"] {
  width: 100%;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  color: #0f172a;
  background: #ffffff;
}
.field select:focus,
.field input[type="date"]:focus {
  outline: none;
  border-color: #2563eb;
  box-shadow: 0 0 0 2px rgba(37, 99, 235, 0.15);
}
.hint {
  display: block;
  font-size: 11px;
  color: #64748b;
  margin-top: 3px;
}
.error-box {
  display: none;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  border-radius: 6px;
  padding: 7px 10px;
  font-size: 12px;
  margin-bottom: 10px;
}
.success-banner {
  display: none;
  background: #f0fdf4;
  border: 1px solid #bbf7d0;
  color: #166534;
  border-radius: 6px;
  padding: 8px 10px;
  font-size: 12px;
  font-weight: 600;
  margin-bottom: 10px;
}
.btn-primary {
  width: 100%;
  padding: 9px 14px;
  background: #2563eb;
  color: #ffffff;
  border: none;
  border-radius: 7px;
  font-family: inherit;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: background 0.15s;
}
.btn-primary:hover:not(:disabled) { background: #1d4ed8; }
.btn-primary:disabled { opacity: 0.6; cursor: not-allowed; }
.btn-primary.btn-manager {
  background: #0f766e;
}
.btn-primary.btn-manager:hover:not(:disabled) {
  background: #115e59;
}
.pending-info-banner {
  background: #fffbeb;
  border: 1px solid #fde68a;
  color: #92400e;
  border-radius: 6px;
  padding: 7px 10px;
  font-size: 11.5px;
  margin-bottom: 10px;
}
.quotite-field {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 9px 11px;
  margin-bottom: 12px;
}
.tp-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 12px;
  margin-bottom: 12px;
}
.tp-head {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 8px;
}
.tp-count {
  font-size: 11.5px;
  font-weight: 600;
  color: #1d4ed8;
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  padding: 2px 8px;
  border-radius: 999px;
}
.tp-grid {
  display: flex;
  flex-direction: column;
  gap: 6px;
}
.tp-row {
  display: flex;
  flex-wrap: wrap;
  align-items: center;
  justify-content: space-between;
  gap: 8px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  padding: 5px 9px;
}
.tp-day {
  font-size: 12px;
  font-weight: 600;
  color: #0f172a;
  min-width: 82px;
}
.tp-slots {
  display: flex;
  gap: 10px;
}
.tp-pill {
  display: inline-flex;
  align-items: center;
  gap: 5px;
  font-size: 12px;
  color: #334155;
  cursor: pointer;
}
.tp-pill input { width: auto; margin: 0; accent-color: #2563eb; cursor: pointer; }
.hidden { display: none !important; }
"""


def _wrap_rythme_html_doc(title, body_inner):
    """Enveloppe le contenu HTML du widget rythme dans un document autonome."""
    return (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        f"  <title>{title}</title>\n"
        '  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>\n'
        f"  <style>{RYTHME_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_inner}\n"
        "</body>\n"
        "</html>"
    )


def generer_widget_rythme_travail(agents_choices=None):
    """Génère le widget HTML et JS unifié de la page 'Mon rythme de travail'."""
    agents = list(agents_choices or DEFAULT_AGENTS_CHOICES)
    rythmes_map = {nom: desc for nom, desc in RYTHMES_INFOS}

    radios_html = "\n".join(
        f"""            <label class="rythme-option" data-rythme="{nom}">
              <input type="radio" name="demandeRythme" value="{nom}">
              <span>
                <span class="rythme-opt-title">{nom}</span>
                <span class="rythme-opt-desc">{desc}</span>
              </span>
            </label>"""
        for nom, desc in RYTHMES_INFOS
    )

    jours_opts = "\n".join(
        f'                <option value="{j}">{j}</option>' for j in JOURS_SEMAINE
    )
    creneaux_opts = "\n".join(
        f'                <option value="{c}">{c}</option>' for c in CRENEAUX_DEMI_REPOS
    )
    quotites_opts = "\n".join(
        f'                <option value="{q}">{q}</option>' for q in QUOTITES_CHOICES
    )

    tp_rows_html = "\n".join(
        f"""              <div class="tp-row">
                <span class="tp-day">{j}</span>
                <div class="tp-slots">
                  <label class="tp-pill"><input type="checkbox" class="tp-slot" data-slot="{j}_M">Matin</label>
                  <label class="tp-pill"><input type="checkbox" class="tp-slot" data-slot="{j}_AM">Après-midi</label>
                </div>
              </div>"""
        for j in JOURS_SEMAINE
    )

    body_html = f"""  <div class="page">
    <div class="profile-bar">
      <div class="profile-id">
        <h1 class="profile-name" id="agentNom">Chargement...</h1>
        <span class="pill pill-imp hidden" id="agentImplantation"></span>
        <span class="pill hidden" id="agentQuotite"></span>
      </div>
      <div class="manager-picker hidden" id="managerPicker">
        <label for="agentSelect">Agent affiché</label>
        <select id="agentSelect"></select>
      </div>
    </div>

    <div class="layout-grid">
      <section class="card card-active" aria-labelledby="titreActuel">
        <h2 class="card-title" id="titreActuel">Rythme de travail actuel</h2>
        <p class="card-sub">Paramètres actuellement validés et appliqués sur le planning.</p>

        <div class="active-highlight">
          <div class="active-rythme-name" id="actifRythme">-</div>
          <div class="active-rythme-desc" id="actifDesc"></div>
        </div>

        <div class="kv-list">
          <div class="kv-row">
            <span class="kv-k">Quotité de travail</span>
            <span class="kv-v" id="actifQuotite">-</span>
          </div>
          <div class="kv-row hidden" id="rowActifTp">
            <span class="kv-k">Temps partiel récurrent</span>
            <span class="kv-v" id="actifTp">-</span>
          </div>
          <div class="kv-row hidden" id="rowActifJour">
            <span class="kv-k">Jour JOP actif</span>
            <span class="kv-v" id="actifJour">-</span>
          </div>
          <div class="kv-row hidden" id="rowActifCreneau">
            <span class="kv-k">Créneau JOP actif</span>
            <span class="kv-v" id="actifCreneau">-</span>
          </div>
          <div class="kv-row hidden" id="rowActifDate">
            <span class="kv-k">Date du premier JOP actif</span>
            <span class="kv-v" id="actifDate">-</span>
          </div>
        </div>

        <div class="info-note">
          Ces informations sont en lecture seule. Elles sont mises à jour automatiquement dès qu'une demande est validée par un gestionnaire.
        </div>
      </section>

      <section class="card card-demande" aria-labelledby="titreDemande">
        <h2 class="card-title" id="titreDemande">Demande de changement de rythme de travail</h2>
        <p class="card-sub" id="subDemande">Choisissez le rythme souhaité puis envoyez votre demande pour validation hiérarchique.</p>

        <div class="status-banner" id="statusBanner">
          <span class="status-pill" id="statusPill">-</span>
          <span class="status-meta" id="statusMeta"></span>
        </div>

        <div id="pendingInfoBanner" class="pending-info-banner hidden"></div>
        <div id="errorBox" class="error-box" role="alert"></div>
        <div id="successBanner" class="success-banner" role="status"></div>

        <form id="rythmeForm" novalidate>
          <div class="field quotite-field hidden" id="fieldQuotite">
            <label for="demandeQuotite">Quotité de travail</label>
            <select id="demandeQuotite">
{quotites_opts}
            </select>
          </div>

          <span class="section-lbl" id="sectionLblRythme">Rythme souhaité</span>
          <div class="rythme-options" id="rythmeOptions">
{radios_html}
          </div>

          <div class="cond-box hidden" id="condBox">
            <div class="cond-grid">
              <div class="field hidden" id="fieldJour">
                <label for="demandeJour">Jour JOP souhaité</label>
                <select id="demandeJour">
                  <option value="">-- Sélectionnez un jour --</option>
{jours_opts}
                </select>
              </div>
              <div class="field hidden" id="fieldCreneau">
                <label for="demandeCreneau">Créneau JOP souhaité</label>
                <select id="demandeCreneau">
                  <option value="">-- Sélectionnez un créneau --</option>
{creneaux_opts}
                </select>
              </div>
            </div>
            <div class="field hidden" id="fieldDatePremier">
              <label for="demandeDatePremier">Date du premier JOP souhaité</label>
              <input type="date" id="demandeDatePremier" min="2027-01-01" max="2027-12-31">
              <span class="hint" id="datePremierHint">Sélectionnez un jour ouvré (du lundi au vendredi) en 2027. Le cycle se répète toutes les deux semaines.</span>
            </div>
          </div>

          <div class="tp-box hidden" id="tpGridSection">
            <div class="tp-head">
              <span class="section-lbl" style="margin:0;">Jours de temps partiel récurrents</span>
              <span class="tp-count" id="tpSummaryCount">0 jour par semaine (0 demi-journée)</span>
            </div>
            <div class="tp-grid" id="tpGrid">
{tp_rows_html}
            </div>
            <span class="hint">Cochez les demi-journées fixes de votre temps partiel. Elles sont reportées sur le planning et préservées automatiquement lors de vos congés.</span>
          </div>

          <button type="submit" class="btn-primary" id="btnSubmit">Envoyer ma demande</button>
        </form>
      </section>
    </div>
  </div>"""

    cfg_json = json.dumps(
        {
            "fallbackAgents": agents,
            "rythmesDesc": rythmes_map,
        },
        ensure_ascii=False,
    )

    js_code = f"""
(function() {{
  const CFG = {cfg_json};
  {COMMON_JS_HELPERS}

  grist.ready({{ requiredAccess: "full" }});

  const agentNomEl = document.getElementById("agentNom");
  const agentImpEl = document.getElementById("agentImplantation");
  const agentQuotEl = document.getElementById("agentQuotite");
  const managerPickerEl = document.getElementById("managerPicker");
  const agentSelectEl = document.getElementById("agentSelect");

  const actifRythmeEl = document.getElementById("actifRythme");
  const actifDescEl = document.getElementById("actifDesc");
  const actifQuotiteEl = document.getElementById("actifQuotite");
  const rowActifJourEl = document.getElementById("rowActifJour");
  const actifJourEl = document.getElementById("actifJour");
  const rowActifCreneauEl = document.getElementById("rowActifCreneau");
  const actifCreneauEl = document.getElementById("actifCreneau");
  const rowActifDateEl = document.getElementById("rowActifDate");
  const actifDateEl = document.getElementById("actifDate");
  const rowActifTpEl = document.getElementById("rowActifTp");
  const actifTpEl = document.getElementById("actifTp");

  const statusBannerEl = document.getElementById("statusBanner");
  const statusPillEl = document.getElementById("statusPill");
  const statusMetaEl = document.getElementById("statusMeta");
  const titreDemandeEl = document.getElementById("titreDemande");
  const subDemandeEl = document.getElementById("subDemande");
  const sectionLblRythmeEl = document.getElementById("sectionLblRythme");
  const pendingInfoBannerEl = document.getElementById("pendingInfoBanner");
  const successBannerEl = document.getElementById("successBanner");

  const formEl = document.getElementById("rythmeForm");
  const fieldQuotiteEl = document.getElementById("fieldQuotite");
  const demandeQuotiteEl = document.getElementById("demandeQuotite");
  const optionLabels = Array.from(document.querySelectorAll(".rythme-option"));
  const condBoxEl = document.getElementById("condBox");
  const fieldJourEl = document.getElementById("fieldJour");
  const fieldCreneauEl = document.getElementById("fieldCreneau");
  const fieldDatePremierEl = document.getElementById("fieldDatePremier");
  const demandeJourEl = document.getElementById("demandeJour");
  const demandeCreneauEl = document.getElementById("demandeCreneau");
  const demandeDateEl = document.getElementById("demandeDatePremier");
  const datePremierHintEl = document.getElementById("datePremierHint");
  const tpGridSectionEl = document.getElementById("tpGridSection");
  const tpSummaryCountEl = document.getElementById("tpSummaryCount");
  const tpCheckboxes = Array.from(document.querySelectorAll(".tp-slot"));
  const btnSubmitEl = document.getElementById("btnSubmit");

  let allRows = [];
  let selectedAgentId = null;
  let isManager = false;
  let isSubmitting = false;
  let validationCongesActive = true;

  function gristDateToIso(val) {{
    if (val === null || val === undefined || val === "") return "";
    let ts = val;
    if (Array.isArray(val) && val[0] === "d") ts = val[1];
    if (typeof ts === "number" && !isNaN(ts)) {{
      const d = new Date(ts * 1000);
      const y = d.getUTCFullYear();
      const m = String(d.getUTCMonth() + 1).padStart(2, "0");
      const day = String(d.getUTCDate()).padStart(2, "0");
      return y + "-" + m + "-" + day;
    }}
    const s = String(ts).trim();
    if (/^\\d{{4}}-\\d{{2}}-\\d{{2}}/.test(s)) return s.slice(0, 10);
    return "";
  }}

  function formatFrDate(val) {{
    const iso = gristDateToIso(val);
    if (!iso) return "";
    const parts = iso.split("-");
    return parts[2] + "/" + parts[1] + "/" + parts[0];
  }}

  function isoToGristTs(iso) {{
    if (!iso) return null;
    const parts = String(iso).split("-").map(Number);
    if (parts.length !== 3 || parts.some(isNaN)) return null;
    const [y, m, d] = parts;
    const utcMs = Date.UTC(y, m - 1, d);
    const dt = new Date(utcMs);
    if (dt.getUTCFullYear() !== y || dt.getUTCMonth() !== m - 1 || dt.getUTCDate() !== d) return null;
    return utcMs / 1000;
  }}

  function weekdayFrFromIso(iso) {{
    const ts = isoToGristTs(iso);
    if (ts === null) return "";
    const names = ["Dimanche", "Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi"];
    return names[new Date(ts * 1000).getUTCDay()] || "";
  }}

  function quotiteClass(q) {{
    if (q === "100 %") return "pill-q-100";
    if (q === "90 %" || q === "80 %") return "pill-q-mid";
    if (q === "70 %" || q === "60 %") return "pill-q-low";
    if (q === "50 %") return "pill-q-50";
    return "";
  }}

  function getSelectedRythme() {{
    const checked = document.querySelector('input[name="demandeRythme"]:checked');
    return checked ? checked.value : "5 jours (temps plein classique)";
  }}

  function setSelectedRythme(val) {{
    const target = val || "5 jours (temps plein classique)";
    let matched = false;
    optionLabels.forEach((lbl) => {{
      const radio = lbl.querySelector('input[type="radio"]');
      const isMatch = radio.value === target;
      radio.checked = isMatch;
      lbl.classList.toggle("selected", isMatch);
      if (isMatch) matched = true;
    }});
    if (!matched && optionLabels.length > 0) {{
      const firstRadio = optionLabels[0].querySelector('input[type="radio"]');
      firstRadio.checked = true;
      optionLabels[0].classList.add("selected");
    }}
    updateConditionalFields();
  }}

  function updateConditionalFields() {{
    const rythme = getSelectedRythme();
    optionLabels.forEach((lbl) => {{
      const radio = lbl.querySelector('input[type="radio"]');
      lbl.classList.toggle("selected", radio.checked);
    }});

    const needJour = rythme === "4 jours (1 repos par semaine)" || rythme === "4,5 jours (1/2 repos par semaine)";
    const needCreneau = rythme === "4,5 jours (1/2 repos par semaine)";
    const needDate = rythme === "4,5 jours (1 repos toutes les deux semaines)";

    condBoxEl.classList.toggle("hidden", !needJour && !needCreneau && !needDate);
    fieldJourEl.classList.toggle("hidden", !needJour);
    fieldCreneauEl.classList.toggle("hidden", !needCreneau);
    fieldDatePremierEl.classList.toggle("hidden", !needDate);
    updateDateHint();
  }}

  function updateDateHint() {{
    const iso = demandeDateEl.value;
    if (!iso) {{
      datePremierHintEl.textContent = "Sélectionnez un jour ouvré (du lundi au vendredi) en 2027. Le cycle se répète toutes les deux semaines.";
      return;
    }}
    if (!iso.startsWith("2027-")) {{
      datePremierHintEl.textContent = "Attention : veuillez choisir une date en 2027.";
      return;
    }}
    const wd = weekdayFrFromIso(iso);
    if (wd === "Samedi" || wd === "Dimanche") {{
      datePremierHintEl.textContent = "Attention : le " + formatFrDate(iso) + " est un " + wd.toLowerCase() + ". Choisissez un jour du lundi au vendredi.";
    }} else if (wd) {{
      datePremierHintEl.textContent = "Premier repos fixé un " + wd.toLowerCase() + " (" + formatFrDate(iso) + "), puis un " + wd.toLowerCase() + " sur deux.";
    }}
  }}

  function parseTpSlots(raw) {{
    if (!raw) return [];
    if (Array.isArray(raw)) return raw.filter(Boolean);
    if (typeof raw === "string") {{
      const t = raw.trim();
      if (!t || !t.startsWith("[")) return [];
      try {{
        const arr = JSON.parse(t);
        return Array.isArray(arr) ? arr.filter(Boolean) : [];
      }} catch (e) {{
        return [];
      }}
    }}
    return [];
  }}

  function formatTpSummary(slots) {{
    if (!Array.isArray(slots) || slots.length === 0) return "";
    const jours = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"];
    const parts = [];
    for (const j of jours) {{
      const hasM = slots.includes(j + "_M");
      const hasAm = slots.includes(j + "_AM");
      if (hasM && hasAm) parts.push(j + " (journée)");
      else if (hasM) parts.push(j + " (matin)");
      else if (hasAm) parts.push(j + " (après-midi)");
    }}
    return parts.join(", ");
  }}

  function getSelectedTpSlots() {{
    return tpCheckboxes.filter((cb) => cb.checked).map((cb) => cb.getAttribute("data-slot"));
  }}

  function updateTpCounter() {{
    const count = getSelectedTpSlots().length;
    const days = (count * 0.5).toFixed(1).replace(".", ",");
    tpSummaryCountEl.textContent = days + " jour" + (count > 2 ? "s" : "") + " par semaine (" + count + " demi-journée" + (count > 1 ? "s" : "") + ")";
  }}

  function updateTpVisibility(currentQuotite) {{
    const effQuotite = isManager ? (demandeQuotiteEl.value || currentQuotite || "100 %") : (currentQuotite || "100 %");
    const isPartTime = Boolean(effQuotite && effQuotite !== "100 %");
    tpGridSectionEl.classList.toggle("hidden", !isPartTime);
    updateTpCounter();
  }}

  function setSelectedTpSlots(slots) {{
    const set = new Set(slots || []);
    tpCheckboxes.forEach((cb) => {{
      cb.checked = set.has(cb.getAttribute("data-slot"));
    }});
    updateTpCounter();
  }}

  function renderAgent(row) {{
    if (!row) return;
    agentNomEl.textContent = row.Nom || "Agent";

    if (row.Brigade) {{
      agentImpEl.textContent = row.Brigade;
      agentImpEl.classList.remove("hidden");
    }} else {{
      agentImpEl.classList.add("hidden");
    }}

    const quotite = row.Quotite_Travail || "100 %";
    agentQuotEl.textContent = "Quotité " + quotite;
    agentQuotEl.className = "pill " + quotiteClass(quotite);

    const rActif = row.Rythme_Actif || "5 jours (temps plein classique)";
    actifRythmeEl.textContent = rActif;
    actifDescEl.textContent = CFG.rythmesDesc[rActif] || "";
    actifQuotiteEl.textContent = quotite;

    const showJourActif = rActif !== "5 jours (temps plein classique)" && Boolean(row.Jour_JOP_Actif);
    rowActifJourEl.classList.toggle("hidden", !showJourActif);
    actifJourEl.textContent = row.Jour_JOP_Actif || "-";

    const showCreneauActif = rActif === "4,5 jours (1/2 repos par semaine)" && Boolean(row.Demi_Jour_JOP_Actif);
    rowActifCreneauEl.classList.toggle("hidden", !showCreneauActif);
    actifCreneauEl.textContent = row.Demi_Jour_JOP_Actif || "-";

    const dateActifFr = formatFrDate(row.Date_Premier_JOP_Actif);
    const showDateActif = rActif === "4,5 jours (1 repos toutes les deux semaines)" && Boolean(dateActifFr);
    rowActifDateEl.classList.toggle("hidden", !showDateActif);
    actifDateEl.textContent = dateActifFr || "-";

    const tpActifSlots = quotite !== "100 %" ? parseTpSlots(row.TP_Jours_Actif) : [];
    const tpActifTxt = formatTpSummary(tpActifSlots);
    rowActifTpEl.classList.toggle("hidden", quotite === "100 %");
    actifTpEl.textContent = tpActifTxt || "Aucun créneau défini";

    const statut = row.Statut_Validation_Rythme || "Validé";
    statusBannerEl.className = "status-banner";
    if (statut === "Validé") statusBannerEl.classList.add("status-valide");
    else if (statut === "En attente") statusBannerEl.classList.add("status-attente");
    else if (statut === "Refusé") statusBannerEl.classList.add("status-refuse");
    statusPillEl.textContent = statut;

    const metaParts = [];
    const dDemFr = formatFrDate(row.Date_Demande);
    if (dDemFr) metaParts.push("Demande du " + dDemFr);
    const dDecFr = formatFrDate(row.Date_Decision_Rythme);
    if (row.Decide_Par_Rythme && !Array.isArray(row.Decide_Par_Rythme)) {{
      metaParts.push((statut === "Refusé" ? "Refusé par " : "Validé par ") + row.Decide_Par_Rythme + (dDecFr ? " le " + dDecFr : ""));
    }} else if (dDecFr && statut !== "En attente") {{
      metaParts.push("Décision le " + dDecFr);
    }}
    statusMetaEl.textContent = metaParts.join(" · ");

    fieldQuotiteEl.classList.toggle("hidden", !isManager);
    if (isManager) {{
      if (quotite && !Array.from(demandeQuotiteEl.options).some((o) => o.value === quotite)) {{
        const extraOpt = document.createElement("option");
        extraOpt.value = quotite;
        extraOpt.textContent = quotite;
        demandeQuotiteEl.appendChild(extraOpt);
      }}
      demandeQuotiteEl.value = quotite;
      titreDemandeEl.textContent = "Modification directe (gestionnaire)";
      subDemandeEl.textContent = "Modifiez la quotité de travail et le rythme de travail de l'agent sélectionné. Les changements s'appliquent immédiatement sur le planning.";
      sectionLblRythmeEl.textContent = "Rythme de travail à appliquer";
      btnSubmitEl.classList.add("btn-manager");
      btnSubmitEl.textContent = "Enregistrer et appliquer immédiatement";

      if (statut === "En attente") {{
        pendingInfoBannerEl.textContent =
          "Demande en attente déposée par l'agent" +
          (dDemFr ? " le " + dDemFr : "") +
          " : ses souhaits sont pré-remplis ci-dessous. L'enregistrement validera et appliquera directement votre choix.";
        pendingInfoBannerEl.classList.remove("hidden");
        setSelectedRythme(row.Demande_Rythme || rActif);
        demandeJourEl.value = row.Demande_Jour_JOP || row.Jour_JOP_Actif || "";
        const creneauVal = row.Demande_Demi_Jour_JOP || row.Demi_Jour_JOP_Actif || "";
        demandeCreneauEl.value = (creneauVal === "Matin" || creneauVal === "Après-midi") ? creneauVal : "";
        demandeDateEl.value = gristDateToIso(row.Demande_Date_Premier_JOP) || gristDateToIso(row.Date_Premier_JOP_Actif) || "";
        setSelectedTpSlots(parseTpSlots(row.Demande_TP_Jours || row.TP_Jours_Actif));
      }} else {{
        pendingInfoBannerEl.classList.add("hidden");
        setSelectedRythme(rActif);
        demandeJourEl.value = row.Jour_JOP_Actif || "";
        const creneauVal = row.Demi_Jour_JOP_Actif || "";
        demandeCreneauEl.value = (creneauVal === "Matin" || creneauVal === "Après-midi") ? creneauVal : "";
        demandeDateEl.value = gristDateToIso(row.Date_Premier_JOP_Actif) || "";
        setSelectedTpSlots(parseTpSlots(row.TP_Jours_Actif));
      }}
    }} else {{
      pendingInfoBannerEl.classList.add("hidden");
      sectionLblRythmeEl.textContent = "Rythme souhaité";
      btnSubmitEl.classList.remove("btn-manager");
      if (!validationCongesActive) {{
        titreDemandeEl.textContent = "Choix de mon rythme de travail (saisie prévisionnelle)";
        subDemandeEl.textContent = "Mode prévisionnel actif : votre choix de rythme s'applique directement au planning sans validation préalable.";
        btnSubmitEl.textContent = "Enregistrer et appliquer mon rythme";
      }} else {{
        titreDemandeEl.textContent = "Demande de changement de rythme de travail";
        subDemandeEl.textContent = "Choisissez le rythme souhaité puis envoyez votre demande pour validation hiérarchique.";
        btnSubmitEl.textContent = statut === "En attente"
          ? "Mettre à jour ma demande en attente"
          : "Envoyer ma demande";
      }}

      setSelectedRythme(row.Demande_Rythme || rActif);
      demandeJourEl.value = row.Demande_Jour_JOP || row.Jour_JOP_Actif || "";
      const creneauVal = row.Demande_Demi_Jour_JOP || row.Demi_Jour_JOP_Actif || "";
      demandeCreneauEl.value = (creneauVal === "Matin" || creneauVal === "Après-midi") ? creneauVal : "";
      demandeDateEl.value = gristDateToIso(row.Demande_Date_Premier_JOP) || gristDateToIso(row.Date_Premier_JOP_Actif) || "";
      setSelectedTpSlots(parseTpSlots(row.Demande_TP_Jours || row.TP_Jours_Actif));
    }}
    updateTpVisibility(quotite);
    updateConditionalFields();
  }}

  function populateManagerSelect() {{
    managerPickerEl.classList.toggle("hidden", !isManager || allRows.length <= 1);
    if (!isManager || allRows.length <= 1) return;

    agentSelectEl.innerHTML = "";
    allRows.forEach((r) => {{
      const opt = document.createElement("option");
      opt.value = String(r.id);
      const pendingMark = r.Statut_Validation_Rythme === "En attente" ? " (En attente)" : "";
      opt.textContent = r.Nom + (r.Brigade ? " — " + r.Brigade : "") + pendingMark;
      agentSelectEl.appendChild(opt);
    }});
    if (selectedAgentId !== null) {{
      agentSelectEl.value = String(selectedAgentId);
    }}
  }}

  async function refreshAgents(preserveSelection) {{
    try {{
      const raw = await grist.docApi.fetchTable("Agents");
      const rows = tableToRows(raw).filter((r) => r.Nom && r.Nom !== "Tous les agents" && r.Actif !== false);
      const orderMap = new Map(CFG.fallbackAgents.map((n, idx) => [n, idx]));
      rows.sort((a, b) => {{
        const ia = orderMap.has(a.Nom) ? orderMap.get(a.Nom) : 999;
        const ib = orderMap.has(b.Nom) ? orderMap.get(b.Nom) : 999;
        return ia !== ib ? ia - ib : String(a.Nom).localeCompare(String(b.Nom), "fr");
      }});

      allRows = rows;
      if (rows.length === 0) {{
        agentNomEl.textContent = "Aucun profil agent accessible";
        return;
      }}

      const flagged = rows.filter((r) => r.Est_Connecte === true);
      if (flagged.length === 1) {{
        isManager = flagged[0].Est_Encadrant === true || rows.length > 1;
      }} else if (rows.length === 1) {{
        isManager = rows[0].Est_Encadrant === true;
      }} else {{
        isManager = true;
      }}
      if (!isManager && rows.length === 1) {{
        try {{
          const acc = await grist.docApi.fetchTable("Acces_Gestionnaires");
          if (acc && Array.isArray(acc.id) && acc.id.length > 0) {{
            isManager = true;
          }}
        }} catch (e) {{}}
      }}
      const refRow = flagged.length === 1 ? flagged[0] : rows[0];
      const rawValAct = refRow
        ? (typeof refRow.Validation_Conges_Active === "boolean"
            ? refRow.Validation_Conges_Active
            : refRow.Validation_conges_active)
        : undefined;
      validationCongesActive = (typeof rawValAct === "boolean") ? rawValAct : true;

      if (!preserveSelection || !rows.some((r) => r.id === selectedAgentId)) {{
        selectedAgentId = flagged.length === 1 ? flagged[0].id : rows[0].id;
      }}

      populateManagerSelect();
      const current = rows.find((r) => r.id === selectedAgentId) || rows[0];
      selectedAgentId = current.id;
      renderAgent(current);
    }} catch (err) {{
      showError(formatGristError(err));
    }}
  }}

  agentSelectEl.addEventListener("change", () => {{
    showError("");
    successBannerEl.style.display = "none";
    selectedAgentId = Number(agentSelectEl.value);
    const current = allRows.find((r) => r.id === selectedAgentId);
    if (current) renderAgent(current);
  }});

  optionLabels.forEach((lbl) => {{
    const radio = lbl.querySelector('input[type="radio"]');
    radio.addEventListener("change", () => {{
      showError("");
      successBannerEl.style.display = "none";
      updateConditionalFields();
    }});
  }});

  demandeDateEl.addEventListener("input", () => {{
    showError("");
    updateDateHint();
  }});

  demandeQuotiteEl.addEventListener("change", () => {{
    showError("");
    successBannerEl.style.display = "none";
    const current = allRows.find((r) => r.id === selectedAgentId);
    updateTpVisibility(current ? current.Quotite_Travail : "100 %");
  }});

  tpCheckboxes.forEach((cb) => {{
    cb.addEventListener("change", () => {{
      showError("");
      successBannerEl.style.display = "none";
      updateTpCounter();
    }});
  }});

  formEl.addEventListener("submit", async (e) => {{
    e.preventDefault();
    showError("");
    successBannerEl.style.display = "none";

    const current = allRows.find((r) => r.id === selectedAgentId);
    if (!current) {{
      showError("Profil agent introuvable.");
      return;
    }}

    const rythme = getSelectedRythme();
    let jour = "";
    let creneau = "";
    let dateTs = null;

    if (rythme === "4 jours (1 repos par semaine)") {{
      jour = demandeJourEl.value;
      if (!jour) {{
        showError("Veuillez sélectionner le jour de repos souhaité.");
        return;
      }}
    }} else if (rythme === "4,5 jours (1/2 repos par semaine)") {{
      jour = demandeJourEl.value;
      creneau = demandeCreneauEl.value;
      if (!jour) {{
        showError("Veuillez sélectionner le jour de repos souhaité.");
        return;
      }}
      if (!creneau) {{
        showError("Veuillez sélectionner le créneau (Matin ou Après-midi).");
        return;
      }}
    }} else if (rythme === "4,5 jours (1 repos toutes les deux semaines)") {{
      const iso = demandeDateEl.value;
      if (!iso) {{
        showError("Veuillez sélectionner la date du premier repos souhaité.");
        return;
      }}
      if (!iso.startsWith("2027-")) {{
        showError("Veuillez choisir une date en 2027.");
        return;
      }}
      dateTs = isoToGristTs(iso);
      if (dateTs === null) {{
        showError("La date saisie n'est pas valide.");
        return;
      }}
      const wd = weekdayFrFromIso(iso);
      if (wd === "Samedi" || wd === "Dimanche") {{
        showError("Le premier jour de repos doit être un jour ouvré (du lundi au vendredi).");
        return;
      }}
      jour = wd;
    }}

    const targetQuotite = isManager ? (demandeQuotiteEl.value || current.Quotite_Travail || "100 %") : (current.Quotite_Travail || "100 %");
    const tpJoursVal = (targetQuotite !== "100 %") ? JSON.stringify(getSelectedTpSlots()) : "";

    isSubmitting = true;
    btnSubmitEl.disabled = true;
    btnSubmitEl.textContent = (isManager || !validationCongesActive) ? "Application en cours..." : "Envoi en cours...";

    try {{
      let updateFields;
      if (isManager) {{
        updateFields = {{
          Quotite_Travail: targetQuotite,
          Rythme_Actif: rythme,
          Jour_JOP_Actif: jour,
          Demi_Jour_JOP_Actif: creneau,
          Date_Premier_JOP_Actif: dateTs,
          TP_Jours_Actif: tpJoursVal,
          Demande_Rythme: rythme,
          Demande_Jour_JOP: jour,
          Demande_Demi_Jour_JOP: creneau,
          Demande_Date_Premier_JOP: dateTs,
          Demande_TP_Jours: tpJoursVal,
          Statut_Validation_Rythme: "Validé",
        }};
      }} else {{
        updateFields = validationCongesActive
          ? {{
              Demande_Rythme: rythme,
              Demande_Jour_JOP: jour,
              Demande_Demi_Jour_JOP: creneau,
              Demande_Date_Premier_JOP: dateTs,
              Demande_TP_Jours: tpJoursVal,
              Statut_Validation_Rythme: "En attente",
            }}
          : {{
              Demande_Rythme: rythme,
              Demande_Jour_JOP: jour,
              Demande_Demi_Jour_JOP: creneau,
              Demande_Date_Premier_JOP: dateTs,
              Demande_TP_Jours: tpJoursVal,
              Statut_Validation_Rythme: "Validé",
            }};
      }}

      await grist.docApi.applyUserActions([[
        "UpdateRecord",
        "Agents",
        current.id,
        updateFields,
      ]]);
      await refreshAgents(true);
      if (isManager) {{
        successBannerEl.textContent = "Le rythme de travail et la quotité de " + current.Nom + " ont été enregistrés et appliqués.";
      }} else if (!validationCongesActive) {{
        successBannerEl.textContent = "Votre rythme de travail a été enregistré et appliqué au planning (saisie prévisionnelle).";
      }} else {{
        successBannerEl.textContent = "Votre demande de changement de rythme de travail a été transmise pour validation.";
      }}
      successBannerEl.style.display = "block";
    }} catch (err) {{
      showError(formatGristError(err));
    }} finally {{
      isSubmitting = false;
      btnSubmitEl.disabled = false;
      const updated = allRows.find((r) => r.id === selectedAgentId);
      if (isManager) {{
        btnSubmitEl.textContent = "Enregistrer et appliquer immédiatement";
      }} else if (!validationCongesActive) {{
        btnSubmitEl.textContent = "Enregistrer et appliquer mon rythme";
      }} else {{
        btnSubmitEl.textContent = (updated && updated.Statut_Validation_Rythme === "En attente")
          ? "Mettre à jour ma demande en attente"
          : "Envoyer ma demande";
      }}
    }}
  }});

  if (typeof grist.onRecords === "function") {{
    grist.onRecords(() => {{
      if (!isSubmitting) {{
        refreshAgents(true);
      }}
    }});
  }}

  refreshAgents(false);
}})();
"""

    return {
        "_html": _wrap_rythme_html_doc("Mon rythme de travail", body_html),
        "_js": js_code.strip(),
    }


generer_widget_rythme = generer_widget_rythme_travail

__all__ = [
    "CRENEAUX_DEMI_REPOS",
    "JOURS_SEMAINE",
    "QUOTITES_CHOICES",
    "RYTHMES_INFOS",
    "construire_options_custom_widget",
    "generer_widget_rythme",
    "generer_widget_rythme_travail",
]
