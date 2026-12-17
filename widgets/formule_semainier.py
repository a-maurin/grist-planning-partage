# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
FORMULE_SEMAINIER_HTML = '''import json
import datetime

agent_code = $Code
agent_nom = str($Nom or "")
if not agent_code or agent_code == "TOUS" or not $Actif:
    _active_agents = [
        int(a.id)
        for a in Agents.lookupRecords(sort_by="Ordre_Affichage")
        if a.Actif and a.Code and a.Code != "TOUS" and a.Nom != "Tous les agents"
    ]
    _fallback_id = _active_agents[0] if _active_agents else 0
    _active_ids_json = json.dumps(_active_agents)
    _is_tous = not agent_code or agent_code == "TOUS"
    _is_tous_json = json.dumps(_is_tous)
    _msg_inactif = (
        "Votre fiche agent n'est pas active sur le planning 2027. Contactez un gestionnaire si besoin."
        if (agent_code and agent_code != "TOUS" and not $Actif)
        else "Chargement de votre semainier…"
    )
    _msg_inactif_json = json.dumps(_msg_inactif)
    _cur_id = int(rec.id)
    _s_open = chr(60) + "script" + chr(62)
    _s_close = chr(60) + "/script" + chr(62)
    _redir_js = f"""
(function() {{
  if (!window.grist) return;
  var curId = {_cur_id};
  var fallbackId = {_fallback_id};
  var activeIds = {_active_ids_json};
  var isTous = {_is_tous_json};
  var msgInactif = {_msg_inactif_json};
  var msgEl = document.getElementById("sem-redirect-msg");
  function goFallback() {{
    if (isTous && fallbackId && fallbackId !== curId) {{
      window.__userChosenAgent = fallbackId;
      window.grist.setCursorPos({{ rowId: fallbackId }});
    }} else if (msgEl) {{
      msgEl.textContent = isTous ? "Aucun agent actif disponible." : msgInactif;
    }}
  }}
  function loadRedirectTableData() {{
    if (window.grist.docApi && typeof window.grist.docApi.fetchTable === "function") {{
      return window.grist.docApi.fetchTable("Agents").catch(function() {{
        if (typeof window.grist.fetchSelectedTable === "function") {{
          return window.grist.fetchSelectedTable();
        }}
        return null;
      }});
    }}
    if (typeof window.grist.fetchSelectedTable === "function") {{
      return window.grist.fetchSelectedTable();
    }}
    return Promise.resolve(null);
  }}
  window.grist.ready();
  loadRedirectTableData().then(function(td) {{
    var rowIds = (td && Array.isArray(td.id)) ? td.id : [];
    var hasCode = td && Array.isArray(td.Code);
    var hasActif = td && Array.isArray(td.Actif);
    var visibleActive = 0;
    for (var k = 0; k < rowIds.length; k++) {{
      if (hasCode && td.Code[k] === "TOUS") continue;
      if (hasActif && td.Actif[k] === false) continue;
      visibleActive++;
    }}
    if (!isTous && visibleActive <= 1 && rowIds.length <= 1) {{
      if (msgEl) msgEl.textContent = msgInactif;
      return;
    }}
    if (isTous && rowIds.length <= 1 && visibleActive === 0) {{
      if (msgEl) msgEl.textContent = msgInactif;
      return;
    }}
    var estConn = (td && Array.isArray(td.Est_Connecte)) ? td.Est_Connecte : [];
    var connId = null;
    for (var i = 0; i < rowIds.length; i++) {{
      var cid = Number(rowIds[i]);
      if (estConn[i] === true && activeIds.indexOf(cid) !== -1) {{
        connId = cid;
        break;
      }}
    }}
    if (connId && connId !== curId) {{
      window.__userChosenAgent = connId;
      window.grist.setCursorPos({{ rowId: connId }});
      return;
    }}
    if (!window.grist.docApi || !window.grist.docApi.getAccessToken) {{
      goFallback();
      return;
    }}
    window.grist.docApi.getAccessToken({{ readOnly: true }}).then(function(tokenInfo) {{
      if (!tokenInfo || !tokenInfo.token || !tokenInfo.baseUrl) {{
        goFallback();
        return;
      }}
      var url = tokenInfo.baseUrl + "/tables/Agents/records?auth=" + encodeURIComponent(tokenInfo.token);
      fetch(url).then(function(res) {{ return res.json(); }}).then(function(data) {{
        var foundId = null;
        if (data && Array.isArray(data.records)) {{
          for (var j = 0; j < data.records.length; j++) {{
            var r = data.records[j];
            if (r && r.fields && r.fields.Est_Connecte === true && r.fields.Actif && r.fields.Code && r.fields.Code !== "TOUS") {{
              foundId = Number(r.id);
              break;
            }}
          }}
        }}
        var targetId = foundId || (isTous ? fallbackId : 0);
        if (targetId && targetId !== curId) {{
          window.__userChosenAgent = targetId;
          window.grist.setCursorPos({{ rowId: targetId }});
        }} else {{
          goFallback();
        }}
      }}).catch(goFallback);
    }}).catch(goFallback);
  }}).catch(goFallback);
}})();
"""
    return (
        '<div id="sem-redirect-msg" style="padding:16px;font-family:system-ui,-apple-system,sans-serif;font-size:13px;color:#475569;text-align:center;">Chargement de votre semainier…</div>'
        + f"{_s_open}{_redir_js}{_s_close}"
    )
pl_rows = Planning.lookupRecords(sort_by="Date")
ev_rows = []
for ev in Evenements_Collectifs.lookupRecords(sort_by="id"):
    if not ev.Date_Debut:
        continue
    concerne = bool(ev.Tout_Le_Service)
    if not concerne:
        cibles = ev.Agents_Concernes or []
        if "Tout le service" in cibles or agent_nom in cibles or agent_code in cibles:
            concerne = True
        elif hasattr(cibles, "Nom") and (agent_nom in cibles.Nom or agent_code in cibles.Code):
            concerne = True
    if concerne:
        ev_rows.append(ev)
dem_rows = Demandes_Periodes.lookupRecords(Code_Agent=agent_code, Est_Valide=True, sort_by="id")

# Indexation des commentaires des demandes pour cet agent
comments_map = {}
for d in dem_rows:
    comm = str(d.Commentaire or "").strip()
    if not comm:
        continue
    d_deb = d.Date_Debut
    d_fin = d.Date_Fin or d_deb
    if not d_deb:
        continue
    cr = getattr(d, "Creneau", "") or "Journée entière"
    m_motif = str(getattr(d, "Motif", "") or "").strip()
    cur_dt = d_deb
    one_day = datetime.timedelta(days=1)
    while cur_dt <= d_fin:
        if cur_dt not in comments_map:
            comments_map[cur_dt] = {}
        if cr == "Matin uniquement":
            comments_map[cur_dt]["Matin"] = (m_motif, comm)
        elif cr == "Après-midi uniquement":
            comments_map[cur_dt]["Après-midi"] = (m_motif, comm)
        else:
            comments_map[cur_dt]["Matin"] = (m_motif, comm)
            comments_map[cur_dt]["Après-midi"] = (m_motif, comm)
        cur_dt += one_day

COLOR_MAP = {
    "Repos": "background: #fff4e6; color: #d9480f; border-color: #ffd8a8;",
    "JF": "background: #d0ebff; color: #1864ab; border-color: #a5d8ff;",
    "RH": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "1/2 RH": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "JOP": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "1/2 JOP": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "RC": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "1/2 RC": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "REC": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "1/2 REC": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "RJOP": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "1/2 RJOP": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "RHN": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "1/2 RHN": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "JSOL": "background: #ffe8cc; color: #c2410c; border-color: #ffc078;",
    "TT_FLOT": "background: #c5f6fa; color: #0c8599; border-color: #66d9e8;",
    "1/2 TT_FLOT": "background: #c5f6fa; color: #0c8599; border-color: #66d9e8;",
    "RS": "background: #e9ecef; color: #495057; border-color: #ced4da;",
    "RCM": "background: #e9ecef; color: #495057; border-color: #ced4da;",
    "ST": "background: #d3f9d8; color: #2b8a3e; border-color: #8ce99a;",
    "DT": "background: #d3f9d8; color: #2b8a3e; border-color: #8ce99a;",
    "JFT": "background: #d3f9d8; color: #2b8a3e; border-color: #8ce99a;",
    "ASIE": "background: #fff3bf; color: #f08c00; border-color: #ffe066;",
    "ASEN": "background: #fff3bf; color: #f08c00; border-color: #ffe066;",
    "CA": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "1/2 CA": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "CAEX": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "1/2 CAEX": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "CAMA": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "1/2 CAMA": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "RTT": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "1/2 RTT": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "FRAC": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "1/2 FRAC": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "CET": "background: #f3d9fa; color: #862e9c; border-color: #e599f7;",
    "FORM": "background: #e8eaf6; color: #283593; border-color: #c5cae9;",
    "FORMATION": "background: #e8eaf6; color: #283593; border-color: #c5cae9;",
    "ASA": "background: #fce4ec; color: #ad1457; border-color: #f8bbd0;",
    "1/2 ASA": "background: #fce4ec; color: #ad1457; border-color: #f8bbd0;",
    "MO": "background: #ffebee; color: #b71c1c; border-color: #ffcdd2;",
    "1/2 MO": "background: #ffebee; color: #b71c1c; border-color: #ffcdd2;",
    "CM": "background: #ffebee; color: #b71c1c; border-color: #ffcdd2;",
    "CPAT": "background: #ffebee; color: #b71c1c; border-color: #ffcdd2;",
    "ADOP": "background: #ffebee; color: #b71c1c; border-color: #ffcdd2;",
    "TP": "background: #f1f5f9; color: #334155; border-color: #cbd5e1;",
    "1/2 TP": "background: #f1f5f9; color: #334155; border-color: #cbd5e1;"
}

weeks_dict = {}
days_abbr = ["Lun", "Mar", "Mer", "Jeu", "Ven", "Sam", "Dim"]
months_abbr = ["", "janv.", "févr.", "mars", "avr.", "mai", "juin", "juil.", "août", "sept.", "oct.", "nov.", "déc."]

today = TODAY()
if today and today.year == 2027:
    _iy, _iw, _ = today.isocalendar()
    if _iy < 2027 and today.month == 1:
        current_week_num = 0
    elif _iy > 2027 and today.month == 12:
        current_week_num = 52
    else:
        current_week_num = _iw
else:
    current_week_num = 0

def _norm_sem(val):
    u = " ".join(str(val or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

_ALIASES_SEM = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
}

act_abs_base = set()
types_abs_ids = set()
try:
    for t in Types_Evenements.lookupRecords():
        if bool(getattr(t, "Compte_Absent", False)):
            tid = getattr(t, "id", None)
            if tid is not None:
                types_abs_ids.add(tid)
            nom_n = _norm_sem(getattr(t, "Nom", ""))
            if nom_n:
                act_abs_base.add(nom_n)
                if nom_n in _ALIASES_SEM:
                    act_abs_base.add(_ALIASES_SEM[nom_n])
except Exception:
    pass

ev_abs_spans = []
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
                lbl_n = _norm_sem(raw_lbl)
                if lbl_n:
                    lbls.add(lbl_n)
                    if lbl_n in _ALIASES_SEM:
                        lbls.add(_ALIASES_SEM[lbl_n])
            if lbls:
                ev_abs_spans.append((d_deb, d_fin, lbls))
except Exception:
    pass

for r in pl_rows:
    dt = r.Date
    if not dt:
        continue
    iso_year, iso_week, iso_day = dt.isocalendar()
    if iso_year < 2027 and dt.month == 1:
        iso_week = 0
    elif iso_year > 2027 and dt.month == 12:
        iso_week = 52

    ea = json.loads(r.Etat_Agents) if r.Etat_Agents else {}
    slots = ea.get(agent_code, ["", ""])
    m = str(slots[0] or "").strip()
    am = str(slots[1] or "").strip()

    c_info = comments_map.get(dt)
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

    ops_m = []
    ops_am = []
    for ev in ev_rows:
        if ev.Date_Debut <= dt <= (ev.Date_Fin or ev.Date_Debut):
            t_ev = str(ev.Intitule or getattr(ev.Type_Evenement, "Nom", ev.Type_Evenement) or "").strip()
            if not t_ev:
                continue
            cr_ev = str(getattr(ev, "Creneau", "") or "Journée entière").strip()
            if cr_ev != "Après-midi uniquement" and t_ev not in ops_m:
                ops_m.append(t_ev)
            if cr_ev != "Matin uniquement" and t_ev not in ops_am:
                ops_am.append(t_ev)

    day_act_abs_ev = set()
    for d_deb, d_fin, lbls in ev_abs_spans:
        if d_deb <= dt <= d_fin:
            day_act_abs_ev.update(lbls)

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
    is_pap = agent_code in pap_codes
    _pap_abs_base = {
        "REPOS", "JF", "RH", "RC", "REC", "RJOP", "RHN", "JSOL", "JOP",
        "CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "ASA", "MO", "CM", "CPAT", "ADOP", "TP", "TT_FLOT",
    }
    def _is_pap_bad(v):
        nv = _norm_sem(str(v or "").replace("1/2", ""))
        if not nv or nv in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
            return False
        return nv in _pap_abs_base or nv in act_abs_base or nv in day_act_abs_ev
    is_pap_conflict = is_pap and (_is_pap_bad(m) or _is_pap_bad(am))

    day_info = {
        "date_str": f"{dt.year:04d}-{dt.month:02d}-{dt.day:02d}",
        "label": f"{days_abbr[iso_day - 1]} {dt.day} {months_abbr[dt.month]}",
        "day_num": dt.day,
        "is_today": (dt == today),
        "is_we": (iso_day >= 6 or bool(r.Est_Ferie)),
        "is_pap": is_pap,
        "is_pap_conflict": is_pap_conflict,
        "matin": m,
        "aprem": am,
        "comm_m": comm_m,
        "comm_am": comm_am,
        "ops": ", ".join(ops_m) if ops_m else "",
        "ops_m": ", ".join(ops_m) if ops_m else "",
        "ops_am": ", ".join(ops_am) if ops_am else "",
        "act_abs_labels": sorted(day_act_abs_ev),
    }

    if iso_week not in weeks_dict:
        weeks_dict[iso_week] = []
    weeks_dict[iso_week].append(day_info)

weeks_data_json = json.dumps(weeks_dict)
act_abs_json = json.dumps(sorted(act_abs_base))

html = []
html.append("""<style>
* { box-sizing: border-box; }
body { margin: 0; padding: 12px; font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif; font-size: 12px; background: #f8fafc; color: #1e293b; }
.sem-wrap { max-width: 1000px; margin: 0 auto; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; box-shadow: 0 1px 3px rgba(0,0,0,0.06); padding: 16px; }
.sem-header { display: flex; align-items: center; justify-content: space-between; border-bottom: 2px solid #e2e8f0; padding-bottom: 12px; margin-bottom: 14px; flex-wrap: wrap; gap: 8px; }
.sem-agent-info { font-size: 14px; font-weight: 700; color: #0f172a; display: flex; align-items: center; gap: 8px; flex-wrap: wrap; }
.select-agent { border: 1px solid #cbd5e1; border-radius: 4px; padding: 4px 8px; font-size: 12px; font-weight: 700; color: #0f172a; background: #ffffff; cursor: pointer; max-width: 280px; }
.select-agent:focus { outline: none; border-color: #0284c7; box-shadow: 0 0 0 2px rgba(2, 132, 199, 0.15); }
.btn-my-profile { background: #f0fdf4; border: 1px solid #bbf7d0; color: #166534; border-radius: 4px; padding: 4px 8px; font-size: 11px; font-weight: 600; cursor: pointer; transition: all 0.15s ease; }
.btn-my-profile:hover { background: #dcfce7; border-color: #86efac; }
.badge-agent { font-size: 11px; font-weight: 600; padding: 2px 7px; border-radius: 4px; background: #e0f2fe; color: #0369a1; }
.sem-nav-controls { display: flex; align-items: center; gap: 6px; }
.btn-nav { background: #ffffff; border: 1px solid #cbd5e1; border-radius: 4px; padding: 5px 10px; font-size: 12px; font-weight: 600; color: #334155; cursor: pointer; transition: all 0.15s ease; }
.btn-nav:hover { background: #f1f5f9; border-color: #94a3b8; }
.btn-today-sem { background: #0284c7; color: #ffffff; border: none; border-radius: 4px; padding: 5px 12px; font-size: 12px; font-weight: 600; cursor: pointer; }
.btn-today-sem:hover { background: #0369a1; }
.select-sem { border: 1px solid #cbd5e1; border-radius: 4px; padding: 5px 8px; font-size: 12px; font-weight: 600; color: #334155; background: #ffffff; cursor: pointer; }
.sem-days-grid { display: grid; grid-template-columns: repeat(7, 1fr); gap: 8px; margin-bottom: 14px; }
.day-card { border: 1px solid #e2e8f0; border-radius: 6px; background: #ffffff; overflow: hidden; display: flex; flex-direction: column; transition: box-shadow 0.15s ease; }
.day-card:hover { box-shadow: 0 2px 6px rgba(0,0,0,0.08); }
.day-card.card-today { border: 2px solid #0284c7; box-shadow: 0 0 0 1px #0284c7; }
.day-card.card-we { background: #f8fafc; }
.day-card.card-pap { border-color: #20c997; background: #f4fdf9; }
.pap-pill { display: inline-block; margin-top: 2px; padding: 1px 6px; border-radius: 999px; font-size: 9px; font-weight: 700; background: #c3fae8; color: #087f5b; border: 1px solid #63e6be; }
.pap-pill-conflict { display: inline-block; margin-top: 2px; padding: 1px 6px; border-radius: 999px; font-size: 9px; font-weight: 700; background: #ffe8cc; color: #b45309; border: 1px solid #fd7e14; }
.day-head { padding: 6px 4px; font-size: 11px; font-weight: 700; text-align: center; border-bottom: 1px solid #e2e8f0; background: #f1f5f9; color: #334155; }
.day-card.card-today .day-head { background: #e0f2fe; color: #0284c7; }
.day-slots { padding: 6px; display: flex; flex-direction: column; gap: 6px; flex: 1; }
.slot-box { border-radius: 4px; padding: 6px 8px; text-align: center; border: 1px solid transparent; font-weight: 600; font-size: 11px; transition: transform 0.1s ease; }
.slot-label { font-size: 9px; text-transform: uppercase; letter-spacing: 0.5px; opacity: 0.75; margin-bottom: 2px; }
.slot-val { font-size: 11px; font-weight: 700; }
.slot-present { background: #f8fafc; color: #64748b; border-color: #e2e8f0; }
.sem-summary-bar { background: #f8fafc; border: 1px solid #e2e8f0; border-radius: 6px; padding: 10px 14px; font-size: 12px; display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 8px; }
.summary-item { font-weight: 700; }
.sem-action-bar { margin-top: 10px; display: flex; justify-content: flex-end; align-items: center; gap: 8px; }
@media (max-width: 760px) {
  body { padding: 8px; }
  .sem-wrap { padding: 12px; }
  .sem-days-grid { grid-template-columns: repeat(auto-fit, minmax(115px, 1fr)); gap: 6px; }
}
</style>""")

agent_nom = str($Nom or "")
agent_brigade = str($Brigade or "")
cur_agent_id = int(rec.id)

agents_lookup = Agents.lookupRecords(sort_by="Nom")
all_agents_data = [
    {"id": int(a.id), "nom": str(a.Nom or ""), "code": str(a.Code or ""), "brigade": str(a.Brigade or "")}
    for a in agents_lookup
    if a.Nom and a.Nom != "Tous les agents" and a.Actif
]
all_agents_json = json.dumps(all_agents_data)

html.append(f"""<div id="sem-loading-veil" style="max-width: 1000px; margin: 0 auto; background: #ffffff; border: 1px solid #cbd5e1; border-radius: 8px; padding: 28px 16px; text-align: center; color: #475569; font-size: 13px; display: none;">Chargement de votre espace…</div>
<div class="sem-wrap" id="sem-wrap-main">
  <div class="sem-header">
    <div class="sem-agent-info" id="sem-agent-container">
      <span>👤 {agent_nom}</span>
      <span class="badge-agent">{agent_brigade}</span>
    </div>
    <div class="sem-nav-controls">
      <button class="btn-nav" id="sem-prev">◀ Précédente</button>
      <select class="select-sem" id="sem-select"></select>
      <button class="btn-nav" id="sem-next">Suivante ▶</button>
      <button class="btn-today-sem" id="sem-today">🎯 Aujourd'hui</button>
    </div>
  </div>
  <div class="sem-days-grid" id="sem-grid"></div>
  <div class="sem-summary-bar" id="sem-summary"></div>
  <div class="sem-action-bar">
    <span style="color: #64748b; font-size: 11px; margin-right: auto;">💡 Pour déclarer un congé ou une mission, utilisez la page « 📝 Déclarer une activité ou un congé » ; consultez ou modifiez vos saisies dans « 📋 Mes saisies 2027 » à droite.</span>
  </div>
</div>
""")

s_open = chr(60) + "script" + chr(62)
s_close = chr(60) + "/script" + chr(62)

js_code = f"""
var semWrapEl = document.getElementById("sem-wrap-main");
var semVeilEl = document.getElementById("sem-loading-veil");
function showSemainierContent() {{
  window.__semIdentityResolved = true;
  if (semVeilEl) semVeilEl.style.display = "none";
  if (semWrapEl) semWrapEl.style.display = "block";
}}
if (!window.__semIdentityResolved && window.grist) {{
  if (semWrapEl) semWrapEl.style.display = "none";
  if (semVeilEl) semVeilEl.style.display = "block";
  setTimeout(showSemainierContent, 1500);
}}

var weeksData = {weeks_data_json};
var actAbsList = {act_abs_json};
var actAbsSet = {{}};
for (var ai = 0; ai !== actAbsList.length; ai++) {{
  actAbsSet[actAbsList[ai]] = true;
}}
function normSemAct(val) {{
  var u = String(val || "").toUpperCase().split(" ").filter(Boolean).join(" ");
  return u.replace(/[ÉÈÊË]/g, "E").replace(/[ÀÂ]/g, "A").replace(/[ÎÏ]/g, "I").replace(/Ô/g, "O").replace(/[ÙÛ]/g, "U").replace(/Ç/g, "C");
}}
var colorMap = {json.dumps(COLOR_MAP)};
var curWeek = {current_week_num};

var sel = document.getElementById("sem-select");
if (sel) {{
  var weekKeys = Object.keys(weeksData).map(Number).sort(function(a, b) {{ return a - b; }});
  for (var i = 0; i < weekKeys.length; i++) {{
    var wNum = weekKeys[i];
    var days = weeksData[wNum] || [];
    var opt = document.createElement("option");
    opt.value = wNum;
    var dStart = days.length > 0 ? days[0].label : "";
    var dEnd = days.length > 0 ? days[days.length - 1].label : "";
    opt.text = (wNum === 0 ? "Début janv. (" : "Semaine " + wNum + " (") + dStart + " au " + dEnd + ")";
    if (wNum === curWeek) opt.selected = true;
    sel.appendChild(opt);
  }}
  sel.addEventListener("change", function() {{
    curWeek = Number(this.value);
    renderWeek(curWeek);
  }});
}}

function createSlotBox(slotText, slotName, opsText, commText) {{
  var box = document.createElement("div");
  box.className = "slot-box";

  var lbl = document.createElement("div");
  lbl.className = "slot-label";
  lbl.textContent = slotName;
  box.appendChild(lbl);

  var val = document.createElement("div");
  val.className = "slot-val";

  if (!slotText) {{
    if (opsText) {{
      box.className = "slot-box slot-present";
      box.style.background = "#e0e7ff";
      box.style.color = "#3730a3";
      box.style.borderColor = "#c7d2fe";
      box.title = opsText;
      val.textContent = opsText;
    }} else {{
      box.className = "slot-box slot-present";
      val.textContent = "Présent";
    }}
  }} else {{
    var u = slotText.toUpperCase();
    var st = colorMap[u];
    if (st) {{
      box.style.cssText = st;
    }} else {{
      box.style.background = "#f1f5f9";
      box.style.color = "#334155";
      box.style.borderColor = "#cbd5e1";
    }}
    if (commText) {{
      box.title = commText;
      box.style.cursor = "help";
    }}
    val.textContent = slotText;
  }}
  box.appendChild(val);
  return box;
}}

function renderWeek(wNum) {{
  var grid = document.getElementById("sem-grid");
  var sumBar = document.getElementById("sem-summary");
  var days = weeksData[wNum] || [];
  if (!grid || days.length === 0) return;

  grid.innerHTML = "";
  var nbPresents = 0;
  var nbRepos = 0;
  var nbConges = 0;
  var nbActAbs = 0;

  for (var i = 0; i < days.length; i++) {{
    var d = days[i];
    var card = document.createElement("div");
    card.className = "day-card" + (d.is_today ? " card-today" : "") + (d.is_we ? " card-we" : "") + (d.is_pap ? " card-pap" : "");

    var head = document.createElement("div");
    head.className = "day-head";
    head.textContent = d.label;
    if (d.is_today) {{
      var dot = document.createElement("span");
      dot.style.color = "#0284c7";
      dot.textContent = " ●";
      head.appendChild(dot);
    }}
    if (d.is_pap) {{
      var papEl = document.createElement("div");
      papEl.className = d.is_pap_conflict ? "pap-pill-conflict" : "pap-pill";
      papEl.textContent = d.is_pap_conflict ? "⚠ PAP / conflit" : "PAP";
      head.appendChild(papEl);
    }}
    card.appendChild(head);

    var slots = document.createElement("div");
    slots.className = "day-slots";
    slots.appendChild(createSlotBox(d.matin, "Matin", d.ops_m !== undefined ? d.ops_m : d.ops, d.comm_m));
    slots.appendChild(createSlotBox(d.aprem, "Après-midi", d.ops_am !== undefined ? d.ops_am : d.ops, d.comm_am));
    card.appendChild(slots);

    grid.appendChild(card);

    [d.matin, d.aprem].forEach(function(val) {{
      var v = (val || "").toUpperCase().trim();
      var clean = v.replace("1/2 ", "").trim();
      var normClean = normSemAct(clean);
      var evAbs = Array.isArray(d.act_abs_labels) ? d.act_abs_labels : [];
      if (!clean) nbPresents += 0.5;
      else if (clean === "REPOS" || clean === "RH" || clean === "JF" || clean === "JOP" || clean === "RC" || clean === "REC" || clean === "RJOP" || clean === "RHN" || clean === "JSOL" || clean === "TP") nbRepos += 0.5;
      else if (clean === "CA" || clean === "CAEX" || clean === "CAMA" || clean === "FRAC" || clean === "CET" || clean === "RTT" || clean === "ASA" || clean === "MO" || clean === "CM" || clean === "CPAT" || clean === "ADOP") nbConges += 0.5;
      else if (actAbsSet[normClean] || evAbs.indexOf(normClean) !== -1) nbActAbs += 0.5;
      else nbPresents += 0.5;
    }});
  }}

  if (sumBar) {{
    sumBar.innerHTML = "";
    var bilDiv = document.createElement("div");
    var strong = document.createElement("strong");
    strong.textContent = "Bilan hebdomadaire : ";
    bilDiv.appendChild(strong);

    var sPres = document.createElement("span");
    sPres.className = "summary-item";
    sPres.style.cssText = "color:#166534; font-weight:600;";
    sPres.textContent = "Présence / missions : " + nbPresents + " j | ";
    bilDiv.appendChild(sPres);

    var sRep = document.createElement("span");
    sRep.className = "summary-item";
    sRep.style.cssText = "color:#c2410c; font-weight:600;";
    sRep.textContent = "Repos / fériés : " + nbRepos + " j | ";
    bilDiv.appendChild(sRep);

    var sCong = document.createElement("span");
    sCong.className = "summary-item";
    sCong.style.cssText = "color:#7e22ce; font-weight:600;";
    sCong.textContent = "Congés : " + nbConges + " j";
    bilDiv.appendChild(sCong);

    if (nbActAbs !== 0) {{
      var sActAbs = document.createElement("span");
      sActAbs.className = "summary-item";
      sActAbs.style.cssText = "color:#b45309; font-weight:600;";
      sActAbs.textContent = " | Activités absentes : " + nbActAbs + " j";
      bilDiv.appendChild(sActAbs);
    }}

    var wDiv = document.createElement("div");
    wDiv.textContent = wNum === 0 ? "Début janvier 2027" : ("Semaine " + wNum + " / 52");

    sumBar.appendChild(bilDiv);
    sumBar.appendChild(wDiv);
  }}
  if (sel) sel.value = wNum;
}}

renderWeek(curWeek);

var weekKeysSorted = Object.keys(weeksData).map(Number).sort(function(a, b) {{ return a - b; }});

var bPrev = document.getElementById("sem-prev");
if (bPrev) bPrev.addEventListener("click", function() {{
  var idx = weekKeysSorted.indexOf(curWeek);
  if (idx > 0) {{ curWeek = weekKeysSorted[idx - 1]; renderWeek(curWeek); }}
}});

var bNext = document.getElementById("sem-next");
if (bNext) bNext.addEventListener("click", function() {{
  var idx = weekKeysSorted.indexOf(curWeek);
  if (idx >= 0 && weekKeysSorted.length - 1 > idx) {{ curWeek = weekKeysSorted[idx + 1]; renderWeek(curWeek); }}
}});

var bToday = document.getElementById("sem-today");
if (bToday) bToday.addEventListener("click", function() {{
  curWeek = {current_week_num};
  renderWeek(curWeek);
}});

var allAgents = {all_agents_json};

function findConnectedIdInTableData(tableData) {{
  if (!tableData || !Array.isArray(tableData.id) || !Array.isArray(tableData.Est_Connecte)) {{
    return null;
  }}
  for (var i = 0; i < tableData.id.length; i++) {{
    if (tableData.Est_Connecte[i] === true) {{
      var cid = Number(tableData.id[i]);
      if (allAgents.some(function(a) {{ return a.id === cid; }})) {{
        return cid;
      }}
    }}
  }}
  return null;
}}

function countVisibleAgents(tableData) {{
  if (!tableData || !Array.isArray(tableData.id)) return 0;
  var hasCode = Array.isArray(tableData.Code);
  var hasActif = Array.isArray(tableData.Actif);
  var count = 0;
  for (var i = 0; i < tableData.id.length; i++) {{
    if (hasCode && tableData.Code[i] === "TOUS") continue;
    if (hasActif && tableData.Actif[i] === false) continue;
    count++;
  }}
  return count;
}}

function loadAgentsTableData() {{
  if (window.grist && window.grist.docApi && typeof window.grist.docApi.fetchTable === "function") {{
    return window.grist.docApi.fetchTable("Agents").catch(function() {{
      if (typeof window.grist.fetchSelectedTable === "function") {{
        return window.grist.fetchSelectedTable();
      }}
      return null;
    }});
  }}
  if (window.grist && typeof window.grist.fetchSelectedTable === "function") {{
    return window.grist.fetchSelectedTable();
  }}
  return Promise.resolve(null);
}}

function getConnectedAgentId(preloadedTableData) {{
  var fromSelected = findConnectedIdInTableData(preloadedTableData);
  if (fromSelected !== null) {{
    return Promise.resolve(fromSelected);
  }}
  return new Promise(function(resolve) {{
    if (!window.grist || !window.grist.docApi || !window.grist.docApi.getAccessToken) {{
      return resolve(null);
    }}
    window.grist.docApi.getAccessToken({{ readOnly: true }}).then(function(tokenInfo) {{
      if (!tokenInfo || !tokenInfo.token || !tokenInfo.baseUrl) {{
        return resolve(null);
      }}
      var url = tokenInfo.baseUrl + "/tables/Agents/records?auth=" + encodeURIComponent(tokenInfo.token);
      fetch(url).then(function(res) {{
        return res.json();
      }}).then(function(data) {{
        if (data && data.records) {{
          for (var i = 0; i < data.records.length; i++) {{
            var rec = data.records[i];
            if (rec && rec.fields && rec.fields.Est_Connecte === true && rec.fields.Actif !== false && rec.fields.Code !== "TOUS") {{
              return resolve(Number(rec.id));
            }}
          }}
        }}
        resolve(null);
      }}).catch(function() {{
        resolve(null);
      }});
    }}).catch(function() {{
      resolve(null);
    }});
  }});
}}

function initManagerSelector(preloadedTableData) {{
  getConnectedAgentId(preloadedTableData).then(function(connId) {{
    var connectedAgent = connId ? allAgents.find(function(a) {{ return a.id === connId; }}) : null;
    var curValid = allAgents.some(function(a) {{ return a.id === {cur_agent_id}; }});

    if (!window.__userChosenAgent) {{
      if (connectedAgent && {cur_agent_id} !== connectedAgent.id) {{
        window.__userChosenAgent = connectedAgent.id;
        window.grist.setCursorPos({{ rowId: connectedAgent.id }});
        return;
      }}
      if (!curValid && allAgents.length > 0) {{
        window.__userChosenAgent = allAgents[0].id;
        window.grist.setCursorPos({{ rowId: allAgents[0].id }});
        return;
      }}
    }}

    var SYNC_CHANNEL = "planning_mon_espace_agent_sync";
    var SYNC_STORAGE_KEY = "planning_mon_espace_agent_sync_msg";

    function broadcastAgentSelection(agentObj) {{
      if (!agentObj || !agentObj.nom) return;
      var payload = {{
        source: "semainier",
        agentId: agentObj.id,
        agentNom: agentObj.nom,
        ts: Date.now()
      }};
      window.__semLastSyncKey = payload.source + "|" + payload.agentNom + "|" + payload.ts;
      try {{
        if (window.__semSyncChan) {{
          window.__semSyncChan.postMessage(payload);
        }} else if (typeof BroadcastChannel === "function") {{
          var chTmp = new BroadcastChannel(SYNC_CHANNEL);
          chTmp.postMessage(payload);
          chTmp.close();
        }}
      }} catch (e) {{}}
      try {{
        if (window.localStorage) {{
          window.localStorage.setItem(SYNC_STORAGE_KEY, JSON.stringify(payload));
        }}
      }} catch (e) {{}}
    }}

    function handleIncomingSync(msg) {{
      if (!msg || msg.source !== "mes_saisies" || !msg.agentNom) return;
      var syncKey = msg.source + "|" + msg.agentNom + "|" + (msg.ts || "");
      if (window.__semLastSyncKey === syncKey) return;
      window.__semLastSyncKey = syncKey;
      var target = allAgents.find(function(a) {{ return a.nom === msg.agentNom; }});
      if (target && target.id !== {cur_agent_id}) {{
        window.__userChosenAgent = target.id;
        window.grist.setCursorPos({{ rowId: target.id }});
      }}
    }}

    try {{
      if (window.__semSyncChan && typeof window.__semSyncChan.close === "function") {{
        window.__semSyncChan.close();
      }}
      if (typeof BroadcastChannel === "function") {{
        window.__semSyncChan = new BroadcastChannel(SYNC_CHANNEL);
        window.__semSyncChan.onmessage = function(ev) {{
          handleIncomingSync(ev && ev.data ? ev.data : null);
        }};
      }}
    }} catch (e) {{}}

    try {{
      if (window.__semStorageHandler) {{
        window.removeEventListener("storage", window.__semStorageHandler);
      }}
      window.__semStorageHandler = function(ev) {{
        if (!ev || ev.key !== SYNC_STORAGE_KEY || !ev.newValue) return;
        try {{
          handleIncomingSync(JSON.parse(ev.newValue));
        }} catch (err) {{}}
      }};
      window.addEventListener("storage", window.__semStorageHandler);
    }} catch (e) {{}}

    var container = document.getElementById("sem-agent-container");
    if (!container) {{
      showSemainierContent();
      return;
    }}
    container.innerHTML = "";

    var iconSpan = document.createElement("span");
    iconSpan.textContent = "👤";
    container.appendChild(iconSpan);

    var selAgent = document.createElement("select");
    selAgent.className = "select-agent";
    selAgent.id = "agent-select";

    if (connectedAgent) {{
      var optMe = document.createElement("option");
      optMe.value = connectedAgent.id;
      optMe.textContent = "★ Mon espace (" + connectedAgent.nom + ")";
      if (connectedAgent.id === {cur_agent_id}) {{
        optMe.selected = true;
      }}
      selAgent.appendChild(optMe);
    }}

    var otherAgents = allAgents.filter(function(a) {{
      return !connectedAgent || a.id !== connectedAgent.id;
    }}).sort(function(a, b) {{
      return (a.nom || "").localeCompare(b.nom || "");
    }});

    for (var j = 0; j < otherAgents.length; j++) {{
      var ag = otherAgents[j];
      var opt = document.createElement("option");
      opt.value = ag.id;
      var bText = ag.brigade ? " (" + ag.brigade + ")" : "";
      opt.textContent = ag.nom + bText;
      if (ag.id === {cur_agent_id}) {{
        opt.selected = true;
      }}
      selAgent.appendChild(opt);
    }}

    selAgent.addEventListener("change", function() {{
      var chosenId = Number(this.value);
      window.__userChosenAgent = chosenId;
      var chosenObj = allAgents.find(function(a) {{ return a.id === chosenId; }});
      if (chosenObj) broadcastAgentSelection(chosenObj);
      window.grist.setCursorPos({{ rowId: chosenId }});
    }});
    container.appendChild(selAgent);

    var curAg = allAgents.find(function(a) {{ return a.id === {cur_agent_id}; }});
    var curBrig = curAg ? curAg.brigade : "{agent_brigade}";
    if (curBrig) {{
      var badge = document.createElement("span");
      badge.className = "badge-agent";
      badge.textContent = curBrig;
      container.appendChild(badge);
    }}

    if (connectedAgent && {cur_agent_id} !== connectedAgent.id) {{
      var btnMe = document.createElement("button");
      btnMe.className = "btn-my-profile";
      btnMe.textContent = "Mon profil";
      btnMe.title = "Revenir à mon propre semainier";
      btnMe.addEventListener("click", function() {{
        window.__userChosenAgent = connectedAgent.id;
        broadcastAgentSelection(connectedAgent);
        window.grist.setCursorPos({{ rowId: connectedAgent.id }});
      }});
      container.appendChild(btnMe);
    }}

    showSemainierContent();
  }}).catch(function() {{
    showSemainierContent();
  }});
}}

if (window.grist) {{
  window.grist.ready();
  loadAgentsTableData().then(function(tableData) {{
    if (countVisibleAgents(tableData) <= 1) {{
      showSemainierContent();
      return;
    }}
    initManagerSelector(tableData);
  }}).catch(function() {{
    showSemainierContent();
  }});
}}
"""

html.append(f"{s_open}{js_code}{s_close}")

return "".join(html)'''
