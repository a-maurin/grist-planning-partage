# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""Générateur et script de déploiement de la page en lecture seule '❓ Aide et légende'."""

import json
import requests

from config import DOC_ID, get_grist_credentials

FORMULE_AIDE_LEGENDE_HTML = '''import html

codes = list(Referentiel_Codes.lookupRecords(sort_by="id"))

PASTEL_PALETTE = {
    "REPOS": ("#fff4e6", "#d9480f"),
    "JF": ("#d0ebff", "#1864ab"),
    "RH": ("#ffe8cc", "#c2410c"),
    "JOP": ("#ffe8cc", "#c2410c"),
    "RC": ("#ffe8cc", "#c2410c"),
    "REC": ("#ffe8cc", "#c2410c"),
    "RJOP": ("#ffe8cc", "#c2410c"),
    "RHN": ("#ffe8cc", "#c2410c"),
    "JSOL": ("#ffe8cc", "#c2410c"),
    "CA": ("#f3d9fa", "#862e9c"),
    "CAEX": ("#f3d9fa", "#862e9c"),
    "CAMA": ("#f3d9fa", "#862e9c"),
    "FRAC": ("#f3d9fa", "#862e9c"),
    "CET": ("#f3d9fa", "#862e9c"),
    "RTT": ("#f3d9fa", "#862e9c"),
    "ASA": ("#fce4ec", "#ad1457"),
    "MO": ("#ffebee", "#b71c1c"),
    "CM": ("#ffebee", "#b71c1c"),
    "CPAT": ("#ffebee", "#b71c1c"),
    "ADOP": ("#ffebee", "#b71c1c"),
    "TP": ("#f1f5f9", "#334155"),
    "TT_FLOT": ("#c5f6fa", "#0c8599"),
    "FORM": ("#e8eaf6", "#283593"),
    "RS": ("#e9ecef", "#495057"),
    "RCM": ("#e9ecef", "#495057"),
    "ST": ("#d3f9d8", "#2b8a3e"),
    "DT": ("#d3f9d8", "#2b8a3e"),
    "JFT": ("#d3f9d8", "#2b8a3e"),
    "ASIE": ("#fff3bf", "#f08c00"),
    "ASEN": ("#fff3bf", "#f08c00"),
}

def _style_pastille(base_code, couleur_brute):
    if base_code in PASTEL_PALETTE:
        return PASTEL_PALETTE[base_code]
    bg = str(couleur_brute or "").strip()
    h = bg[1:] if bg.startswith("#") else ""
    if len(h) == 3:
        h = "".join(ch * 2 for ch in h)
        bg = "#" + h
    if len(h) == 6:
        try:
            r, g, b = int(h[0:2], 16), int(h[2:4], 16), int(h[4:6], 16)
            lum = 0.299 * r + 0.587 * g + 0.114 * b
            return (bg, "#ffffff" if lum < 150 else "#0f172a")
        except ValueError:
            pass
    return ("#f1f3f5", "#212529")

codes_conges = ["CA", "CAEX", "CAMA", "FRAC", "CET", "RTT", "RH", "JOP", "RC", "REC", "RJOP", "RHN", "JSOL", "REPOS", "JF"]
codes_absences = ["ASA", "MO", "CM", "CPAT", "ADOP", "TP"]
codes_activites = ["TT_FLOT", "FORM", "RS", "RCM"]
codes_astreintes = ["ST", "DT", "JFT", "ASIE", "ASEN"]

ordre_par_famille = {
    "conges": {c: i for i, c in enumerate(codes_conges)},
    "absences": {c: i for i, c in enumerate(codes_absences)},
    "activites": {c: i for i, c in enumerate(codes_activites)},
    "astreintes_we": {c: i for i, c in enumerate(codes_astreintes)},
}
set_conges = set(codes_conges)
set_absences = set(codes_absences)
set_activites = set(codes_activites)
set_astreintes = set(codes_astreintes)

groups = {}
for idx, c in enumerate(codes):
    code_txt = str(c.Code or "").strip()
    if not code_txt:
        continue
    up = " ".join(code_txt.upper().split())
    base = " ".join(up.replace("1/2", "").split())
    is_half = (base != up) and bool(base)
    if not base:
        base = up
        is_half = False
    cat = str(c.Categorie or "").strip()
    libelle = str(c.Libelle or code_txt).strip()
    desc = str(c.Description or "").strip()
    couleur = str(c.Couleur or "").strip()
    absent = bool(c.Compte_Absent)

    grp = groups.get(base)
    if grp is None:
        grp = {
            "base": base,
            "main_code": "" if is_half else code_txt,
            "half_codes": [code_txt] if is_half else [],
            "libelle": libelle,
            "desc": desc,
            "couleur": couleur,
            "absent": absent,
            "cat": cat,
            "order_idx": idx,
        }
        groups[base] = grp
    elif is_half:
        if code_txt not in grp["half_codes"]:
            grp["half_codes"].append(code_txt)
    else:
        grp["main_code"] = code_txt
        grp["libelle"] = libelle
        grp["desc"] = desc
        grp["couleur"] = couleur
        grp["absent"] = absent
        grp["cat"] = cat
        grp["order_idx"] = idx

familles = [
    ("conges", "Congés et repos", "Congés annuels, RTT, repos de cycle ou compensateurs et jours fériés.", []),
    ("absences", "Absences autorisées, maladie et temps partiel", "Autorisations spéciales d'absence, arrêts maladie et temps partiel.", []),
    ("activites", "Télétravail, formations et activités", "Télétravail (TT_FLOT, affiché TT dans les cellules étroites du planning annuel), formations, réunions et activités de service. Une activité paramétrée en « Compté absent » retranche l'agent des effectifs présents (journée ou demi-journée) tout en restant une déclaration directe sans validation hiérarchique.", []),
    ("astreintes_we", "Astreintes et week-ends travaillés", "Samedis, dimanches ou jours fériés travaillés (ST, DT, JFT : soumis à arbitrage gestionnaire y compris en période de prévisionnel) et périodes d'astreinte (ASEN, ASIE : déclaration directe hors validation).", []),
]

for grp in groups.values():
    base = grp["base"]
    cat = grp["cat"]
    if base in set_absences:
        familles[1][3].append(grp)
    elif base in set_conges:
        familles[0][3].append(grp)
    elif base in set_astreintes:
        familles[3][3].append(grp)
    elif base in set_activites:
        familles[2][3].append(grp)
    elif cat in ("Absence", "Férié") or base == "WE":
        familles[0][3].append(grp)
    else:
        familles[2][3].append(grp)

def _norm_aide(val):
    u = " ".join(str(val or "").strip().upper().split())
    for a, b in (("É", "E"), ("È", "E"), ("Ê", "E"), ("Ë", "E"), ("À", "A"), ("Â", "A"), ("Î", "I"), ("Ï", "I"), ("Ô", "O"), ("Ù", "U"), ("Û", "U"), ("Ç", "C")):
        u = u.replace(a, b)
    return u

existing_bases_norm = {_norm_aide(k) for k in groups.keys()}
_aliases_aide = {"FORMATION": "FORM", "REUNION DE SERVICE": "RS"}
try:
    for idx_t, t in enumerate(Types_Evenements.lookupRecords(sort_by="id")):
        if not bool(getattr(t, "Compte_Absent", False)):
            continue
        nom_t = str(getattr(t, "Nom", "") or "").strip()
        if not nom_t:
            continue
        nom_up = _norm_aide(nom_t)
        alias_code = _aliases_aide.get(nom_up, nom_up)
        if nom_up in existing_bases_norm or alias_code in existing_bases_norm:
            continue
        existing_bases_norm.add(nom_up)
        desc_t = str(getattr(t, "Description", "") or "").strip()
        if not desc_t or desc_t.casefold() == nom_t.casefold():
            desc_t = "Activité déclarative directe, paramétrée comme comptée absente des effectifs."
        familles[2][3].append({
            "base": nom_up,
            "main_code": nom_t,
            "half_codes": [],
            "libelle": nom_t,
            "desc": desc_t,
            "couleur": "",
            "absent": True,
            "cat": "Activité",
            "order_idx": 1000 + idx_t,
        })
except Exception:
    pass

sections_html = []
for fid, titre, sous_titre, items in familles:
    if not items:
        continue
    ord_map = ordre_par_famille[fid]
    items_sorted = sorted(items, key=lambda it: (ord_map.get(it["base"], 999), it["order_idx"]))
    cards = []
    for it in items_sorted:
        statut = "Compté absent" if it["absent"] else "Compté présent"
        statut_cls = "st-abs" if it["absent"] else "st-pres"
        bg_pill, fg_pill = _style_pastille(it["base"], it["couleur"])
        pill_style = f"background:{html.escape(bg_pill)};color:{html.escape(fg_pill)};"
        pills = []
        if it["main_code"]:
            pills.append(f'<span class="code-pill" style="{pill_style}">{html.escape(it["main_code"])}</span>')
        for hc in it["half_codes"]:
            pills.append(f'<span class="code-pill code-pill-half" style="{pill_style}">{html.escape(hc)}</span>')
        desc = it["desc"]
        show_desc = bool(desc) and desc.casefold() != it["libelle"].casefold()
        desc_html = f'<div class="code-desc">{html.escape(desc)}</div>' if show_desc else ""
        cards.append(
            f'<div class="code-card">'
            f'<div class="code-head">'
            f'<div class="code-pills">{"".join(pills)}</div>'
            f'<span class="code-statut {statut_cls}">{statut}</span>'
            f'</div>'
            f'<div class="code-lbl">{html.escape(it["libelle"])}</div>'
            f'{desc_html}'
            f'</div>'
        )
    sections_html.append(
        f'<section class="fam-section">'
        f'<h2>{html.escape(titre)}</h2>'
        f'<p class="fam-sub">{html.escape(sous_titre)}</p>'
        f'<div class="codes-grid">{"".join(cards)}</div>'
        f'</section>'
    )

return f"""<!DOCTYPE html>
<html lang="fr">
<head>
<meta charset="utf-8">
<style>
* {{ box-sizing: border-box; }}
body {{
  margin: 0;
  padding: 16px;
  background: #f8fafc;
  color: #0f172a;
  font-family: -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, Arial, sans-serif;
  font-size: 13px;
  line-height: 1.45;
}}
.page {{ max-width: 1100px; margin: 0 auto; }}
.hero {{
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px 18px;
  margin-bottom: 14px;
}}
.hero h1 {{ margin: 0 0 4px; font-size: 18px; color: #0f172a; }}
.hero p {{ margin: 0; color: #475569; }}
.guide-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fit, minmax(280px, 1fr));
  gap: 10px;
  margin-bottom: 16px;
}}
.guide-card {{
  background: #eff6ff;
  border: 1px solid #bfdbfe;
  border-radius: 9px;
  padding: 12px 14px;
}}
.guide-card h3 {{ margin: 0 0 5px; font-size: 13.5px; color: #1e3a8a; }}
.guide-card p {{ margin: 0; font-size: 12.5px; color: #1e293b; }}
.kbd-chip {{
  display: inline-block;
  padding: 1px 6px;
  border-radius: 4px;
  background: #ffffff;
  border: 1px solid #94a3b8;
  box-shadow: 0 1px 0 #cbd5e1;
  font-family: ui-monospace, SFMono-Regular, Menlo, monospace;
  font-size: 11px;
  font-weight: 700;
  color: #0f172a;
  white-space: nowrap;
}}
.demo-pending {{
  display: inline-block;
  padding: 1px 5px;
  border-radius: 4px;
  border: 1px dashed #9c36b5;
  background: #f8f0fc;
  color: #70208a;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.2;
  white-space: nowrap;
}}
.demo-annul {{
  display: inline-block;
  padding: 1px 5px;
  border-radius: 4px;
  border: 1px dashed #e03131;
  background: #fff5f5;
  color: #c92a2a;
  font-size: 11px;
  font-weight: 700;
  line-height: 1.2;
  white-space: nowrap;
}}
.fam-section {{
  background: #ffffff;
  border: 1px solid #e2e8f0;
  border-radius: 10px;
  padding: 14px 16px;
  margin-bottom: 14px;
}}
.fam-section h2 {{ margin: 0 0 3px; font-size: 15px; color: #0f172a; }}
.fam-sub {{ margin: 0 0 12px; font-size: 12px; color: #64748b; }}
.codes-grid {{
  display: grid;
  grid-template-columns: repeat(auto-fill, minmax(220px, 1fr));
  gap: 10px;
}}
.code-card {{
  border: 1px solid #e2e8f0;
  border-radius: 8px;
  padding: 10px 11px;
  background: #f8fafc;
}}
.code-head {{
  display: flex;
  align-items: center;
  justify-content: space-between;
  gap: 6px;
  margin-bottom: 6px;
}}
.code-pill {{
  display: inline-block;
  padding: 2px 8px;
  border-radius: 5px;
  font-weight: 700;
  font-size: 12px;
  border: 1px solid rgba(15, 23, 42, 0.12);
}}
.code-pills {{
  display: flex;
  flex-wrap: wrap;
  gap: 5px;
  align-items: center;
}}
.code-pill-half {{
  font-size: 11px;
  opacity: 0.92;
}}
.code-statut {{
  font-size: 11px;
  font-weight: 600;
  padding: 1px 7px;
  border-radius: 999px;
  white-space: nowrap;
  flex-shrink: 0;
}}
.st-pres {{ background: #dcfce7; color: #166534; }}
.st-abs {{ background: #fee2e2; color: #991b1b; }}
.code-lbl {{ font-weight: 700; font-size: 12.5px; color: #0f172a; }}
.code-desc {{ font-size: 12px; color: #475569; margin-top: 3px; }}
.project-note {{
  background: #f8fafc;
  border: 1px solid #e2e8f0;
  border-radius: 9px;
  padding: 10px 14px;
  margin-top: 4px;
  font-size: 11.5px;
  line-height: 1.5;
  color: #64748b;
}}
.project-note strong {{
  color: #475569;
  font-weight: 600;
}}
</style>
</head>
<body>
  <div class="page">
    <div class="hero">
      <h1>❓ Aide et légende des codes de service</h1>
      <p>Repères pratiques pour déclarer vos activités, vos congés et consulter le planning partagé 2027.</p>
    </div>

    <div class="guide-grid">
      <div class="guide-card">
        <h3>1. Saisir directement depuis le planning</h3>
        <p>Dans « 📅 Planning partagé », cliquez sur une case de votre colonne (en-tête mis en évidence) ou sur « + Nouvelle saisie » : le panneau s'ouvre à droite tout en gardant votre colonne visible. Si une demi-journée est déjà occupée, l'autre est présélectionnée. La page « 📝 Déclarer une activité ou un congé » reste aussi disponible.</p>
      </div>
      <div class="guide-card">
        <h3>2. Sélectionner plusieurs jours</h3>
        <p>Pour poser une période sans taper les dates, maintenez <kbd class="kbd-chip">Maj + clic</kbd> sur une autre date de votre colonne, ou cliquez sur « Choisir la fin sur la grille » dans le panneau puis sur le dernier jour souhaité.</p>
      </div>
      <div class="guide-card">
        <h3>3. Modifier, supprimer ou déclarer présent</h3>
        <p>Cliquez sur un jour déjà renseigné : le panneau liste vos saisies en haut avec les boutons « Modifier », « Supprimer » ou « Demander l'annulation » selon le statut (l'historique complet reste aussi accessible dans « 👤 Mon espace », bloc « 📋 Mes saisies 2027 »). Utilisez « Supprimer » pour retirer une saisie simple. Un bouton contextuel « Déclarer présent ce créneau » n'apparaît que pour travailler exceptionnellement un JOP ou un temps partiel, ne pas participer à un événement collectif ou libérer une journée isolée dans une plage multi-jours.</p>
      </div>
      <div class="guide-card">
        <h3>4. Lire les demandes en attente</h3>
        <p>Les demandes en cours de validation (congés ainsi que week-ends et jours fériés travaillés ST, DT et JFT) s'affichent directement dans la grille avec un contour en pointillés : <span class="demo-pending">CA ?</span> ou <span class="demo-pending">ST ?</span> en attente (suivi de (M) ou (AM) en demi-journée) et <span class="demo-annul">Annul. ?</span> pour une demande d'annulation.</p>
      </div>
      <div class="guide-card">
        <h3>5. JOP, temps partiel et navigation</h3>
        <p>Sur plusieurs jours consécutifs, un congé (CA, CAEX, CAMA, FRAC, CET, RTT, RC, REC, RJOP, RHN, JSOL, ASA) conserve automatiquement vos JOP et vos demi-journées de temps partiel récurrent. Un JOP ou un temps partiel issu de votre rythme automatique ne se supprime pas comme une saisie manuelle : pour travailler ponctuellement ce créneau, cliquez sur la case puis sur le bouton d'annulation ponctuelle dans le panneau latéral. En haut du planning, filtrez par implantation (si le service est multi-sites) ou accédez directement à un mois ou à Aujourd'hui.</p>
      </div>
      <div class="guide-card">
        <h3>6. Rejoindre une opération collective</h3>
        <p>Si une opération collective est prévue à la date cliquée, elle apparaît en haut du panneau dans « Opérations collectives prévues ce jour ». Cliquez sur « Rejoindre » pour vous y rattacher avec le même libellé et la même couleur que vos collègues (sur toute sa période si elle couvre plusieurs jours), ou sur « Me retirer » pour vous désinscrire. Une activité individuelle déjà posée sur ce créneau peut être remplacée automatiquement pour éviter tout doublon, tandis qu'un congé validé reste prioritaire. Les opérations « Tout le service » vous incluent déjà automatiquement.</p>
      </div>
    </div>

    {"".join(sections_html)}
    <footer class="project-note">
      Planning partagé — Aguirre MAURIN — Licence GNU GPL v3
    </footer>
  </div>
</body>
</html>"""'''


REFERENTIEL_HARMONISATION = {
    "JF": ("Jour férié", "Jour férié"),
    "Repos": ("Repos samedi dimanche", "Repos automatique des samedis et dimanches non travaillés"),
    "JFT": ("Jour férié travaillé", "Jour férié travaillé"),
    "ST": ("Samedi travaillé", "Samedi travaillé"),
    "DT": ("Dimanche travaillé", "Dimanche travaillé"),
    "RH": ("Repos hebdomadaire", "Repos hebdomadaire décalé (jour ouvré posé à la place du samedi ou dimanche)"),
    "1/2 RH": ("Demi-journée de repos hebdomadaire", "Demi-journée de repos hebdomadaire décalé"),
    "ASIE": ("Astreinte technique", "Astreinte opérationnelle"),
    "ASEN": ("Astreinte encadrant", "Astreinte d'encadrement"),
    "CA": ("Congés annuels", "Journée complète de congés annuels"),
    "1/2 CA": ("Demi-journée de congés annuels", "Demi-journée de congés annuels"),
    "CAEX": ("Report exceptionnel CA", "Report exceptionnel de congés annuels"),
    "1/2 CAEX": ("Demi-journée de report exceptionnel CA", "Demi-journée de report exceptionnel de congés annuels"),
    "CAMA": ("Congé annuel Report Maladie", "Report de congés annuels suite à maladie"),
    "1/2 CAMA": ("Demi-journée de congé annuel Report Maladie", "Demi-journée de report de congés annuels suite à maladie"),
    "FRAC": ("CA-FRAC", "Congé de fractionnement (CA-FRAC)"),
    "1/2 FRAC": ("Demi-journée de CA-FRAC", "Demi-journée de congé de fractionnement (CA-FRAC)"),
    "CET": ("Congés sur CET", "Congé annuel pris sur compte épargne-temps (CET)"),
    "RTT": ("RTT", "Réduction du temps de travail"),
    "1/2 RTT": ("Demi-journée de RTT", "Demi-journée de réduction du temps de travail"),
    "RC": ("Repos compensateur", "Repos compensateur"),
    "1/2 RC": ("Demi-journée de repos compensateur", "Demi-journée de repos compensateur"),
    "REC": ("Récupération sur crédit heures", "Récupération sur crédit d'heures"),
    "1/2 REC": ("Demi-journée de récupération sur crédit heures", "Demi-journée de récupération sur crédit d'heures"),
    "RJOP": ("Récupération Jour Option Férié", "Récupération de jour d'option férié"),
    "1/2 RJOP": ("Demi-journée de récupération Jour Option Férié", "Demi-journée de récupération de jour d'option férié"),
    "RHN": ("Récupération heures de nuit", "Récupération d'heures de nuit"),
    "1/2 RHN": ("Demi-journée de récupération heures de nuit", "Demi-journée de récupération d'heures de nuit"),
    "JSOL": ("Journée de solidarité", "Journée de solidarité"),
    "TT_FLOT": ("Télétravail Flottant", "Journée complète de télétravail flottant (affiché TT dans le planning annuel)"),
    "1/2 TT_FLOT": ("Demi-journée de télétravail flottant", "Demi-journée de télétravail flottant (affiché 1/2 TT dans le planning annuel)"),
    "RS": ("Réunion de service", "Réunion de service"),
    "JOP": ("Jour d'Option", "Jour d'option lié au rythme de travail (4,5 j et 4 j)"),
    "1/2 JOP": ("Demi-journée d'option", "Demi-journée d'option"),
    "RCM": ("Réunion d'encadrement", "Réunion de coordination ou d'encadrement"),
    "FORM": ("Formation reçue", "Formation suivie par l'agent"),
    "ASA": ("Autorisation Spéciale d'Absence", "Autorisation spéciale d'absence"),
    "1/2 ASA": ("Demi-journée d'ASA", "Demi-journée d'autorisation spéciale d'absence"),
    "MO": ("Maladie ordinaire", "Congé de maladie ordinaire"),
    "1/2 MO": ("Demi-journée de maladie ordinaire", "Demi-journée de maladie ordinaire"),
    "CM": ("Congé maternité", "Congé de maternité"),
    "CPAT": ("Congé paternité", "Congé de paternité et d'accueil de l'enfant"),
    "ADOP": ("Congé d'adoption", "Congé d'adoption"),
    "TP": ("Temps partiel", "Absence liée au temps partiel"),
    "1/2 TP": ("Demi-journée de temps partiel", "Demi-journée d'absence liée au temps partiel"),
}


def harmoniser_referentiel_codes(api_url=None, headers=None):
    """Uniformise les libellés et descriptions de Referentiel_Codes en casse naturelle."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    r = requests.get(f"{api_url}/docs/{DOC_ID}/tables/Referentiel_Codes/records", headers=headers)
    r.raise_for_status()
    updates = []
    for rec in r.json().get("records", []):
        fields = rec.get("fields", {})
        code = str(fields.get("Code") or "").strip()
        cible = REFERENTIEL_HARMONISATION.get(code)
        if not cible:
            continue
        new_lib, new_desc = cible
        if fields.get("Libelle") != new_lib or fields.get("Description") != new_desc:
            updates.append({
                "id": rec["id"],
                "fields": {"Libelle": new_lib, "Description": new_desc},
            })

    if updates:
        requests.patch(
            f"{api_url}/docs/{DOC_ID}/tables/Referentiel_Codes/records",
            headers=headers,
            json={"records": updates},
        ).raise_for_status()

    return {"updated": len(updates)}


def configurer_page_aide_legende(api_url=None, headers=None):
    """Crée ou met à jour la colonne Planning_HTML.Aide_Legende_HTML et la vue '❓ Aide et légende'."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    harmoniser_referentiel_codes(api_url=api_url, headers=headers)

    r_tbls = requests.get(f"{api_url}/docs/{DOC_ID}/tables/_grist_Tables/records", headers=headers)
    r_tbls.raise_for_status()
    tables_by_name = {t["fields"].get("tableId"): t["id"] for t in r_tbls.json().get("records", [])}
    table_cible = "Vues_Agents_HTML" if "Vues_Agents_HTML" in tables_by_name else "Planning_HTML"
    table_ref_ph = tables_by_name.get(table_cible, 10)

    r_cols = requests.get(f"{api_url}/docs/{DOC_ID}/tables/{table_cible}/columns", headers=headers)
    r_cols.raise_for_status()
    cols = r_cols.json().get("columns", [])
    existing_col = next(
        (
            c["id"]
            for c in cols
            if c["id"] in ("Aide_et_legende_HTML_", "Aide_Legende_HTML")
            or c.get("fields", {}).get("label") == "Aide et légende (HTML)"
        ),
        None,
    )
    target_col = existing_col or "Aide_et_legende_HTML_"
    col_fields = {
        "untieColIdFromLabel": True,
        "label": "Aide et légende (HTML)",
        "type": "Text",
        "isFormula": True,
        "formula": FORMULE_AIDE_LEGENDE_HTML,
    }
    if existing_col:
        r_col = requests.patch(
            f"{api_url}/docs/{DOC_ID}/tables/{table_cible}/columns",
            headers=headers,
            json={"columns": [{"id": target_col, "fields": col_fields}]},
        )
    else:
        r_col = requests.post(
            f"{api_url}/docs/{DOC_ID}/tables/{table_cible}/columns",
            headers=headers,
            json={"columns": [{"id": target_col, "fields": col_fields}]},
        )
    status_col = getattr(r_col, "status_code", 200)
    if status_col >= 400:
        print(f"[ERREUR GRIST] Aide et légende -> HTTP {status_col} ({getattr(r_col, 'url', '')}) : {(getattr(r_col, 'text', '') or '')[:500]}")
    r_col.raise_for_status()
    data_col = r_col.json() if (getattr(r_col, "text", "") or "").strip() else None
    cols_res = (data_col.get("columns") if isinstance(data_col, dict) else None) or []
    actual_col_id = (cols_res[0].get("id") if cols_res and isinstance(cols_res[0], dict) else None) or target_col

    r_tcols = requests.get(f"{api_url}/docs/{DOC_ID}/tables/_grist_Tables_column/records", headers=headers)
    r_tcols.raise_for_status()
    aide_col_id = next(
        c["id"]
        for c in r_tcols.json().get("records", [])
        if c["fields"].get("parentId") == table_ref_ph and c["fields"].get("colId") == actual_col_id
    )

    view_name = "❓ Aide et légende"
    r_views = requests.get(f"{api_url}/docs/{DOC_ID}/tables/_grist_Views/records", headers=headers)
    r_views.raise_for_status()
    view_rec = next((v for v in r_views.json().get("records", []) if v["fields"].get("name") == view_name), None)
    if not view_rec:
        r_v = requests.post(
            f"{api_url}/docs/{DOC_ID}/tables/_grist_Views/records",
            headers=headers,
            json={"records": [{"fields": {"name": view_name, "type": "empty", "layoutSpec": ""}}]},
        )
        r_v.raise_for_status()
        view_id = r_v.json()["records"][0]["id"]
    else:
        view_id = view_rec["id"]

    custom_opts = json.dumps({
        "customView": json.dumps({
            "mode": "url",
            "url": "https://gristlabs.github.io/grist-widget/renderhtml/index.html?tags=script",
            "access": "read table",
            "columnsMapping": {"Html": aide_col_id},
        })
    })

    r_secs = requests.get(f"{api_url}/docs/{DOC_ID}/tables/_grist_Views_section/records", headers=headers)
    r_secs.raise_for_status()
    sec_rec = next(
        (
            s for s in r_secs.json().get("records", [])
            if s["fields"].get("parentId") == view_id and s["fields"].get("parentKey") == "custom"
        ),
        None,
    )
    if not sec_rec:
        r_s = requests.post(
            f"{api_url}/docs/{DOC_ID}/tables/_grist_Views_section/records",
            headers=headers,
            json={"records": [{
                "fields": {
                    "parentId": view_id,
                    "tableRef": table_ref_ph,
                    "parentKey": "custom",
                    "title": view_name,
                    "description": "Légende des codes et mode d'emploi rapide du planning partagé.",
                    "defaultWidth": 100,
                    "borderWidth": 1,
                    "theme": "",
                    "options": custom_opts,
                    "chartType": "",
                    "layoutSpec": "",
                    "filterSpec": "",
                    "sortColRefs": "[]",
                    "linkSrcSectionRef": 0,
                    "linkSrcColRef": 0,
                    "linkTargetColRef": 0,
                    "embedId": "",
                    "shareOptions": "",
                }
            }]},
        )
        r_s.raise_for_status()
        sec_id = r_s.json()["records"][0]["id"]
    else:
        sec_id = sec_rec["id"]
        requests.patch(
            f"{api_url}/docs/{DOC_ID}/tables/_grist_Views_section/records",
            headers=headers,
            json={"records": [{
                "id": sec_id,
                "fields": {
                    "tableRef": table_ref_ph,
                    "parentKey": "custom",
                    "title": view_name,
                    "options": custom_opts,
                },
            }]},
        ).raise_for_status()

    layout_spec = json.dumps({"children": [{"size": 100, "leaf": sec_id}], "collapsed": []})
    requests.patch(
        f"{api_url}/docs/{DOC_ID}/tables/_grist_Views/records",
        headers=headers,
        json={"records": [{"id": view_id, "fields": {"layoutSpec": layout_spec}}]},
    ).raise_for_status()

    r_pages = requests.get(f"{api_url}/docs/{DOC_ID}/tables/_grist_Pages/records", headers=headers)
    r_pages.raise_for_status()
    page_rec = next((p for p in r_pages.json().get("records", []) if p["fields"].get("viewRef") == view_id), None)
    if not page_rec:
        requests.post(
            f"{api_url}/docs/{DOC_ID}/tables/_grist_Pages/records",
            headers=headers,
            json={"records": [{"fields": {"viewRef": view_id, "pagePos": 3.5, "indentation": 0}}]},
        ).raise_for_status()

    print(f"Page '{view_name}' configurée avec succès (view={view_id}, section={sec_id}).")
    return {"view_id": view_id, "section_id": sec_id}


__all__ = [
    "FORMULE_AIDE_LEGENDE_HTML",
    "REFERENTIEL_HARMONISATION",
    "configurer_page_aide_legende",
    "harmoniser_referentiel_codes",
]
