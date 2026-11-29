# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Script d'application des infobulles sur les commentaires pour les 3 vues HTML de Grist :
1. Planning_HTML.Html (Planning partagé annuel)
2. Agents.Semainier_HTML (Semainier individuel)
3. Planning.Situation_du_jour_HTML_ (Situation du jour)
"""

import os
import sys
import requests
sys.path.insert(0, os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from config import DOC_ID, get_grist_credentials

# 1. Formule Planning partagé HTML
FORMULE_OPERATIONS = """jour = $Date
if not jour:
    return ""

res = []
for ev in Evenements_Collectifs.lookupRecords(sort_by="id"):
    d_deb = ev.Date_Debut
    if d_deb and d_deb <= jour and jour <= (ev.Date_Fin or d_deb):
        nom_type = str(getattr(ev.Type_Evenement, "Nom", ev.Type_Evenement) or "").strip()
        intitule = str(ev.Intitule or "").strip()
        if intitule and nom_type and intitule.upper() != nom_type.upper():
            base_label = f"{nom_type} : {intitule}"
        else:
            base_label = nom_type or intitule
        
        creneau = str(getattr(ev, "Creneau", "") or "Journée entière").strip()
        suffix = ""
        if creneau == "Matin uniquement":
            suffix = " [M]"
        elif creneau == "Après-midi uniquement":
            suffix = " [AM]"
        
        label = (base_label + suffix).strip()
        if label and label not in res:
            res.append(label)

return " / ".join(res)
"""


FORMULE_PLANNING_COLLECTIF = """import json
import datetime

def escape_text(s):
    if not s:
        return ""
    return str(s).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")

agents = [(a.Code, a.Nom, str(getattr(a, "Brigade", "") or "").strip(), int(getattr(a, "Ordre_Affichage", 0) or 0)) for a in Agents.lookupRecords(Actif=True) if getattr(a, "Code", "") != "TOUS" and a.Nom != "Tous les agents"]
ORDER_MAP = {}
agents.sort(key=lambda x: (x[3] if x[3] > 0 else 100, x[2], x[1].split()[-1]))
agents = [(c, n, b) for c, n, b, _ in agents]

sites_uniques = sorted({b for _, _, b in agents if b})
if len(sites_uniques) >= 2:
    sites_nav_html = (
        '<div class="btn-group">'
        '<button class="btn-filter active" id="filter-all" data-filter="all">👥 Tout le service</button>'
        + "".join(
            f'<button class="btn-filter" data-filter="{escape_text(s)}">{escape_text(s)}</button>'
            for s in sites_uniques
        )
        + '</div>'
    )
else:
    sites_nav_html = ""

rows = Planning.lookupRecords(sort_by="Date")
annee_plan = rows[0].Date.year if (rows and rows[0].Date) else datetime.date.today().year
mois_noms = ("Janvier", "Février", "Mars", "Avril", "Mai", "Juin", "Juillet", "Août", "Septembre", "Octobre", "Novembre", "Décembre")
month_opts_html = "".join(f'<option value="month-{annee_plan}-{i:02d}">{m}</option>' for i, m in enumerate(mois_noms, 1))
all_events = Evenements_Collectifs.lookupRecords(sort_by="id")
all_demandes = Demandes_Periodes.lookupRecords(Est_Valide=True, sort_by="id")
all_vacances = Vacances_Scolaires.lookupRecords(sort_by="Date_Debut")

# Indexation des commentaires des demandes validées par (code_agent, date) -> {"Matin": (motif, comm), "Après-midi": (motif, comm)}
comments_map = {}
for d in all_demandes:
    comm = str(d.Commentaire or "").strip()
    if not comm:
        continue
    c_agent = getattr(d, "Code_Agent", "") or ""
    d_deb = d.Date_Debut
    d_fin = d.Date_Fin or d_deb
    if not (c_agent and d_deb):
        continue
    cr = getattr(d, "Creneau", "") or "Journée entière"
    m_motif = str(getattr(d, "Motif", "") or "").strip()
    cur_dt = d_deb
    one_day = datetime.timedelta(days=1)
    while cur_dt <= d_fin:
        key = (c_agent, cur_dt)
        if key not in comments_map:
            comments_map[key] = {}
        if cr == "Matin uniquement":
            comments_map[key]["Matin"] = (m_motif, comm)
        elif cr == "Après-midi uniquement":
            comments_map[key]["Après-midi"] = (m_motif, comm)
        else:
            comments_map[key]["Matin"] = (m_motif, comm)
            comments_map[key]["Après-midi"] = (m_motif, comm)
        cur_dt += one_day

COLOR_MAP = {
    "JF": "bc-jf",
    "RH": "bc-rh",
    "1/2 RH": "bc-rh",
    "JOP": "bc-rh",
    "1/2 JOP": "bc-rh",
    "RC": "bc-rh",
    "1/2 RC": "bc-rh",
    "JTEL": "bc-jt",
    "1/2 JTEL": "bc-jt",
    "RS": "bc-rs",
    "RCM": "bc-rs",
    "ST": "bc-st",
    "DT": "bc-st",
    "JFT": "bc-st",
    "ASIE": "bc-as",
    "ASEN": "bc-as",
    "CA": "bc-ca",
    "1/2 CA": "bc-ca",
    "CA N-1": "bc-ca",
    "1/2 CA N-1": "bc-ca",
    "RT": "bc-ca",
    "1/2 RT": "bc-ca",
    "FRAC": "bc-ca",
    "1/2 FRAC": "bc-ca",
    "BTSA": "bc-bt",
    "FORM": "bc-fo",
    "FORMATION": "bc-fo",
    "ASA": "bc-aa",
    "1/2 ASA": "bc-aa",
    "AM": "bc-am",
    "1/2 AM": "bc-am",
    "TP": "bc-tp",
    "1/2 TP": "bc-tp",
}

EVENT_COLORS_VIVID = {
    "Vert": "background-color: #43A047; color: #FFFFFF; border: 1px solid #388E3C;",
    "Bleu": "background-color: #1E88E5; color: #FFFFFF; border: 1px solid #1976D2;",
    "Orange": "background-color: #FB8C00; color: #FFFFFF; border: 1px solid #F57C00;",
    "Violet": "background-color: #8E24AA; color: #FFFFFF; border: 1px solid #7B1FA2;",
    "Ardoise": "background-color: #546E7A; color: #FFFFFF; border: 1px solid #455A64;",
    "Gris": "background-color: #78909C; color: #FFFFFF; border: 1px solid #607D8B;",
    "Cyan": "background-color: #00ACC1; color: #FFFFFF; border: 1px solid #0097A7;",
    "Rouge": "background-color: #E53935; color: #FFFFFF; border: 1px solid #D32F2F;",
    "Jaune": "background-color: #FDD835; color: #000000; border: 1px solid #FBC02D;",
}

EVENT_COLOR_CLASSES = {
    "Vert": "ev-vert",
    "Bleu": "ev-bleu",
    "Orange": "ev-orange",
    "Violet": "ev-violet",
    "Ardoise": "ev-ardoise",
    "Gris": "ev-gris",
    "Cyan": "ev-cyan",
    "Rouge": "ev-rouge",
    "Jaune": "ev-jaune",
}

DEFAULT_VIVID = "background-color: #78909C; color: #FFFFFF; border: 1px solid #607D8B;"
DEFAULT_PASTEL_CLS = "ev-def"

events_info_map = {}
for ev in all_events:
    nom_type = str(getattr(ev.Type_Evenement, "Nom", ev.Type_Evenement) or "").strip()
    c_nom = getattr(ev.Type_Evenement, "Couleur", "") or ""
    pastel_cls = EVENT_COLOR_CLASSES.get(c_nom, DEFAULT_PASTEL_CLS)
    intitule = str(ev.Intitule or "").strip()
    creneau = str(ev.Creneau or "Journée entière").strip()
    if intitule and nom_type and intitule.upper() != nom_type.upper():
        full_title = f"{nom_type} : {intitule}"
    else:
        full_title = nom_type or intitule or "Événement collectif"
    tooltip = f"{full_title}\\nCréneau : {creneau}"
    d_deb = ev.Date_Debut
    d_fin = ev.Date_Fin or d_deb
    for k in (intitule, nom_type):
        if k:
            events_info_map[k] = (pastel_cls, tooltip)
            events_info_map[k.upper()] = (pastel_cls, tooltip)
            if d_deb:
                cur_d = d_deb
                one_d = datetime.timedelta(days=1)
                while cur_d <= d_fin:
                    events_info_map[(cur_d, k)] = (pastel_cls, tooltip)
                    events_info_map[(cur_d, k.upper())] = (pastel_cls, tooltip)
                    cur_d += one_d

try:
    for te in Types_Evenements.lookupRecords():
        t_nom = str(te.Nom or "").strip()
        c_nom = getattr(te, "Couleur", "") or ""
        pastel_cls = EVENT_COLOR_CLASSES.get(c_nom, DEFAULT_PASTEL_CLS)
        if t_nom and t_nom not in events_info_map:
            events_info_map[t_nom] = (pastel_cls, t_nom)
            events_info_map[t_nom.upper()] = (pastel_cls, t_nom)
except Exception:
    pass

badge_cache = {}
def badge(c, is_full=False, title="", dt_ctx=None):
    if not c:
        return ""
    key = (c, is_full, title, dt_ctx)
    res = badge_cache.get(key)
    if res is None:
        u = str(c).strip().upper()
        ev_info = None
        if dt_ctx:
            ev_info = events_info_map.get((dt_ctx, str(c).strip())) or events_info_map.get((dt_ctx, u))
        if not ev_info:
            ev_info = events_info_map.get(str(c).strip()) or events_info_map.get(u)
        
        if ev_info:
            cls_color = ev_info[0]
            resolved_title = title or ev_info[1]
        else:
            cls_color = COLOR_MAP.get(u, "bc-df")
            resolved_title = title

        title_text = resolved_title or (c if len(str(c)) > 6 else "")
        t_attr = f' title="{escape_text(title_text)}"' if title_text else ""
        classes = ["b", "bf" if is_full else "bh", "bw" if len(str(c)) > 6 else "bi", cls_color]
        if title_text:
            classes.append("ch")
        res = f'<span class="{" ".join(classes)}"{t_attr}>{escape_text(c)}</span>'
        badge_cache[key] = res
    return res

def badge_op(ev):
    nom_type = str(getattr(ev.Type_Evenement, "Nom", ev.Type_Evenement) or "").strip()
    c_nom = getattr(ev.Type_Evenement, "Couleur", "") or ""
    style = EVENT_COLORS_VIVID.get(c_nom, DEFAULT_VIVID)
    intitule = str(ev.Intitule or "").strip()
    if intitule and nom_type and intitule.upper() != nom_type.upper():
        base_label = f"{nom_type} : {intitule}"
    else:
        base_label = nom_type or intitule or "Autre"
    creneau = str(ev.Creneau or "Journée entière").strip()
    suffix = ""
    if creneau == "Matin uniquement":
        suffix = " [M]"
    elif creneau == "Après-midi uniquement":
        suffix = " [AM]"

    cibles = "Tout le service" if (ev.Tout_Le_Service or (ev.Agents_Concernes and "Tout le service" in ev.Agents_Concernes)) else (", ".join(ev.Agents_Concernes or []) if ev.Agents_Concernes else "À préciser")
    details = f"{base_label}\\nCréneau : {creneau}\\nAgents mobilisés : {cibles}"
    label = base_label + suffix
    return f'<span class="badge-op" style="{style}" title="{escape_text(details)}">{escape_text(label)}</span>'

ev_spans = [(ev.Date_Debut, ev.Date_Fin or ev.Date_Debut, badge_op(ev)) for ev in all_events if ev.Date_Debut]
vac_spans = [(v.Date_Debut, v.Date_Fin or v.Date_Debut, str(v.Libelle or "Vacances scolaires").strip(), str(getattr(v, "Zone", "") or "Vacances").strip()) for v in all_vacances if v.Date_Debut]

today = TODAY()
start_date = datetime.date(2027, 1, 1)
ref_date = start_date if (today is None or today <= start_date) else today

html = []
html.append(\"\"\"<style>
* { box-sizing: border-box; }
body { margin: 0; padding: 0; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 11px; background: #fafbfc; color: #212529; }
.planning-wrap { height: 100vh; display: flex; flex-direction: column; }
.planning-nav { padding: 8px 12px; background: #ffffff; border-bottom: 1px solid #dee2e6; display: flex; align-items: center; justify-content: space-between; position: sticky; top: 0; z-index: 100; flex-wrap: wrap; gap: 8px; }
.planning-title { font-size: 13px; font-weight: 700; color: #1c7ed6; }
.planning-controls { display: flex; align-items: center; gap: 10px; flex-wrap: wrap; }
.btn-group { display: inline-flex; border-radius: 4px; overflow: hidden; border: 1px solid #ced4da; }
.btn-filter { background: #ffffff; color: #495057; border: none; padding: 5px 11px; font-size: 11px; font-weight: 600; cursor: pointer; transition: all 0.15s ease; border-right: 1px solid #ced4da; }
.btn-filter:last-child { border-right: none; }
.btn-filter:hover { background: #f8f9fa; }
.btn-filter.active { background: #1971c2; color: #ffffff; }
.select-month { background: #ffffff; border: 1px solid #ced4da; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: 600; color: #495057; cursor: pointer; }
.btn-today { background: #1971c2; color: #ffffff; border: none; border-radius: 4px; padding: 6px 14px; font-size: 11px; font-weight: 600; cursor: pointer; display: flex; align-items: center; gap: 4px; box-shadow: 0 1px 3px rgba(0,0,0,0.15); transition: background 0.15s ease; }
.btn-today:hover { background: #1864ab; }
.planning-scroll { flex: 1; overflow: auto; position: relative; }
.planning-table { border-collapse: separate; border-spacing: 0; width: max-content; background: #ffffff; }
.planning-table th, .planning-table td { border-right: 1px solid #e9ecef; border-bottom: 1px solid #e9ecef; padding: 4px 6px; text-align: center; height: 78px; vertical-align: middle; }
.planning-table thead tr th { position: sticky; top: 0; background: #212529; color: #ffffff; z-index: 20; font-weight: 600; font-size: 11px; white-space: nowrap; height: 32px; }
.col-date { position: sticky; left: 0; background: #f8f9fa; z-index: 10; text-align: left !important; padding-left: 10px !important; white-space: nowrap; font-weight: 600; width: 130px; min-width: 130px; }
.col-eff { position: sticky; left: 130px; background: #f8f9fa; z-index: 10; text-align: center; width: 75px; min-width: 75px; }
.col-ops { position: sticky; left: 205px; background: #f8f9fa; z-index: 10; text-align: center; width: 140px; min-width: 140px; max-width: 150px; padding: 2px 4px !important; }
.planning-table thead tr th.col-date { z-index: 30; left: 0; background: #000000; }
.planning-table thead tr th.col-eff { z-index: 30; left: 130px; background: #000000; }
.planning-table thead tr th.col-ops { z-index: 30; left: 205px; background: #000000; }
.col-agent { width: 102px; min-width: 102px; max-width: 102px; box-sizing: border-box; }
.planning-table thead tr th.col-agent { white-space: normal; line-height: 1.2; padding: 2px 4px; vertical-align: middle; }
.row-we { background-color: #f8f9fa; color: #868e96; }
.row-we .col-date, .row-we .col-eff, .row-we .col-ops { background-color: #f1f3f5; color: #495057; }
.col-date-vacances { background-color: #f3f0ff !important; color: #5f3dc4 !important; }
.row-work:hover .col-date-vacances { background-color: #ede7f6 !important; }
.row-work:hover td { background-color: #f1f8ff; }
.row-today { background-color: #e7f5ff !important; border-top: 3px solid #1971c2; border-bottom: 3px solid #1971c2; }
.row-today td { border-bottom: 3px solid #1971c2 !important; font-weight: 600; }
.row-today .col-date { background-color: #d0ebff !important; color: #1864ab; }
.row-today .col-eff, .row-today .col-ops { background-color: #d0ebff !important; }
.badge-today-pill { background: #1971c2; color: #ffffff; font-size: 9px; padding: 2px 6px; border-radius: 10px; margin-left: 6px; font-weight: 700; display: inline-block; vertical-align: middle; }
.split-cell { display: flex; flex-direction: column; gap: 4px; justify-content: center; align-items: center; height: 100%; }
.badge-alert { background: #ffe3e3; color: #c92a2a; border-radius: 4px; padding: 2px 5px; font-weight: 700; font-size: 11px; }
.badge-ok { font-weight: 600; color: #2b8a3e; font-size: 12px; }
.ops-stack { display: flex; flex-direction: column; gap: 3px; align-items: center; justify-content: center; width: 100%; }
.badge-op { display: -webkit-inline-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; padding: 2px 6px; border-radius: 4px; font-weight: 600; font-size: 10px; line-height: 1.15; max-width: 135px; white-space: normal; word-break: break-word; overflow: hidden; text-overflow: ellipsis; cursor: default; box-shadow: 0 1px 2px rgba(0,0,0,0.05); }
.col-hidden { display: none !important; }
.b { border-radius: 3px; font-weight: 600; vertical-align: middle; }
.bf { padding: 3px 6px; font-size: 12px; }
.bh { padding: 2px 5px; font-size: 11px; }
.bi { display: inline-block; }
.bw { display: -webkit-inline-box; -webkit-line-clamp: 2; -webkit-box-orient: vertical; overflow: hidden; text-overflow: ellipsis; white-space: normal; word-break: break-word; line-height: 1.15; max-width: 90px; }
.ch { cursor: help; }
.sm { color: #adb5bd; }
.smo { color: #adb5bd; font-size: 10px; }
.bc-jf { background-color: #d0ebff; color: #1864ab; }
.bc-rh { background-color: #ffe8cc; color: #d9480f; }
.bc-jt { background-color: #c5f6fa; color: #0c8599; }
.bc-rs { background-color: #e9ecef; color: #495057; }
.bc-st { background-color: #d3f9d8; color: #2b8a3e; }
.bc-as { background-color: #fff3bf; color: #f08c00; }
.bc-ca { background-color: #f3d9fa; color: #862e9c; }
.bc-bt { background-color: #e8eaf6; color: #283593; }
.bc-fo { background-color: #e8eaf6; color: #283593; }
.bc-aa { background-color: #fce4ec; color: #ad1457; }
.bc-am { background-color: #ffebee; color: #b71c1c; }
.bc-tp { background-color: #f1f5f9; color: #334155; }
.bc-df { background-color: #f1f3f5; color: #212529; }
.ev-vert { background-color: #dcfce7; color: #166534; border: 1px solid #bbf7d0; }
.ev-bleu { background-color: #dbeafe; color: #1e40af; border: 1px solid #bfdbfe; }
.ev-orange { background-color: #ffedd5; color: #9a3412; border: 1px solid #fed7aa; }
.ev-violet { background-color: #f3e8ff; color: #6b21a8; border: 1px solid #e9d5ff; }
.ev-ardoise { background-color: #e2e8f0; color: #334155; border: 1px solid #cbd5e1; }
.ev-gris { background-color: #f1f5f9; color: #475569; border: 1px solid #e2e8f0; }
.ev-cyan { background-color: #cffafe; color: #0e7490; border: 1px solid #a5f3fc; }
.ev-rouge { background-color: #fee2e2; color: #991b1b; border: 1px solid #fecaca; }
.ev-jaune { background-color: #fef9c3; color: #854d0e; border: 1px solid #fef08a; }
.ev-def { background-color: #f1f5f9; color: #475569; border: 1px solid #e2e8f0; }
</style>
<div class="planning-wrap">
  <div class="planning-nav">
    <div class="planning-title">📅 Planning partagé</div>
    <div class="planning-controls">
      {sites_nav_html}
      <select class="select-month" id="select-month">
        <option value="">🗓️ Aller au mois...</option>
        {month_opts_html}
      </select>
      <button class="btn-today" id="btn-today">🎯 Revenir à aujourd'hui</button>
    </div>
  </div>
  <div class="planning-scroll" id="scrollArea">
    <table class="planning-table">
      <thead>
        <tr>
          <th class="col-date">Date</th>
          <th class="col-eff">Effectif</th>
          <th class="col-ops">Opérations / Réunions</th>
\"\"\")

SITE_PALETTE = ["#339af0", "#51cf66", "#f59f00", "#845ef7", "#20c997", "#ff6b6b"]
sites_uniques = sorted({str(a[2] or "").strip() for a in agents if str(a[2] or "").strip()})
site_colors = {s: SITE_PALETTE[idx % len(SITE_PALETTE)] for idx, s in enumerate(sites_uniques)}

for a in agents:
    brig = str(a[2] or "").strip()
    badge_html = ""
    if brig and len(sites_uniques) >= 2:
        badge_label = escape_text(brig[0].upper())
        c_brig = site_colors.get(brig, "#64748b")
        badge_html = f' <span style="font-size:9px; background:{c_brig}; color:#fff; padding:1px 3px; border-radius:2px;">{badge_label}</span>'
    parts = a[1].split(" ", 1)
    if len(parts) == 2:
        nom_affiche = f'{parts[0]}<br><span style="white-space:nowrap;">{parts[1]}{badge_html}</span>'
    else:
        nom_affiche = f'<span style="white-space:nowrap;">{a[1]}{badge_html}</span>'
    html.append(f'<th class="col-agent" data-brigade="{escape_text(brig)}" data-agent="{escape_text(a[1])}" data-agent-code="{escape_text(a[0])}">{nom_affiche}</th>')
html.append("</tr></thead><tbody>")

for idx, r in enumerate(rows):
    dt = r.Date
    js = str(r.Jour or "")
    eff = r.Effectifs_Presents if r.Effectifs_Presents is not None else 0
    alt = str(r.Alerte_effectifs or "")
    is_ferie = bool(r.Est_Ferie)
    ea = json.loads(r.Etat_Agents) if r.Etat_Agents else {}

    is_we = js in ("Samedi", "Dimanche") or is_ferie
    is_today = (dt == ref_date)

    row_classes = ["row-we" if is_we else "row-work"]
    if is_today:
        row_classes.append("row-today")

    iso_date = f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}"
    attrs = [f'data-date="{iso_date}"']
    if is_today:
        attrs.append('id="target-today"')
    else:
        attrs.append(f'id="day-{iso_date}"')

    if dt.day == 1:
        attrs.append(f'data-month-target="month-{dt.year:04d}-{dt.month:02d}"')

    html.append(f'<tr class="{" ".join(row_classes)}" {" ".join(attrs)}>')

    vac_match = next((v_nom for d_deb, d_fin, v_nom, v_zone in vac_spans if d_deb <= dt <= d_fin), None)
    col_date_classes = ["col-date"]
    date_title_attr = ""
    if vac_match:
        date_title_attr = f' title="{escape_text(vac_match)} (Vacances)"'
        if not is_we:
            col_date_classes.append("col-date-vacances")

    today_badge = '<span class="badge-today-pill">Aujourd\\'hui</span>' if is_today else ''
    date_label = f"{js[:3]}. {dt.day:02d}/{dt.month:02d}{today_badge}"
    html.append(f'<td class="{" ".join(col_date_classes)}"{date_title_attr}>{date_label}</td>')

    if alt:
        eff_html = f'<span class="badge-alert" title="{escape_text(alt)}">⚠️ {eff}</span>'
    else:
        eff_html = f'<span class="badge-ok">{eff}</span>'
    html.append(f'<td class="col-eff">{eff_html}</td>')

    b_list = [b_html for d_deb, d_fin, b_html in ev_spans if d_deb <= dt <= d_fin]
    if b_list:
        ops_html = f'<div class="ops-stack">{"".join(b_list)}</div>'
    else:
        ops_html = '<span class="smo">-</span>'
    html.append(f'<td class="col-ops" data-ops="1" data-date="{iso_date}">{ops_html}</td>')

    for a in agents:
        brig = str(a[2] or "").strip()
        slots = ea.get(a[0], ["", ""])
        m = slots[0] if len(slots) > 0 and slots[0] else ""
        am = slots[1] if len(slots) > 1 and slots[1] else ""

        c_info = comments_map.get((a[0], dt))
        comm_m = ""
        comm_am = ""
        if c_info:
            motif_m, c_m = c_info.get("Matin", ("", ""))
            clean_m = m.replace("1/2 ", "").strip().upper() if m else ""
            if clean_m and clean_m == motif_m.upper():
                comm_m = c_m

            motif_am, c_am = c_info.get("Après-midi", ("", ""))
            clean_am = am.replace("1/2 ", "").strip().upper() if am else ""
            if clean_am and clean_am == motif_am.upper():
                comm_am = c_am

        if not m and not am:
            cell_content = ''
        elif m == am:
            if comm_m and comm_am:
                title_full = comm_m if comm_m == comm_am else f"Matin : {comm_m}\\nAprès-midi : {comm_am}"
            elif comm_m:
                title_full = comm_m
            elif comm_am:
                title_full = comm_am
            else:
                title_full = ""
            cell_content = badge(m, is_full=True, title=title_full, dt_ctx=dt)
        else:
            b_m = badge(m, is_full=False, title=comm_m, dt_ctx=dt) if m else '<span class="sm">-</span>'
            b_am = badge(am, is_full=False, title=comm_am, dt_ctx=dt) if am else '<span class="sm">-</span>'
            cell_content = f'<div class="split-cell">{b_m}{b_am}</div>'

        html.append(f'<td class="col-agent" data-brigade="{brig}" data-date="{iso_date}" data-agent="{escape_text(a[1])}" data-agent-code="{escape_text(a[0])}">{cell_content}</td>')

    html.append('</tr>')

html.append("</tbody></table></div></div>")

s_open = chr(60) + "script" + chr(62)
s_close = chr(60) + "/script" + chr(62)

js_code = \"\"\"
function doScroll(beh) {
  var target = document.getElementById("target-today");
  if (target) {
    target.scrollIntoView({behavior: beh, block: "center"});
  }
}
setTimeout(function() { doScroll("auto"); }, 150);
setTimeout(function() { doScroll("auto"); }, 600);

var bToday = document.getElementById("btn-today");
if (bToday) {
  bToday.addEventListener("click", function() { doScroll("smooth"); });
}

var sMonth = document.getElementById("select-month");
if (sMonth) {
  sMonth.addEventListener("change", function() {
    var val = this.value;
    if (val) {
      var target = document.querySelector('[data-month-target="' + val + '"]');
      if (target) {
        target.scrollIntoView({behavior: "smooth", block: "start"});
      }
    }
  });
}

function applyBrigadeFilter(brigade) {
  var agentCols = document.querySelectorAll('.col-agent');
  for (var i = 0; i < agentCols.length; i++) {
    var el = agentCols[i];
    if (brigade === 'all' || el.getAttribute('data-brigade') === brigade) {
      el.classList.remove('col-hidden');
    } else {
      el.classList.add('col-hidden');
    }
  }
  var buttons = document.querySelectorAll('.btn-filter');
  for (var j = 0; j < buttons.length; j++) {
    if (buttons[j].getAttribute('data-filter') === brigade) {
      buttons[j].classList.add('active');
    } else {
      buttons[j].classList.remove('active');
    }
  }
}

var filterBtns = document.querySelectorAll('.btn-filter');
for (var k = 0; k < filterBtns.length; k++) {
  (function(btn) {
    btn.addEventListener('click', function() {
      applyBrigadeFilter(btn.getAttribute('data-filter') || 'all');
    });
  })(filterBtns[k]);
}
\"\"\"

html.append(f"{s_open}{js_code}{s_close}")

return "".join(html)"""


# 2. Formule Semainier individuel HTML (centralisée dans widgets/formule_semainier.py)
try:
    from widgets.formule_semainier import FORMULE_SEMAINIER_HTML
except ImportError:
    from formule_semainier import FORMULE_SEMAINIER_HTML


# 3. Formule Situation du jour HTML
FORMULE_SITUATION_JOUR_HTML = """import json

months = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
days = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

dt = $Date
date_fr = f"{days[dt.weekday()]} {dt.day} {months[dt.month]} {dt.year}"
op = str($Operations or "").strip()

ORDER_MAP = {}
all_agents = [a for a in Agents.lookupRecords(Actif=True) if getattr(a, "Code", "") != "TOUS" and a.Nom != "Tous les agents"]
all_agents.sort(key=lambda a: (int(getattr(a, "Ordre_Affichage", 0) or 0) or 100, str(getattr(a, "Brigade", "") or ""), a.Nom.split()[-1]))
agents_map = {a.Code: a.Nom for a in all_agents}
ea = json.loads($Etat_Agents) if $Etat_Agents else {}

comments_map = {}
for d in Demandes_Periodes.lookupRecords(Est_Valide=True):
    comm = str(d.Commentaire or "").strip()
    if not comm:
        continue
    c_agent = getattr(d, "Code_Agent", "") or ""
    d_deb = d.Date_Debut
    d_fin = d.Date_Fin or d_deb
    if c_agent and d_deb and d_deb <= dt <= d_fin:
        if c_agent not in comments_map:
            comments_map[c_agent] = {}
        cr = getattr(d, "Creneau", "") or "Journée entière"
        m_motif = str(getattr(d, "Motif", "") or "").strip()
        if cr == "Matin uniquement":
            comments_map[c_agent]["Matin"] = (m_motif, comm)
        elif cr == "Après-midi uniquement":
            comments_map[c_agent]["Après-midi"] = (m_motif, comm)
        else:
            comments_map[c_agent]["Matin"] = (m_motif, comm)
            comments_map[c_agent]["Après-midi"] = (m_motif, comm)

def _norm_act_label(val):
    u = " ".join(str(val or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

_ALIASES_ACT = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
}

conges_abs_base = set()
try:
    for c in Referentiel_Codes.lookupRecords(Compte_Absent=True):
        if c.Code and str(getattr(c, "Categorie", "") or "") in ("Absence", "Férié"):
            conges_abs_base.add(_norm_act_label(c.Code))
except Exception:
    pass
if not conges_abs_base:
    conges_abs_base = {
        "RH", "1/2 RH", "RC", "1/2 RC", "JOP", "1/2 JOP",
        "CA", "1/2 CA", "CA N-1", "1/2 CA N-1", "FRAC", "1/2 FRAC", "RT", "1/2 RT", "JF",
        "ASA", "1/2 ASA", "AM", "1/2 AM", "TP", "1/2 TP",
    }

act_abs_base = set()
types_abs_ids = set()
try:
    for t in Types_Evenements.lookupRecords():
        if bool(getattr(t, "Compte_Absent", False)):
            tid = getattr(t, "id", None)
            if tid is not None:
                types_abs_ids.add(tid)
            nom_n = _norm_act_label(getattr(t, "Nom", ""))
            if nom_n:
                act_abs_base.add(nom_n)
                if nom_n in _ALIASES_ACT:
                    act_abs_base.add(_ALIASES_ACT[nom_n])
except Exception:
    pass

day_act_abs = set(act_abs_base)
try:
    for ev in Evenements_Collectifs.lookupRecords():
        d_deb = getattr(ev, "Date_Debut", None)
        if not d_deb:
            continue
        d_fin = getattr(ev, "Date_Fin", None) or d_deb
        if not (d_deb <= dt <= d_fin):
            continue
        te = getattr(ev, "Type_Evenement", None)
        te_id = getattr(te, "id", te)
        if bool(getattr(te, "Compte_Absent", False)) or (te_id in types_abs_ids):
            nom_te = getattr(te, "Nom", "") if hasattr(te, "Nom") else ""
            for raw_lbl in (getattr(ev, "Intitule", ""), nom_te):
                lbl_n = _norm_act_label(raw_lbl)
                if lbl_n:
                    day_act_abs.add(lbl_n)
                    if lbl_n in _ALIASES_ACT:
                        day_act_abs.add(_ALIASES_ACT[lbl_n])
except Exception:
    pass

has_act_abs_config = bool(act_abs_base)
tel_codes = {"JTEL", "1/2 JTEL"}

def slot_cat(val):
    u = _norm_act_label(val)
    if not u or u in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
        return "pres"
    if u in tel_codes:
        return "tel"
    u_clean = " ".join(u.replace("1/2", "").split()) if "1/2" in u else u
    if u in conges_abs_base or u_clean in conges_abs_base:
        return "abs"
    if u in day_act_abs or u_clean in day_act_abs:
        return "act_abs"
    return "pres"

presents = []
teletravail = []
absents_activite = []
conges_repos = []

for code, nom in agents_map.items():
    slots = ea.get(code, ["", ""])
    matin = str(slots[0]).strip() if len(slots) > 0 and slots[0] is not None else ""
    aprem = str(slots[1]).strip() if len(slots) > 1 and slots[1] is not None else ""
    
    c_info = comments_map.get(code)
    comm_m = ""
    comm_am = ""
    if c_info:
        motif_m, c_m = c_info.get("Matin", ("", ""))
        clean_m = matin.replace("1/2 ", "").strip().upper() if matin else ""
        if clean_m and clean_m == motif_m.upper():
            comm_m = c_m

        motif_am, c_am = c_info.get("Après-midi", ("", ""))
        clean_am = aprem.replace("1/2 ", "").strip().upper() if aprem else ""
        if clean_am and clean_am == motif_am.upper():
            comm_am = c_am

    cat_m = slot_cat(matin)
    cat_a = slot_cat(aprem)
    if comm_m and comm_am:
        comm_full = comm_m if comm_m == comm_am else f"Matin : {comm_m}\\nAprès-midi : {comm_am}"
    else:
        comm_full = comm_m or comm_am

    if matin == aprem or cat_m == cat_a:
        if matin == aprem:
            tag = f" [{matin}]" if matin else ""
        elif matin and aprem:
            tag = f" [{matin} (Matin) / {aprem} (Après-midi)]"
        elif matin:
            tag = f" [{matin} (Matin)]"
        else:
            tag = f" [{aprem} (Après-midi)]"

        if cat_m == "tel":
            teletravail.append((f"{nom}{tag}", comm_full))
        elif cat_m == "abs":
            conges_repos.append((f"{nom}{tag}", comm_full))
        elif cat_m == "act_abs":
            absents_activite.append((f"{nom}{tag}", comm_full))
        else:
            presents.append((f"{nom}{tag}", comm_full))
    else:
        tag_m = f" [{matin}] (Matin)" if matin else " (Matin)"
        if cat_m == "tel":
            teletravail.append((f"{nom}{tag_m}", comm_m))
        elif cat_m == "abs":
            conges_repos.append((f"{nom}{tag_m}", comm_m))
        elif cat_m == "act_abs":
            absents_activite.append((f"{nom}{tag_m}", comm_m))
        else:
            presents.append((f"{nom}{tag_m}", comm_m))

        tag_a = f" [{aprem}] (Après-midi)" if aprem else " (Après-midi)"
        if cat_a == "tel":
            teletravail.append((f"{nom}{tag_a}", comm_am))
        elif cat_a == "abs":
            conges_repos.append((f"{nom}{tag_a}", comm_am))
        elif cat_a == "act_abs":
            absents_activite.append((f"{nom}{tag_a}", comm_am))
        else:
            presents.append((f"{nom}{tag_a}", comm_am))

op_badge = f'<span style="background: #e0e7ff; color: #3730a3; padding: 3px 8px; border-radius: 4px; font-weight: 600; font-size: 13px; margin-left: 10px;">{op}</span>' if op else ""

def render_list(items):
    if not items:
        return '<div style="color: #94a3b8; font-style: italic; font-size: 12px; padding: 4px 0;">Aucun agent</div>'
    items_html = []
    for it in items:
        if isinstance(it, tuple):
            text, comm = it
        else:
            text, comm = it, ""
        comm_clean = str(comm or "").replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")
        t_attr = f' title="{comm_clean}"' if comm_clean else ""
        cur = "cursor: help; " if comm_clean else ""
        items_html.append(f'<li style="{cur}margin-bottom: 4px; padding: 3px 8px; background: #ffffff; border: 1px solid #e2e8f0; border-radius: 4px; font-size: 13px; color: #1e293b; list-style: none;"{t_attr}>{text}</li>')
    return f'<ul style="margin: 0; padding: 0;">{"".join(items_html)}</ul>'

show_act_abs = has_act_abs_config or bool(absents_activite)
kpi_act_abs = (
    f'      <div style="background: #fef3c7; border: 1px solid #fcd34d; color: #92400e; padding: 4px 12px; border-radius: 6px; font-size: 13px; font-weight: 600;">'
    f'🟠 Activités absentes : {len(absents_activite)}'
    f'</div>'
    if show_act_abs else ""
)
col_act_abs = (
    f'    <div style="background: #fffbeb; border: 1px solid #fde68a; border-radius: 6px; padding: 12px;">'
    f'<div style="font-size: 14px; font-weight: 700; color: #92400e; margin-bottom: 8px; border-bottom: 1px solid #fde68a; padding-bottom: 4px;">'
    f'🟠 Activités (comptées absentes) ({len(absents_activite)})'
    f'</div>'
    f'{render_list(absents_activite)}'
    f'</div>'
    if show_act_abs else ""
)

return f\"\"\"<div style="font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif; background: #f8fafc; border: 1px solid #cbd5e1; border-radius: 8px; padding: 16px; color: #0f172a; box-shadow: 0 1px 3px rgba(0,0,0,0.05); max-width: 900px; margin: 0 auto;">
  <div style="border-bottom: 2px solid #e2e8f0; padding-bottom: 12px; margin-bottom: 14px;">
    <div style="display: flex; align-items: center; justify-content: space-between; flex-wrap: wrap; gap: 8px;">
      <div style="font-size: 18px; font-weight: 700; color: #1e293b;">
        📅 {date_fr}{op_badge}
      </div>
    </div>
    <div style="display: flex; gap: 12px; margin-top: 10px; flex-wrap: wrap;">
      <div style="background: #dcfce7; border: 1px solid #86efac; color: #166534; padding: 4px 12px; border-radius: 6px; font-size: 13px; font-weight: 600;">
        🟢 Présents en service : {len(presents)}
      </div>
      <div style="background: #cffafe; border: 1px solid #67e8f9; color: #0e7490; padding: 4px 12px; border-radius: 6px; font-size: 13px; font-weight: 600;">
        🔵 Télétravail : {len(teletravail)}
      </div>
{kpi_act_abs}
      <div style="background: #f3e8ff; border: 1px solid #d8b4fe; color: #6b21a8; padding: 4px 12px; border-radius: 6px; font-size: 13px; font-weight: 600;">
        🟣 Congés et repos : {len(conges_repos)}
      </div>
    </div>
  </div>
  <div style="display: grid; grid-template-columns: repeat(auto-fit, minmax(200px, 1fr)); gap: 14px;">
    <div style="background: #f0fdf4; border: 1px solid #bbf7d0; border-radius: 6px; padding: 12px;">
      <div style="font-size: 14px; font-weight: 700; color: #166534; margin-bottom: 8px; border-bottom: 1px solid #bbf7d0; padding-bottom: 4px;">
        🟢 Présents en service ({len(presents)})
      </div>
      {render_list(presents)}
    </div>
    <div style="background: #ecfeff; border: 1px solid #a5f3fc; border-radius: 6px; padding: 12px;">
      <div style="font-size: 14px; font-weight: 700; color: #0e7490; margin-bottom: 8px; border-bottom: 1px solid #a5f3fc; padding-bottom: 4px;">
        🔵 Télétravail ({len(teletravail)})
      </div>
      {render_list(teletravail)}
    </div>
{col_act_abs}
    <div style="background: #faf5ff; border: 1px solid #e9d5ff; border-radius: 6px; padding: 12px;">
      <div style="font-size: 14px; font-weight: 700; color: #6b21a8; margin-bottom: 8px; border-bottom: 1px solid #e9d5ff; padding-bottom: 4px;">
        🟣 Congés et repos ({len(conges_repos)})
      </div>
      {render_list(conges_repos)}
    </div>
  </div>
</div>\"\"\""""


FORMULE_REFERENTIEL_UI_JSON = '''import json

feries = []
try:
    for r in Jours_Feries.lookupRecords(sort_by="Date"):
        if r.Date:
            feries.append([r.Date.isoformat(), str(r.Libelle or "Jour férié")])
except Exception:
    pass

types_ev = []
try:
    for t in Types_Evenements.lookupRecords(sort_by="id"):
        if t.Nom:
            types_ev.append({
                "id": int(t.id),
                "Nom": str(t.Nom).strip(),
                "Couleur": str(getattr(t, "Couleur", "") or ""),
                "Compte_Absent": bool(getattr(t, "Compte_Absent", False)),
            })
except Exception:
    pass

ev_list = []
try:
    for ev in Evenements_Collectifs.lookupRecords(sort_by="Date_Debut"):
        if not ev.Date_Debut:
            continue
        cibles = list(ev.Agents_Concernes or []) if ev.Agents_Concernes else []
        ev_list.append({
            "deb": ev.Date_Debut.isoformat(),
            "fin": (ev.Date_Fin or ev.Date_Debut).isoformat(),
            "creneau": str(ev.Creneau or "Journée entière"),
            "all": bool(ev.Tout_Le_Service) or ("Tout le service" in cibles),
            "agents": [str(x) for x in cibles if x],
        })
except Exception:
    pass

codes = []
try:
    for c in Referentiel_Codes.lookupRecords(sort_by="id"):
        if c.Code:
            codes.append({
                "Code": str(c.Code).strip(),
                "Libelle": str(c.Libelle or "").strip(),
                "Categorie": str(c.Categorie or "").strip(),
                "Couleur": str(c.Couleur or "").strip(),
                "Description": str(c.Description or "").strip(),
                "Compte_Absent": bool(c.Compte_Absent),
            })
except Exception:
    pass

return json.dumps({
    "feries": feries,
    "types_evenements": types_ev,
    "evenements": ev_list,
    "codes": codes,
}, ensure_ascii=False)'''


def appliquer():
    api_url, api_key = get_grist_credentials()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    print("=== 1. Application de la formule sur Planning_HTML.Html ===")
    r1 = requests.post(
        f"{api_url}/docs/{DOC_ID}/apply",
        headers=headers,
        json=[["ModifyColumn", "Planning_HTML", "Html", {"formula": FORMULE_PLANNING_COLLECTIF}]]
    )
    r1.raise_for_status()
    print("Planning_HTML.Html mis à jour avec succès.")

    print("=== 1 bis. Application de Planning_HTML.Referentiel_UI_JSON ===")
    r_cols = requests.get(f"{api_url}/docs/{DOC_ID}/tables/Planning_HTML/columns", headers=headers)
    r_cols.raise_for_status()
    existing_cols = {c["id"] for c in r_cols.json().get("columns", [])}
    op_ref = "ModifyColumn" if "Referentiel_UI_JSON" in existing_cols else "AddColumn"
    requests.post(
        f"{api_url}/docs/{DOC_ID}/apply",
        headers=headers,
        json=[[
            op_ref,
            "Planning_HTML",
            "Referentiel_UI_JSON",
            {"label": "Referentiel_UI_JSON", "type": "Text", "isFormula": True, "formula": FORMULE_REFERENTIEL_UI_JSON},
        ]]
    ).raise_for_status()
    print("Planning_HTML.Referentiel_UI_JSON mis à jour avec succès.")

    print("=== 2. Application de la formule sur Agents.Semainier_HTML ===")
    r2 = requests.post(
        f"{api_url}/docs/{DOC_ID}/apply",
        headers=headers,
        json=[["ModifyColumn", "Agents", "Semainier_HTML", {"formula": FORMULE_SEMAINIER_HTML}]]
    )
    r2.raise_for_status()
    print("Agents.Semainier_HTML mis à jour avec succès.")

    print("=== 3. Application de la formule sur Planning.Operations ===")
    r4 = requests.post(
        f"{api_url}/docs/{DOC_ID}/apply",
        headers=headers,
        json=[["ModifyColumn", "Planning", "Operations", {"formula": FORMULE_OPERATIONS}]]
    )
    r4.raise_for_status()
    print("Planning.Operations mis à jour avec succès.")

    # Mise à jour des copies locales de référence si scratch existe
    if os.path.exists("scratch"):
        with open("scratch/current_planning_html_formula.py", "w", encoding="utf-8") as f:
            f.write(FORMULE_PLANNING_COLLECTIF)
        print("scratch/current_planning_html_formula.py synchronisé.")


if __name__ == "__main__":
    appliquer()
