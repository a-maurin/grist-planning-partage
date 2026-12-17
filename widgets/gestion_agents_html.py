# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur du widget HTML gestionnaire '👥 Gestion des agents' branché sur Acces_Gestionnaires."""

import html as _html
import json

from config import EMAIL_PLACEHOLDER, PLANNING_ANNEE, SITES_NOMS
from widgets.formulaire_html import (
    COMMON_JS_HELPERS,
    construire_options_custom_widget,
)
from widgets.rythme_html import (
    CRENEAUX_DEMI_REPOS,
    JOURS_SEMAINE,
    QUOTITES_CHOICES,
    RYTHMES_INFOS,
)

GESTION_AGENTS_CSS = """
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
.ga-wrap {
  max-width: 1280px;
  margin: 0 auto;
  padding: 12px 14px 20px;
}
.ga-header {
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
.ga-title-row { display: flex; flex-wrap: wrap; align-items: center; gap: 9px; }
.ga-title { margin: 0; font-size: 16px; font-weight: 700; color: #0f172a; }
.ga-pill {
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
.ga-actions { display: flex; flex-wrap: wrap; gap: 8px; }
.ga-filters {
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
.ga-pills { display: flex; flex-wrap: wrap; gap: 6px; }
.ga-seg {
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
.ga-seg.active { background: #1d4ed8; border-color: #1d4ed8; color: #ffffff; }
.ga-search {
  flex: 1 1 200px;
  min-width: 180px;
  padding: 6px 9px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
}
.ga-check {
  display: inline-flex;
  align-items: center;
  gap: 6px;
  font-size: 12px;
  font-weight: 600;
  color: #334155;
  cursor: pointer;
}
.ga-check input { width: auto; margin: 0; cursor: pointer; }
.ga-banner {
  display: none;
  border-radius: 8px;
  padding: 9px 12px;
  margin-bottom: 10px;
  font-size: 12.5px;
  font-weight: 600;
}
.ga-banner-ok { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; }
.ga-banner-warn { background: #fffbeb; border: 1px solid #fde68a; color: #92400e; }
.ga-banner-err { background: #fef2f2; border: 1px solid #fecaca; color: #991b1b; }
.ga-table-wrap {
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  overflow-x: auto;
}
.ga-table { width: 100%; border-collapse: collapse; font-size: 12.5px; }
.ga-table th {
  text-align: left;
  padding: 9px 10px;
  background: #f8fafc;
  border-bottom: 1px solid #cbd5e1;
  font-size: 11.5px;
  font-weight: 700;
  color: #334155;
  white-space: nowrap;
}
.ga-table td {
  padding: 8px 10px;
  border-bottom: 1px solid #e2e8f0;
  vertical-align: middle;
}
.ga-row-inactive td { opacity: 0.62; background: #f8fafc; }
.ga-badge {
  display: inline-flex;
  align-items: center;
  padding: 2px 8px;
  border-radius: 999px;
  font-size: 11px;
  font-weight: 700;
  white-space: nowrap;
}
.ga-b-ok { background: #dcfce7; color: #166534; }
.ga-b-off { background: #e2e8f0; color: #475569; }
.ga-b-mgr { background: #fef3c7; color: #92400e; }
.ga-b-enc { background: #ede9fe; color: #5b21b6; }
.ga-b-imp { background: #eff6ff; color: #1d4ed8; }
.ga-btn {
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
.ga-btn:hover:not(:disabled) { background: #f1f5f9; }
.ga-btn:disabled { opacity: 0.55; cursor: not-allowed; }
.ga-btn-primary { background: #1d4ed8; border-color: #1d4ed8; color: #ffffff; }
.ga-btn-primary:hover:not(:disabled) { background: #1e40af; }
.ga-btn-warn { background: #fff7ed; border-color: #fdba74; color: #c2410c; }
.ga-confirm {
  display: inline-flex;
  flex-wrap: wrap;
  align-items: center;
  gap: 5px;
  background: #fff7ed;
  border: 1px solid #fdba74;
  border-radius: 6px;
  padding: 4px 7px;
  font-size: 11.5px;
  color: #9a3412;
  font-weight: 600;
}
.ga-modal-backdrop {
  position: fixed;
  inset: 0;
  background: rgba(15, 23, 42, 0.5);
  display: none;
  align-items: center;
  justify-content: center;
  padding: 12px;
  z-index: 200;
}
.ga-modal-backdrop.open { display: flex; }
.ga-modal {
  background: #ffffff;
  border-radius: 10px;
  max-width: 560px;
  width: 100%;
  max-height: 92vh;
  overflow: auto;
  padding: 16px;
  box-shadow: 0 12px 32px rgba(15, 23, 42, 0.25);
}
.ga-modal h2 { margin: 0 0 10px; font-size: 15px; font-weight: 700; }
.ga-grid-2 { display: grid; grid-template-columns: 1fr 1fr; gap: 8px; }
.ga-field { margin-bottom: 9px; }
.ga-field label { display: block; font-size: 12px; font-weight: 600; color: #334155; margin-bottom: 3px; }
.ga-field input[type="text"],
.ga-field input[type="email"],
.ga-field input[type="number"],
.ga-field input[type="date"],
.ga-field select {
  width: 100%;
  padding: 6px 8px;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  font-family: inherit;
  font-size: 12.5px;
  color: #0f172a;
  background: #ffffff;
}
.ga-tp-box {
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 8px 10px;
  margin-bottom: 9px;
}
.ga-tp-row {
  display: flex;
  align-items: center;
  justify-content: space-between;
  padding: 3px 0;
  border-bottom: 1px dashed #e2e8f0;
  font-size: 12px;
}
.ga-tp-row:last-child { border-bottom: none; }
.ga-tp-slots { display: flex; gap: 10px; }
.ga-modal-err {
  display: none;
  background: #fef2f2;
  border: 1px solid #fecaca;
  color: #991b1b;
  border-radius: 6px;
  padding: 7px 9px;
  font-size: 12px;
  margin-bottom: 9px;
}
.ga-modal-foot { display: flex; justify-content: flex-end; gap: 8px; margin-top: 10px; }
.hidden { display: none !important; }
@media (max-width: 720px) {
  .ga-grid-2 { grid-template-columns: 1fr; }
}
"""


def generer_widget_gestion_agents(sites_noms=None, email_placeholder=None, annee=None):
    """Génère le widget HTML gestionnaire '👥 Gestion des agents' branché sur Acces_Gestionnaires."""
    sites = list(SITES_NOMS if sites_noms is None else sites_noms)
    placeholder_email = _html.escape(str(email_placeholder or EMAIL_PLACEHOLDER), quote=True)
    annee_cible = int(annee or PLANNING_ANNEE)
    default_site = sites[0] if sites else ""
    if len(sites) >= 2:
        site_pills_html = (
            '      <div class="ga-pills" role="group" aria-label="Filtrer par implantation">\n'
            '        <button type="button" class="ga-seg active" data-imp="ALL">Toutes</button>\n'
            + "".join(
                f'        <button type="button" class="ga-seg" data-imp="{_html.escape(s, quote=True)}">{_html.escape(s)}</button>\n'
                for s in sites
            )
            + '      </div>'
        )
    else:
        site_pills_html = '      <div class="ga-pills" role="group" aria-label="Filtrer par implantation" style="display:none;"></div>'

    if sites:
        site_options_html = "\n".join(
            f'              <option value="{_html.escape(s, quote=True)}">{_html.escape(s)}</option>'
            for s in sites
        )
    else:
        site_options_html = '              <option value="">Aucune implantation</option>'

    quotites_opts = "\n".join(f'              <option value="{q}">{q}</option>' for q in QUOTITES_CHOICES)
    rythmes_opts = "\n".join(f'            <option value="{nom}">{nom}</option>' for nom, _ in RYTHMES_INFOS)
    jours_opts = "\n".join(f'              <option value="{j}">{j}</option>' for j in JOURS_SEMAINE)
    creneaux_opts = "\n".join(f'              <option value="{c}">{c}</option>' for c in CRENEAUX_DEMI_REPOS)
    tp_rows_html = "\n".join(
        f"""            <div class="ga-tp-row">
              <strong>{j}</strong>
              <div class="ga-tp-slots">
                <label class="ga-check"><input type="checkbox" class="ga-tp-cb" data-slot="{j}_M">Matin</label>
                <label class="ga-check"><input type="checkbox" class="ga-tp-cb" data-slot="{j}_AM">Après-midi</label>
              </div>
            </div>"""
        for j in JOURS_SEMAINE
    )

    body_html = f"""  <div class="ga-wrap">
    <div class="ga-header">
      <div class="ga-title-row">
        <h1 class="ga-title">👥 Gestion des agents</h1>
        <span class="ga-pill" id="gaActiveBadge">0 agent actif</span>
      </div>
      <div class="ga-actions">
        <button type="button" class="ga-btn ga-btn-primary" id="btnAddAgent">Ajouter un agent</button>
        <button type="button" class="ga-btn" id="btnRefreshAgents">Actualiser</button>
      </div>
    </div>

    <div class="ga-filters">
{site_pills_html}
      <input type="search" class="ga-search" id="gaSearch" placeholder="Rechercher un nom, un code ou un courriel...">
      <label class="ga-check">
        <input type="checkbox" id="gaShowInactive">
        <span>Afficher les agents désactivés</span>
      </label>
    </div>

    <div id="shareReminderBanner" class="ga-banner ga-banner-warn" role="status">
      Agent enregistré dans les tables Agents et Synthese. Pensez également à ajouter son adresse courriel dans le menu Grist « Partager le document » avec le rôle Éditeur pour lui ouvrir l'accès.
    </div>
    <div id="gaBanner" class="ga-banner" role="status"></div>

    <div class="ga-table-wrap">
      <table class="ga-table">
        <thead>
          <tr>
            <th>Ordre</th>
            <th>Agent</th>
            <th>Code</th>
            <th>Courriel</th>
            <th>Implantation</th>
            <th>Quotité</th>
            <th>Rythme et temps partiel</th>
            <th>Statut</th>
            <th>Actions</th>
          </tr>
        </thead>
        <tbody id="gaTbody">
          <tr><td colspan="9" style="text-align:center;color:#64748b;padding:20px;">Chargement des agents...</td></tr>
        </tbody>
      </table>
    </div>
  </div>

  <div id="gaModalBackdrop" class="ga-modal-backdrop" role="dialog" aria-modal="true" aria-labelledby="gaModalTitle">
    <div class="ga-modal">
      <h2 id="gaModalTitle">Ajouter un agent</h2>
      <div id="gaModalErr" class="ga-modal-err" role="alert"></div>
      <form id="gaForm" novalidate>
        <div class="ga-grid-2">
          <div class="ga-field">
            <label for="gaNom">Prénom et nom</label>
            <input type="text" id="gaNom" placeholder="Ex. Marie DUPONT" required>
          </div>
          <div class="ga-field">
            <label for="gaCode">Code agent unique</label>
            <input type="text" id="gaCode" placeholder="Ex. MD" maxlength="10" required>
          </div>
        </div>
        <div class="ga-grid-2">
          <div class="ga-field">
            <label for="gaEmail">Courriel professionnel</label>
            <input type="email" id="gaEmail" placeholder="{placeholder_email}" required>
          </div>
          <div class="ga-field">
            <label for="gaInitiales">Initiales</label>
            <input type="text" id="gaInitiales" placeholder="Ex. M.DU" maxlength="10">
          </div>
        </div>
        <div class="ga-grid-2">
          <div class="ga-field">
            <label for="gaBrigade">Implantation</label>
            <select id="gaBrigade">
{site_options_html}
            </select>
          </div>
          <div class="ga-field">
            <label for="gaOrdre">Ordre d'affichage</label>
            <input type="number" id="gaOrdre" min="1" max="998" value="18">
          </div>
        </div>
        <div class="ga-grid-2">
          <div class="ga-field">
            <label for="gaQuotite">Quotité de travail</label>
            <select id="gaQuotite">
{quotites_opts}
            </select>
          </div>
          <div class="ga-field" style="display:flex;flex-direction:column;justify-content:flex-end;gap:6px;padding-bottom:6px;">
            <label class="ga-check">
              <input type="checkbox" id="gaEstEncadrant">
              <span>Encadrant (droits d'encadrement et seuil d'effectif)</span>
            </label>
          </div>
        </div>
        <div class="ga-field">
          <label for="gaRythme">Rythme de travail</label>
          <select id="gaRythme">
{rythmes_opts}
          </select>
        </div>
        <div class="ga-grid-2 hidden" id="gaJopBox">
          <div class="ga-field" id="gaJourWrap">
            <label for="gaJourJop">Jour JOP actif</label>
            <select id="gaJourJop">
              <option value="">-- Choisir --</option>
{jours_opts}
            </select>
          </div>
          <div class="ga-field hidden" id="gaDemiWrap">
            <label for="gaDemiJop">Créneau JOP</label>
            <select id="gaDemiJop">
              <option value="">-- Choisir --</option>
{creneaux_opts}
            </select>
          </div>
          <div class="ga-field hidden" id="gaDateWrap">
            <label for="gaDateJop">Date premier JOP (2027)</label>
            <input type="date" id="gaDateJop" min="2027-01-01" max="2027-12-31">
          </div>
        </div>
        <div class="ga-tp-box hidden" id="gaTpBox">
          <div style="font-size:12px;font-weight:700;margin-bottom:6px;">Créneaux de temps partiel récurrents</div>
{tp_rows_html}
        </div>
        <div class="ga-modal-foot">
          <button type="button" class="ga-btn" id="gaBtnCancel">Annuler</button>
          <button type="submit" class="ga-btn ga-btn-primary" id="gaBtnSave">Enregistrer</button>
        </div>
      </form>
    </div>
  </div>"""

    html_doc = (
        "<!DOCTYPE html>\n"
        '<html lang="fr">\n'
        "<head>\n"
        '  <meta charset="utf-8">\n'
        '  <meta name="viewport" content="width=device-width, initial-scale=1.0">\n'
        "  <title>Gestion des agents</title>\n"
        '  <script src="https://docs.getgrist.com/grist-plugin-api.js"></script>\n'
        f"  <style>{GESTION_AGENTS_CSS}</style>\n"
        "</head>\n"
        "<body>\n"
        f"{body_html}\n"
        "</body>\n"
        "</html>"
    )

    js_body = r"""
(function() {
  grist.ready({ requiredAccess: "full" });

  let accessDenied = false;
  let allAgents = [];
  let syntheseRows = [];
  let impFilter = "ALL";
  let confirmToggleId = null;
  let editingAgent = null;

  const gaActiveBadgeEl = document.getElementById("gaActiveBadge");
  const btnAddAgentEl = document.getElementById("btnAddAgent");
  const btnRefreshAgentsEl = document.getElementById("btnRefreshAgents");
  const segBtns = Array.from(document.querySelectorAll(".ga-seg"));
  const gaSearchEl = document.getElementById("gaSearch");
  const gaShowInactiveEl = document.getElementById("gaShowInactive");
  const shareReminderEl = document.getElementById("shareReminderBanner");
  const gaBannerEl = document.getElementById("gaBanner");
  const gaTbodyEl = document.getElementById("gaTbody");

  const modalBackdropEl = document.getElementById("gaModalBackdrop");
  const modalTitleEl = document.getElementById("gaModalTitle");
  const modalErrEl = document.getElementById("gaModalErr");
  const gaFormEl = document.getElementById("gaForm");
  const gaNomEl = document.getElementById("gaNom");
  const gaCodeEl = document.getElementById("gaCode");
  const gaEmailEl = document.getElementById("gaEmail");
  const gaInitialesEl = document.getElementById("gaInitiales");
  const gaBrigadeEl = document.getElementById("gaBrigade");
  const gaOrdreEl = document.getElementById("gaOrdre");
  const gaQuotiteEl = document.getElementById("gaQuotite");
  const gaEstEncadrantEl = document.getElementById("gaEstEncadrant");
  const gaRythmeEl = document.getElementById("gaRythme");
  const gaJopBoxEl = document.getElementById("gaJopBox");
  const gaJourWrapEl = document.getElementById("gaJourWrap");
  const gaDemiWrapEl = document.getElementById("gaDemiWrap");
  const gaDateWrapEl = document.getElementById("gaDateWrap");
  const gaJourJopEl = document.getElementById("gaJourJop");
  const gaDemiJopEl = document.getElementById("gaDemiJop");
  const gaDateJopEl = document.getElementById("gaDateJop");
  const gaTpBoxEl = document.getElementById("gaTpBox");
  const tpCbs = Array.from(document.querySelectorAll(".ga-tp-cb"));
  const gaBtnCancelEl = document.getElementById("gaBtnCancel");
  const gaBtnSaveEl = document.getElementById("gaBtnSave");

  function showBanner(msg, isError) {
    if (!msg) {
      gaBannerEl.style.display = "none";
      gaBannerEl.textContent = "";
      return;
    }
    gaBannerEl.textContent = msg;
    gaBannerEl.className = "ga-banner " + (isError ? "ga-banner-err" : "ga-banner-ok");
    gaBannerEl.style.display = "block";
  }

  function showModalErr(msg) {
    if (!msg) {
      modalErrEl.style.display = "none";
      modalErrEl.textContent = "";
      return;
    }
    modalErrEl.textContent = msg;
    modalErrEl.style.display = "block";
  }

  function formatTpList(raw) {
    let arr = [];
    try {
      if (Array.isArray(raw)) arr = raw;
      else if (typeof raw === "string" && raw.trim().startsWith("[")) arr = JSON.parse(raw);
    } catch (e) { arr = []; }
    if (!arr || arr.length === 0) return "";
    return "TP : " + arr.join(", ").replace(/_M/g, " (M)").replace(/_AM/g, " (AM)");
  }

  function updateModalConditionalFields() {
    const r = gaRythmeEl.value;
    const needJour = r === "4 jours (1 repos par semaine)" || r === "4,5 jours (1/2 repos par semaine)";
    const needDemi = r === "4,5 jours (1/2 repos par semaine)";
    const needDate = r === "4,5 jours (1 repos toutes les deux semaines)";
    gaJopBoxEl.classList.toggle("hidden", !needJour && !needDemi && !needDate);
    gaJourWrapEl.classList.toggle("hidden", !needJour);
    gaDemiWrapEl.classList.toggle("hidden", !needDemi);
    gaDateWrapEl.classList.toggle("hidden", !needDate);
    gaTpBoxEl.classList.toggle("hidden", !gaQuotiteEl.value || gaQuotiteEl.value === "100 %");
  }

  function openModal(agent) {
    editingAgent = agent || null;
    showModalErr(null);
    if (agent) {
      modalTitleEl.textContent = "Modifier l'agent : " + agent.Nom;
      gaNomEl.value = agent.Nom || "";
      gaCodeEl.value = agent.Code || "";
      gaEmailEl.value = agent.Email || "";
      gaInitialesEl.value = agent.Initiales || "";
      gaBrigadeEl.value = agent.Brigade || __DEFAULT_SITE__;
      gaOrdreEl.value = String(agent.Ordre_Affichage || 99);
      gaQuotiteEl.value = agent.Quotite_Travail || "100 %";
      gaEstEncadrantEl.checked = Boolean(agent.Est_Encadrant);
      gaRythmeEl.value = agent.Rythme_Actif || "5 jours (temps plein classique)";
      gaJourJopEl.value = agent.Jour_JOP_Actif || "";
      gaDemiJopEl.value = agent.Demi_Jour_JOP_Actif || "";
      const dNum = toDayNum(agent.Date_Premier_JOP_Actif);
      gaDateJopEl.value = dNum !== null ? dayNumToIso(dNum) : "";
      let tpSlots = [];
      try {
        if (typeof agent.TP_Jours_Actif === "string" && agent.TP_Jours_Actif.trim().startsWith("[")) {
          tpSlots = JSON.parse(agent.TP_Jours_Actif);
        }
      } catch (e) { tpSlots = []; }
      const tpSet = new Set(tpSlots);
      tpCbs.forEach((cb) => { cb.checked = tpSet.has(cb.getAttribute("data-slot")); });
    } else {
      modalTitleEl.textContent = "Ajouter un nouvel agent";
      gaFormEl.reset();
      gaBrigadeEl.value = __DEFAULT_SITE__;
      const maxOrd = allAgents.reduce((m, a) => Math.max(m, Number(a.Ordre_Affichage || 0) || 0), 0);
      gaOrdreEl.value = String(maxOrd + 1);
      gaQuotiteEl.value = "100 %";
      gaEstEncadrantEl.checked = false;
      gaRythmeEl.value = "5 jours (temps plein classique)";
      tpCbs.forEach((cb) => { cb.checked = false; });
    }
    updateModalConditionalFields();
    modalBackdropEl.classList.add("open");
  }

  function closeModal() {
    editingAgent = null;
    modalBackdropEl.classList.remove("open");
    showModalErr(null);
  }

  function renderTable() {
    if (accessDenied) {
      gaActiveBadgeEl.textContent = "Accès restreint";
      gaTbodyEl.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#991b1b;padding:24px;font-weight:700;">Accès réservé aux encadrants.</td></tr>';
      return;
    }

    const activeCount = allAgents.filter(a => a.Actif !== false).length;
    gaActiveBadgeEl.textContent = activeCount + " agent" + (activeCount > 1 ? "s" : "") + " actif" + (activeCount > 1 ? "s" : "");

    const q = (gaSearchEl.value || "").trim().toLowerCase();
    const showOff = Boolean(gaShowInactiveEl.checked);
    const rows = allAgents
      .filter((a) => {
        if (!showOff && a.Actif === false) return false;
        if (impFilter !== "ALL" && a.Brigade !== impFilter) return false;
        if (q) {
          const hay = [a.Nom, a.Code, a.Email, a.Brigade].join(" ").toLowerCase();
          if (!hay.includes(q)) return false;
        }
        return true;
      })
      .slice()
      .sort((a, b) => ((Number(a.Ordre_Affichage || 999) - Number(b.Ordre_Affichage || 999)) || String(a.Nom).localeCompare(String(b.Nom), "fr")));

    if (rows.length === 0) {
      gaTbodyEl.innerHTML = '<tr><td colspan="9" style="text-align:center;color:#64748b;padding:20px;">Aucun agent à afficher.</td></tr>';
      return;
    }

    gaTbodyEl.innerHTML = rows.map((a) => {
      const isActif = a.Actif !== false;
      const rythmeTxt = a.Rythme_Actif || "5 jours (temps plein classique)";
      const jopTxt = (rythmeTxt !== "5 jours (temps plein classique)" && a.Jour_JOP_Actif)
        ? (" · " + a.Jour_JOP_Actif + (a.Demi_Jour_JOP_Actif ? " (" + a.Demi_Jour_JOP_Actif + ")" : ""))
        : "";
      const tpTxt = a.Quotite_Travail !== "100 %" ? formatTpList(a.TP_Jours_Actif) : "";
      const statutBadges = [
        '<span class="ga-badge ' + (isActif ? "ga-b-ok" : "ga-b-off") + '">' + (isActif ? "Actif" : "Désactivé") + "</span>",
        a.Est_Encadrant ? '<span class="ga-badge ga-b-enc">Encadrant</span>' : "",
      ].filter(Boolean).join(" ");

      const toggleLabel = isActif ? "Désactiver" : "Réactiver";
      const actCell = confirmToggleId === a.id
        ? '<div class="ga-confirm"><span>' + (isActif ? "Désactiver (l'historique annuel est conservé) ?" : "Réactiver cet agent ?") + "</span>" +
          '<button type="button" class="ga-btn ga-btn-warn" data-act="confirm-toggle" data-id="' + a.id + '">Confirmer</button>' +
          '<button type="button" class="ga-btn" data-act="cancel-toggle" data-id="' + a.id + '">Annuler</button></div>'
        : '<div style="display:flex;gap:5px;flex-wrap:wrap;">' +
          '<button type="button" class="ga-btn" data-act="edit" data-id="' + a.id + '">Modifier</button>' +
          '<button type="button" class="ga-btn ga-btn-warn" data-act="ask-toggle" data-id="' + a.id + '">' + toggleLabel + "</button>" +
          "</div>";

      return (
        '<tr class="' + (isActif ? "" : "ga-row-inactive") + '">' +
          "<td>" + escapeHtml(String(a.Ordre_Affichage || "-")) + "</td>" +
          "<td><strong>" + escapeHtml(a.Nom) + "</strong></td>" +
          "<td><code>" + escapeHtml(a.Code || "") + "</code></td>" +
          "<td>" + escapeHtml(a.Email || "") + "</td>" +
          '<td><span class="ga-badge ga-b-imp">' + escapeHtml(a.Brigade || "-") + "</span></td>" +
          "<td>" + escapeHtml(a.Quotite_Travail || "100 %") + "</td>" +
          "<td>" + escapeHtml(rythmeTxt + jopTxt) + (tpTxt ? "<br><small style=\"color:#475569;\">" + escapeHtml(tpTxt) + "</small>" : "") + "</td>" +
          "<td>" + statutBadges + "</td>" +
          "<td>" + actCell + "</td>" +
        "</tr>"
      );
    }).join("");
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
      const [rawAg, rawSyn] = await Promise.all([
        grist.docApi.fetchTable("Agents"),
        grist.docApi.fetchTable("Synthese"),
      ]);
      allAgents = tableToRows(rawAg).filter((r) => r.Nom && r.Nom !== "Tous les agents" && r.Code !== "TOUS");
      syntheseRows = tableToRows(rawSyn);
      renderTable();
    } catch (err) {
      showBanner(formatGristError(err), true);
    }
  }

  segBtns.forEach((btn) => {
    btn.addEventListener("click", () => {
      segBtns.forEach((b) => b.classList.remove("active"));
      btn.classList.add("active");
      impFilter = btn.getAttribute("data-imp") || "ALL";
      renderTable();
    });
  });

  gaSearchEl.addEventListener("input", renderTable);
  gaShowInactiveEl.addEventListener("change", renderTable);
  btnAddAgentEl.addEventListener("click", () => openModal(null));
  btnRefreshAgentsEl.addEventListener("click", loadData);
  gaBtnCancelEl.addEventListener("click", closeModal);
  gaRythmeEl.addEventListener("change", updateModalConditionalFields);
  gaQuotiteEl.addEventListener("change", updateModalConditionalFields);

  gaTbodyEl.addEventListener("click", async (ev) => {
    const btn = ev.target.closest("button[data-act]");
    if (!btn) return;
    const act = btn.getAttribute("data-act");
    const rid = Number(btn.getAttribute("data-id"));
    const ag = allAgents.find((r) => r.id === rid);
    if (!ag) return;

    showBanner(null, false);
    if (act === "edit") { openModal(ag); return; }
    if (act === "ask-toggle") { confirmToggleId = rid; renderTable(); return; }
    if (act === "cancel-toggle") { confirmToggleId = null; renderTable(); return; }
    if (act === "confirm-toggle") {
      const nextActif = ag.Actif === false;
      if (!nextActif && Boolean(ag.Est_Encadrant)) {
        const autresEncadrants = allAgents.filter((a) => a.id !== rid && a.Actif !== false && Boolean(a.Est_Encadrant));
        if (autresEncadrants.length === 0) {
          confirmToggleId = null;
          renderTable();
          showBanner("Impossible de désactiver le dernier encadrant actif.", true);
          return;
        }
      }
      btn.disabled = true;
      try {
        await grist.docApi.applyUserActions([["UpdateRecord", "Agents", rid, { Actif: nextActif }]]);
        confirmToggleId = null;
        await loadData();
        showBanner(
          nextActif
            ? (ag.Nom + " a été réactivé(e).")
            : (ag.Nom + " a été désactivé(e). Son historique 2027 est conservé."),
          false
        );
      } catch (err) {
        showBanner(formatGristError(err), true);
      }
    }
  });

  gaFormEl.addEventListener("submit", async (ev) => {
    ev.preventDefault();
    showModalErr(null);

    const nom = gaNomEl.value.trim();
    const code = gaCodeEl.value.trim().toUpperCase();
    const email = gaEmailEl.value.trim().toLowerCase();
    const brigade = gaBrigadeEl.value;
    const ordre = Math.max(1, Number(gaOrdreEl.value) || 99);
    const quotite = gaQuotiteEl.value || "100 %";
    const estEnc = Boolean(gaEstEncadrantEl.checked);
    const rythme = gaRythmeEl.value || "5 jours (temps plein classique)";
    const parts = nom.split(/\s+/).filter(Boolean);
    const initiales = gaInitialesEl.value.trim() || (parts.length >= 2 ? (parts[0][0] + "." + parts[1].slice(0, 2)).toUpperCase() : code);

    if (!nom || !code || !email) {
      showModalErr("Veuillez renseigner le nom, le code et le courriel.");
      return;
    }
    if (!email.includes("@")) {
      showModalErr("Veuillez saisir une adresse courriel valide.");
      return;
    }
    if (editingAgent && editingAgent.Actif !== false && Boolean(editingAgent.Est_Encadrant) && !estEnc) {
      const autresEncadrants = allAgents.filter((a) => a.id !== editingAgent.id && a.Actif !== false && Boolean(a.Est_Encadrant));
      if (autresEncadrants.length === 0) {
        showModalErr("Impossible de retirer le statut Encadrant au dernier encadrant actif.");
        return;
      }
    }
    const dupCode = allAgents.find((a) => (!editingAgent || a.id !== editingAgent.id) && String(a.Code || "").toUpperCase() === code);
    if (dupCode) {
      showModalErr("Ce code agent (" + code + ") est déjà utilisé par " + dupCode.Nom + ".");
      return;
    }

    let jourJop = "";
    let demiJop = "";
    let dateJopTs = null;
    if (rythme === "4 jours (1 repos par semaine)") {
      jourJop = gaJourJopEl.value;
      if (!jourJop) { showModalErr("Choisissez le jour JOP actif."); return; }
    } else if (rythme === "4,5 jours (1/2 repos par semaine)") {
      jourJop = gaJourJopEl.value;
      demiJop = gaDemiJopEl.value;
      if (!jourJop || !demiJop) { showModalErr("Choisissez le jour et le créneau JOP actif."); return; }
    } else if (rythme === "4,5 jours (1 repos toutes les deux semaines)") {
      const p = parseDate2027(gaDateJopEl.value);
      if (!p || p.error) { showModalErr((p && p.error) || "Choisissez une date de premier JOP en 2027."); return; }
      dateJopTs = p.ts;
    }

    const tpSlots = quotite !== "100 %"
      ? tpCbs.filter((cb) => cb.checked).map((cb) => cb.getAttribute("data-slot"))
      : [];
    const tpStr = quotite !== "100 %" ? JSON.stringify(tpSlots) : "";

    const agentFields = {
      Nom: nom,
      Code: code,
      Initiales: initiales,
      Email: email,
      Brigade: brigade,
      Ordre_Affichage: ordre,
      Quotite_Travail: quotite,
      Est_Encadrant: estEnc,
      Rythme_Actif: rythme,
      Jour_JOP_Actif: jourJop,
      Demi_Jour_JOP_Actif: demiJop,
      Date_Premier_JOP_Actif: dateJopTs,
      TP_Jours_Actif: tpStr,
      Demande_Rythme: rythme,
      Demande_Jour_JOP: jourJop,
      Demande_Demi_Jour_JOP: demiJop,
      Demande_Date_Premier_JOP: dateJopTs,
      Demande_TP_Jours: tpStr,
      Statut_Validation_Rythme: "Validé",
    };

    gaBtnSaveEl.disabled = true;
    try {
      const actions = [];
      let isNew = false;
      const synFields = { Agent: nom, Initiales: initiales, Code_Agent: code };
      if (!editingAgent) {
        isNew = true;
        agentFields.Actif = true;
        actions.push(["AddRecord", "Agents", null, agentFields]);
        actions.push(["AddRecord", "Synthese", null, synFields]);
      } else {
        actions.push(["UpdateRecord", "Agents", editingAgent.id, agentFields]);
        const synRow = syntheseRows.find((s) => s.Agent === editingAgent.Nom || s.Code_Agent === editingAgent.Code);
        if (synRow) {
          actions.push(["UpdateRecord", "Synthese", synRow.id, synFields]);
        } else {
          actions.push(["AddRecord", "Synthese", null, synFields]);
        }
      }
      await grist.docApi.applyUserActions(actions);
      closeModal();
      await loadData();
      if (isNew) {
        shareReminderEl.style.display = "block";
        showBanner("Nouvel agent ajouté : " + nom + ".", false);
      } else {
        showBanner("Fiche agent mise à jour pour " + nom + ".", false);
      }
    } catch (err) {
      showModalErr(formatGristError(err));
    } finally {
      gaBtnSaveEl.disabled = false;
    }
  });

  if (typeof grist.onRecords === "function") {
    grist.onRecords(() => { loadData(); });
  }

  loadData();
})();
"""

    js_code = f"{COMMON_JS_HELPERS}\n{js_body}".replace("__DEFAULT_SITE__", json.dumps(default_site)).strip()
    return {
        "_html": html_doc,
        "_js": js_code,
    }


__all__ = [
    "construire_options_custom_widget",
    "generer_widget_gestion_agents",
]
