# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Configuration idempotente des colonnes, choix et formules réactives du planning partagé Grist.

Ce script configure :
1. Les formules de la table Planning (Jour, Est_Ferie, Operations, Etat_Agents,
   Effectifs_Presents, Effectifs_Par_Site en JSON multi-sites et Alerte_effectifs) ;
2. La synchronisation dynamique Compte_Absent entre Types_Evenements et Referentiel_Codes ;
3. Les compteurs annuels de Synthese (lus directement depuis Planning.Etat_Agents) ;
4. Les colonnes de choix, validations, alertes anti-chevauchement et audit sur Demandes_Periodes ;
5. Les rythmes de travail, temps partiel récurrent et déclencheurs sur Agents.
"""

import json
import requests

from config import (
    DOC_ID,
    SITES_NOMS,
    TABLE_PLANNING,
    TABLE_SYNTHESE,
    get_grist_credentials,
    verifier_reponse_grist,
)

REQUEST_TIMEOUT = 20

RYTHMES_CHOICES = [
    "5 jours (temps plein classique)",
    "4,5 jours (1/2 repos par semaine)",
    "4,5 jours (1 repos toutes les deux semaines)",
    "4 jours (1 repos par semaine)",
]
JOURS_CHOICES = ["Lundi", "Mardi", "Mercredi", "Jeudi", "Vendredi"]
CRENEAUX_JOP_CHOICES = ["Journée entière", "Matin", "Après-midi"]
STATUTS_RYTHME_CHOICES = ["Validé", "En attente", "Refusé"]
QUOTITES_CHOICES = ["100 %", "90 %", "80 %", "70 %", "60 %", "50 %"]
CRENEAUX_DEMANDE_CHOICES = ["Journée entière", "Matin uniquement", "Après-midi uniquement"]
STATUTS_VALIDATION_CHOICES = ["En attente", "Validée", "Refusée"]
TYPES_DEMANDE_CHOICES = ["Congé", "WE / Férié", "Activité"]
MOTIFS_CONGE_CHOICES = [
    "Case vide", "CA", "CAEX", "CAMA", "FRAC", "CET",
    "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL",
    "TT_FLOT", "ASA", "MO", "CM", "CPAT", "ADOP", "TP", "FORM",
]

MOTIFS_CONGE_CHOICE_OPTIONS = {
    "Case vide": {"fillColor": "#F1F5F9", "textColor": "#334155"},
    "CA": {"fillColor": "#AB47BC", "textColor": "#FFFFFF"},
    "CAEX": {"fillColor": "#AB47BC", "textColor": "#FFFFFF"},
    "CAMA": {"fillColor": "#AB47BC", "textColor": "#FFFFFF"},
    "FRAC": {"fillColor": "#AB47BC", "textColor": "#FFFFFF"},
    "CET": {"fillColor": "#AB47BC", "textColor": "#FFFFFF"},
    "RTT": {"fillColor": "#8E24AA", "textColor": "#FFFFFF"},
    "RH": {"fillColor": "#FFA726", "textColor": "#000000"},
    "JOP": {"fillColor": "#FF9800", "textColor": "#000000"},
    "RC": {"fillColor": "#FFA726", "textColor": "#000000"},
    "REC": {"fillColor": "#FFA726", "textColor": "#000000"},
    "RJOP": {"fillColor": "#FF9800", "textColor": "#000000"},
    "RHN": {"fillColor": "#FFA726", "textColor": "#000000"},
    "JSOL": {"fillColor": "#FFA726", "textColor": "#000000"},
    "TT_FLOT": {"fillColor": "#00BCD4", "textColor": "#000000"},
    "ASA": {"fillColor": "#EC407A", "textColor": "#FFFFFF"},
    "MO": {"fillColor": "#D32F2F", "textColor": "#FFFFFF"},
    "CM": {"fillColor": "#D32F2F", "textColor": "#FFFFFF"},
    "CPAT": {"fillColor": "#D32F2F", "textColor": "#FFFFFF"},
    "ADOP": {"fillColor": "#D32F2F", "textColor": "#FFFFFF"},
    "TP": {"fillColor": "#64748B", "textColor": "#FFFFFF"},
    "FORM": {"fillColor": "#3F51B5", "textColor": "#FFFFFF"},
}

COL_COMPTE_ABSENT_DESCRIPTION = (
    "Si cochée, les agents indiquant cette activité (ou rattachés à un événement collectif de ce type) "
    "sont décomptés des effectifs présents tout en restant en déclaration directe sans validation des congés."
)

FORMULE_JOUR = (
    "['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'][$Date.weekday()] "
    "if $Date else ''"
)

FORMULE_EST_FERIE = "bool($Date and Jours_Feries.lookupOne(Date=$Date))"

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
        suffix = " [M]" if creneau == "Matin uniquement" else (" [AM]" if creneau == "Après-midi uniquement" else "")
        label = (base_label + suffix).strip()
        if label and label not in res:
            res.append(label)

return " / ".join(res)"""

FORMULE_REFERENTIEL_COMPTE_ABSENT = """if $Categorie in ("Absence", "Férié"):
    return True

def _norm(s):
    u = " ".join(str(s or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

code_norm = _norm(str($Code or "").upper().replace("1/2", ""))
if not code_norm:
    return False
aliases = {
    "FORM": "FORMATION",
    "RS": "REUNION DE SERVICE",
}
cible = aliases.get(code_norm, code_norm)
try:
    for t in Types_Evenements.all:
        if bool(getattr(t, "Compte_Absent", False)):
            nom = _norm(getattr(t, "Nom", ""))
            if nom in (code_norm, cible):
                return True
except Exception:
    pass
return False"""

FORMULE_ETAT_AGENTS = """import json
jour = $Date
if not jour:
    return "{}"

est_we = (jour.weekday() >= 5)
est_jf = bool($Est_Ferie)
jour_nom = $Jour or ['Lundi', 'Mardi', 'Mercredi', 'Jeudi', 'Vendredi', 'Samedi', 'Dimanche'][jour.weekday()]
sans_we = {"ASEN", "ASIE", "ST", "DT", "JFT"}
demi_codes = {"CA", "CAEX", "CAMA", "FRAC", "RTT", "RH", "RC", "JOP", "RJOP", "REC", "RHN", "TT_FLOT", "ASA", "MO", "TP"}
conges_preservant_jop = {"CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA"}
demis_creneaux = {"Matin uniquement", "Après-midi uniquement"}

demandes_par_agent = {}
for d in Demandes_Periodes.lookupRecords(Est_Valide=True, order_by="-id"):
    d_deb = d.Date_Debut
    if d_deb and d_deb <= jour and jour <= (d.Date_Fin or d_deb):
        motif_up = str(d.Motif or "").strip().upper()
        if (est_we or est_jf) and not d.Inclure_WE_Feries and motif_up not in sans_we:
            continue
        demandes_par_agent.setdefault(d.Code_Agent, []).append(d)

evs_jour = [
    ev for ev in Evenements_Collectifs.lookupRecords(order_by="-id")
    if ev.Date_Debut and ev.Date_Debut <= jour and jour <= (ev.Date_Fin or ev.Date_Debut)
]

def jop_cycle(agent, autre_demi):
    if est_jf or est_we:
        return ""
    rythme = getattr(agent, "Rythme_Actif", None) or "5 jours (temps plein classique)"
    if rythme == "4 jours (1 repos par semaine)":
        if jour_nom == agent.Jour_JOP_Actif:
            return "JOP"
    elif rythme == "4,5 jours (1/2 repos par semaine)":
        if jour_nom == agent.Jour_JOP_Actif:
            creneau = agent.Demi_Jour_JOP_Actif or "Après-midi"
            if creneau == "Matin" and autre_demi == "Après-midi uniquement":
                return "1/2 JOP"
            elif creneau in ("Après-midi", "ApresMidi") and autre_demi == "Matin uniquement":
                return "1/2 JOP"
            elif creneau == "Journée entière":
                return "JOP"
    elif rythme == "4,5 jours (1 repos toutes les deux semaines)":
        ref_date = agent.Date_Premier_JOP_Actif
        if ref_date and (jour - ref_date).days % 14 == 0:
            return "JOP"
    return ""

def tp_cycle(agent, autre_demi):
    if est_jf or est_we:
        return ""
    quotite = str(getattr(agent, "Quotite_Travail", "") or "").strip()
    if not quotite or quotite == "100 %":
        return ""
    raw_tp = getattr(agent, "TP_Jours_Actif", "") or ""
    if not raw_tp:
        return ""
    try:
        slots = json.loads(raw_tp) if isinstance(raw_tp, str) else list(raw_tp)
    except Exception:
        return ""
    if not isinstance(slots, list) or not slots:
        return ""
    has_m = f"{jour_nom}_M" in slots
    has_am = f"{jour_nom}_AM" in slots
    if has_m and has_am:
        return "TP"
    if has_m and autre_demi == "Après-midi uniquement":
        return "1/2 TP"
    if has_am and autre_demi == "Matin uniquement":
        return "1/2 TP"
    return ""

def etat(agent, d_list, autre_demi):
    for d in d_list:
        if d.Creneau == autre_demi:
            continue
        m = (d.Motif or "").strip()
        if m:
            if m in ("Case vide", "Case vide (présence normale)"):
                return ""
            est_plage_multi = bool(d.Date_Fin and d.Date_Fin > d.Date_Debut)
            m_norm = " ".join(m.upper().replace("1/2", "").split())
            if est_plage_multi and m_norm in conges_preservant_jop and not est_jf and not est_we:
                cycle_slot = jop_cycle(agent, autre_demi) or tp_cycle(agent, autre_demi)
                if cycle_slot:
                    return cycle_slot
                autre_cible = "Matin uniquement" if autre_demi == "Après-midi uniquement" else "Après-midi uniquement"
                autre_cycle = jop_cycle(agent, autre_cible) or tp_cycle(agent, autre_cible)
                if autre_cycle in ("1/2 JOP", "1/2 TP") and m in demi_codes:
                    return "1/2 " + m
            if d.Creneau in demis_creneaux and m in demi_codes:
                return "1/2 " + m
            return m
        continue

    for ev in evs_jour:
        if ev.Creneau == autre_demi:
            continue
        concerne = bool(ev.Tout_Le_Service)
        if not concerne:
            cibles = ev.Agents_Concernes or []
            if "Tout le service" in cibles or agent.Nom in cibles or agent.Code in cibles:
                concerne = True
            elif hasattr(cibles, "Nom") and (agent.Nom in cibles.Nom or agent.Code in cibles.Code):
                concerne = True
        if concerne:
            nom_type = getattr(ev.Type_Evenement, "Nom", ev.Type_Evenement) or ""
            label_ev = str(ev.Intitule or nom_type).strip()
            if label_ev:
                return label_ev

    if est_jf:
        return "JF"
    if est_we:
        return "Repos"

    return jop_cycle(agent, autre_demi) or tp_cycle(agent, autre_demi)

res = {}
for a in Agents.all:
    if a.Actif:
        d_ag = demandes_par_agent.get(a.Code, ())
        res[a.Code] = [etat(a, d_ag, "Après-midi uniquement"), etat(a, d_ag, "Matin uniquement")]

return json.dumps(res)"""

_BLOC_IS_ABS = """import json
d = json.loads($Etat_Agents) if $Etat_Agents else {}

def _norm(s):
    u = " ".join(str(s or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

base_abs = {_norm(c.Code) for c in Referentiel_Codes.lookupRecords(Compte_Absent=True) if c.Code}
aliases = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
}

types_abs_ids = set()
try:
    for t in Types_Evenements.all:
        if bool(getattr(t, "Compte_Absent", False)):
            tid = getattr(t, "id", None)
            if tid is not None:
                types_abs_ids.add(tid)
            nom_n = _norm(getattr(t, "Nom", ""))
            if nom_n:
                base_abs.add(nom_n)
                if nom_n in aliases:
                    base_abs.add(aliases[nom_n])
except Exception:
    pass

try:
    dt = $Date
    if dt:
        for ev in Evenements_Collectifs.all:
            d_deb = getattr(ev, "Date_Debut", None)
            if not d_deb:
                continue
            d_fin = getattr(ev, "Date_Fin", None) or d_deb
            if not (d_deb <= dt <= d_fin):
                continue
            te = getattr(ev, "Type_Evenement", None)
            te_id = getattr(te, "id", te)
            te_abs = bool(getattr(te, "Compte_Absent", False)) or (te_id in types_abs_ids)
            if te_abs:
                nom_te = getattr(te, "Nom", "") if hasattr(te, "Nom") else ""
                for raw_lbl in (getattr(ev, "Intitule", ""), nom_te):
                    lbl_n = _norm(raw_lbl)
                    if lbl_n:
                        base_abs.add(lbl_n)
                        if lbl_n in aliases:
                            base_abs.add(aliases[lbl_n])
except Exception:
    pass

abs_codes = base_abs | {f"1/2 {c}" for c in base_abs}

def is_abs(v):
    if not v:
        return False
    u = _norm(v)
    if not u or u in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
        return False
    if u in abs_codes:
        return True
    if "1/2" in u:
        u_clean = " ".join(u.replace("1/2", "").split())
        return u_clean in base_abs
    return False
"""

FORMULE_EFFECTIFS_PRESENTS = (
    _BLOC_IS_ABS
    + """
total_abs = sum(0.5 for slots in d.values() for v in slots if is_abs(v))
return len(d) - total_abs"""
)

FORMULE_EFFECTIFS_PAR_SITE = (
    _BLOC_IS_ABS
    + """
par_site = {}
for a in Agents.all:
    if not a.Actif:
        continue
    site = str(getattr(a, "Brigade", "") or "").strip()
    if not site:
        continue
    par_site.setdefault(site, []).append(a.Code)

res = {}
for site, codes in sorted(par_site.items()):
    total_abs = sum(0.5 for code in codes for v in d.get(code, ()) if is_abs(v))
    val = len(codes) - total_abs
    res[site] = int(val) if float(val).is_integer() else val
return json.dumps(res, ensure_ascii=False)"""
)

def _build_effectifs_demi_journee_min_formula(encadrant_only):
    """Construit la formule min(matin, après-midi) pour encadrants ou agents hors encadrants."""
    flag_lit = "True" if encadrant_only else "False"
    return (
        _BLOC_IS_ABS
        + f"""
group_codes = {{
    a.Code
    for a in Agents.lookupRecords(Actif=True)
    if getattr(a, "Code", "") not in ("", "TOUS")
    and getattr(a, "Nom", "") != "Tous les agents"
    and bool(getattr(a, "Est_Encadrant", False)) is {flag_lit}
}}
matin = sum(1 for c in group_codes if not is_abs((d.get(c) or ["", ""])[0]))
aprem = sum(1 for c in group_codes if not is_abs((d.get(c) or ["", ""])[1]))
return min(matin, aprem)"""
    )


FORMULE_EFFECTIFS_PRESENTS_ENCADRANTS = _build_effectifs_demi_journee_min_formula(True)
FORMULE_EFFECTIFS_PRESENTS_HORS_ENCADRANTS = _build_effectifs_demi_journee_min_formula(False)

FORMULE_ALERTE_EFFECTIFS = """if not $Date:
    return ""
if $Date.weekday() < 5 and not $Est_Ferie:
    r_enc = Parametres.lookupOne(Cle="seuil_encadrants_min")
    s_enc = int(r_enc.Valeur) if r_enc and r_enc.Valeur is not None else 1
    r_ag = Parametres.lookupOne(Cle="seuil_agents_hors_encadrants_min")
    s_ag = int(r_ag.Valeur) if r_ag and r_ag.Valeur is not None else 4
    enc = $Effectifs_Presents_Encadrants if $Effectifs_Presents_Encadrants is not None else 0
    ag = $Effectifs_Presents_Hors_Encadrants if $Effectifs_Presents_Hors_Encadrants is not None else 0
    alertes = []
    if enc < s_enc:
        alertes.append(f"Encadrants < {s_enc}")
    if ag < s_ag:
        alertes.append(f"Agents < {s_ag}")
    return ("⚠️ " + " · ".join(alertes)) if alertes else ""
r_perm = Parametres.lookupOne(Cle="seuil_permanence_we")
s_perm = int(r_perm.Valeur) if r_perm and r_perm.Valeur is not None else 2
eff = $Effectifs_Presents if $Effectifs_Presents is not None else 0
return f"⚠️ Permanence WE/JF (< {s_perm})" if eff < s_perm else ""
"""

FORMULE_PLANNING_AGENTS_PAP = """import json
if not $Date:
    return "[]"
codes = set()
try:
    for r in Permanences_PAP.lookupRecords(Date=$Date):
        c = str(getattr(r, "Code_Agent", "") or "").strip()
        if not c:
            ag_nom = str(getattr(r, "Agent", "") or "").strip()
            if ag_nom:
                ag = Agents.lookupOne(Nom=ag_nom)
                c = str(getattr(ag, "Code", "") or "").strip() if ag else ""
        if c:
            codes.add(c)
except Exception:
    pass
return json.dumps(sorted(codes))"""

FORMULE_HELPER_COMPTEURS = f"""import json
code = $Code_Agent
counts = {{k: 0.0 for k in ("ST", "DT", "JFT", "ASEN", "ASIE", "RC", "REC", "RJOP", "RHN", "JSOL", "TT_FLOT", "CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "JOP", "FORM", "ASA", "MO", "CM", "CPAT", "ADOP", "TP", "PAP")}}
if not code:
    return json.dumps(counts)

exact_map = {{
    "ST": "ST", "1/2 ST": "ST",
    "DT": "DT", "1/2 DT": "DT",
    "JFT": "JFT", "1/2 JFT": "JFT",
    "ASEN": "ASEN", "1/2 ASEN": "ASEN",
    "ASIE": "ASIE", "1/2 ASIE": "ASIE",
    "RC": "RC", "1/2 RC": "RC",
    "REC": "REC", "1/2 REC": "REC",
    "RJOP": "RJOP", "1/2 RJOP": "RJOP",
    "RHN": "RHN", "1/2 RHN": "RHN",
    "JSOL": "JSOL",
    "TT_FLOT": "TT_FLOT", "1/2 TT_FLOT": "TT_FLOT",
    "CA": "CA", "1/2 CA": "CA",
    "CAEX": "CAEX", "1/2 CAEX": "CAEX",
    "CAMA": "CAMA", "1/2 CAMA": "CAMA",
    "FRAC": "FRAC", "1/2 FRAC": "FRAC",
    "CET": "CET",
    "RTT": "RTT", "1/2 RTT": "RTT",
    "JOP": "JOP", "1/2 JOP": "JOP",
    "FORM": "FORM", "1/2 FORM": "FORM",
    "FORMATION": "FORM", "1/2 FORMATION": "FORM",
    "ASA": "ASA", "1/2 ASA": "ASA",
    "MO": "MO", "1/2 MO": "MO",
    "CM": "CM",
    "CPAT": "CPAT",
    "ADOP": "ADOP",
    "TP": "TP", "1/2 TP": "TP",
}}

abs_codes_pap = {{
    "REPOS", "JF", "RH", "1/2 RH", "RC", "1/2 RC", "REC", "1/2 REC",
    "RJOP", "1/2 RJOP", "RHN", "1/2 RHN", "JSOL", "JOP", "1/2 JOP",
    "CA", "1/2 CA", "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA",
    "FRAC", "1/2 FRAC", "CET", "RTT", "1/2 RTT",
    "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP",
    "TP", "1/2 TP",
}}
try:
    for _rc in Referentiel_Codes.lookupRecords(Compte_Absent=True):
        _c = " ".join(str(getattr(_rc, "Code", "") or "").upper().split())
        if _c:
            abs_codes_pap.add(_c)
            abs_codes_pap.add(f"1/2 {{_c}}")
except Exception:
    pass

def _is_pap_absent(v):
    u = " ".join(str(v or "").upper().split())
    if not u or u in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
        return False
    if u in abs_codes_pap:
        return True
    if "1/2" in u:
        return " ".join(u.replace("1/2", "").split()) in abs_codes_pap
    return False

for p in {TABLE_PLANNING}.all:
    ea = json.loads(p.Etat_Agents) if p.Etat_Agents else {{}}
    slots = ea.get(code, ("", ""))
    for val in slots:
        if not val:
            continue
        u = " ".join(str(val).upper().split())
        if u in exact_map:
            counts[exact_map[u]] += 0.5
    pap_codes = []
    try:
        pap_raw = getattr(p, "Agents_PAP", "")
        pap_codes = json.loads(pap_raw) if pap_raw else []
    except Exception:
        pap_codes = []
    if code in pap_codes:
        s0 = slots[0] if len(slots) > 0 else ""
        s1 = slots[1] if len(slots) > 1 else ""
        if not (_is_pap_absent(s0) and _is_pap_absent(s1)):
            counts["PAP"] += 1.0

return json.dumps({{k: (int(v) if v.is_integer() else v) for k, v in counts.items()}})"""

FORMULE_STATUT_VALIDATION = """conges = {"CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA", "MO", "CM", "CPAT", "ADOP", "TP"}
we_feries = {"ST", "DT", "JFT"}
mc = " ".join(str($Motif_Conge or "").upper().replace("1/2", "").split())
al = " ".join(str($Activite_Libre or "").upper().replace("1/2", "").split())
code = mc or al
if code in we_feries:
    u_email = str(getattr(user, "Email", "") or "").strip().lower()
    u_access = str(getattr(user, "Access", "") or "").strip().lower()
    ag_u = Agents.lookupOne(Email=u_email) if u_email else None
    est_ges = (u_access in ("owners", "owner")) or bool(ag_u and getattr(ag_u, "Actif", True) and getattr(ag_u, "Est_Encadrant", False))
    courriel_cible = str($Courriel_agent or "").strip().lower()
    if not courriel_cible and $Agent:
        ag_c = Agents.lookupOne(Nom=$Agent)
        courriel_cible = str(getattr(ag_c, "Email", "") or "").strip().lower() if ag_c else ""
    est_tiers = bool(u_email and courriel_cible and u_email != courriel_cible)
    return "Validée" if (est_ges and est_tiers) else "En attente"
p_val = Parametres.lookupOne(Cle="validation_conges_active")
validation_active = True if not p_val else bool(p_val.Valeur)
if not validation_active and code:
    return "Validée"
if code:
    return "En attente" if code in conges else "Validée"
return "En attente" """.strip()

FORMULE_TYPE_DEMANDE = """conges = {"CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "ASA", "MO", "CM", "CPAT", "ADOP", "TP"}
we_feries = {"ST", "DT", "JFT"}
mc = " ".join(str($Motif_Conge or "").upper().replace("1/2", "").split())
al = " ".join(str($Activite_Libre or "").upper().replace("1/2", "").split())
code = mc or al
if code in conges:
    return "Congé"
if code in we_feries:
    return "WE / Férié"
return "Activité" if code else "" """.strip()

FORMULE_ALERTE_CONTROLE = """if $Statut_Validation == "Refusée" or not $Date_Debut or $Motif == "Case vide":
    return ""
d_deb = $Date_Debut
d_fin = $Date_Fin or d_deb
c1 = $Creneau or "Journée entière"
for autre in Demandes_Periodes.lookupRecords(Agent=$Agent):
    if autre.id == $id or autre.Statut_Validation == "Refusée" or not autre.Date_Debut or autre.Motif == "Case vide":
        continue
    a_deb = autre.Date_Debut
    a_fin = autre.Date_Fin or a_deb
    if d_deb <= a_fin and a_deb <= d_fin:
        c2 = autre.Creneau or "Journée entière"
        if c1 == "Journée entière" or c2 == "Journée entière" or c1 == c2:
            return f"⚠️ Chevauchement avec {autre.Motif} ({a_deb.strftime('%d/%m')})"
return "" """.strip()

FORMULE_DECIDE_PAR = """if not $Statut_Validation or $Statut_Validation == "En attente":
    return ""
p_val = Parametres.lookupOne(Cle="validation_conges_active")
validation_active = True if not p_val else bool(p_val.Valeur)
em = (user.Email or "").strip().lower()
if $Statut_Validation == "Validée" and not validation_active and $Type_Demande != "WE / Férié" and (not em or em == str($Courriel_agent or "").strip().lower()):
    return "Saisie prévisionnelle"
if $Type_Demande == "Activité" and $Statut_Validation == "Validée" and not value:
    return "Validation directe"
return user.Email if (user.Email and user.Email != "anon@getgrist.com") else (value or "Gestionnaire")"""

FORMULE_AUTEUR_SAISIE = """if value:
    return value
ag = Agents.lookupOne(Email=user.Email) if user.Email else None
return ag.Nom if ag else (user.Email or "Système")"""


def _upsert_colonne(actions, existantes, table_id, col_id, props):
    op = "ModifyColumn" if col_id in existantes else "AddColumn"
    props_clean = dict(props)
    if "label" in props_clean:
        props_clean.setdefault("untieColIdFromLabel", True)
    actions.append([op, table_id, col_id, props_clean])
    existantes.add(col_id)


def _lire_colonnes_table(api_url, headers, doc_id, table_id):
    r = requests.get(f"{api_url}/docs/{doc_id}/tables/{table_id}/columns", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, f"lecture colonnes {table_id}")
    return {c["id"]: c for c in r.json().get("columns", [])}


def _recalc_deps_ids(cols_meta, noms_colonnes):
    ids = [
        cols_meta[nom]["fields"].get("colRef")
        for nom in noms_colonnes
        if nom in cols_meta and cols_meta[nom].get("fields", {}).get("colRef")
    ]
    return ["L", *ids] if ids else None


def configurer_colonnes(api_url=None, headers=None, doc_id=DOC_ID, sites_noms=None):
    """Applique l'ensemble des colonnes calculées, choix et triggers sur les tables du classeur."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    sites = SITES_NOMS if sites_noms is None else list(sites_noms)
    actions = []

    # 1. Referentiel_Codes et Types_Evenements
    cols_ref = set(_lire_colonnes_table(api_url, headers, doc_id, "Referentiel_Codes").keys())
    _upsert_colonne(actions, cols_ref, "Referentiel_Codes", "Compte_Absent", {
        "label": "Compte absent",
        "type": "Bool",
        "isFormula": True,
        "formula": FORMULE_REFERENTIEL_COMPTE_ABSENT,
    })

    cols_te = set(_lire_colonnes_table(api_url, headers, doc_id, "Types_Evenements").keys())
    _upsert_colonne(actions, cols_te, "Types_Evenements", "Compte_Absent", {
        "label": "Compte absent",
        "type": "Bool",
        "isFormula": False,
        "description": COL_COMPTE_ABSENT_DESCRIPTION,
        "widgetOptions": json.dumps({"widget": "CheckBox"}),
    })

    # 2. Planning
    cols_plan = set(_lire_colonnes_table(api_url, headers, doc_id, TABLE_PLANNING).keys())
    for col_id, label, ctype, formula in (
        ("Jour", "Jour", "Text", FORMULE_JOUR),
        ("Est_Ferie", "Férié", "Bool", FORMULE_EST_FERIE),
        ("Operations", "Opérations / Réunions", "Text", FORMULE_OPERATIONS),
        ("Etat_Agents", "État des agents (JSON)", "Text", FORMULE_ETAT_AGENTS),
        ("Effectifs_Presents", "Effectif présent", "Numeric", FORMULE_EFFECTIFS_PRESENTS),
        ("Effectifs_Presents_Encadrants", "Encadrants présents (min demi-journée)", "Numeric", FORMULE_EFFECTIFS_PRESENTS_ENCADRANTS),
        ("Effectifs_Presents_Hors_Encadrants", "Agents présents hors encadrants (min demi-journée)", "Numeric", FORMULE_EFFECTIFS_PRESENTS_HORS_ENCADRANTS),
        ("Effectifs_Par_Site", "Effectifs par site (JSON)", "Text", FORMULE_EFFECTIFS_PAR_SITE),
        ("Alerte_effectifs", "Alerte effectifs", "Text", FORMULE_ALERTE_EFFECTIFS),
        ("Agents_PAP", "Agents PAP", "Text", FORMULE_PLANNING_AGENTS_PAP),
    ):
        _upsert_colonne(actions, cols_plan, TABLE_PLANNING, col_id, {
            "label": label,
            "type": ctype,
            "isFormula": True,
            "formula": formula,
        })

    # 3. Synthese
    cols_syn = set(_lire_colonnes_table(api_url, headers, doc_id, TABLE_SYNTHESE).keys())
    _upsert_colonne(actions, cols_syn, TABLE_SYNTHESE, "gristHelper_Compteurs", {
        "label": "Compteurs JSON",
        "type": "Text",
        "isFormula": True,
        "formula": FORMULE_HELPER_COMPTEURS,
    })
    for cle_compteur in (
        "ST", "DT", "JFT", "ASEN", "ASIE", "RC", "REC", "RJOP", "RHN", "JSOL",
        "TT_FLOT", "CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "JOP",
        "FORM", "ASA", "MO", "CM", "CPAT", "ADOP", "TP", "PAP",
    ):
        props_compteur = {
            "type": "Numeric",
            "isFormula": True,
            "formula": f'import json\nreturn json.loads($gristHelper_Compteurs).get("{cle_compteur}", 0) if $gristHelper_Compteurs else 0',
        }
        if cle_compteur == "FRAC":
            props_compteur["label"] = "CA-FRAC"
        elif cle_compteur == "PAP":
            props_compteur["label"] = "PAP"
        _upsert_colonne(actions, cols_syn, TABLE_SYNTHESE, cle_compteur, props_compteur)
    _upsert_colonne(actions, cols_syn, TABLE_SYNTHESE, "Total_Conges", {
        "label": "Total congés",
        "type": "Numeric",
        "isFormula": True,
        "formula": "($CA or 0) + ($CAEX or 0) + ($CAMA or 0) + ($FRAC or 0) + ($CET or 0)",
    })
    for col_id, expr, ctype in (
        ("Brigade", "ag = Agents.lookupOne(Nom=$Agent)\nreturn ag.Brigade if ag else ''", "Text"),
        ("Quotite", "ag = Agents.lookupOne(Nom=$Agent)\nreturn (ag.Quotite_Travail or '100 %') if ag else '100 %'", "Text"),
        ("Option_TT", "ag = Agents.lookupOne(Nom=$Agent)\nreturn ag.Rythme_Actif if ag else ''", "Text"),
        ("Jour_JOP", "ag = Agents.lookupOne(Nom=$Agent)\nreturn ag.Jour_JOP_Actif if ag else ''", "Text"),
        ("Demi_Jour_JOP", "ag = Agents.lookupOne(Nom=$Agent)\nreturn ag.Demi_Jour_JOP_Actif if ag else ''", "Text"),
        ("Date_Premier_JOP", "ag = Agents.lookupOne(Nom=$Agent)\nreturn ag.Date_Premier_JOP_Actif if ag else None", "Date"),
    ):
        _upsert_colonne(actions, cols_syn, TABLE_SYNTHESE, col_id, {
            "type": ctype,
            "isFormula": True,
            "formula": expr,
        })

    # 4. Agents (choix + formules + triggers de rythme)
    cols_ag_meta = _lire_colonnes_table(api_url, headers, doc_id, "Agents")
    cols_ag = set(cols_ag_meta.keys())
    _upsert_colonne(actions, cols_ag, "Agents", "Brigade", {
        "label": "Implantation",
        "type": "Choice",
        "widgetOptions": json.dumps({"choices": sites}),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Quotite_Travail", {
        "label": "Quotité de travail",
        "type": "Choice",
        "widgetOptions": json.dumps({"choices": QUOTITES_CHOICES}),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Est_Encadrant", {
        "label": "Encadrant",
        "type": "Bool",
        "isFormula": False,
        "widgetOptions": json.dumps({"widget": "CheckBox"}),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Est_Connecte", {
        "label": "Est connecté",
        "type": "Bool",
        "isFormula": True,
        "formula": "True",
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Validation_Conges_Active", {
        "label": "Validation congés active",
        "type": "Bool",
        "isFormula": True,
        "formula": 'p = Parametres.lookupOne(Cle="validation_conges_active")\nreturn True if not p else bool(p.Valeur)',
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Rythme_Actif", {
        "label": "Rythme de travail actif",
        "type": "Choice",
        "isFormula": False,
        "formula": 'if $Statut_Validation_Rythme == "Validé" and $Demande_Rythme:\n    return $Demande_Rythme\nreturn value',
        "recalcWhen": 0,
        "widgetOptions": json.dumps({"choices": RYTHMES_CHOICES}),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Jour_JOP_Actif", {
        "label": "Jour JOP actif",
        "type": "Choice",
        "isFormula": False,
        "formula": 'if $Statut_Validation_Rythme == "Validé":\n    if $Demande_Rythme == "5 jours (temps plein classique)":\n        return ""\n    if $Demande_Jour_JOP:\n        return $Demande_Jour_JOP\nreturn value',
        "recalcWhen": 0,
        "widgetOptions": json.dumps({"choices": JOURS_CHOICES}),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Demi_Jour_JOP_Actif", {
        "label": "Créneau JOP actif",
        "type": "Choice",
        "isFormula": False,
        "formula": 'if $Statut_Validation_Rythme == "Validé":\n    if $Demande_Rythme != "4,5 jours (1/2 repos par semaine)":\n        return ""\n    if $Demande_Demi_Jour_JOP:\n        return $Demande_Demi_Jour_JOP\nreturn value',
        "recalcWhen": 0,
        "widgetOptions": json.dumps({"choices": CRENEAUX_JOP_CHOICES}),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Date_Premier_JOP_Actif", {
        "label": "Date premier JOP actif",
        "type": "Date",
        "isFormula": False,
        "formula": 'if $Statut_Validation_Rythme == "Validé":\n    if $Demande_Rythme != "4,5 jours (1 repos toutes les deux semaines)":\n        return None\n    if $Demande_Date_Premier_JOP:\n        return $Demande_Date_Premier_JOP\nreturn value',
        "recalcWhen": 0,
    })
    _upsert_colonne(actions, cols_ag, "Agents", "TP_Jours_Actif", {
        "label": "Jours de temps partiel actifs",
        "type": "Text",
        "isFormula": False,
        "formula": 'if $Statut_Validation_Rythme == "Validé":\n    return $Demande_TP_Jours if $Demande_TP_Jours is not None else value\nreturn value',
        "recalcWhen": 0,
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Statut_Validation_Rythme", {
        "label": "Statut validation rythme",
        "type": "Choice",
        "isFormula": False,
        "widgetOptions": json.dumps({
            "choices": STATUTS_RYTHME_CHOICES,
            "choiceOptions": {
                "Validé": {"fillColor": "#C8E6C9"},
                "En attente": {"fillColor": "#FFE082"},
                "Refusé": {"fillColor": "#FFCDD2"},
            },
        }),
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Date_Demande", {
        "label": "Date de la demande",
        "type": "Date",
        "isFormula": False,
        "formula": 'import datetime\np_val = Parametres.lookupOne(Cle="validation_conges_active")\nvalidation_active = True if not p_val else bool(p_val.Valeur)\nif $Statut_Validation_Rythme == "En attente" or ($Statut_Validation_Rythme == "Validé" and not validation_active):\n    return datetime.date.today()\nreturn value',
        "recalcWhen": 0,
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Decide_Par_Rythme", {
        "label": "Décidé par",
        "type": "Text",
        "isFormula": False,
        "formula": 'if $Statut_Validation_Rythme in ["Validé", "Refusé"]:\n    p_val = Parametres.lookupOne(Cle="validation_conges_active")\n    validation_active = True if not p_val else bool(p_val.Valeur)\n    em = (user.Email or "").strip().lower()\n    if $Statut_Validation_Rythme == "Validé" and not validation_active and (not em or em == str($Email or "").strip().lower()):\n        return "Saisie prévisionnelle"\n    return user.Email if (user.Email and user.Email != "anon@getgrist.com") else (value or "Gestionnaire")\nreturn value',
        "recalcWhen": 0,
    })
    _upsert_colonne(actions, cols_ag, "Agents", "Date_Decision_Rythme", {
        "label": "Date décision",
        "type": "Date",
        "isFormula": False,
        "formula": 'import datetime\nif $Statut_Validation_Rythme in ["Validé", "Refusé"]:\n    return datetime.date.today()\nreturn value',
        "recalcWhen": 0,
    })

    # 5. Demandes_Periodes (formules et triggers)
    cols_dem_meta = _lire_colonnes_table(api_url, headers, doc_id, "Demandes_Periodes")
    cols_dem = set(cols_dem_meta.keys())

    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Creneau", {
        "type": "Choice",
        "isFormula": False,
        "formula": 'value or "Journée entière"',
        "recalcWhen": 1,
        "widgetOptions": json.dumps({"choices": CRENEAUX_DEMANDE_CHOICES}),
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Motif_Conge", {
        "type": "Choice",
        "isFormula": False,
        "widgetOptions": json.dumps({
            "choices": MOTIFS_CONGE_CHOICES,
            "choiceOptions": MOTIFS_CONGE_CHOICE_OPTIONS,
        }),
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Statut_Validation", {
        "type": "Choice",
        "isFormula": False,
        "formula": FORMULE_STATUT_VALIDATION,
        "recalcWhen": 0,
        "widgetOptions": json.dumps({"choices": STATUTS_VALIDATION_CHOICES}),
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Type_Demande", {
        "type": "Choice",
        "isFormula": True,
        "formula": FORMULE_TYPE_DEMANDE,
        "widgetOptions": json.dumps({
            "choices": TYPES_DEMANDE_CHOICES,
            "choiceOptions": {
                "Congé": {"fillColor": "#CE93D8"},
                "WE / Férié": {"fillColor": "#A5D6A7"},
                "Activité": {"fillColor": "#81D4FA"},
            },
        }),
    })
    for col_id, ctype, expr in (
        ("Motif", "Text", '$Motif_Conge if $Motif_Conge else ($Activite_Libre or "")'),
        ("Initiales", "Text", 'a = Agents.lookupOne(Nom=$Agent)\nreturn a.Initiales if a else ""'),
        ("Courriel_agent", "Text", 'a = Agents.lookupOne(Nom=$Agent)\nreturn a.Email if a else ""'),
        ("Code_Agent", "Text", 'a = Agents.lookupOne(Nom=$Agent)\nreturn a.Code if a else ""'),
        ("Est_Valide", "Bool", '$Statut_Validation == "Validée"'),
        ("Alerte_Controle", "Text", FORMULE_ALERTE_CONTROLE),
        ("Agents_Lies", "RefList:Agents", 'tous = Agents.lookupOne(Nom="Tous les agents")\nag = Agents.lookupOne(Nom=$Agent)\nreturn [x for x in (tous, ag) if x]'),
        ("A_Instruire", "Bool", '$Statut_Validation == "En attente" or bool($Annulation_Demandee)'),
    ):
        _upsert_colonne(actions, cols_dem, "Demandes_Periodes", col_id, {
            "type": ctype,
            "isFormula": True,
            "formula": expr,
        })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Decide_par", {
        "type": "Text",
        "isFormula": False,
        "formula": FORMULE_DECIDE_PAR,
        "recalcWhen": 0,
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Date_Decision", {
        "type": "DateTime:Europe/Paris",
        "isFormula": False,
        "formula": 'NOW() if $Statut_Validation in ("Validée", "Refusée") else None',
        "recalcWhen": 0,
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Date_de_saisie", {
        "type": "DateTime:Europe/Paris",
        "isFormula": False,
        "formula": "value or NOW()",
        "recalcWhen": 1,
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Auteur_de_la_saisie", {
        "type": "Text",
        "isFormula": False,
        "formula": FORMULE_AUTEUR_SAISIE,
        "recalcWhen": 1,
    })
    _upsert_colonne(actions, cols_dem, "Demandes_Periodes", "Derniere_modification", {
        "type": "DateTime:Europe/Paris",
        "isFormula": False,
        "formula": "NOW()",
        "recalcWhen": 2,
    })

    # 6. Evenements_Collectifs : créneaux standards
    cols_ev = set(_lire_colonnes_table(api_url, headers, doc_id, "Evenements_Collectifs").keys())
    _upsert_colonne(actions, cols_ev, "Evenements_Collectifs", "Creneau", {
        "type": "Choice",
        "isFormula": False,
        "widgetOptions": json.dumps({"choices": CRENEAUX_DEMANDE_CHOICES}),
    })

    r_apply = requests.post(
        f"{api_url}/docs/{doc_id}/apply",
        headers=headers,
        json=actions,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_apply, "apply configurer_colonnes")

    # 7. Dépendances recalcDeps appliquées via UpdateRecord sur _grist_Tables_column
    # (ModifyColumn rejette recalcDeps côté sandbox Grist avec AssertionError)
    cols_ag_post = _lire_colonnes_table(api_url, headers, doc_id, "Agents")
    cols_dem_post = _lire_colonnes_table(api_url, headers, doc_id, "Demandes_Periodes")
    deps_rythme = _recalc_deps_ids(cols_ag_post, (
        "Statut_Validation_Rythme", "Demande_Rythme", "Demande_Jour_JOP",
        "Demande_Demi_Jour_JOP", "Demande_Date_Premier_JOP", "Demande_TP_Jours",
    ))
    deps_statut = _recalc_deps_ids(cols_dem_post, ("Motif_Conge", "Activite_Libre"))
    deps_decision = _recalc_deps_ids(cols_dem_post, ("Statut_Validation",))

    actions_recalc = []
    for col_nom in (
        "Rythme_Actif", "Jour_JOP_Actif", "Demi_Jour_JOP_Actif",
        "Date_Premier_JOP_Actif", "TP_Jours_Actif",
        "Date_Demande", "Decide_Par_Rythme", "Date_Decision_Rythme",
    ):
        col_ref = cols_ag_post.get(col_nom, {}).get("fields", {}).get("colRef")
        if col_ref:
            actions_recalc.append(["UpdateRecord", "_grist_Tables_column", col_ref, {"recalcWhen": 0, "recalcDeps": deps_rythme}])
    for col_nom, deps in (
        ("Statut_Validation", deps_statut),
        ("Decide_par", deps_decision),
        ("Date_Decision", deps_decision),
    ):
        col_ref = cols_dem_post.get(col_nom, {}).get("fields", {}).get("colRef")
        if col_ref:
            actions_recalc.append(["UpdateRecord", "_grist_Tables_column", col_ref, {"recalcWhen": 0, "recalcDeps": deps}])

    if actions_recalc:
        r_recalc = requests.post(
            f"{api_url}/docs/{doc_id}/apply",
            headers=headers,
            json=actions_recalc,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_recalc, "apply recalcDeps _grist_Tables_column")

    total_ops = len(actions) + len(actions_recalc)
    print(f"Configuration des colonnes et formules appliquée ({total_ops} opérations).")
    return total_ops


if __name__ == "__main__":
    configurer_colonnes()
