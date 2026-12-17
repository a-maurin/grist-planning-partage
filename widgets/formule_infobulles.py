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

raw_agents = [a for a in Agents.lookupRecords(Actif=True) if getattr(a, "Code", "") != "TOUS" and a.Nom != "Tous les agents"]
agents = [(a.Code, a.Nom, str(getattr(a, "Brigade", "") or "").strip(), int(getattr(a, "Ordre_Affichage", 0) or 0)) for a in raw_agents]
enc_codes = {a.Code for a in raw_agents if bool(getattr(a, "Est_Encadrant", False))}
hors_enc_codes = {a.Code for a in raw_agents if not bool(getattr(a, "Est_Encadrant", False))}
ORDER_MAP = {}
agents.sort(key=lambda x: (x[3] if x[3] > 0 else 100, x[2], x[1].split()[-1]))
agents = [(c, n, b) for c, n, b, _ in agents]

def _norm_eff(s):
    u = " ".join(str(s or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

_eff_aliases = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
}
_eff_base_abs = set()
try:
    for c in Referentiel_Codes.lookupRecords(Compte_Absent=True):
        if getattr(c, "Code", None):
            _eff_base_abs.add(_norm_eff(c.Code))
except Exception:
    pass
_eff_types_abs_ids = set()
try:
    for t in Types_Evenements.all:
        if bool(getattr(t, "Compte_Absent", False)):
            tid = getattr(t, "id", None)
            if tid is not None:
                _eff_types_abs_ids.add(tid)
            nom_n = _norm_eff(getattr(t, "Nom", ""))
            if nom_n:
                _eff_base_abs.add(nom_n)
                if nom_n in _eff_aliases:
                    _eff_base_abs.add(_eff_aliases[nom_n])
except Exception:
    pass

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
    "REPOS": "bc-repos",
    "JF": "bc-jf",
    "RH": "bc-rh",
    "1/2 RH": "bc-rh",
    "JOP": "bc-rh",
    "1/2 JOP": "bc-rh",
    "RC": "bc-rh",
    "1/2 RC": "bc-rh",
    "REC": "bc-rh",
    "1/2 REC": "bc-rh",
    "RJOP": "bc-rh",
    "1/2 RJOP": "bc-rh",
    "RHN": "bc-rh",
    "1/2 RHN": "bc-rh",
    "JSOL": "bc-rh",
    "TT_FLOT": "bc-jt",
    "1/2 TT_FLOT": "bc-jt",
    "RS": "bc-rs",
    "RCM": "bc-rs",
    "ST": "bc-st",
    "DT": "bc-st",
    "JFT": "bc-st",
    "ASIE": "bc-as",
    "ASEN": "bc-as",
    "CA": "bc-ca",
    "1/2 CA": "bc-ca",
    "CAEX": "bc-ca",
    "1/2 CAEX": "bc-ca",
    "CAMA": "bc-ca",
    "1/2 CAMA": "bc-ca",
    "FRAC": "bc-ca",
    "1/2 FRAC": "bc-ca",
    "CET": "bc-ca",
    "RTT": "bc-ca",
    "1/2 RTT": "bc-ca",
    "FORM": "bc-fo",
    "FORMATION": "bc-fo",
    "ASA": "bc-aa",
    "1/2 ASA": "bc-aa",
    "MO": "bc-am",
    "1/2 MO": "bc-am",
    "CM": "bc-am",
    "CPAT": "bc-am",
    "ADOP": "bc-am",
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
        
        display_c = "TT" if u == "TT_FLOT" else ("1/2 TT" if u == "1/2 TT_FLOT" else str(c))
        if ev_info:
            cls_color = ev_info[0]
            resolved_title = title or ev_info[1]
        else:
            cls_color = COLOR_MAP.get(u, "bc-df")
            if u in ("TT_FLOT", "1/2 TT_FLOT"):
                tt_info = "TT_FLOT — Télétravail Flottant"
                resolved_title = f"{tt_info}\\n{title}" if title else tt_info
            else:
                resolved_title = title

        title_text = resolved_title or (str(c) if len(display_c) > 6 else "")
        t_attr = f' title="{escape_text(title_text)}"' if title_text else ""
        classes = ["b", "bf" if is_full else "bh", "bw" if len(display_c) > 6 else "bi", cls_color]
        if title_text:
            classes.append("ch")
        res = f'<span class="{" ".join(classes)}"{t_attr}>{escape_text(display_c)}</span>'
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
.bc-repos { background-color: #fff4e6; color: #d9480f; }
.bc-rh { background-color: #ffe8cc; color: #c2410c; }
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
.cell-pap { background-color: #e6fcf5 !important; box-shadow: inset 3px 0 0 #20c997; }
.cell-pap-conflict { background-color: #fff3bf !important; box-shadow: inset 3px 0 0 #e67700; }
.pap-tag { display: inline-block; font-size: 9px; font-weight: 700; color: #087f5b; background: #c3fae8; border: 1px solid #63e6be; border-radius: 3px; padding: 0 4px; margin-bottom: 2px; line-height: 1.3; }
.pap-tag-conflict { display: inline-block; font-size: 9px; font-weight: 700; color: #b45309; background: #ffe8cc; border: 1px solid #fd7e14; border-radius: 3px; padding: 0 4px; margin-bottom: 2px; line-height: 1.3; }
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

    day_abs_set = set(_eff_base_abs)
    for ev in all_events:
        d_deb = getattr(ev, "Date_Debut", None)
        if not d_deb:
            continue
        d_fin = getattr(ev, "Date_Fin", None) or d_deb
        if not (d_deb <= dt <= d_fin):
            continue
        te = getattr(ev, "Type_Evenement", None)
        te_id = getattr(te, "id", te if isinstance(te, (int, str)) else None)
        if bool(getattr(te, "Compte_Absent", False)) or (te_id is not None and te_id in _eff_types_abs_ids):
            nom_te = getattr(te, "Nom", "") if hasattr(te, "Nom") else ""
            for raw_lbl in (getattr(ev, "Intitule", ""), nom_te):
                lbl_n = _norm_eff(raw_lbl)
                if lbl_n:
                    day_abs_set.add(lbl_n)
                    if lbl_n in _eff_aliases:
                        day_abs_set.add(_eff_aliases[lbl_n])
    day_abs_half = day_abs_set | {f"1/2 {c}" for c in day_abs_set}
    def _is_eff_abs(v):
        if not v:
            return False
        u = _norm_eff(v)
        if not u or u in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
            return False
        if u in day_abs_half:
            return True
        if "1/2" in u:
            return " ".join(u.replace("1/2", "").split()) in day_abs_set
        return False

    enc_m = sum(1 for c in enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[0]))
    enc_am = sum(1 for c in enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[1]))
    ag_m = sum(1 for c in hors_enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[0]))
    ag_am = sum(1 for c in hors_enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[1]))
    enc_txt = f"{enc_m}" if enc_m == enc_am else f"{min(enc_m, enc_am)} (M:{enc_m} / AM:{enc_am})"
    ag_txt = f"{ag_m}" if ag_m == ag_am else f"{min(ag_m, ag_am)} (M:{ag_m} / AM:{ag_am})"
    eff_detail = f"Encadrants : {enc_txt} · Agents : {ag_txt}"

    if alt:
        eff_title = f"{alt} — {eff_detail}"
        eff_html = f'<span class="badge-alert" title="{escape_text(eff_title)}">⚠️ {eff}</span>'
    else:
        eff_html = f'<span class="badge-ok" title="{escape_text(eff_detail)}">{eff}</span>'
    html.append(f'<td class="col-eff">{eff_html}</td>')

    b_list = [b_html for d_deb, d_fin, b_html in ev_spans if d_deb <= dt <= d_fin]
    if b_list:
        ops_html = f'<div class="ops-stack">{"".join(b_list)}</div>'
    else:
        ops_html = '<span class="smo">-</span>'
    html.append(f'<td class="col-ops" data-ops="1" data-date="{iso_date}">{ops_html}</td>')

    pap_codes = set()
    try:
        raw_pap = getattr(r, "Agents_PAP", "")
        if raw_pap:
            pap_codes = {str(x).strip() for x in json.loads(raw_pap) if x}
    except Exception:
        pap_codes = set()
    if not pap_codes:
        try:
            for pr in Permanences_PAP.lookupRecords(Date=dt):
                c_pap = str(getattr(pr, "Code_Agent", "") or "").strip()
                if c_pap:
                    pap_codes.add(c_pap)
        except Exception:
            pass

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

        is_pap = a[0] in pap_codes
        td_classes = ["col-agent"]
        pap_attrs = ""
        if is_pap:
            is_pap_conflict = (
                _is_eff_abs(m)
                or _is_eff_abs(am)
                or _norm_eff(m) in ("TT_FLOT", "1/2 TT_FLOT")
                or _norm_eff(am) in ("TT_FLOT", "1/2 TT_FLOT")
            )
            if is_pap_conflict:
                td_classes.append("cell-pap-conflict")
                pap_attrs = ' data-pap="1" data-pap-conflict="1"'
                pap_badge = '<div class="pap-tag-conflict" title="Conflit PAP : agent en télétravail ou absent">⚠ PAP / conflit</div>'
            else:
                td_classes.append("cell-pap")
                pap_attrs = ' data-pap="1"'
                pap_badge = '<div class="pap-tag" title="Prêt à partir (PAP)">PAP</div>'
            cell_content = pap_badge + cell_content

        html.append(f'<td class="{" ".join(td_classes)}" data-brigade="{brig}" data-date="{iso_date}" data-agent="{escape_text(a[1])}" data-agent-code="{escape_text(a[0])}"{pap_attrs}>{cell_content}</td>')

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


# 1 bis. Formule Planning partagé HTML lecture seule externe (Planning_HTML.Html_Direction)
FORMULE_PLANNING_DIRECTION = """import json
import datetime

def escape_text(s):
    if not s:
        return ""
    return str(s).replace("&", "&amp;").replace('"', "&quot;").replace("<", "&lt;").replace(">", "&gt;")

raw_agents = [a for a in Agents.lookupRecords(Actif=True) if getattr(a, "Code", "") != "TOUS" and a.Nom != "Tous les agents"]
agents = [(a.Code, a.Nom, str(getattr(a, "Brigade", "") or "").strip(), int(getattr(a, "Ordre_Affichage", 0) or 0)) for a in raw_agents]
enc_codes = {a.Code for a in raw_agents if bool(getattr(a, "Est_Encadrant", False))}
hors_enc_codes = {a.Code for a in raw_agents if not bool(getattr(a, "Est_Encadrant", False))}
agents.sort(key=lambda x: (x[3] if x[3] > 0 else 100, x[2], x[1].split()[-1]))
agents = [(c, n, b) for c, n, b, _ in agents]

def _norm_eff(s):
    u = " ".join(str(s or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

_CONFIDENTIAL_FULL = {"MO", "CM", "CPAT", "ADOP", "ASA"}
_CONFIDENTIAL_HALF = {"1/2 MO", "1/2 ASA", "1/2 CM", "1/2 CPAT", "1/2 ADOP"}

def _mask_external_code(c):
    if not c:
        return ""
    u = _norm_eff(c)
    if u in _CONFIDENTIAL_FULL:
        return "ABS"
    if u in _CONFIDENTIAL_HALF:
        return "1/2 ABS"
    return c

_eff_aliases = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
}
_eff_base_abs = set()
try:
    for c in Referentiel_Codes.lookupRecords(Compte_Absent=True):
        if getattr(c, "Code", None):
            _eff_base_abs.add(_norm_eff(c.Code))
except Exception:
    pass
_eff_types_abs_ids = set()
try:
    for t in Types_Evenements.all:
        if bool(getattr(t, "Compte_Absent", False)):
            tid = getattr(t, "id", None)
            if tid is not None:
                _eff_types_abs_ids.add(tid)
            nom_n = _norm_eff(getattr(t, "Nom", ""))
            if nom_n:
                _eff_base_abs.add(nom_n)
                if nom_n in _eff_aliases:
                    _eff_base_abs.add(_eff_aliases[nom_n])
except Exception:
    pass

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
all_vacances = Vacances_Scolaires.lookupRecords(sort_by="Date_Debut")

COLOR_MAP = {
    "REPOS": "bc-repos",
    "JF": "bc-jf",
    "RH": "bc-rh",
    "1/2 RH": "bc-rh",
    "JOP": "bc-rh",
    "1/2 JOP": "bc-rh",
    "RC": "bc-rh",
    "1/2 RC": "bc-rh",
    "REC": "bc-rh",
    "1/2 REC": "bc-rh",
    "RJOP": "bc-rh",
    "1/2 RJOP": "bc-rh",
    "RHN": "bc-rh",
    "1/2 RHN": "bc-rh",
    "JSOL": "bc-rh",
    "TT_FLOT": "bc-jt",
    "1/2 TT_FLOT": "bc-jt",
    "RS": "bc-rs",
    "RCM": "bc-rs",
    "ST": "bc-st",
    "DT": "bc-st",
    "JFT": "bc-st",
    "ASIE": "bc-as",
    "ASEN": "bc-as",
    "CA": "bc-ca",
    "1/2 CA": "bc-ca",
    "CAEX": "bc-ca",
    "1/2 CAEX": "bc-ca",
    "CAMA": "bc-ca",
    "1/2 CAMA": "bc-ca",
    "FRAC": "bc-ca",
    "1/2 FRAC": "bc-ca",
    "CET": "bc-ca",
    "RTT": "bc-ca",
    "1/2 RTT": "bc-ca",
    "FORM": "bc-fo",
    "FORMATION": "bc-fo",
    "ABS": "bc-abs",
    "1/2 ABS": "bc-abs",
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
    d_deb = ev.Date_Debut
    d_fin = ev.Date_Fin or d_deb
    for k in (intitule, nom_type):
        if k:
            events_info_map[k] = pastel_cls
            events_info_map[k.upper()] = pastel_cls
            if d_deb:
                cur_d = d_deb
                one_d = datetime.timedelta(days=1)
                while cur_d <= d_fin:
                    events_info_map[(cur_d, k)] = pastel_cls
                    events_info_map[(cur_d, k.upper())] = pastel_cls
                    cur_d += one_d

try:
    for te in Types_Evenements.lookupRecords():
        t_nom = str(te.Nom or "").strip()
        c_nom = getattr(te, "Couleur", "") or ""
        pastel_cls = EVENT_COLOR_CLASSES.get(c_nom, DEFAULT_PASTEL_CLS)
        if t_nom and t_nom not in events_info_map:
            events_info_map[t_nom] = pastel_cls
            events_info_map[t_nom.upper()] = pastel_cls
except Exception:
    pass

badge_cache = {}
def badge(c, is_full=False, dt_ctx=None):
    if not c:
        return ""
    masked = _mask_external_code(c)
    key = (masked, is_full, dt_ctx)
    res = badge_cache.get(key)
    if res is None:
        u = str(masked).strip().upper()
        ev_cls = None
        if u not in ("ABS", "1/2 ABS"):
            if dt_ctx:
                ev_cls = events_info_map.get((dt_ctx, str(masked).strip())) or events_info_map.get((dt_ctx, u))
            if not ev_cls:
                ev_cls = events_info_map.get(str(masked).strip()) or events_info_map.get(u)
        display_c = "TT" if u == "TT_FLOT" else ("1/2 TT" if u == "1/2 TT_FLOT" else str(masked))
        cls_color = ev_cls if ev_cls else COLOR_MAP.get(u, "bc-df")
        classes = ["b", "bf" if is_full else "bh", "bw" if len(display_c) > 6 else "bi", cls_color]
        res = f'<span class="{" ".join(classes)}">{escape_text(display_c)}</span>'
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
start_date = datetime.date(annee_plan, 1, 1)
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
.sm { color: #adb5bd; }
.smo { color: #adb5bd; font-size: 10px; }
.bc-jf { background-color: #d0ebff; color: #1864ab; }
.bc-repos { background-color: #fff4e6; color: #d9480f; }
.bc-rh { background-color: #ffe8cc; color: #c2410c; }
.bc-jt { background-color: #c5f6fa; color: #0c8599; }
.bc-rs { background-color: #e9ecef; color: #495057; }
.bc-st { background-color: #d3f9d8; color: #2b8a3e; }
.bc-as { background-color: #fff3bf; color: #f08c00; }
.bc-ca { background-color: #f3d9fa; color: #862e9c; }
.bc-bt { background-color: #e8eaf6; color: #283593; }
.bc-fo { background-color: #e8eaf6; color: #283593; }
.bc-abs { background-color: #e9ecef; color: #495057; }
.bc-tp { background-color: #f1f5f9; color: #334155; }
.bc-df { background-color: #f1f3f5; color: #212529; }
.cell-pap { background-color: #e6fcf5 !important; box-shadow: inset 3px 0 0 #20c997; }
.cell-pap-conflict { background-color: #fff3bf !important; box-shadow: inset 3px 0 0 #e67700; }
.pap-tag { display: inline-block; font-size: 9px; font-weight: 700; color: #087f5b; background: #c3fae8; border: 1px solid #63e6be; border-radius: 3px; padding: 0 4px; margin-bottom: 2px; line-height: 1.3; }
.pap-tag-conflict { display: inline-block; font-size: 9px; font-weight: 700; color: #b45309; background: #ffe8cc; border: 1px solid #fd7e14; border-radius: 3px; padding: 0 4px; margin-bottom: 2px; line-height: 1.3; }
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

    day_abs_set = set(_eff_base_abs)
    for ev in all_events:
        d_deb = getattr(ev, "Date_Debut", None)
        if not d_deb:
            continue
        d_fin = getattr(ev, "Date_Fin", None) or d_deb
        if not (d_deb <= dt <= d_fin):
            continue
        te = getattr(ev, "Type_Evenement", None)
        te_id = getattr(te, "id", te if isinstance(te, (int, str)) else None)
        if bool(getattr(te, "Compte_Absent", False)) or (te_id is not None and te_id in _eff_types_abs_ids):
            nom_te = getattr(te, "Nom", "") if hasattr(te, "Nom") else ""
            for raw_lbl in (getattr(ev, "Intitule", ""), nom_te):
                lbl_n = _norm_eff(raw_lbl)
                if lbl_n:
                    day_abs_set.add(lbl_n)
                    if lbl_n in _eff_aliases:
                        day_abs_set.add(_eff_aliases[lbl_n])
    day_abs_half = day_abs_set | {f"1/2 {c}" for c in day_abs_set}
    def _is_eff_abs(v):
        if not v:
            return False
        u = _norm_eff(v)
        if not u or u in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
            return False
        if u in day_abs_half:
            return True
        if "1/2" in u:
            return " ".join(u.replace("1/2", "").split()) in day_abs_set
        return False

    enc_m = sum(1 for c in enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[0]))
    enc_am = sum(1 for c in enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[1]))
    ag_m = sum(1 for c in hors_enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[0]))
    ag_am = sum(1 for c in hors_enc_codes if not _is_eff_abs((ea.get(c) or ["", ""])[1]))
    enc_txt = f"{enc_m}" if enc_m == enc_am else f"{min(enc_m, enc_am)} (M:{enc_m} / AM:{enc_am})"
    ag_txt = f"{ag_m}" if ag_m == ag_am else f"{min(ag_m, ag_am)} (M:{ag_m} / AM:{ag_am})"
    eff_detail = f"Encadrants : {enc_txt} · Agents : {ag_txt}"

    if alt:
        eff_title = f"{alt} — {eff_detail}"
        eff_html = f'<span class="badge-alert" title="{escape_text(eff_title)}">⚠️ {eff}</span>'
    else:
        eff_html = f'<span class="badge-ok" title="{escape_text(eff_detail)}">{eff}</span>'
    html.append(f'<td class="col-eff">{eff_html}</td>')

    b_list = [b_html for d_deb, d_fin, b_html in ev_spans if d_deb <= dt <= d_fin]
    if b_list:
        ops_html = f'<div class="ops-stack">{"".join(b_list)}</div>'
    else:
        ops_html = '<span class="smo">-</span>'
    html.append(f'<td class="col-ops" data-ops="1" data-date="{iso_date}">{ops_html}</td>')

    pap_codes = set()
    try:
        raw_pap = getattr(r, "Agents_PAP", "")
        if raw_pap:
            pap_codes = {str(x).strip() for x in json.loads(raw_pap) if x}
    except Exception:
        pap_codes = set()
    if not pap_codes:
        try:
            for pr in Permanences_PAP.lookupRecords(Date=dt):
                c_pap = str(getattr(pr, "Code_Agent", "") or "").strip()
                if c_pap:
                    pap_codes.add(c_pap)
        except Exception:
            pass

    for a in agents:
        brig = str(a[2] or "").strip()
        slots = ea.get(a[0], ["", ""])
        m = slots[0] if len(slots) > 0 and slots[0] else ""
        am = slots[1] if len(slots) > 1 and slots[1] else ""

        if not m and not am:
            cell_content = ''
        elif m == am:
            cell_content = badge(m, is_full=True, dt_ctx=dt)
        else:
            b_m = badge(m, is_full=False, dt_ctx=dt) if m else '<span class="sm">-</span>'
            b_am = badge(am, is_full=False, dt_ctx=dt) if am else '<span class="sm">-</span>'
            cell_content = f'<div class="split-cell">{b_m}{b_am}</div>'

        is_pap = a[0] in pap_codes
        td_classes = ["col-agent"]
        pap_attrs = ""
        if is_pap:
            is_pap_conflict = (
                _is_eff_abs(m)
                or _is_eff_abs(am)
                or _norm_eff(m) in ("TT_FLOT", "1/2 TT_FLOT")
                or _norm_eff(am) in ("TT_FLOT", "1/2 TT_FLOT")
            )
            if is_pap_conflict:
                td_classes.append("cell-pap-conflict")
                pap_attrs = ' data-pap="1" data-pap-conflict="1"'
                pap_badge = '<div class="pap-tag-conflict" title="Conflit PAP : agent en télétravail ou absent">⚠ PAP / conflit</div>'
            else:
                td_classes.append("cell-pap")
                pap_attrs = ' data-pap="1"'
                pap_badge = '<div class="pap-tag" title="Prêt à partir (PAP)">PAP</div>'
            cell_content = pap_badge + cell_content

        html.append(f'<td class="{" ".join(td_classes)}" data-brigade="{brig}" data-date="{iso_date}" data-agent="{escape_text(a[1])}" data-agent-code="{escape_text(a[0])}"{pap_attrs}>{cell_content}</td>')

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


# 3. Formule Situation du jour HTML (tableau de bord unifié sur Planning_HTML)
FORMULE_SITUATION_JOUR_HTML = '''import json
import datetime

all_agents = [a for a in Agents.lookupRecords(Actif=True) if getattr(a, "Code", "") != "TOUS" and a.Nom != "Tous les agents"]
all_agents.sort(key=lambda a: (int(getattr(a, "Ordre_Affichage", 0) or 0) or 100, str(getattr(a, "Brigade", "") or ""), a.Nom.split()[-1]))
agents_map = {a.Code: a.Nom for a in all_agents}

# Demandes validées avec commentaires
dem_rows = list(Demandes_Periodes.lookupRecords(Est_Valide=True))
dem_list = []
for d in dem_rows:
    comm = str(d.Commentaire or "").strip()
    if not comm:
        continue
    c_agent = getattr(d, "Code_Agent", "") or ""
    d_deb = d.Date_Debut
    d_fin = d.Date_Fin or d_deb
    if c_agent and d_deb:
        cr = getattr(d, "Creneau", "") or "Journée entière"
        m_motif = str(getattr(d, "Motif", "") or "").strip().upper()
        dem_list.append((c_agent, d_deb, d_fin, cr, m_motif, comm))

months = ["", "janvier", "février", "mars", "avril", "mai", "juin", "juillet", "août", "septembre", "octobre", "novembre", "décembre"]
days_fr = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi", "Samedi", "Dimanche"]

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
        "REPOS", "RH", "1/2 RH", "RC", "1/2 RC", "JOP", "1/2 JOP",
        "REC", "1/2 REC", "RJOP", "1/2 RJOP", "RHN", "1/2 RHN", "JSOL",
        "CA", "1/2 CA", "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA", "FRAC", "1/2 FRAC", "CET",
        "RTT", "1/2 RTT", "JF", "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP", "TP", "1/2 TP",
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

ev_abs_list = []
try:
    for ev in Evenements_Collectifs.lookupRecords():
        d_deb = getattr(ev, "Date_Debut", None)
        if not d_deb:
            continue
        d_fin = getattr(ev, "Date_Fin", None) or d_deb
        te = getattr(ev, "Type_Evenement", None)
        te_id = getattr(te, "id", te)
        if bool(getattr(te, "Compte_Absent", False)) or (te_id in types_abs_ids):
            lbls = set()
            nom_te = getattr(te, "Nom", "") if hasattr(te, "Nom") else ""
            for raw_lbl in (getattr(ev, "Intitule", ""), nom_te):
                lbl_n = _norm_act_label(raw_lbl)
                if lbl_n:
                    lbls.add(lbl_n)
                    if lbl_n in _ALIASES_ACT:
                        lbls.add(_ALIASES_ACT[lbl_n])
            if lbls:
                ev_abs_list.append((d_deb, d_fin, lbls))
except Exception:
    pass

has_act_abs_config = bool(act_abs_base)
tel_codes = {"TT_FLOT", "1/2 TT_FLOT"}

def slot_cat(val, day_act_abs):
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

pl_rows = Planning.lookupRecords(sort_by="Date")

days_data = {}
all_dates = []

for r in pl_rows:
    dt = r.Date
    if not dt:
        continue
    iso_date = dt.isoformat()
    all_dates.append(iso_date)
    date_label = f"{days_fr[dt.weekday()]} {dt.day} {months[dt.month]} {dt.year}"
    ea = json.loads(r.Etat_Agents) if r.Etat_Agents else {}
    op = str(r.Operations or "").strip()
    est_ferie = bool(getattr(r, "Est_Ferie", False))
    alerte_eff = str(getattr(r, "Alerte_effectifs", "") or "").strip()

    day_act_abs = set(act_abs_base)
    for d_deb, d_fin, lbls in ev_abs_list:
        if d_deb <= dt <= d_fin:
            day_act_abs.update(lbls)

    presents = []
    teletravail = []
    absents_activite = []
    conges_repos = []
    pap_items = []

    pap_codes = set()
    try:
        raw_pap = getattr(r, "Agents_PAP", "")
        if raw_pap:
            pap_codes = {str(x).strip() for x in json.loads(raw_pap) if x}
    except Exception:
        pap_codes = set()
    if not pap_codes:
        try:
            for pr in Permanences_PAP.lookupRecords(Date=dt):
                c_pap = str(getattr(pr, "Code_Agent", "") or "").strip()
                if c_pap:
                    pap_codes.add(c_pap)
        except Exception:
            pass

    for code, nom in agents_map.items():
        slots = ea.get(code, ["", ""])
        matin = str(slots[0]).strip() if len(slots) > 0 and slots[0] is not None else ""
        aprem = str(slots[1]).strip() if len(slots) > 1 and slots[1] is not None else ""

        comm_m, comm_am = "", ""
        for d_code, d_deb, d_fin, cr, m_motif, comm in dem_list:
            if d_code != code:
                continue
            if d_deb <= dt <= d_fin:
                if cr == "Matin uniquement":
                    if matin.replace("1/2 ", "").strip().upper() == m_motif:
                        comm_m = comm
                elif cr == "Après-midi uniquement":
                    if aprem.replace("1/2 ", "").strip().upper() == m_motif:
                        comm_am = comm
                else:
                    if matin.replace("1/2 ", "").strip().upper() == m_motif:
                        comm_m = comm
                    if aprem.replace("1/2 ", "").strip().upper() == m_motif:
                        comm_am = comm

        cat_m = slot_cat(matin, day_act_abs)
        cat_a = slot_cat(aprem, day_act_abs)
        is_pap = code in pap_codes
        is_pap_conflict = is_pap and (cat_m != "pres" or cat_a != "pres")
        if is_pap:
            pap_items.append({"nom": nom, "code": code, "conflict": is_pap_conflict})
        pap_suffix = " [⚠ PAP / conflit]" if is_pap_conflict else (" [PAP]" if is_pap else "")
        comm_full = comm_m if comm_m == comm_am else (f"Matin : {comm_m} | Après-midi : {comm_am}" if (comm_m and comm_am) else (comm_m or comm_am))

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
                teletravail.append((f"{nom}{tag}{pap_suffix}", comm_full))
            elif cat_m == "abs":
                conges_repos.append((f"{nom}{tag}{pap_suffix}", comm_full))
            elif cat_m == "act_abs":
                absents_activite.append((f"{nom}{tag}{pap_suffix}", comm_full))
            else:
                presents.append((f"{nom}{tag}{pap_suffix}", comm_full))
        else:
            tag_m = f" [{matin}] (Matin)" if matin else " (Matin)"
            if cat_m == "tel":
                teletravail.append((f"{nom}{tag_m}{pap_suffix}", comm_m))
            elif cat_m == "abs":
                conges_repos.append((f"{nom}{tag_m}{pap_suffix}", comm_m))
            elif cat_m == "act_abs":
                absents_activite.append((f"{nom}{tag_m}{pap_suffix}", comm_m))
            else:
                presents.append((f"{nom}{tag_m}{pap_suffix}", comm_m))

            tag_a = f" [{aprem}] (Après-midi)" if aprem else " (Après-midi)"
            if cat_a == "tel":
                teletravail.append((f"{nom}{tag_a}{pap_suffix}", comm_am))
            elif cat_a == "abs":
                conges_repos.append((f"{nom}{tag_a}{pap_suffix}", comm_am))
            elif cat_a == "act_abs":
                absents_activite.append((f"{nom}{tag_a}{pap_suffix}", comm_am))
            else:
                presents.append((f"{nom}{tag_a}{pap_suffix}", comm_am))

    days_data[iso_date] = {
        "date": iso_date,
        "label": date_label,
        "weekday": dt.weekday(),
        "is_we": dt.weekday() >= 5,
        "is_ferie": est_ferie,
        "op": op,
        "alerte_eff": alerte_eff,
        "pap": pap_items,
        "presents": presents,
        "teletravail": teletravail,
        "absents_activite": absents_activite,
        "conges_repos": conges_repos
    }

json_data_str = json.dumps(days_data, ensure_ascii=False).replace("<", r"<").replace(">", r">")
dates_json_str = json.dumps(all_dates)
has_act_abs_json = json.dumps(has_act_abs_config)

today = TODAY()
min_date = all_dates[0] if all_dates else ""
max_date = all_dates[-1] if all_dates else ""
default_date = today.isoformat() if (today and today.isoformat() in days_data) else min_date

html = []
html.append(f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<style>
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 14px 18px;
  font-family: -apple-system, BlinkMacSystemFont, 'Segoe UI', Roboto, Helvetica, Arial, sans-serif;
  background: #f8fafc;
  color: #0f172a;
}}
.sit-wrap {{
  max-width: 1100px;
  margin: 0 auto;
}}
.sit-header-card {{
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 10px;
  padding: 16px 20px;
  box-shadow: 0 1px 4px rgba(0,0,0,0.06);
  margin-bottom: 16px;
}}
.nav-row {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  padding-bottom: 14px;
  border-bottom: 1px solid #e2e8f0;
}}
.nav-controls {{
  display: flex;
  align-items: center;
  gap: 8px;
  flex-wrap: wrap;
}}
.nav-btn {{
  background: #ffffff;
  border: 1px solid #cbd5e1;
  color: #334155;
  padding: 6px 14px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  cursor: pointer;
  transition: all 0.15s ease;
  user-select: none;
}}
.nav-btn:hover {{
  background: #f1f5f9;
  border-color: #94a3b8;
  color: #0f172a;
}}
.nav-btn-primary {{
  background: #0284c7;
  color: #ffffff;
  border-color: #0284c7;
}}
.nav-btn-primary:hover {{
  background: #0369a1;
  border-color: #0369a1;
  color: #ffffff;
}}
.date-input {{
  background: #ffffff;
  border: 1px solid #cbd5e1;
  border-radius: 6px;
  padding: 5px 10px;
  font-size: 13px;
  font-weight: 600;
  color: #1e293b;
  cursor: pointer;
}}
.date-input:focus {{
  outline: none;
  border-color: #0284c7;
  box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.2);
}}
.date-banner {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  flex-wrap: wrap;
  gap: 12px;
  margin-top: 14px;
}}
.current-date-title {{
  font-size: 20px;
  font-weight: 700;
  color: #0f172a;
  display: flex;
  align-items: center;
  gap: 10px;
  flex-wrap: wrap;
}}
.badge-op {{
  background: #e0e7ff;
  color: #3730a3;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 13px;
  font-weight: 600;
  border: 1px solid #c7d2fe;
}}
.badge-we {{
  background: #fef3c7;
  color: #92400e;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  border: 1px solid #fde68a;
}}
.badge-ferie {{
  background: #fee2e2;
  color: #991b1b;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  border: 1px solid #fecaca;
}}
.badge-alerte-eff {{
  background: #fee2e2;
  color: #991b1b;
  padding: 4px 10px;
  border-radius: 6px;
  font-size: 12px;
  font-weight: 600;
  border: 1px solid #fca5a5;
}}
.kpi-row {{
  display: flex;
  gap: 12px;
  flex-wrap: wrap;
}}
.kpi-badge {{
  padding: 6px 14px;
  border-radius: 8px;
  font-size: 13px;
  font-weight: 700;
  display: flex;
  align-items: center;
  gap: 6px;
}}
.kpi-presents {{
  background: #dcfce7;
  border: 1px solid #86efac;
  color: #166534;
}}
.kpi-pap {{
  background: #e6fcf5;
  border: 1px solid #20c997;
  color: #087f5b;
}}
.kpi-pap-conflict {{
  background: #fff3bf;
  border: 1px solid #f59f00;
  color: #b45309;
}}
.kpi-teletravail {{
  background: #cffafe;
  border: 1px solid #67e8f9;
  color: #0e7490;
}}
.kpi-conges {{
  background: #f3e8ff;
  border: 1px solid #d8b4fe;
  color: #6b21a8;
}}
.kpi-abs-activite {{
  background: #fef3c7;
  border: 1px solid #fcd34d;
  color: #92400e;
}}
.columns-grid {{
  display: grid;
  grid-template-columns: repeat(3, 1fr);
  gap: 16px;
}}
.columns-grid.columns-grid-4 {{
  grid-template-columns: repeat(4, 1fr);
}}
@media (max-width: 850px) {{
  .columns-grid,
  .columns-grid.columns-grid-4 {{
    grid-template-columns: 1fr;
  }}
}}
.col-card {{
  background: #ffffff;
  border-radius: 8px;
  padding: 14px;
  box-shadow: 0 1px 3px rgba(0,0,0,0.05);
}}
.col-presents {{
  border: 1px solid #bbf7d0;
  background: #f0fdf4;
}}
.col-teletravail {{
  border: 1px solid #a5f3fc;
  background: #ecfeff;
}}
.col-conges {{
  border: 1px solid #e9d5ff;
  background: #faf5ff;
}}
.col-abs-activite {{
  border: 1px solid #fde68a;
  background: #fffbeb;
}}
.col-title {{
  font-size: 14px;
  font-weight: 700;
  padding-bottom: 8px;
  margin-bottom: 10px;
  display: flex;
  align-items: center;
  justify-content: space-between;
}}
.col-presents .col-title {{
  color: #166534;
  border-bottom: 1px solid #bbf7d0;
}}
.col-teletravail .col-title {{
  color: #0e7490;
  border-bottom: 1px solid #a5f3fc;
}}
.col-conges .col-title {{
  color: #6b21a8;
  border-bottom: 1px solid #e9d5ff;
}}
.col-abs-activite .col-title {{
  color: #92400e;
  border-bottom: 1px solid #fde68a;
}}
.agent-list {{
  list-style: none;
  margin: 0;
  padding: 0;
  display: flex;
  flex-direction: column;
  gap: 6px;
}}
.agent-item {{
  padding: 6px 10px;
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 6px;
  font-size: 13px;
  color: #1e293b;
  display: flex;
  align-items: center;
  justify-content: space-between;
  line-height: 1.3;
}}
.agent-item-with-comm {{
  cursor: help;
  border-left: 3px solid #0284c7;
}}
.comm-dot {{
  color: #0284c7;
  font-size: 11px;
  font-weight: bold;
  margin-left: 6px;
}}
.empty-msg {{
  color: #94a3b8;
  font-style: italic;
  font-size: 12px;
  padding: 8px 0;
  text-align: center;
}}
</style>
</head>
<body>
<div class="sit-wrap">
  <div class="sit-header-card">
    <div class="nav-row">
      <div class="nav-controls">
        <button id="btn-prev-week" class="nav-btn" title="Reculer d'une semaine">« -7 j</button>
        <button id="btn-prev" class="nav-btn" title="Jour précédent">◀ Précédent</button>
        <button id="btn-today" class="nav-btn nav-btn-primary" title="Aller à la date courante">Aujourd'hui</button>
        <button id="btn-next" class="nav-btn" title="Jour suivant">Suivant ▶</button>
        <button id="btn-next-week" class="nav-btn" title="Avancer d'une semaine">+7 j »</button>
        <input type="date" id="date-picker" class="date-input" min="{min_date}" max="{max_date}" value="{default_date}">
      </div>
      <div id="kpi-container" class="kpi-row"></div>
    </div>
    <div class="date-banner">
      <div id="date-title" class="current-date-title"></div>
      <div id="extra-badges" style="display:flex; gap:8px; align-items:center;"></div>
    </div>
  </div>

  <div id="columns-grid" class="columns-grid">
    <div class="col-card col-presents">
      <div id="head-presents" class="col-title">🟢 Présents en service</div>
      <ul id="list-presents" class="agent-list"></ul>
    </div>
    <div class="col-card col-teletravail">
      <div id="head-teletravail" class="col-title">🔵 Télétravail</div>
      <ul id="list-teletravail" class="agent-list"></ul>
    </div>
    <div id="card-abs-activite" class="col-card col-abs-activite" style="display:none;">
      <div id="head-abs-activite" class="col-title">🟠 Activités (comptées absentes)</div>
      <ul id="list-abs-activite" class="agent-list"></ul>
    </div>
    <div class="col-card col-conges">
      <div id="head-conges" class="col-title">🟣 Congés et repos</div>
      <ul id="list-conges" class="agent-list"></ul>
    </div>
  </div>
</div>
""" )

s_open = "<script>"
s_close = "</script>"
js_code = f"""
var daysData = {json_data_str};
var allDates = {dates_json_str};
var hasActAbsConfig = {has_act_abs_json};
var curDate = "{default_date}";

function renderDay(isoStr) {{
  var d = daysData[isoStr];
  if (!d) return;
  curDate = isoStr;

  var picker = document.getElementById("date-picker");
  if (picker && picker.value !== isoStr) picker.value = isoStr;

  var titleEl = document.getElementById("date-title");
  if (titleEl) {{
    titleEl.textContent = "📅 " + d.label + " ";
    if (d.op) {{
      var badge = document.createElement("span");
      badge.className = "badge-op";
      badge.textContent = d.op;
      titleEl.appendChild(badge);
    }}
  }}

  var extraEl = document.getElementById("extra-badges");
  if (extraEl) {{
    extraEl.innerHTML = "";
    if (d.is_ferie) {{
      var bf = document.createElement("span");
      bf.className = "badge-ferie";
      bf.textContent = "🎉 Jour férié";
      extraEl.appendChild(bf);
    }}
    if (d.is_we) {{
      var bw = document.createElement("span");
      bw.className = "badge-we";
      bw.textContent = "🏖️ Week-end";
      extraEl.appendChild(bw);
    }}
    if (d.alerte_eff) {{
      var ba = document.createElement("span");
      ba.className = "badge-alerte-eff";
      ba.textContent = d.alerte_eff;
      extraEl.appendChild(ba);
    }}
  }}

  var absActList = Array.isArray(d.absents_activite) ? d.absents_activite : [];
  var showActAbs = hasActAbsConfig || absActList.length !== 0;

  var kpiEl = document.getElementById("kpi-container");
  if (kpiEl) {{
    kpiEl.innerHTML = "";
    var kp = document.createElement("div");
    kp.className = "kpi-badge kpi-presents";
    kp.textContent = "🟢 Présents : " + d.presents.length;
    kpiEl.appendChild(kp);

    var kt = document.createElement("div");
    kt.className = "kpi-badge kpi-teletravail";
    kt.textContent = "🔵 Télétravail : " + d.teletravail.length;
    kpiEl.appendChild(kt);

    if (showActAbs) {{
      var ka = document.createElement("div");
      ka.className = "kpi-badge kpi-abs-activite";
      ka.textContent = "🟠 Activités absentes : " + absActList.length;
      kpiEl.appendChild(ka);
    }}

    var kc = document.createElement("div");
    kc.className = "kpi-badge kpi-conges";
    kc.textContent = "🟣 Congés : " + d.conges_repos.length;
    kpiEl.appendChild(kc);

    var papList = Array.isArray(d.pap) ? d.pap : [];
    if (papList.length > 0) {{
      var papConfCount = 0;
      var papNoms = [];
      for (var pi = 0; pi !== papList.length; pi++) {{
        if (papList[pi].conflict) papConfCount += 1;
        papNoms.push(papList[pi].nom + (papList[pi].conflict ? " (⚠ conflit)" : ""));
      }}
      var kpap = document.createElement("div");
      kpap.className = "kpi-badge " + (papConfCount > 0 ? "kpi-pap-conflict" : "kpi-pap");
      kpap.textContent = (papConfCount > 0 ? "⚠ PAP : " : "🟢 PAP : ") + papList.length + "/2 — " + papNoms.join(", ");
      kpiEl.appendChild(kpap);
    }}
  }}

  var gridEl = document.getElementById("columns-grid");
  var cardActAbs = document.getElementById("card-abs-activite");
  if (gridEl) {{
    gridEl.classList.toggle("columns-grid-4", showActAbs);
  }}
  if (cardActAbs) {{
    cardActAbs.style.display = showActAbs ? "" : "none";
  }}

  function renderUl(listId, headId, baseTitle, items) {{
    var headEl = document.getElementById(headId);
    if (headEl) headEl.textContent = baseTitle + " (" + items.length + ")";
    var ulEl = document.getElementById(listId);
    if (!ulEl) return;
    ulEl.innerHTML = "";
    if (items.length === 0) {{
      var liEmpty = document.createElement("li");
      liEmpty.className = "empty-msg";
      liEmpty.textContent = "Aucun agent";
      ulEl.appendChild(liEmpty);
      return;
    }}
    for (var i = 0; i !== items.length; i++) {{
      var text = items[i][0];
      var comm = items[i][1];
      var li = document.createElement("li");
      li.className = comm ? "agent-item agent-item-with-comm" : "agent-item";
      if (comm) li.title = comm;

      var span = document.createElement("span");
      span.textContent = text;
      li.appendChild(span);

      if (comm) {{
        var dot = document.createElement("span");
        dot.className = "comm-dot";
        dot.title = comm;
        dot.textContent = "💬";
        li.appendChild(dot);
      }}
      ulEl.appendChild(li);
    }}
  }}

  renderUl("list-presents", "head-presents", "🟢 Présents en service", d.presents);
  renderUl("list-teletravail", "head-teletravail", "🔵 Télétravail", d.teletravail);
  if (showActAbs) {{
    renderUl("list-abs-activite", "head-abs-activite", "🟠 Activités (comptées absentes)", absActList);
  }}
  renderUl("list-conges", "head-conges", "🟣 Congés et repos", d.conges_repos);
}}

function changeDayByOffset(offset) {{
  var idx = allDates.indexOf(curDate);
  if (idx === -1) idx = 0;
  var nextIdx = idx + offset;
  if (nextIdx >= 0 && allDates.length > nextIdx) {{
    renderDay(allDates[nextIdx]);
  }}
}}

function attachListeners() {{
  var btnPrevWeek = document.getElementById("btn-prev-week");
  if (btnPrevWeek) btnPrevWeek.onclick = function() {{ changeDayByOffset(-7); }};

  var btnPrev = document.getElementById("btn-prev");
  if (btnPrev) btnPrev.onclick = function() {{ changeDayByOffset(-1); }};

  var btnNext = document.getElementById("btn-next");
  if (btnNext) btnNext.onclick = function() {{ changeDayByOffset(1); }};

  var btnNextWeek = document.getElementById("btn-next-week");
  if (btnNextWeek) btnNextWeek.onclick = function() {{ changeDayByOffset(7); }};

  var btnToday = document.getElementById("btn-today");
  if (btnToday) btnToday.onclick = function() {{
    var todayObj = new Date();
    var y = todayObj.getFullYear();
    var m = String(todayObj.getMonth() + 1).padStart(2, "0");
    var d = String(todayObj.getDate()).padStart(2, "0");
    var todayIso = y + "-" + m + "-" + d;
    if (daysData[todayIso]) {{
      renderDay(todayIso);
    }} else {{
      renderDay("{default_date}");
    }}
  }};

  var picker = document.getElementById("date-picker");
  if (picker) {{
    var handler = function(e) {{
      var val = (e && e.target) ? e.target.value : picker.value;
      if (daysData[val]) {{
        renderDay(val);
      }}
    }};
    picker.onchange = handler;
    picker.oninput = handler;
  }}
}}

attachListeners();
renderDay(curDate);
"""

html.append(f"{s_open}{js_code}{s_close}")
html.append("</body></html>")

return "".join(html)
'''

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
