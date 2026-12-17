# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Exporteur du planning partagé depuis Grist.

Ce script extrait le planning prévisionnel hébergé sur Grist
et génère le classeur Excel mis en page comprenant :
1. « Planning_partage » : vue linéaire annuelle (365 jours) avec en-têtes à deux niveaux,
   volets figés et nuancier pastel.
2. « Planning_trimestriel » : vue trimestrielle pour la hiérarchie.
3. « Synthese_annuelle » : synthèse annuelle par agent et par code d'activité.
"""

import os
import sys
import json
import re
import datetime
try:
    from zoneinfo import ZoneInfo
    _PARIS_TZ = ZoneInfo("Europe/Paris")
except Exception:
    _PARIS_TZ = datetime.timezone.utc
import requests
from openpyxl import Workbook
from openpyxl.utils import get_column_letter
from openpyxl.styles import PatternFill, Font, Border, Side, Alignment
from openpyxl.worksheet.pagebreak import Break

# ====================== CONFIGURATION ======================
SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
OUTPUT_DIR = SCRIPT_DIR
ARCHIVES_DIR = os.path.join(SCRIPT_DIR, "archives")
try:
    os.makedirs(ARCHIVES_DIR, exist_ok=True)
except Exception:
    pass

from config import (
    AGENTS_INITIAUX,
    DOC_ID,
    EXPORT_FILENAME,
    PLANNING_ANNEE,
    SERVICE_NOM,
    SEUIL_AGENTS_HORS_ENCADRANTS_MIN,
    SEUIL_ENCADRANTS_MIN,
    TABLE_PLANNING,
    ZONE_VACANCES,
    get_grist_credentials,
    normaliser_grist_api_url,
)
from creer_planning_partage import obtenir_vacances_scolaires
REQUEST_TIMEOUT = 20


def _get_doc_id(doc_id=None):
    """Retourne l'identifiant du document Grist actif (env GRIST_DOC_ID prioritaire)."""
    return str(doc_id or os.environ.get("GRIST_DOC_ID") or DOC_ID).strip()


def _resolve_grist_credentials(api_url=None, api_key=None):
    """Résout dynamiquement (api_url, api_key) en normalisant l'URL."""
    resolved_url = api_url or os.environ.get("GRIST_API_URL")
    resolved_key = api_key or os.environ.get("GRIST_API_KEY")
    if not resolved_url or not resolved_key:
        cfg_url, cfg_key = get_grist_credentials()
        resolved_url = resolved_url or cfg_url
        resolved_key = resolved_key or cfg_key
    return normaliser_grist_api_url(resolved_url), str(resolved_key).strip()


AGENTS = [
    {
        "id": a["Code"],
        "name": a["Nom"],
        "est_encadrant": bool(a.get("Est_Encadrant", a.get("est_encadrant", False))),
    }
    for a in AGENTS_INITIAUX
]
DEFAULT_ENCADRANTS_CODES = {a["id"] for a in AGENTS if a.get("est_encadrant")}
DEFAULT_ENCADRANTS_NAMES = {a["name"] for a in AGENTS if a.get("est_encadrant")}
DEFAULT_SEUILS_ALERTE = {
    "encadrants": SEUIL_ENCADRANTS_MIN,
    "agents": SEUIL_AGENTS_HORS_ENCADRANTS_MIN,
}

ABSENCE_CODES = {
    "Repos", "RH", "1/2 RH", "JOP", "1/2 JOP", "RC", "1/2 RC",
    "REC", "1/2 REC", "RJOP", "1/2 RJOP", "RHN", "1/2 RHN", "JSOL",
    "CA", "1/2 CA", "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA",
    "FRAC", "1/2 FRAC", "CET", "RTT", "1/2 RTT", "JF",
    "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP", "TP", "1/2 TP",
}

VALID_DAY_CODES = {
    "Repos", "ST", "DT", "JFT", "RC", "1/2 RC", "RH", "1/2 RH", "JOP", "1/2 JOP",
    "REC", "1/2 REC", "RJOP", "1/2 RJOP", "RHN", "1/2 RHN", "JSOL",
    "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA", "FRAC", "1/2 FRAC", "CET",
    "ASIE", "ASEN", "TT_FLOT", "1/2 TT_FLOT", "FORM",
    "CA", "1/2 CA", "RTT", "1/2 RTT", "JF",
    "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP", "TP", "1/2 TP",
    "RS", "RCM",
}

# Nuancier flashy contrasté pour une vision d'ensemble immédiate
FLASHY_PALETTE = {
    "Repos": "FFE0B2",    # Orange très pâle (week-end automatique)
    "JF": "2196F3",       # Bleu azur franc
    "RH": "FFA726",       # Orange chaud
    "1/2 RH": "FFA726",
    "JOP": "FF9800",      # Orange chaud franc (3ème RH)
    "1/2 JOP": "FF9800",
    "REC": "FFA726",
    "1/2 REC": "FFA726",
    "RJOP": "FF9800",
    "1/2 RJOP": "FF9800",
    "RHN": "FFA726",
    "1/2 RHN": "FFA726",
    "JSOL": "FFA726",
    "RC": "FFA726",
    "1/2 RC": "FFA726",
    "CA": "AB47BC",       # Violet vif
    "1/2 CA": "AB47BC",
    "CAEX": "AB47BC",
    "1/2 CAEX": "AB47BC",
    "CAMA": "AB47BC",
    "1/2 CAMA": "AB47BC",
    "FRAC": "AB47BC",
    "1/2 FRAC": "AB47BC",
    "CET": "AB47BC",
    "RTT": "8E24AA",      # Violet soutenu
    "1/2 RTT": "8E24AA",
    "TT_FLOT": "00BCD4",  # Turquoise vif
    "1/2 TT_FLOT": "00BCD4",
    "ASIE": "FDD835",     # Jaune d'or soutenu
    "ASEN": "FDD835",
    "ST": "43A047",       # Vert franc
    "DT": "43A047",
    "JFT": "43A047",
    "RS": "78909C",       # Gris ardoise
    "RCM": "546E7A",
    "FORM": "3F51B5",     # Bleu indigo (formation reçue)
    "ASA": "EC407A",      # Rose franc (autorisation spéciale d'absence)
    "1/2 ASA": "EC407A",
    "MO": "D32F2F",       # Rouge vif (maladie ordinaire)
    "1/2 MO": "D32F2F",
    "CM": "D32F2F",
    "CPAT": "D32F2F",
    "ADOP": "D32F2F",
    "TP": "64748B",       # Gris bleuté (temps partiel)
    "1/2 TP": "64748B",
    "PAP": "E6FCF5",      # Vert pastel PAP
    "DEFAULT": "FFFFFF"
}

PASTEL_PALETTE = FLASHY_PALETTE

DARK_BACKGROUNDS = {
    "JF", "CA", "1/2 CA", "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA", "FRAC", "1/2 FRAC", "CET",
    "RTT", "1/2 RTT", "ST", "DT", "JFT", "RS", "RCM",
    "FORM", "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP", "TP", "1/2 TP",
}

BOLD_FONT = Font(name='Arial', size=10, bold=True)
BOLD_WHITE_FONT = Font(name='Arial', size=10, bold=True, color='FFFFFF')
SMALL_BOLD_FONT = Font(name='Arial', size=9, bold=True)
SMALL_BOLD_WHITE_FONT = Font(name='Arial', size=9, bold=True, color='FFFFFF')
REGULAR_FONT = Font(name='Arial', size=9)
LARGE_BOLD_FONT = Font(name='Arial', size=15, bold=True)

THIN_BORDER = Border(left=Side(style='thin', color='D9D9D9'),
                     right=Side(style='thin', color='D9D9D9'),
                     top=Side(style='thin', color='D9D9D9'),
                     bottom=Side(style='thin', color='D9D9D9'))

HEADER_BORDER = Border(left=Side(style='thin', color='BFBFBF'),
                      right=Side(style='thin', color='BFBFBF'),
                      top=Side(style='thin', color='BFBFBF'),
                      bottom=Side(style='thin', color='BFBFBF'))

CENTER = Alignment(horizontal='center', vertical='center')
WRAP_ALIGNMENT = Alignment(horizontal='center', vertical='center', wrap_text=True)

PENDING_DEFAULT_CODES = ("ST", "DT", "JFT")
CONFIDENTIAL_PENDING_CODES = {"MO", "1/2 MO", "CM", "CPAT", "ADOP", "ASA", "1/2 ASA"}
PENDING_WE_AUTO_CODES = {"ST", "DT", "JFT", "ASEN", "ASIE"}
PENDING_GREEN_CODES = {"ST", "DT", "JFT"}
PENDING_OVERRIDABLE_REST_CODES = {"REPOS", "RH", "JF"}

PENDING_GREEN_FILL = PatternFill(start_color="E8F5E9", end_color="E8F5E9", fill_type="solid")
PENDING_OTHER_FILL = PatternFill(start_color="F3F4F6", end_color="F3F4F6", fill_type="solid")
PAP_FILL = PatternFill(start_color="E6FCF5", end_color="E6FCF5", fill_type="solid")
PAP_FONT = Font(name='Arial', size=9, bold=True, color='087F5B')
PENDING_GREEN_FONT = Font(name='Arial', size=9, italic=True, color='1B5E20')
PENDING_OTHER_FONT = Font(name='Arial', size=9, italic=True, color='374151')
PENDING_GREEN_BORDER = Border(
    left=Side(style='dashed', color='43A047'),
    right=Side(style='dashed', color='43A047'),
    top=Side(style='dashed', color='43A047'),
    bottom=Side(style='dashed', color='43A047'),
)
PENDING_OTHER_BORDER = Border(
    left=Side(style='dashed', color='6B7280'),
    right=Side(style='dashed', color='6B7280'),
    top=Side(style='dashed', color='6B7280'),
    bottom=Side(style='dashed', color='6B7280'),
)
PENDING_LEGEND_TEXT = "Code ? (italique, bordure en tirets) : demande en attente d'arbitrage, incluse dans les effectifs et la synthèse"


def format_planning_cell_display(val):
    """Abrège TT_FLOT en TT (et 1/2 TT_FLOT en 1/2 TT) pour l'affichage dans les grilles Excel."""
    if not val:
        return ""
    return re.sub(r'\bTT_FLOT\b', 'TT', str(val), flags=re.IGNORECASE)


def _get_pending_style(code):
    """Retourne le triplet (fill, font, border) pour un code en attente."""
    norm = str(code or "").replace("1/2 ", "").strip().upper()
    if norm in PENDING_GREEN_CODES:
        return PENDING_GREEN_FILL, PENDING_GREEN_FONT, PENDING_GREEN_BORDER
    return PENDING_OTHER_FILL, PENDING_OTHER_FONT, PENDING_OTHER_BORDER


def _can_override_with_pending(validated_code, pending_code):
    """Autorise une demande en attente sur créneau vide ou sur repos par défaut (RH/JF pour ST/DT/JFT)."""
    if not pending_code:
        return False
    val_up = str(validated_code or "").strip().upper()
    if not val_up:
        return True
    pend_base = str(pending_code or "").replace("1/2 ", "").strip().upper()
    return val_up in PENDING_OVERRIDABLE_REST_CODES and pend_base in PENDING_GREEN_CODES

MONTH_ABBR = {
    1: "jan", 2: "fév", 3: "mar", 4: "avr", 5: "mai", 6: "jun",
    7: "jul", 8: "aoû", 9: "sep", 10: "oct", 11: "nov", 12: "déc"
}

MONTHS = {
    1: "Janvier", 2: "Février", 3: "Mars", 4: "Avril", 5: "Mai", 6: "Juin",
    7: "Juillet", 8: "Août", 9: "Septembre", 10: "Octobre", 11: "Novembre", 12: "Décembre"
}

def get_agent_initials(full_name):
    parts = full_name.split()
    if len(parts) >= 2:
        return f"{parts[0][0]}.{parts[1][:2]}".upper()
    return full_name[:4].upper()

def format_date_french(d):
    tr = {'Mon': 'Lun', 'Tue': 'Mar', 'Wed': 'Mer', 'Thu': 'Jeu', 'Fri': 'Ven', 'Sat': 'Sam', 'Sun': 'Dim'}
    return f"{tr.get(d.strftime('%a'), d.strftime('%a'))}-{d.strftime('%d')}-{MONTH_ABBR[d.month]}"

def extract_valid_code(raw_text, date=None, is_ferie=False):
    if not raw_text or raw_text != raw_text:
        return ""
    text = str(raw_text).strip().upper()
    text_norm = text.replace("É", "E").replace("È", "E").replace("Ê", "E")

    if "REUNION DE SERVICE" in text_norm:
        return "RS"
    if "MANAGERIAL" in text_norm or text_norm == "RCM":
        return "RCM"

    pattern = re.compile(
        r'(^|\b|\s)(1/2\s*RH|1/2\s*JOP|1/2\s*RC|1/2\s*REC|1/2\s*RJOP|1/2\s*RHN|1/2\s*CAEX|1/2\s*CAMA|1/2\s*FRAC|1/2\s*CA|1/2\s*RTT|1/2\s*TT_FLOT|1/2\s*ASA|1/2\s*MO|1/2\s*TP|REPOS|ST|DT|JFT|RC|RECUP|REC|RJOP|RHN|JSOL|RH|JOP|CAEX|CAMA|FRAC|CET|ASIE|ASEN|TT_FLOT|FORM|ASA|MO|CM|CPAT|ADOP|TP|CA|RTT|JF|RS|RCM)(\b|\s|$)',
        re.IGNORECASE
    )
    match = pattern.search(text_norm)
    if match:
        code = match.group(2).strip()
        code = re.sub(r'\s+', ' ', code)
        if code == "RECUP":
            code = "RH"
        if code in VALID_DAY_CODES:
            if date is not None and hasattr(date, "weekday"):
                if code == "ST" and date.weekday() != 5:
                    return ""
                if code == "DT" and date.weekday() != 6:
                    return ""
                if code == "JFT" and not is_ferie:
                    return ""
            return code

    return ""

def _norm_label_export(val):
    u = " ".join(str(val or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u


_EXPORT_ALIASES = {
    "FORMATION": "FORM",
    "FORM": "FORMATION",
    "REUNION DE SERVICE": "RS",
    "RS": "REUNION DE SERVICE",
}


def load_absence_rules_from_grist(api_url=None, api_key=None):
    """Charge depuis Grist les codes et types d'activités comptés absents (ainsi que les événements collectifs associés)."""
    absent_codes = {_norm_label_export(c) for c in ABSENCE_CODES}
    types_abs_ids = set()

    try:
        api_url, api_key = _resolve_grist_credentials(api_url, api_key)
    except Exception:
        return {"absent_codes": absent_codes, "collective_events": []}
    doc_id = _get_doc_id()
    headers = {"Authorization": f"Bearer {api_key}"}

    try:
        r_ref = requests.get(f"{api_url}/docs/{doc_id}/tables/Referentiel_Codes/records", headers=headers, timeout=REQUEST_TIMEOUT)
        if r_ref.status_code == 200:
            for rec in r_ref.json().get("records", []):
                f = rec.get("fields", {})
                if f.get("Compte_Absent") and f.get("Code"):
                    c_n = _norm_label_export(f["Code"])
                    absent_codes.add(c_n)
                    if c_n in _EXPORT_ALIASES:
                        absent_codes.add(_EXPORT_ALIASES[c_n])
    except Exception:
        pass

    try:
        r_types = requests.get(f"{api_url}/docs/{doc_id}/tables/Types_Evenements/records", headers=headers, timeout=REQUEST_TIMEOUT)
        if r_types.status_code == 200:
            for rec in r_types.json().get("records", []):
                f = rec.get("fields", {})
                if f.get("Compte_Absent"):
                    types_abs_ids.add(rec["id"])
                    nom_n = _norm_label_export(f.get("Nom"))
                    if nom_n:
                        absent_codes.add(nom_n)
                        if nom_n in _EXPORT_ALIASES:
                            absent_codes.add(_EXPORT_ALIASES[nom_n])
    except Exception:
        pass

    collective_events = []
    if types_abs_ids:
        try:
            r_ev = requests.get(f"{api_url}/docs/{doc_id}/tables/Evenements_Collectifs/records", headers=headers, timeout=REQUEST_TIMEOUT)
            if r_ev.status_code == 200:
                for rec in r_ev.json().get("records", []):
                    f = rec.get("fields", {})
                    if f.get("Type_Evenement") not in types_abs_ids:
                        continue
                    ts_deb = f.get("Date_Debut")
                    if not ts_deb:
                        continue
                    ts_fin = f.get("Date_Fin") or ts_deb
                    d_deb = datetime.datetime.fromtimestamp(ts_deb, tz=datetime.timezone.utc).date()
                    d_fin = datetime.datetime.fromtimestamp(ts_fin, tz=datetime.timezone.utc).date()
                    lbl = _norm_label_export(f.get("Intitule"))
                    if lbl:
                        collective_events.append((d_deb, d_fin, lbl))
        except Exception:
            pass

    return {"absent_codes": absent_codes, "collective_events": collective_events}


def is_slot_absent(val, absence_rules=None, dt=None):
    """Retourne True si la valeur de créneau (journée ou demi-journée) doit être décomptée des effectifs présents."""
    if not val:
        return False
    u = _norm_label_export(val)
    if not u or u in ("CASE VIDE", "CASE VIDE (PRESENCE NORMALE)"):
        return False

    if absence_rules is None:
        base_set = {_norm_label_export(c) for c in ABSENCE_CODES}
        ev_list = []
    else:
        base_set = set(absence_rules.get("absent_codes") or ())
        ev_list = absence_rules.get("collective_events") or []

    u_clean = " ".join(u.replace("1/2", "").split()) if "1/2" in u else u
    candidates = {u, u_clean}
    if u in _EXPORT_ALIASES:
        candidates.add(_EXPORT_ALIASES[u])
    if u_clean in _EXPORT_ALIASES:
        candidates.add(_EXPORT_ALIASES[u_clean])

    if candidates & base_set:
        return True

    if dt is not None and ev_list:
        cur_d = dt.date() if isinstance(dt, datetime.datetime) else dt
        for d_deb, d_fin, lbl in ev_list:
            if d_deb <= cur_d <= d_fin and lbl in candidates:
                return True

    return False


class GristAuthError(Exception):
    """Exception levée en cas d'erreur d'authentification ou de clé d'API Grist invalide."""
    pass

def load_agents_from_grist(api_url=None, api_key=None):
    """Charge la liste ordonnée des agents actifs depuis Grist avec repli sur AGENTS."""
    fallback_order = {a["id"]: idx for idx, a in enumerate(AGENTS, start=1)}
    try:
        api_url, api_key = _resolve_grist_credentials(api_url, api_key)
        doc_id = _get_doc_id()
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get(f"{api_url}/docs/{doc_id}/tables/Agents/records", headers=headers, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            rows = []
            for rec in resp.json().get("records", []):
                f = rec.get("fields", {})
                nom = str(f.get("Nom") or "").strip()
                code = str(f.get("Code") or "").strip()
                if not nom or not code or code == "TOUS" or nom == "Tous les agents" or f.get("Actif") is False:
                    continue
                ord_val = int(f.get("Ordre_Affichage") or fallback_order.get(code, 100))
                raw_enc = f.get("Est_Encadrant")
                est_enc = bool(raw_enc) if raw_enc is not None else (code in DEFAULT_ENCADRANTS_CODES)
                rows.append((ord_val, nom, {"id": code, "name": nom, "est_encadrant": est_enc}))
            if rows:
                rows.sort(key=lambda x: (x[0], x[1]))
                return [x[2] for x in rows]
    except Exception:
        pass
    return list(AGENTS)


def load_seuils_from_grist(api_url=None, api_key=None):
    """Charge les seuils d'alerte effectifs depuis Parametres avec repli propre."""
    seuils = dict(DEFAULT_SEUILS_ALERTE)
    try:
        api_url, api_key = _resolve_grist_credentials(api_url, api_key)
        doc_id = _get_doc_id()
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get(f"{api_url}/docs/{doc_id}/tables/Parametres/records", headers=headers, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            for rec in resp.json().get("records", []):
                f = rec.get("fields", {})
                cle = str(f.get("Cle") or "").strip()
                val = f.get("Valeur")
                if val is None:
                    continue
                if cle == "seuil_encadrants_min":
                    seuils["encadrants"] = int(val)
                elif cle == "seuil_agents_hors_encadrants_min":
                    seuils["agents"] = int(val)
    except Exception:
        pass
    return seuils


def _resolve_encadrants_set(encadrants=None):
    if encadrants is not None:
        return {str(x).strip() for x in encadrants if str(x).strip()}
    return set(DEFAULT_ENCADRANTS_NAMES) | set(DEFAULT_ENCADRANTS_CODES)


def _compute_day_presence_stats(dr, agents, pending_map, absence_rules, encadrants_set):
    dt = dr["Date"]
    cur_d = dt.date() if isinstance(dt, datetime.datetime) else dt
    pres = 0.0
    enc_m = 0
    enc_am = 0
    ag_m = 0
    ag_am = 0
    for a in agents:
        matin_code = str(dr.get(f"{a}_Matin", "") or "").strip()
        apres_code = str(dr.get(f"{a}_AprèsMidi", "") or "").strip()
        matin_raw = str(dr.get(f"{a}_RawMatin", matin_code) or "").strip()
        aprem_raw = str(dr.get(f"{a}_RawAprèsMidi", apres_code) or "").strip()
        p_m = pending_map.get((cur_d, a.strip(), "Matin"), "")
        p_a = pending_map.get((cur_d, a.strip(), "AprèsMidi"), "")
        eff_matin_raw = p_m if _can_override_with_pending(matin_code, p_m) else matin_raw
        eff_aprem_raw = p_a if _can_override_with_pending(apres_code, p_a) else aprem_raw
        abs_m = is_slot_absent(eff_matin_raw, absence_rules=absence_rules, dt=dt)
        abs_a = is_slot_absent(eff_aprem_raw, absence_rules=absence_rules, dt=dt)
        if not abs_m:
            pres += 0.5
        if not abs_a:
            pres += 0.5
        is_enc = (a.strip() in encadrants_set) or (get_agent_initials(a) in encadrants_set)
        if is_enc:
            if not abs_m:
                enc_m += 1
            if not abs_a:
                enc_am += 1
        else:
            if not abs_m:
                ag_m += 1
            if not abs_a:
                ag_am += 1
    return pres, min(enc_m, enc_am), min(ag_m, ag_am)


def _is_workday_effectif_alert(dr, agents, enc_min, ag_min, seuils=None):
    dt = dr["Date"]
    if dt.weekday() >= 5:
        return False
    op = str(dr.get("Operations", "") or "").strip()
    if op == "JF" or any(str(dr.get(f"{a}_Matin", "")).strip() == "JF" for a in agents):
        return False
    s = seuils if seuils is not None else DEFAULT_SEUILS_ALERTE
    return enc_min < s.get("encadrants", SEUIL_ENCADRANTS_MIN) or ag_min < s.get("agents", SEUIL_AGENTS_HORS_ENCADRANTS_MIN)


def load_data_from_grist(api_url=None, api_key=None):
    api_url, api_key = _resolve_grist_credentials(api_url, api_key)
    doc_id = _get_doc_id()
    headers = {"Authorization": f"Bearer {api_key}"}

    agents_list = load_agents_from_grist(api_url, api_key)

    print("Interrogation de l'API Grist pour le planning...")
    resp = requests.get(f"{api_url}/docs/{doc_id}/tables/{TABLE_PLANNING}/records", headers=headers, timeout=REQUEST_TIMEOUT)
    if resp.status_code in (401, 403):
        raise GristAuthError(f"Erreur d'authentification Grist ({resp.status_code}): clé d'API invalide ou révoquée.")
    if resp.status_code != 200:
        raise RuntimeError(f"Erreur API Grist ({resp.status_code}): {resp.text}")

    records = resp.json().get("records", [])
    print(f"{len(records)} enregistrements récupérés depuis Grist.")

    rows = []
    agent_names = [a["name"] for a in agents_list]

    for r in records:
        fields = r["fields"]
        ts = fields.get("Date")
        if not ts:
            continue
        dt = datetime.datetime.fromtimestamp(ts, tz=datetime.timezone.utc)

        is_ferie = bool(fields.get("Est_Ferie", False))
        etat_json = {}
        raw_ea = fields.get("Etat_Agents")
        if raw_ea:
            try:
                etat_json = json.loads(raw_ea) if isinstance(raw_ea, str) else dict(raw_ea)
            except Exception:
                etat_json = {}

        row = {"Date": dt, "Operations": fields.get("Operations", "")}
        for a in agents_list:
            col_m = f"{a['id']}_Matin"
            col_a = f"{a['id']}_ApresMidi"
            if col_m in fields or col_a in fields:
                raw_m = fields.get(col_m, "")
                raw_a = fields.get(col_a, "")
            else:
                pair = etat_json.get(a["id"], ["", ""])
                raw_m = pair[0] if len(pair) > 0 else ""
                raw_a = pair[1] if len(pair) > 1 else ""
            row[f"{a['name']}_Matin"] = extract_valid_code(raw_m, date=dt, is_ferie=is_ferie)
            row[f"{a['name']}_AprèsMidi"] = extract_valid_code(raw_a, date=dt, is_ferie=is_ferie)
            row[f"{a['name']}_RawMatin"] = str(raw_m or "").strip()
            row[f"{a['name']}_RawAprèsMidi"] = str(raw_a or "").strip()

        rows.append(row)

    rows.sort(key=lambda r: r["Date"])
    return rows, agent_names

def load_vacances_from_grist(api_url=None, api_key=None):
    """Charge le référentiel des vacances scolaires depuis Grist avec repli automatique sur le calendrier officiel configuré."""
    try:
        api_url, api_key = _resolve_grist_credentials(api_url, api_key)
        doc_id = _get_doc_id()
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get(f"{api_url}/docs/{doc_id}/tables/Vacances_Scolaires/records", headers=headers, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            recs = resp.json().get("records", [])
            vac_list = []
            for r in recs:
                f = r.get("fields", {})
                ts_deb = f.get("Date_Debut")
                ts_fin = f.get("Date_Fin") or ts_deb
                if ts_deb and ts_fin:
                    d_deb = datetime.datetime.fromtimestamp(ts_deb, tz=datetime.timezone.utc).date()
                    d_fin = datetime.datetime.fromtimestamp(ts_fin, tz=datetime.timezone.utc).date()
                    vac_list.append((d_deb, d_fin, f.get("Libelle", "Vacances scolaires")))
            if vac_list:
                print(f"{len(vac_list)} périodes de vacances scolaires chargées depuis Grist.")
                return vac_list
    except Exception as e:
        print(f"Avertissement lors de la récupération des vacances scolaires : {e}")

    print("Utilisation du calendrier de secours configuré.")
    return [
        (datetime.date(2027, 1, 1), datetime.date(2027, 1, 3), "Fin des vacances de Noël 2026-2027"),
        (datetime.date(2027, 2, 13), datetime.date(2027, 2, 28), "Vacances d'hiver"),
        (datetime.date(2027, 4, 10), datetime.date(2027, 4, 25), "Vacances de printemps"),
        (datetime.date(2027, 5, 6), datetime.date(2027, 5, 9), "Pont de l'Ascension"),
        (datetime.date(2027, 7, 3), datetime.date(2027, 9, 1), "Vacances d'été"),
        (datetime.date(2027, 10, 23), datetime.date(2027, 11, 7), "Vacances de la Toussaint"),
        (datetime.date(2027, 12, 18), datetime.date(2027, 12, 31), "Vacances de Noël")
    ]

def _parse_pending_date(raw_val):
    """Convertit un timestamp Grist (heure Europe/Paris), une date ou une chaîne ISO en datetime.date."""
    if raw_val is None or raw_val == "":
        return None
    if isinstance(raw_val, datetime.datetime):
        return raw_val.date()
    if isinstance(raw_val, datetime.date):
        return raw_val
    if isinstance(raw_val, (int, float)):
        return datetime.datetime.fromtimestamp(raw_val, tz=_PARIS_TZ).date()
    if isinstance(raw_val, str):
        txt = raw_val.strip()[:10]
        try:
            return datetime.date.fromisoformat(txt)
        except ValueError:
            return None
    return None


def _resolve_pending_agent_name(raw_agent, agents_id_map, api_url, headers):
    """Résout un nom d'agent depuis un texte ou un identifiant numérique Grist."""
    if isinstance(raw_agent, int) or (isinstance(raw_agent, str) and raw_agent.strip().isdigit()):
        agent_id = int(raw_agent)
        if not agents_id_map:
            try:
                doc_id = _get_doc_id()
                r_ag = requests.get(
                    f"{api_url}/docs/{doc_id}/tables/Agents/records",
                    headers=headers,
                    timeout=REQUEST_TIMEOUT,
                )
                if r_ag.status_code == 200:
                    for rec in r_ag.json().get("records", []):
                        nom = str((rec.get("fields") or {}).get("Nom") or "").strip()
                        if nom:
                            agents_id_map[rec["id"]] = nom
            except Exception:
                pass
        return agents_id_map.get(agent_id, "")
    return str(raw_agent or "").strip()


def _parse_pending_slots(raw_creneau):
    """Retourne les créneaux cibles selon le libellé Creneau de Demandes_Periodes."""
    c_low = str(raw_creneau or "").strip().lower()
    if c_low in ("matin", "matin uniquement"):
        return ("Matin",)
    if c_low in ("après-midi", "apres-midi", "après-midi uniquement", "apres-midi uniquement"):
        return ("AprèsMidi",)
    return ("Matin", "AprèsMidi")


def load_pending_demands_from_grist(
    api_url=None,
    api_key=None,
    year=None,
    allowed_codes=PENDING_DEFAULT_CODES,
    feries_dates=None,
):
    """Charge les demandes en attente depuis Grist avec repli silencieux sur {}."""
    try:
        api_url, api_key = _resolve_grist_credentials(api_url, api_key)
        doc_id = _get_doc_id()
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get(
            f"{api_url}/docs/{doc_id}/tables/Demandes_Periodes/records",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code != 200:
            return {}

        if allowed_codes is None:
            allowed_set = {c.upper() for c in VALID_DAY_CODES} - CONFIDENTIAL_PENDING_CODES
        else:
            allowed_set = {str(c).strip().upper() for c in allowed_codes} - CONFIDENTIAL_PENDING_CODES

        year_start = None
        year_end = None
        if year is not None:
            year_int = int(year)
            year_start = datetime.date(year_int, 1, 1)
            year_end = datetime.date(year_int, 12, 31)

        agents_id_map = {}
        pending = {}
        for rec in resp.json().get("records", []):
            f = rec.get("fields", {})
            if str(f.get("Statut_Validation") or "").strip() != "En attente":
                continue
            if bool(f.get("Est_Valide")):
                continue

            agent_name = _resolve_pending_agent_name(f.get("Agent"), agents_id_map, api_url, headers)
            if not agent_name:
                continue

            motif_candidates = [
                str(f.get(k) or "").strip()
                for k in ("Motif", "Activite_Libre", "Motif_Conge")
                if str(f.get(k) or "").strip()
            ]
            if not motif_candidates or motif_candidates[0].lower().startswith("case vide"):
                continue

            d_deb = _parse_pending_date(f.get("Date_Debut"))
            d_fin = _parse_pending_date(f.get("Date_Fin")) or d_deb
            if not d_deb or not d_fin or d_fin < d_deb:
                continue
            if year_start is not None and (d_fin < year_start or d_deb > year_end):
                continue

            slots = _parse_pending_slots(f.get("Creneau"))
            include_off = bool(f.get("Inclure_WE_Feries"))
            cur_d = max(d_deb, year_start) if year_start is not None else d_deb
            end_d = min(d_fin, year_end) if year_end is not None else d_fin
            while cur_d <= end_d:
                is_ferie = (cur_d in feries_dates) if feries_dates is not None else True
                code = ""
                for cand in motif_candidates:
                    if cand.lower().startswith("case vide"):
                        continue
                    code = extract_valid_code(cand, date=cur_d, is_ferie=is_ferie)
                    if code:
                        break
                code_up = code.upper() if code else ""
                if code and code_up not in CONFIDENTIAL_PENDING_CODES and code_up in allowed_set:
                    is_off_day = cur_d.weekday() >= 5 or (feries_dates is not None and cur_d in feries_dates)
                    if not (is_off_day and not include_off and code_up not in PENDING_WE_AUTO_CODES):
                        for slot in slots:
                            pending[(cur_d, agent_name, slot)] = code
                cur_d += datetime.timedelta(days=1)

        return pending
    except Exception:
        return {}


def load_pap_from_grist(api_url=None, api_key=None):
    """Charge les désignations Permanences_PAP depuis Grist avec repli silencieux si la table est absente."""
    try:
        if not api_url or not api_key:
            api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}"}
        resp = requests.get(
            f"{api_url}/docs/{DOC_ID}/tables/Permanences_PAP/records",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        if resp.status_code != 200:
            return set()
        pap_set = set()
        for r in resp.json().get("records", []):
            f = r.get("fields", {})
            dt_val = _parse_pending_date(f.get("Date"))
            if dt_val is None:
                continue
            ag_nom = str(f.get("Agent") or "").strip()
            ag_code = str(f.get("Code_Agent") or "").strip()
            if ag_nom:
                pap_set.add((dt_val, ag_nom))
            if ag_code:
                pap_set.add((dt_val, ag_code))
        return pap_set
    except Exception:
        return set()


def _is_agent_pap(cur_d, agent_name, pap_assignments):
    if not pap_assignments or cur_d is None:
        return False
    ag = str(agent_name or "").strip()
    return (cur_d, ag) in pap_assignments or (cur_d, agent_name) in pap_assignments


def create_linear_planning(ws, df, agents, vacances_list=None, absence_rules=None, pending_demands=None, encadrants=None, seuils=None, pap_assignments=None):
    """Génère la feuille Planning_partage enrichie (en-têtes 2 niveaux, volets figés, nuancier flashy et mise en page A3 R/V)."""
    if hasattr(df, "to_dict"):
        df = df.to_dict(orient="records")
    print("Génération de la vue linéaire enrichie (Planning partagé)...")
    ws.freeze_panes = 'D3'

    # Configuration de la page pour impression A3 recto/verso (1 semestre par face)
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 2
    ws.print_title_rows = '1:2'

    # 1. En-tête Ligne 1
    title_cell = ws.cell(row=1, column=1, value=f"PLANNING PARTAGÉ {SERVICE_NOM.upper()}")
    title_cell.font = Font(name='Arial', size=11, bold=True, color='1F4E79')
    title_cell.alignment = CENTER
    title_cell.fill = PatternFill(start_color="D9E1F2", end_color="D9E1F2", fill_type="solid")
    title_cell.border = HEADER_BORDER

    ws.merge_cells(start_row=1, start_column=1, end_row=1, end_column=3)
    for c in range(1, 4):
        ws.cell(row=1, column=c).border = HEADER_BORDER

    agent_header_fill = PatternFill(start_color="EAEEF3", end_color="EAEEF3", fill_type="solid")
    for i, a in enumerate(agents):
        c_start = 4 + i * 2
        c_end = c_start + 1
        ws.merge_cells(start_row=1, start_column=c_start, end_row=1, end_column=c_end)
        cell = ws.cell(row=1, column=c_start, value=a)
        cell.font = BOLD_FONT
        cell.alignment = CENTER
        cell.fill = agent_header_fill
        cell.border = HEADER_BORDER
        ws.cell(row=1, column=c_end).border = HEADER_BORDER

    # 2. En-tête Ligne 2 (Sous-en-têtes intermédiaires)
    sub_headers = [("Date", 13), ("Opérations / Réunions", 28), ("Effectifs\nprésents", 11)]
    sub_fill = PatternFill(start_color="F2F2F2", end_color="F2F2F2", fill_type="solid")

    for col_idx, (label, width) in enumerate(sub_headers, start=1):
        c_cell = ws.cell(row=2, column=col_idx, value=label)
        c_cell.font = SMALL_BOLD_FONT
        c_cell.alignment = WRAP_ALIGNMENT
        c_cell.fill = sub_fill
        c_cell.border = HEADER_BORDER
        ws.column_dimensions[get_column_letter(col_idx)].width = width

    for i in range(len(agents)):
        c_m = ws.cell(row=2, column=4 + i * 2, value="MATIN")
        c_m.font = SMALL_BOLD_FONT
        c_m.alignment = CENTER
        c_m.fill = sub_fill
        c_m.border = HEADER_BORDER

        c_a = ws.cell(row=2, column=4 + i * 2 + 1, value="APRÈS-MIDI")
        c_a.font = SMALL_BOLD_FONT
        c_a.alignment = CENTER
        c_a.fill = sub_fill
        c_a.border = HEADER_BORDER

        ws.column_dimensions[get_column_letter(4 + i * 2)].width = 9.5
        ws.column_dimensions[get_column_letter(4 + i * 2 + 1)].width = 9.5

    ws.row_dimensions[1].height = 28
    ws.row_dimensions[2].height = 22

    # 3. Lignes de données
    weekend_fill = PatternFill(start_color="FFE0B2", end_color="FFE0B2", fill_type="solid")
    holiday_fill = PatternFill(start_color="2196F3", end_color="2196F3", fill_type="solid")
    vacation_fill = PatternFill(start_color="F3F0FF", end_color="F3F0FF", fill_type="solid")
    vacation_font = Font(name='Arial', size=10, bold=False, color='5F3DC4')
    low_pres_fill = PatternFill(start_color="F8CECC", end_color="F8CECC", fill_type="solid")
    low_pres_font = Font(name='Arial', size=10, bold=True, color='9C0006')

    for di, dr in enumerate(df):
        r = 3 + di
        dt = dr['Date']
        op = str(dr.get('Operations', '')).strip()

        # Date
        date_cell = ws.cell(row=r, column=1, value=format_date_french(dt))
        date_cell.alignment = CENTER
        date_cell.border = THIN_BORDER
        date_cell.font = BOLD_FONT if dt.weekday() >= 5 else REGULAR_FONT
        cur_d = dt.date() if isinstance(dt, datetime.datetime) else dt
        is_vac = any(d_deb <= cur_d <= d_fin for d_deb, d_fin, _ in (vacances_list or []))
        if dt.weekday() >= 5:
            date_cell.fill = weekend_fill
        elif op == "JF" or any(str(dr.get(f"{a}_Matin", "")).strip() == "JF" for a in agents):
            date_cell.fill = holiday_fill
            date_cell.font = BOLD_WHITE_FONT
        elif is_vac:
            date_cell.fill = vacation_fill
            date_cell.font = vacation_font

        # Opérations / Réunions
        op_cell = ws.cell(row=r, column=2, value=op if op else "")
        op_cell.alignment = CENTER
        op_cell.border = THIN_BORDER
        op_cell.font = BOLD_FONT if op == "JF" else REGULAR_FONT
        if op == "JF":
            op_cell.fill = holiday_fill
            op_cell.font = BOLD_WHITE_FONT

        # Décompte effectifs présents (inclut les souhaits en attente affichés)
        pending_map = pending_demands or {}
        enc_set = _resolve_encadrants_set(encadrants)
        pres, enc_min, ag_min = _compute_day_presence_stats(dr, agents, pending_map, absence_rules, enc_set)

        pres_cell = ws.cell(row=r, column=3, value=int(pres) if pres == int(pres) else f"{pres:.1f}")
        pres_cell.alignment = CENTER
        pres_cell.border = THIN_BORDER
        pres_cell.font = BOLD_FONT

        if _is_workday_effectif_alert(dr, agents, enc_min, ag_min, seuils=seuils):
            pres_cell.fill = low_pres_fill
            pres_cell.font = low_pres_font
        else:
            pres_cell.fill = PatternFill(start_color="FAFAFA", end_color="FAFAFA", fill_type="solid")

        # Cellules agents matin et après-midi
        for i, a in enumerate(agents):
            matin_code = str(dr.get(f"{a}_Matin", "")).strip()
            apres_code = str(dr.get(f"{a}_AprèsMidi", "")).strip()
            is_pap = _is_agent_pap(cur_d, a, pap_assignments)

            c_m = ws.cell(row=r, column=4 + i * 2)
            c_m.alignment = CENTER
            p_m = pending_map.get((cur_d, a.strip(), "Matin"), "")
            if _can_override_with_pending(matin_code, p_m):
                c_m.value = format_planning_cell_display(f"{p_m} ?")
                p_fill, p_font, p_border = _get_pending_style(p_m)
                c_m.fill = p_fill
                c_m.font = p_font
                c_m.border = p_border
            elif matin_code:
                disp_m = format_planning_cell_display(matin_code)
                c_m.value = f"{disp_m} (PAP)" if is_pap else disp_m
                c_m.border = THIN_BORDER
                if is_pap and not is_slot_absent(matin_code, absence_rules, cur_d):
                    c_m.fill = PAP_FILL
                    c_m.font = PAP_FONT
                else:
                    col_m = FLASHY_PALETTE.get(matin_code, "FFFFFF")
                    c_m.fill = PatternFill(start_color=col_m, end_color=col_m, fill_type="solid")
                    c_m.font = BOLD_WHITE_FONT if matin_code in DARK_BACKGROUNDS else BOLD_FONT
            else:
                c_m.value = "PAP" if is_pap else ""
                c_m.border = THIN_BORDER
                if is_pap:
                    c_m.fill = PAP_FILL
                    c_m.font = PAP_FONT
                else:
                    c_m.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
                    c_m.font = REGULAR_FONT

            c_a = ws.cell(row=r, column=4 + i * 2 + 1)
            c_a.alignment = CENTER
            p_a = pending_map.get((cur_d, a.strip(), "AprèsMidi"), "")
            if _can_override_with_pending(apres_code, p_a):
                c_a.value = format_planning_cell_display(f"{p_a} ?")
                p_fill, p_font, p_border = _get_pending_style(p_a)
                c_a.fill = p_fill
                c_a.font = p_font
                c_a.border = p_border
            elif apres_code:
                disp_a = format_planning_cell_display(apres_code)
                c_a.value = f"{disp_a} (PAP)" if is_pap else disp_a
                c_a.border = THIN_BORDER
                if is_pap and not is_slot_absent(apres_code, absence_rules, cur_d):
                    c_a.fill = PAP_FILL
                    c_a.font = PAP_FONT
                else:
                    col_a = FLASHY_PALETTE.get(apres_code, "FFFFFF")
                    c_a.fill = PatternFill(start_color=col_a, end_color=col_a, fill_type="solid")
                    c_a.font = BOLD_WHITE_FONT if apres_code in DARK_BACKGROUNDS else BOLD_FONT
            else:
                c_a.value = "PAP" if is_pap else ""
                c_a.border = THIN_BORDER
                if is_pap:
                    c_a.fill = PAP_FILL
                    c_a.font = PAP_FONT
                else:
                    c_a.fill = PatternFill(start_color="FFFFFF", end_color="FFFFFF", fill_type="solid")
                    c_a.font = REGULAR_FONT

        ws.row_dimensions[r].height = 22

        # Saut de page horizontal au 30 juin pour l'impression A3 recto/verso
        if dt.month == 6 and dt.day == 30:
            ws.row_breaks.append(Break(id=r))

    ws.oddFooter.left.text = PENDING_LEGEND_TEXT

def calculate_totals(df, agents, pending_demands=None, pap_assignments=None):
    if hasattr(df, "to_dict"):
        df = df.to_dict(orient="records")
    types = list(VALID_DAY_CODES) + ["PAP"]
    tot = {a: {t: 0 for t in types} for a in agents}
    pending_map = pending_demands or {}

    for day in df:
        cur_d = _parse_pending_date(day.get("Date")) if (pending_map or pap_assignments) else None
        for a in agents:
            raw_m = str(day.get(f"{a}_Matin", "") or "").strip()
            raw_a = str(day.get(f"{a}_AprèsMidi", "") or "").strip()
            if pending_map and cur_d is not None:
                p_m = pending_map.get((cur_d, a.strip(), "Matin"), "")
                p_a = pending_map.get((cur_d, a.strip(), "AprèsMidi"), "")
                matin = p_m if _can_override_with_pending(raw_m, p_m) else raw_m
                après_midi = p_a if _can_override_with_pending(raw_a, p_a) else raw_a
            else:
                matin = raw_m
                après_midi = raw_a

            if _is_agent_pap(cur_d, a, pap_assignments):
                if not (is_slot_absent(matin, dt=cur_d) and is_slot_absent(après_midi, dt=cur_d)):
                    tot[a]["PAP"] += 1

            if matin == après_midi and matin != "" and not matin.startswith("1/2 "):
                if matin in tot[a]:
                    tot[a][matin] += 1
            elif matin.startswith("1/2 ") and après_midi == "":
                if matin in tot[a]:
                    tot[a][matin] += 1
            elif après_midi.startswith("1/2 ") and matin == "":
                if après_midi in tot[a]:
                    tot[a][après_midi] += 1
            elif matin.startswith("1/2 ") and après_midi.startswith("1/2 "):
                if matin in tot[a]:
                    tot[a][matin] += 1
                if après_midi in tot[a]:
                    tot[a][après_midi] += 1
            elif matin != "" and après_midi == "" and not matin.startswith("1/2 "):
                demi_type = f"1/2 {matin}"
                if demi_type in tot[a]:
                    tot[a][demi_type] += 1
                if matin in tot[a]:
                    tot[a][matin] += 1
            elif après_midi != "" and matin == "" and not après_midi.startswith("1/2 "):
                demi_type = f"1/2 {après_midi}"
                if demi_type in tot[a]:
                    tot[a][demi_type] += 1
                if après_midi in tot[a]:
                    tot[a][après_midi] += 1
            elif matin != après_midi and matin != "" and après_midi != "":
                if not matin.startswith("1/2 "):
                    demi_m = f"1/2 {matin}"
                    if demi_m in tot[a]:
                        tot[a][demi_m] += 1
                if not après_midi.startswith("1/2 "):
                    demi_a = f"1/2 {après_midi}"
                    if demi_a in tot[a]:
                        tot[a][demi_a] += 1
                if matin in tot[a]:
                    tot[a][matin] += 1
                if après_midi in tot[a]:
                    tot[a][après_midi] += 1

    return tot


def calculate_pending_totals(df, agents, pending_demands=None, codes=PENDING_DEFAULT_CODES):
    """Calcule le nombre de jours/demi-journées issus de demandes en attente par agent et par code."""
    if hasattr(df, "to_dict"):
        df = df.to_dict(orient="records")
    ptot = {a: {c: 0 for c in codes} for a in agents}
    pending_map = pending_demands or {}
    if not pending_map:
        return ptot

    for day in df:
        cur_d = _parse_pending_date(day.get("Date"))
        if cur_d is None:
            continue
        for a in agents:
            raw_m = str(day.get(f"{a}_Matin", "") or "").strip()
            raw_a = str(day.get(f"{a}_AprèsMidi", "") or "").strip()
            p_m = pending_map.get((cur_d, a.strip(), "Matin"), "")
            p_a = pending_map.get((cur_d, a.strip(), "AprèsMidi"), "")
            eff_pm = p_m if _can_override_with_pending(raw_m, p_m) else ""
            eff_pa = p_a if _can_override_with_pending(raw_a, p_a) else ""
            if eff_pm and eff_pm == eff_pa:
                if eff_pm in ptot[a]:
                    ptot[a][eff_pm] += 1
            else:
                if eff_pm in ptot[a]:
                    ptot[a][eff_pm] += 1
                if eff_pa in ptot[a]:
                    ptot[a][eff_pa] += 1

    return ptot


def create_synthesis(ws, df, agents, start_row, pending_demands=None, pap_assignments=None):
    types = [
        "ST", "DT", "JFT", "ASEN", "ASIE", "FORM", "PAP", "JF", "Repos",
        "RH", "1/2 RH", "JOP", "1/2 JOP", "RC", "1/2 RC",
        "REC", "1/2 REC", "RJOP", "1/2 RJOP", "RHN", "1/2 RHN", "JSOL",
        "TT_FLOT", "1/2 TT_FLOT",
        "CA", "1/2 CA", "CAEX", "1/2 CAEX", "CAMA", "1/2 CAMA", "FRAC", "1/2 FRAC", "CET",
        "RTT", "1/2 RTT", "ASA", "1/2 ASA", "MO", "1/2 MO", "CM", "CPAT", "ADOP", "TP", "1/2 TP",
    ]
    totals = calculate_totals(df, agents, pending_demands=pending_demands, pap_assignments=pap_assignments)
    pending_totals = calculate_pending_totals(df, agents, pending_demands=pending_demands)
    ws.cell(row=start_row, column=1, value="Type de jour").font = BOLD_FONT
    ws.cell(row=start_row + 1, column=1, value="Libellé").font = BOLD_FONT
    for c, a in enumerate(agents, start=2):
        ws.cell(row=start_row + 1, column=c, value=get_agent_initials(a)).font = BOLD_FONT
        ws.cell(row=start_row + 1, column=c).alignment = CENTER
    for ri, t in enumerate(types, start=start_row + 2):
        ws.cell(row=ri, column=1, value=t).font = BOLD_FONT
        ws.cell(row=ri, column=1).alignment = CENTER
        fill_color = FLASHY_PALETTE.get(t, "FFFFFF")
        fill = PatternFill(start_color=fill_color, end_color=fill_color, fill_type="solid")
        for c in range(2, 2 + len(agents)):
            cell = ws.cell(row=ri, column=c, value=totals[agents[c - 2]].get(t, 0))
            cell.fill = fill
            cell.font = BOLD_WHITE_FONT if t in DARK_BACKGROUNDS else BOLD_FONT
            cell.border = THIN_BORDER
            cell.alignment = CENTER

    pend_start = start_row + 2 + len(types) + 1
    hdr_cell = ws.cell(row=pend_start, column=1, value="Dont en attente")
    hdr_cell.font = Font(name='Arial', size=9, bold=True, italic=True, color='1B5E20')
    for idx, code in enumerate(PENDING_DEFAULT_CODES, start=1):
        ri = pend_start + idx
        p_fill, p_font, p_border = _get_pending_style(code)
        lbl_cell = ws.cell(row=ri, column=1, value=f"{code} ?")
        lbl_cell.font = p_font
        lbl_cell.alignment = CENTER
        lbl_cell.fill = p_fill
        lbl_cell.border = p_border
        for c in range(2, 2 + len(agents)):
            cell = ws.cell(row=ri, column=c, value=pending_totals[agents[c - 2]].get(code, 0))
            cell.fill = p_fill
            cell.font = p_font
            cell.border = p_border
            cell.alignment = CENTER

    note_row = pend_start + len(PENDING_DEFAULT_CODES) + 2
    note_cell = ws.cell(row=note_row, column=1, value=PENDING_LEGEND_TEXT)
    note_cell.font = Font(name='Arial', size=9, italic=True, color='4B5563')
    ws.oddFooter.left.text = PENDING_LEGEND_TEXT

    ws.column_dimensions['A'].width = 18
    for c in range(2, 2 + len(agents)):
        ws.column_dimensions[get_column_letter(c)].width = 8

def apply_formatting_and_present(ws, df, agents, block_start_cols, group_start_rows, vacances_list=None, absence_rules=None, pending_demands=None, encadrants=None, seuils=None, pap_assignments=None):
    if hasattr(df, "to_dict"):
        df = df.to_dict(orient="records")
    month_title_fill = PatternFill(start_color="D0E1FD", end_color="D0E1FD", fill_type="solid")
    month_title_alignment = Alignment(horizontal='center', vertical='center')

    date_col_width = 12
    agent_col_width = 8.5
    pres_col_width = 9
    row_height = 30

    for m in range(1, 13):
        g = (m - 1) // 3
        sr = group_start_rows[g]
        sc = block_start_cols[m]

        month_cell = ws.cell(row=sr + 1, column=sc, value=MONTHS[m])
        month_cell.fill = month_title_fill
        month_cell.font = LARGE_BOLD_FONT
        month_cell.alignment = month_title_alignment
        month_cell.border = THIN_BORDER

        header_row = sr + 1
        for i, a in enumerate(agents):
            cell = ws.cell(row=header_row, column=sc + 1 + i, value=get_agent_initials(a))
            cell.fill = PatternFill(start_color="D3D3D3", end_color="D3D3D3", fill_type="solid")
            cell.alignment = CENTER
            cell.font = BOLD_FONT
            cell.border = THIN_BORDER

        pres_col = sc + 1 + len(agents)
        pres_header = ws.cell(row=header_row, column=pres_col, value="Agents\nprésents")
        pres_header.fill = PatternFill(start_color="FFC1CC", end_color="FFC1CC", fill_type="solid")
        pres_header.alignment = WRAP_ALIGNMENT
        pres_header.font = BOLD_FONT
        pres_header.border = THIN_BORDER

        month_data = [row for row in df if row['Date'].month == m]
        for di, dr in enumerate(month_data):
            r = sr + 2 + di

            date_cell = ws.cell(row=r, column=sc, value=format_date_french(dr['Date']))
            date_cell.border = THIN_BORDER
            date_cell.alignment = CENTER
            cur_d = dr['Date'].date() if isinstance(dr['Date'], datetime.datetime) else dr['Date']
            is_vac = any(d_deb <= cur_d <= d_fin for d_deb, d_fin, _ in (vacances_list or []))
            if dr['Date'].weekday() >= 5:
                date_cell.fill = PatternFill(start_color="FCE5CD", end_color="FCE5CD", fill_type="solid")
            elif any(str(dr.get(f"{a}_Matin", "")).strip() == "JF" for a in agents):
                date_cell.fill = PatternFill(start_color="90CAF9", end_color="90CAF9", fill_type="solid")
            elif is_vac:
                date_cell.fill = PatternFill(start_color="F3F0FF", end_color="F3F0FF", fill_type="solid")
                date_cell.font = Font(name='Arial', size=10, bold=False, color='5F3DC4')

            pending_map = pending_demands or {}
            enc_set = _resolve_encadrants_set(encadrants)
            pres, enc_min, ag_min = _compute_day_presence_stats(dr, agents, pending_map, absence_rules, enc_set)

            pres_cell = ws.cell(row=r, column=pres_col, value=int(pres) if pres == int(pres) else f"{pres:.1f}" if pres > 0 else 0)
            pres_cell.font = BOLD_FONT
            pres_cell.alignment = WRAP_ALIGNMENT
            pres_cell.border = THIN_BORDER
            if _is_workday_effectif_alert(dr, agents, enc_min, ag_min, seuils=seuils):
                pres_cell.fill = PatternFill(start_color="F8CECC", end_color="F8CECC", fill_type="solid")
            else:
                pres_cell.fill = PatternFill(start_color="FFC1CC", end_color="FFC1CC", fill_type="solid")

            for i, a in enumerate(agents):
                matin = str(dr.get(f"{a}_Matin", "") or "").strip()
                après_midi = str(dr.get(f"{a}_AprèsMidi", "") or "").strip()
                raw_p_m = pending_map.get((cur_d, a.strip(), "Matin"), "")
                raw_p_a = pending_map.get((cur_d, a.strip(), "AprèsMidi"), "")
                p_m = raw_p_m if _can_override_with_pending(matin, raw_p_m) else ""
                p_a = raw_p_a if _can_override_with_pending(après_midi, raw_p_a) else ""
                eff_matin = "" if p_m else matin
                eff_aprem = "" if p_a else après_midi

                col_idx = sc + 1 + i
                cell_obj = ws.cell(row=r, column=col_idx)
                cell_obj.border = THIN_BORDER
                cell_obj.alignment = WRAP_ALIGNMENT
                cell_obj.font = BOLD_FONT
                is_pap = _is_agent_pap(cur_d, a, pap_assignments)

                if not p_m and not p_a:
                    if eff_matin == eff_aprem and eff_matin != "":
                        code = eff_matin
                    elif eff_matin == "" and eff_aprem.startswith("1/2 "):
                        code = eff_aprem
                    elif eff_aprem == "" and eff_matin.startswith("1/2 "):
                        code = eff_matin
                    elif eff_matin.startswith("1/2 ") and eff_aprem.startswith("1/2 "):
                        code = f"{eff_matin}\n{eff_aprem}"
                    elif eff_matin != "" and eff_aprem == "":
                        code = f"1/2 {eff_matin}"
                    elif eff_matin == "" and eff_aprem != "":
                        code = f"1/2 {eff_aprem}"
                    elif eff_matin != eff_aprem and eff_matin != "" and eff_aprem != "":
                        code = f"{eff_matin}\n{eff_aprem}"
                    else:
                        code = ""

                    if code:
                        code_str = str(code).strip()
                        disp_str = format_planning_cell_display(code_str)
                        cell_obj.value = f"{disp_str}\nPAP" if is_pap else disp_str
                        if "\n" in code_str:
                            cell_obj.fill = PatternFill(start_color="FF0000", end_color="FF0000", fill_type="solid")
                            cell_obj.font = Font(name='Arial', size=10, bold=True, color="FFFFFF")
                        elif is_pap and not (is_slot_absent(eff_matin, absence_rules, cur_d) or is_slot_absent(eff_aprem, absence_rules, cur_d)):
                            cell_obj.fill = PAP_FILL
                            cell_obj.font = PAP_FONT
                        else:
                            col = FLASHY_PALETTE.get(code_str, FLASHY_PALETTE["DEFAULT"])
                            cell_obj.fill = PatternFill(start_color=col, end_color=col, fill_type="solid")
                            if code_str in DARK_BACKGROUNDS:
                                cell_obj.font = BOLD_WHITE_FONT
                            else:
                                cell_obj.font = BOLD_FONT
                    else:
                        if is_pap:
                            cell_obj.value = "PAP"
                            cell_obj.fill = PAP_FILL
                            cell_obj.font = PAP_FONT
                        else:
                            cell_obj.value = ""
                elif not eff_matin and not eff_aprem:
                    if p_m == p_a and p_m != "":
                        code_str = f"{p_m} ?"
                        primary = p_m
                    elif p_m != "" and p_a == "":
                        code_str = f"{p_m} ?" if p_m.startswith("1/2 ") else f"1/2 {p_m} ?"
                        primary = p_m
                    elif p_a != "" and p_m == "":
                        code_str = f"{p_a} ?" if p_a.startswith("1/2 ") else f"1/2 {p_a} ?"
                        primary = p_a
                    else:
                        code_str = f"{p_m} ?\n{p_a} ?"
                        primary = p_m
                    cell_obj.value = format_planning_cell_display(code_str)
                    p_fill, p_font, p_border = _get_pending_style(primary)
                    cell_obj.fill = p_fill
                    cell_obj.font = p_font
                    cell_obj.border = p_border
                else:
                    left_lbl = format_planning_cell_display(eff_matin if eff_matin else f"{p_m} ?")
                    right_lbl = format_planning_cell_display(eff_aprem if eff_aprem else f"{p_a} ?")
                    cell_obj.value = f"{left_lbl}\n{right_lbl}"
                    val_code = eff_matin or eff_aprem
                    pend_code = p_m or p_a
                    col = FLASHY_PALETTE.get(val_code, FLASHY_PALETTE["DEFAULT"])
                    cell_obj.fill = PatternFill(start_color=col, end_color=col, fill_type="solid")
                    cell_obj.font = BOLD_WHITE_FONT if val_code in DARK_BACKGROUNDS else BOLD_FONT
                    cell_obj.border = _get_pending_style(pend_code)[2]

            ws.row_dimensions[r].height = row_height

        ws.column_dimensions[get_column_letter(sc)].width = date_col_width
        for i in range(len(agents)):
            col_letter = get_column_letter(sc + 1 + i)
            ws.column_dimensions[col_letter].width = agent_col_width
        col_letter = get_column_letter(pres_col)
        ws.column_dimensions[col_letter].width = pres_col_width

    # Configuration d'impression : A3 paysage, centrage et 1 semestre (2 lignes de 3 mois) par page
    ws.page_setup.orientation = ws.ORIENTATION_LANDSCAPE
    ws.page_setup.paperSize = ws.PAPERSIZE_A3
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = 1
    ws.page_setup.fitToHeight = 2
    ws.print_options.horizontalCentered = True
    ws.print_options.verticalCentered = True
    ws.page_margins.left = 0.25
    ws.page_margins.right = 0.25
    ws.page_margins.top = 0.3
    ws.page_margins.bottom = 0.3
    if 2 in group_start_rows:
        ws.row_breaks.append(Break(id=group_start_rows[2] - 1))
    ws.oddFooter.left.text = PENDING_LEGEND_TEXT
    if group_start_rows:
        legend_row = ws.max_row + 2
        legend_cell = ws.cell(row=legend_row, column=1, value=PENDING_LEGEND_TEXT)
        legend_cell.font = Font(name='Arial', size=9, italic=True, color='4B5563')

def create_planning_partage_final(df, agents, path, vacances_list=None, absence_rules=None, pending_demands=None, encadrants=None, seuils=None, pap_assignments=None):
    if hasattr(df, "to_dict"):
        df = df.to_dict(orient="records")
    if vacances_list is None:
        vacances_list = load_vacances_from_grist()
    print(f"Génération du classeur Excel planning partagé enrichi : {path}...")
    wb = Workbook()

    # Feuille 1 : Planning partagé linéaire annuel (enrichi)
    ws_linear = wb.active
    ws_linear.title = "Planning_partage"
    create_linear_planning(
        ws_linear,
        df,
        agents,
        vacances_list,
        absence_rules=absence_rules,
        pending_demands=pending_demands,
        encadrants=encadrants,
        seuils=seuils,
        pap_assignments=pap_assignments,
    )

    # Feuille 2 : Planning trimestriel officiel
    ws_trimestriel = wb.create_sheet("Planning_trimestriel")
    groups = [range(1, 4), range(4, 7), range(7, 10), range(10, 13)]
    block_start_cols = {}
    group_start_rows = {}
    current_row = 1

    for g_idx, month_range in enumerate(groups):
        group_start_rows[g_idx] = current_row
        max_days = 0
        for month in month_range:
            if month == month_range.start:
                col = 1
            else:
                prev = month - 1
                col = block_start_cols[prev] + len(agents) + 1 + 2
            block_start_cols[month] = col
            for i, a in enumerate(agents):
                ws_trimestriel.cell(row=current_row + 1, column=col + 1 + i, value=get_agent_initials(a))
            ws_trimestriel.cell(row=current_row + 1, column=col + 1 + len(agents), value="Agents\nprésents")
            mdata = [row for row in df if row['Date'].month == month]
            for di, dr in enumerate(mdata):
                r = current_row + 2 + di
                ws_trimestriel.cell(row=r, column=col, value=format_date_french(dr['Date']))
            max_days = max(max_days, len(mdata))
        current_row += max_days + 5

    apply_formatting_and_present(
        ws_trimestriel,
        df,
        agents,
        block_start_cols,
        group_start_rows,
        vacances_list,
        absence_rules=absence_rules,
        pending_demands=pending_demands,
        encadrants=encadrants,
        seuils=seuils,
        pap_assignments=pap_assignments,
    )

    # Feuille 3 : Synthèse annuelle
    ws_syn = wb.create_sheet("Synthese_annuelle")
    create_synthesis(ws_syn, df, agents, 1, pending_demands=pending_demands, pap_assignments=pap_assignments)

    # Définir la feuille trimestrielle comme onglet actif par défaut
    wb.active = ws_trimestriel

    wb.save(path)
    print(f"Classeur Excel officiel complet généré : {path}")

def main():
    print("=" * 70)
    print("      EXPORTATION OFFICIELLE DU PLANNING PARTAGÉ DEPUIS GRIST")
    print("=" * 70)

    try:
        # 1. Lecture directe de la grille quotidienne calculée en temps réel dans Grist
        print("Lecture directe de la grille quotidienne calculée en temps réel dans Grist...")

        df, agents = load_data_from_grist()
        if not df:
            print("Aucune donnée trouvée dans la table Grist Planning.")
            return

        vacances_list = load_vacances_from_grist()
        absence_rules = load_absence_rules_from_grist()
        pending_demands = load_pending_demands_from_grist()
        agents_meta = load_agents_from_grist()
        encadrants = {a["name"] for a in agents_meta if a.get("est_encadrant")} | {a["id"] for a in agents_meta if a.get("est_encadrant")}
        seuils = load_seuils_from_grist()
        pap_assignments = load_pap_from_grist()

        timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
        versioned_file = os.path.join(ARCHIVES_DIR, f"Planning_partage_{timestamp}.xlsx")
        latest_file = os.path.join(OUTPUT_DIR, EXPORT_FILENAME)

        create_planning_partage_final(
            df,
            agents,
            versioned_file,
            vacances_list,
            absence_rules=absence_rules,
            pending_demands=pending_demands,
            encadrants=encadrants,
            seuils=seuils,
            pap_assignments=pap_assignments,
        )
        create_planning_partage_final(
            df,
            agents,
            latest_file,
            vacances_list,
            absence_rules=absence_rules,
            pending_demands=pending_demands,
            encadrants=encadrants,
            seuils=seuils,
            pap_assignments=pap_assignments,
        )

        print("\nTraitement achevé sans erreur.")
        print(f"Fichier de travail : {latest_file}")
        print(f"Fichier horodaté : {versioned_file}")

    except Exception as e:
        print(f"\nErreur critique lors de l'export : {e}", file=sys.stderr)
        sys.exit(1)

if __name__ == "__main__":
    main()
