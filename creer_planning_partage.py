# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Création et peuplement initial idempotent du classeur Grist « Planning partagé ».

Ce script réalise les opérations suivantes :
1. Recherche ou création de l'espace de travail et du document Grist si DOC_ID n'est pas fourni ;
2. Création des 14 tables métier (dont Planning, Synthese, Parametres_Synthese et Permanences_PAP, sans millésime figé dans le schéma) ;
3. Suppression de Table1 uniquement après vérification de la présence des 14 tables métier ;
4. Peuplement idempotent des référentiels (Parametres, Referentiel_Codes, Types_Evenements,
   Jours_Feries calculés pour PLANNING_ANNEE, Vacances_Scolaires Zones A/B/C, 365/366 dates,
   lignes témoins, agents initiaux et données de démonstration optionnelles).
"""

import datetime
import json
import requests

from config import (
    AGENTS_INITIAUX,
    DOC_ID,
    DOC_ID_PLACEHOLDER,
    DOC_NAME,
    INSERER_DONNEES_DEMO,
    ORG_ID,
    PLANNING_ANNEE,
    SEUIL_AGENTS_HORS_ENCADRANTS_MIN,
    SEUIL_ENCADRANTS_MIN,
    SEUIL_PERMANENCE_WE,
    SITES_NOMS,
    SITES_SERVICE,
    TABLE_PLANNING,
    TABLE_SYNTHESE,
    VALIDATION_CONGES_ACTIVE,
    WORKSPACE_NAME,
    ZONE_VACANCES,
    get_grist_credentials,
    verifier_reponse_grist,
)

REQUEST_TIMEOUT = 20

TABLES_METIER = (
    TABLE_PLANNING,
    TABLE_SYNTHESE,
    "Agents",
    "Demandes_Periodes",
    "Referentiel_Codes",
    "Types_Evenements",
    "Evenements_Collectifs",
    "Parametres",
    "Jours_Feries",
    "Vacances_Scolaires",
    "Planning_HTML",
    "Vues_Agents_HTML",
    "Lecteurs_Externes",
    "Acces_Gestionnaires",
    "Parametres_Synthese",
    "Permanences_PAP",
)

PARAMETRES_SYNTHESE_DEFAULTS = [
    ("CA", "Congés annuels", "Congés annuels", 1),
    ("CAEX", "Report exceptionnel CA", "Congés annuels", 2),
    ("CAMA", "Congé annuel Report Maladie", "Congés annuels", 3),
    ("FRAC", "CA-FRAC", "Congés annuels", 4),
    ("CET", "Congés sur CET", "Congés annuels", 5),
    ("RTT", "RTT", "RTT, repos et récupérations", 6),
    ("JOP", "Jour d'Option", "RTT, repos et récupérations", 7),
    ("RC", "Repos compensateur", "RTT, repos et récupérations", 8),
    ("REC", "Récupération sur crédit heures", "RTT, repos et récupérations", 9),
    ("RJOP", "Récupération Jour Option Férié", "RTT, repos et récupérations", 10),
    ("RHN", "Récupération heures de nuit", "RTT, repos et récupérations", 11),
    ("JSOL", "Journée de solidarité", "RTT, repos et récupérations", 12),
    ("TP", "Temps partiel", "RTT, repos et récupérations", 13),
    ("ASA", "Autorisation Spéciale d'Absence", "Absences autorisées, santé et parentalité", 14),
    ("MO", "Maladie ordinaire", "Absences autorisées, santé et parentalité", 15),
    ("CM", "Congé maternité", "Absences autorisées, santé et parentalité", 16),
    ("CPAT", "Congé paternité", "Absences autorisées, santé et parentalité", 17),
    ("ADOP", "Congé d'adoption", "Absences autorisées, santé et parentalité", 18),
    ("ST", "Samedi travaillé", "Sujétions week-end et fériés", 19),
    ("DT", "Dimanche travaillé", "Sujétions week-end et fériés", 20),
    ("JFT", "Jour férié travaillé", "Sujétions week-end et fériés", 21),
    ("ASEN", "Astreinte encadrant", "Astreintes", 22),
    ("ASIE", "Astreinte technique", "Astreintes", 23),
    ("TT_FLOT", "Télétravail Flottant", "Télétravail et formation", 24),
    ("FORM", "Formation reçue", "Télétravail et formation", 25),
    ("PAP", "Prêt à partir (PAP)", "Permanences PAP", 26),
]

PARAMETRES_SYNTHESE_DEFAULT_FALSE = {"MO", "CM", "CPAT", "ADOP"}

REFERENTIEL_CODES_INITIAUX = [
    ("JF", "Jour férié", "Férié", "#2196F3", "Jour férié"),
    ("Repos", "Repos samedi dimanche", "Absence", "#FFE0B2", "Repos automatique des samedis et dimanches non travaillés"),
    ("JFT", "Jour férié travaillé", "Présence", "#43A047", "Jour férié travaillé"),
    ("ST", "Samedi travaillé", "Présence", "#43A047", "Samedi travaillé"),
    ("DT", "Dimanche travaillé", "Présence", "#43A047", "Dimanche travaillé"),
    ("RH", "Repos hebdomadaire", "Absence", "#FFA726", "Repos hebdomadaire décalé (jour ouvré posé à la place du samedi ou dimanche)"),
    ("1/2 RH", "Demi-journée de repos hebdomadaire", "Absence", "#FFA726", "Demi-journée de repos hebdomadaire décalé"),
    ("ASIE", "Astreinte technique", "Présence", "#FDD835", "Astreinte opérationnelle"),
    ("ASEN", "Astreinte encadrement", "Présence", "#FDD835", "Astreinte d'encadrement"),
    ("CA", "Congés annuels", "Absence", "#AB47BC", "Journée complète de congés annuels"),
    ("1/2 CA", "Demi-journée de congés annuels", "Absence", "#AB47BC", "Demi-journée de congés annuels"),
    ("CAEX", "Report exceptionnel CA", "Absence", "#AB47BC", "Report exceptionnel de congés annuels"),
    ("1/2 CAEX", "Demi-journée de report exceptionnel CA", "Absence", "#AB47BC", "Demi-journée de report exceptionnel de congés annuels"),
    ("CAMA", "Congé annuel Report Maladie", "Absence", "#AB47BC", "Report de congés annuels suite à maladie"),
    ("1/2 CAMA", "Demi-journée de congé annuel Report Maladie", "Absence", "#AB47BC", "Demi-journée de report de congés annuels suite à maladie"),
    ("FRAC", "CA-FRAC", "Absence", "#AB47BC", "Congé de fractionnement (CA-FRAC)"),
    ("1/2 FRAC", "Demi-journée de CA-FRAC", "Absence", "#AB47BC", "Demi-journée de congé de fractionnement (CA-FRAC)"),
    ("CET", "Congés sur CET", "Absence", "#AB47BC", "Congé annuel pris sur compte épargne-temps (CET)"),
    ("RTT", "RTT", "Absence", "#8E24AA", "Réduction du temps de travail"),
    ("1/2 RTT", "Demi-journée de RTT", "Absence", "#8E24AA", "Demi-journée de réduction du temps de travail"),
    ("RC", "Repos compensateur", "Absence", "#FFA726", "Repos compensateur"),
    ("1/2 RC", "Demi-journée de repos compensateur", "Absence", "#FFA726", "Demi-journée de repos compensateur"),
    ("REC", "Récupération sur crédit heures", "Absence", "#FFA726", "Récupération sur crédit d'heures"),
    ("1/2 REC", "Demi-journée de récupération sur crédit heures", "Absence", "#FFA726", "Demi-journée de récupération sur crédit d'heures"),
    ("RJOP", "Récupération Jour Option Férié", "Absence", "#FF9800", "Récupération de jour d'option férié"),
    ("1/2 RJOP", "Demi-journée de récupération Jour Option Férié", "Absence", "#FF9800", "Demi-journée de récupération de jour d'option férié"),
    ("RHN", "Récupération heures de nuit", "Absence", "#FFA726", "Récupération d'heures de nuit"),
    ("1/2 RHN", "Demi-journée de récupération heures de nuit", "Absence", "#FFA726", "Demi-journée de récupération d'heures de nuit"),
    ("JSOL", "Journée de solidarité", "Absence", "#FFA726", "Journée de solidarité"),
    ("TT_FLOT", "Télétravail Flottant", "Présence", "#00BCD4", "Journée complète de télétravail flottant (affiché TT dans le planning annuel)"),
    ("1/2 TT_FLOT", "Demi-journée de télétravail flottant", "Présence", "#00BCD4", "Demi-journée de télétravail flottant (affiché 1/2 TT dans le planning annuel)"),
    ("RS", "Réunion de service", "Présence", "#78909C", "Réunion de service"),
    ("JOP", "Jour d'Option", "Absence", "#FF9800", "Jour d'option lié au rythme de travail (4,5 j et 4 j)"),
    ("1/2 JOP", "Demi-journée d'option", "Absence", "#FF9800", "Demi-journée d'option"),
    ("RCM", "Réunion d'encadrement", "Présence", "#546E7A", "Réunion de coordination ou d'encadrement"),
    ("FORM", "Formation suivie", "Présence", "#3F51B5", "Formation suivie par l'agent"),
    ("ASA", "Autorisation Spéciale d'Absence", "Absence", "#EC407A", "Autorisation spéciale d'absence"),
    ("1/2 ASA", "Demi-journée d'ASA", "Absence", "#EC407A", "Demi-journée d'autorisation spéciale d'absence"),
    ("MO", "Maladie ordinaire", "Absence", "#D32F2F", "Congé de maladie ordinaire"),
    ("1/2 MO", "Demi-journée de maladie ordinaire", "Absence", "#D32F2F", "Demi-journée de maladie ordinaire"),
    ("CM", "Congé maternité", "Absence", "#D32F2F", "Congé de maternité"),
    ("CPAT", "Congé paternité", "Absence", "#D32F2F", "Congé de paternité et d'accueil de l'enfant"),
    ("ADOP", "Congé d'adoption", "Absence", "#D32F2F", "Congé d'adoption"),
    ("TP", "Temps partiel", "Absence", "#64748B", "Absence liée au temps partiel"),
    ("1/2 TP", "Demi-journée de temps partiel", "Absence", "#64748B", "Demi-journée d'absence liée au temps partiel"),
]

TYPES_EVENEMENTS_INITIAUX = [
    ("Réunion de service", "Réunion collective du service", "Jaune", False),
    ("RCM", "Réunion de coordination et d'encadrement", "Vert", False),
    ("Mission de terrain", "Opération ou contrôle de terrain", "Bleu", False),
    ("Séminaire", "Séminaire interne ou inter-services", "Gris", False),
    ("Formation", "Session de formation professionnelle", "Gris", False),
    ("Connaissance", "Suivi technique ou acquisition de données", "Cyan", False),
    ("Appui technique", "Intervention d'appui ou expertise", "Violet", False),
    ("Permanence", "Permanence ou accueil programmé", "Ardoise", False),
    ("Autre", "Événement ponctuel ou mission spécifique", "Gris", False),
]

# Calendrier des vacances scolaires métropolitaines (Zones A, B, C) pour 2026 à 2028.
# Chaque entrée : (libelle, (y1, m1, d1), (y2, m2, d2))
VACANCES_SCOLAIRES_REF = {
    2026: {
        "Zone A": [
            ("Fin des vacances de Noël 2025-2026", (2026, 1, 1), (2026, 1, 4)),
            ("Vacances d'hiver", (2026, 2, 7), (2026, 2, 22)),
            ("Vacances de printemps", (2026, 4, 4), (2026, 4, 19)),
            ("Pont de l'Ascension", (2026, 5, 14), (2026, 5, 17)),
            ("Vacances d'été", (2026, 7, 4), (2026, 8, 31)),
            ("Vacances de la Toussaint", (2026, 10, 17), (2026, 11, 1)),
            ("Vacances de Noël", (2026, 12, 19), (2026, 12, 31)),
        ],
        "Zone B": [
            ("Fin des vacances de Noël 2025-2026", (2026, 1, 1), (2026, 1, 4)),
            ("Vacances d'hiver", (2026, 2, 14), (2026, 3, 1)),
            ("Vacances de printemps", (2026, 4, 11), (2026, 4, 26)),
            ("Pont de l'Ascension", (2026, 5, 14), (2026, 5, 17)),
            ("Vacances d'été", (2026, 7, 4), (2026, 8, 31)),
            ("Vacances de la Toussaint", (2026, 10, 17), (2026, 11, 1)),
            ("Vacances de Noël", (2026, 12, 19), (2026, 12, 31)),
        ],
        "Zone C": [
            ("Fin des vacances de Noël 2025-2026", (2026, 1, 1), (2026, 1, 4)),
            ("Vacances d'hiver", (2026, 2, 21), (2026, 3, 8)),
            ("Vacances de printemps", (2026, 4, 18), (2026, 5, 3)),
            ("Pont de l'Ascension", (2026, 5, 14), (2026, 5, 17)),
            ("Vacances d'été", (2026, 7, 4), (2026, 8, 31)),
            ("Vacances de la Toussaint", (2026, 10, 17), (2026, 11, 1)),
            ("Vacances de Noël", (2026, 12, 19), (2026, 12, 31)),
        ],
    },
    2027: {
        "Zone A": [
            ("Fin des vacances de Noël 2026-2027", (2027, 1, 1), (2027, 1, 3)),
            ("Vacances d'hiver", (2027, 2, 13), (2027, 2, 28)),
            ("Vacances de printemps", (2027, 4, 10), (2027, 4, 25)),
            ("Pont de l'Ascension", (2027, 5, 6), (2027, 5, 9)),
            ("Vacances d'été", (2027, 7, 3), (2027, 9, 1)),
            ("Vacances de la Toussaint", (2027, 10, 23), (2027, 11, 7)),
            ("Vacances de Noël", (2027, 12, 18), (2027, 12, 31)),
        ],
        "Zone B": [
            ("Fin des vacances de Noël 2026-2027", (2027, 1, 1), (2027, 1, 3)),
            ("Vacances d'hiver", (2027, 2, 20), (2027, 3, 7)),
            ("Vacances de printemps", (2027, 4, 17), (2027, 5, 2)),
            ("Pont de l'Ascension", (2027, 5, 6), (2027, 5, 9)),
            ("Vacances d'été", (2027, 7, 3), (2027, 9, 1)),
            ("Vacances de la Toussaint", (2027, 10, 23), (2027, 11, 7)),
            ("Vacances de Noël", (2027, 12, 18), (2027, 12, 31)),
        ],
        "Zone C": [
            ("Fin des vacances de Noël 2026-2027", (2027, 1, 1), (2027, 1, 3)),
            ("Vacances d'hiver", (2027, 2, 6), (2027, 2, 21)),
            ("Vacances de printemps", (2027, 4, 3), (2027, 4, 18)),
            ("Pont de l'Ascension", (2027, 5, 6), (2027, 5, 9)),
            ("Vacances d'été", (2027, 7, 3), (2027, 9, 1)),
            ("Vacances de la Toussaint", (2027, 10, 23), (2027, 11, 7)),
            ("Vacances de Noël", (2027, 12, 18), (2027, 12, 31)),
        ],
    },
    2028: {
        "Zone A": [
            ("Fin des vacances de Noël 2027-2028", (2028, 1, 1), (2028, 1, 2)),
            ("Vacances d'hiver", (2028, 2, 12), (2028, 2, 27)),
            ("Vacances de printemps", (2028, 4, 8), (2028, 4, 23)),
            ("Pont de l'Ascension", (2028, 5, 25), (2028, 5, 28)),
            ("Vacances d'été", (2028, 7, 8), (2028, 9, 3)),
            ("Vacances de la Toussaint", (2028, 10, 21), (2028, 11, 5)),
            ("Vacances de Noël", (2028, 12, 23), (2028, 12, 31)),
        ],
        "Zone B": [
            ("Fin des vacances de Noël 2027-2028", (2028, 1, 1), (2028, 1, 2)),
            ("Vacances d'hiver", (2028, 2, 26), (2028, 3, 12)),
            ("Vacances de printemps", (2028, 4, 22), (2028, 5, 7)),
            ("Pont de l'Ascension", (2028, 5, 25), (2028, 5, 28)),
            ("Vacances d'été", (2028, 7, 8), (2028, 9, 3)),
            ("Vacances de la Toussaint", (2028, 10, 21), (2028, 11, 5)),
            ("Vacances de Noël", (2028, 12, 23), (2028, 12, 31)),
        ],
        "Zone C": [
            ("Fin des vacances de Noël 2027-2028", (2028, 1, 1), (2028, 1, 2)),
            ("Vacances d'hiver", (2028, 2, 19), (2028, 3, 5)),
            ("Vacances de printemps", (2028, 4, 15), (2028, 4, 30)),
            ("Pont de l'Ascension", (2028, 5, 25), (2028, 5, 28)),
            ("Vacances d'été", (2028, 7, 8), (2028, 9, 3)),
            ("Vacances de la Toussaint", (2028, 10, 21), (2028, 11, 5)),
            ("Vacances de Noël", (2028, 12, 23), (2028, 12, 31)),
        ],
    },
}


def date_to_ts(y, m, d):
    """Convertit une date (année, mois, jour) en timestamp UTC à minuit."""
    return int(datetime.datetime(y, m, d, 0, 0, 0, tzinfo=datetime.timezone.utc).timestamp())


def calculer_paques(annee):
    """Calcule le dimanche de Pâques pour une année grégorienne (algorithme de Butcher-Meeus)."""
    a = annee % 19
    b = annee // 100
    c = annee % 100
    d = b // 4
    e = b % 4
    f = (b + 8) // 25
    g = (b - f + 1) // 3
    h = (19 * a + b - d - g + 15) % 30
    i = c // 4
    k = c % 4
    l = (32 + 2 * e + 2 * i - h - k) % 7
    m = (a + 11 * h + 22 * l) // 451
    mois = (h + l - 7 * m + 114) // 31
    jour = ((h + l - 7 * m + 114) % 31) + 1
    return datetime.date(annee, mois, jour)


def calculer_jours_feries(annee):
    """Retourne les 11 jours fériés légaux français pour l'année demandée."""
    paques = calculer_paques(annee)
    lundi_paques = paques + datetime.timedelta(days=1)
    ascension = paques + datetime.timedelta(days=39)
    lundi_pentecote = paques + datetime.timedelta(days=50)

    jours = [
        (datetime.date(annee, 1, 1), "Jour de l'An"),
        (lundi_paques, "Lundi de Pâques"),
        (datetime.date(annee, 5, 1), "Fête du Travail"),
        (datetime.date(annee, 5, 8), "Victoire 1945"),
        (ascension, "Ascension"),
        (lundi_pentecote, "Lundi de Pentecôte"),
        (datetime.date(annee, 7, 14), "Fête Nationale"),
        (datetime.date(annee, 8, 15), "Assomption"),
        (datetime.date(annee, 11, 1), "Toussaint"),
        (datetime.date(annee, 11, 11), "Armistice 1918"),
        (datetime.date(annee, 12, 25), "Noël"),
    ]
    jours.sort(key=lambda item: item[0])
    return [
        {
            "Date": date_to_ts(dt.year, dt.month, dt.day),
            "Libelle": libelle,
            "Annee": annee,
            "date_obj": dt,
        }
        for dt, libelle in jours
    ]


def obtenir_vacances_scolaires(annee, zone):
    """Retourne les plages de vacances scolaires pour l'année et la zone demandées (repli vide sans erreur)."""
    zone_norm = str(zone or "").strip()
    if not zone_norm:
        return []
    for z in ("Zone A", "Zone B", "Zone C"):
        if zone_norm.lower() in (z.lower(), z[-1].lower()):
            zone_norm = z
            break

    par_zone = VACANCES_SCOLAIRES_REF.get(int(annee), {})
    plages = par_zone.get(zone_norm)
    if not plages:
        return []
    return [
        {
            "Libelle": libelle,
            "Zone": zone_norm,
            "Date_Debut": date_to_ts(*deb),
            "Date_Fin": date_to_ts(*fin),
            "Annee": int(annee),
        }
        for libelle, deb, fin in plages
    ]


def generer_dates_annee(annee):
    """Génère la liste ordonnée des timestamps UTC minuit pour tous les jours de l'année."""
    courant = datetime.date(annee, 1, 1)
    fin = datetime.date(annee, 12, 31)
    dates = []
    while courant <= fin:
        dates.append(date_to_ts(courant.year, courant.month, courant.day))
        courant += datetime.timedelta(days=1)
    return dates


def _est_doc_id_configure(doc_id):
    """Indique si un identifiant de document cible réel a été configuré."""
    return bool(doc_id and str(doc_id).strip() and str(doc_id).strip() != DOC_ID_PLACEHOLDER)


def obtenir_ou_creer_espace(api_url, headers, org_id=ORG_ID, workspace_name=WORKSPACE_NAME):
    """Recherche l'espace de travail configuré dans l'organisation ou le crée s'il n'existe pas."""
    r = requests.get(f"{api_url}/orgs/{org_id}/workspaces", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, "liste espaces")
    for ws in r.json():
        if ws.get("name") == workspace_name:
            print(f"Espace de travail existant trouvé : {ws['name']} (id {ws['id']})")
            return ws["id"]

    r_create = requests.post(
        f"{api_url}/orgs/{org_id}/workspaces",
        headers=headers,
        json={"name": workspace_name},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_create, "création espace")
    ws_id = r_create.json()
    print(f"Espace de travail créé : {workspace_name} (id {ws_id})")
    return ws_id


def obtenir_ou_creer_document(
    api_url,
    headers,
    doc_id=DOC_ID,
    org_id=ORG_ID,
    workspace_name=WORKSPACE_NAME,
    doc_name=DOC_NAME,
):
    """Retourne le doc_id configuré ou crée le document dans l'espace de travail cible."""
    if _est_doc_id_configure(doc_id):
        print(f"Utilisation du document cible configuré : {doc_id}")
        return doc_id

    ws_id = obtenir_ou_creer_espace(api_url, headers, org_id=org_id, workspace_name=workspace_name)
    r = requests.get(f"{api_url}/workspaces/{ws_id}", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, "lecture espace")
    for doc in r.json().get("docs", []):
        if doc.get("name") == doc_name:
            print(f"Document existant trouvé : {doc['name']} (id {doc['id']})")
            return doc["id"]

    r_doc = requests.post(
        f"{api_url}/workspaces/{ws_id}/docs",
        headers=headers,
        json={"name": doc_name},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_doc, "création document")
    nouveau_doc_id = r_doc.json()
    print(f"Document créé : {doc_name} (id {nouveau_doc_id})")
    return nouveau_doc_id


def _definitions_tables_initiales():
    """Définit le schéma de base des 12 tables métier (les formules sont appliquées dans configurer_colonnes.py)."""
    date_opts = json.dumps({"widget": "TextBox", "dateFormat": "DD/MM/YYYY", "isCustomDateFormat": True})
    return [
        {
            "id": TABLE_PLANNING,
            "columns": [
                {"id": "Date", "fields": {"label": "Date", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Jour", "fields": {"label": "Jour", "type": "Text"}},
                {"id": "Est_Ferie", "fields": {"label": "Férié", "type": "Bool"}},
                {"id": "Operations", "fields": {"label": "Opérations / Réunions", "type": "Text"}},
                {"id": "Etat_Agents", "fields": {"label": "État des agents (JSON)", "type": "Text"}},
                {"id": "Effectifs_Presents", "fields": {"label": "Effectif présent", "type": "Numeric"}},
                {"id": "Effectifs_Presents_Encadrants", "fields": {"label": "Encadrants présents (min demi-journée)", "type": "Numeric", "untieColIdFromLabel": True}},
                {"id": "Effectifs_Presents_Hors_Encadrants", "fields": {"label": "Agents présents hors encadrants (min demi-journée)", "type": "Numeric", "untieColIdFromLabel": True}},
                {"id": "Effectifs_Par_Site", "fields": {"label": "Effectifs par site (JSON)", "type": "Text"}},
                {"id": "Alerte_effectifs", "fields": {"label": "Alerte effectifs", "type": "Text"}},
                {"id": "Agents_PAP", "fields": {"label": "Agents PAP", "type": "Text", "untieColIdFromLabel": True}},
            ],
        },
        {
            "id": TABLE_SYNTHESE,
            "columns": [
                {"id": "Agent", "fields": {"label": "Agent", "type": "Text"}},
                {"id": "Initiales", "fields": {"label": "Initiales", "type": "Text"}},
                {"id": "Code_Agent", "fields": {"label": "Code agent", "type": "Text"}},
                {"id": "gristHelper_Compteurs", "fields": {"label": "Compteurs JSON", "type": "Text"}},
                {"id": "CA", "fields": {"label": "CA", "type": "Numeric"}},
                {"id": "CAEX", "fields": {"label": "Report exceptionnel CA", "type": "Numeric"}},
                {"id": "CAMA", "fields": {"label": "Congé annuel Report Maladie", "type": "Numeric"}},
                {"id": "FRAC", "fields": {"label": "CA-FRAC", "type": "Numeric"}},
                {"id": "CET", "fields": {"label": "Congés sur CET", "type": "Numeric"}},
                {"id": "Total_Conges", "fields": {"label": "Total congés", "type": "Numeric"}},
                {"id": "RTT", "fields": {"label": "RTT", "type": "Numeric"}},
                {"id": "JOP", "fields": {"label": "JOP", "type": "Numeric"}},
                {"id": "RC", "fields": {"label": "RC", "type": "Numeric"}},
                {"id": "REC", "fields": {"label": "Récupération sur crédit heures", "type": "Numeric"}},
                {"id": "RJOP", "fields": {"label": "Récupération Jour Option Férié", "type": "Numeric"}},
                {"id": "RHN", "fields": {"label": "Récupération heures de nuit", "type": "Numeric"}},
                {"id": "JSOL", "fields": {"label": "Journée de solidarité", "type": "Numeric"}},
                {"id": "TP", "fields": {"label": "TP", "type": "Numeric"}},
                {"id": "ASA", "fields": {"label": "ASA", "type": "Numeric"}},
                {"id": "MO", "fields": {"label": "Maladie ordinaire", "type": "Numeric"}},
                {"id": "CM", "fields": {"label": "Congé maternité", "type": "Numeric"}},
                {"id": "CPAT", "fields": {"label": "Congé paternité", "type": "Numeric"}},
                {"id": "ADOP", "fields": {"label": "Congé d'adoption", "type": "Numeric"}},
                {"id": "ST", "fields": {"label": "ST", "type": "Numeric"}},
                {"id": "DT", "fields": {"label": "DT", "type": "Numeric"}},
                {"id": "JFT", "fields": {"label": "JFT", "type": "Numeric"}},
                {"id": "ASEN", "fields": {"label": "ASEN", "type": "Numeric"}},
                {"id": "ASIE", "fields": {"label": "ASIE", "type": "Numeric"}},
                {"id": "TT_FLOT", "fields": {"label": "Télétravail Flottant", "type": "Numeric"}},
                {"id": "FORM", "fields": {"label": "FORM", "type": "Numeric"}},
                {"id": "PAP", "fields": {"label": "PAP", "type": "Numeric", "untieColIdFromLabel": True}},
                {"id": "Brigade", "fields": {"label": "Implantation", "type": "Text"}},
                {"id": "Quotite", "fields": {"label": "Quotité", "type": "Text"}},
                {"id": "Option_TT", "fields": {"label": "Rythme", "type": "Text"}},
                {"id": "Jour_JOP", "fields": {"label": "Jour JOP", "type": "Text"}},
                {"id": "Demi_Jour_JOP", "fields": {"label": "Créneau JOP", "type": "Text"}},
                {"id": "Date_Premier_JOP", "fields": {"label": "Date premier JOP", "type": "Date", "widgetOptions": date_opts}},
            ],
        },
        {
            "id": "Agents",
            "columns": [
                {"id": "Nom", "fields": {"label": "Nom", "type": "Text"}},
                {"id": "Email", "fields": {"label": "Courriel", "type": "Text"}},
                {"id": "Initiales", "fields": {"label": "Initiales", "type": "Text"}},
                {"id": "Code", "fields": {"label": "Code", "type": "Text"}},
                {"id": "Brigade", "fields": {"label": "Implantation", "type": "Choice", "widgetOptions": json.dumps({"choices": SITES_NOMS})}},
                {"id": "Actif", "fields": {"label": "Actif", "type": "Bool"}},
                {"id": "Est_Gestionnaire", "fields": {"label": "Gestionnaire", "type": "Bool"}},
                {"id": "Est_Encadrant", "fields": {"label": "Encadrant", "type": "Bool", "untieColIdFromLabel": True, "widgetOptions": json.dumps({"widget": "CheckBox"})}},
                {"id": "Ordre_Affichage", "fields": {"label": "Ordre d'affichage", "type": "Int"}},
                {"id": "Quotite_Travail", "fields": {"label": "Quotité de travail", "type": "Choice"}},
                {"id": "Rythme_Actif", "fields": {"label": "Rythme de travail actif", "type": "Choice"}},
                {"id": "Jour_JOP_Actif", "fields": {"label": "Jour JOP actif", "type": "Choice"}},
                {"id": "Demi_Jour_JOP_Actif", "fields": {"label": "Créneau JOP actif", "type": "Choice"}},
                {"id": "Date_Premier_JOP_Actif", "fields": {"label": "Date premier JOP actif", "type": "Date", "widgetOptions": date_opts}},
                {"id": "TP_Jours_Actif", "fields": {"label": "Jours de temps partiel actifs", "type": "Text"}},
                {"id": "Demande_Rythme", "fields": {"label": "Rythme de travail souhaité", "type": "Choice"}},
                {"id": "Demande_Jour_JOP", "fields": {"label": "Jour JOP souhaité", "type": "Choice"}},
                {"id": "Demande_Demi_Jour_JOP", "fields": {"label": "Créneau JOP souhaité", "type": "Choice"}},
                {"id": "Demande_Date_Premier_JOP", "fields": {"label": "Date premier JOP souhaité", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Demande_TP_Jours", "fields": {"label": "Jours de temps partiel souhaités", "type": "Text"}},
                {"id": "Statut_Validation_Rythme", "fields": {"label": "Statut validation rythme", "type": "Choice"}},
                {"id": "Date_Demande", "fields": {"label": "Date de la demande", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Decide_Par_Rythme", "fields": {"label": "Décidé par", "type": "Text"}},
                {"id": "Date_Decision_Rythme", "fields": {"label": "Date décision", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Semainier_HTML", "fields": {"label": "Semainier (HTML)", "type": "Text"}},
                {"id": "Est_Connecte", "fields": {"label": "Est connecté", "type": "Bool"}},
                {"id": "Validation_Conges_Active", "fields": {"label": "Validation congés active", "type": "Bool"}},
            ],
        },
        {
            "id": "Demandes_Periodes",
            "columns": [
                {"id": "Date_Debut", "fields": {"label": "Date de début", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Date_Fin", "fields": {"label": "Date de fin", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Agent", "fields": {"label": "Agent", "type": "Choice"}},
                {"id": "Creneau", "fields": {"label": "Créneau", "type": "Choice"}},
                {"id": "Motif_Conge", "fields": {"label": "Motif congé ou absence", "type": "Choice"}},
                {"id": "Activite_Libre", "fields": {"label": "Activité ou mission", "type": "Text"}},
                {"id": "Motif", "fields": {"label": "Motif", "type": "Text"}},
                {"id": "Commentaire", "fields": {"label": "Commentaire", "type": "Text"}},
                {"id": "Inclure_WE_Feries", "fields": {"label": "Inclure WE et fériés", "type": "Bool"}},
                {"id": "Statut_Validation", "fields": {"label": "Statut de validation", "type": "Choice"}},
                {"id": "Type_Demande", "fields": {"label": "Type de demande", "type": "Choice"}},
                {"id": "Initiales", "fields": {"label": "Initiales", "type": "Text"}},
                {"id": "Courriel_agent", "fields": {"label": "Courriel agent", "type": "Text"}},
                {"id": "Code_Agent", "fields": {"label": "Code agent", "type": "Text"}},
                {"id": "Est_Valide", "fields": {"label": "Est validée", "type": "Bool"}},
                {"id": "Alerte_Controle", "fields": {"label": "Alerte contrôle", "type": "Text"}},
                {"id": "Motif_Refus", "fields": {"label": "Motif de refus", "type": "Text"}},
                {"id": "Decide_par", "fields": {"label": "Décidé par", "type": "Text"}},
                {"id": "Date_Decision", "fields": {"label": "Date de décision", "type": "DateTime:Europe/Paris"}},
                {"id": "Agents_Lies", "fields": {"label": "Agents liés", "type": "RefList:Agents"}},
                {"id": "Annulation_Demandee", "fields": {"label": "Annulation demandée", "type": "Bool"}},
                {"id": "A_Instruire", "fields": {"label": "À instruire", "type": "Bool"}},
                {"id": "Date_de_saisie", "fields": {"label": "Date de saisie", "type": "DateTime:Europe/Paris"}},
                {"id": "Auteur_de_la_saisie", "fields": {"label": "Auteur de la saisie", "type": "Text"}},
                {"id": "Derniere_modification", "fields": {"label": "Dernière modification", "type": "DateTime:Europe/Paris"}},
            ],
        },
        {
            "id": "Referentiel_Codes",
            "columns": [
                {"id": "Code", "fields": {"label": "Code", "type": "Text"}},
                {"id": "Libelle", "fields": {"label": "Libellé", "type": "Text"}},
                {"id": "Categorie", "fields": {"label": "Catégorie", "type": "Text"}},
                {"id": "Couleur", "fields": {"label": "Couleur", "type": "Text"}},
                {"id": "Description", "fields": {"label": "Description", "type": "Text"}},
                {"id": "Compte_Absent", "fields": {"label": "Compte absent", "type": "Bool"}},
            ],
        },
        {
            "id": "Types_Evenements",
            "columns": [
                {"id": "Nom", "fields": {"label": "Nom", "type": "Text"}},
                {"id": "Description", "fields": {"label": "Description", "type": "Text"}},
                {"id": "Couleur", "fields": {"label": "Couleur", "type": "Choice", "widgetOptions": json.dumps({"choices": ["Bleu", "Cyan", "Vert", "Jaune", "Violet", "Ardoise", "Gris"]})}},
                {"id": "Compte_Absent", "fields": {"label": "Compte absent", "type": "Bool", "widgetOptions": json.dumps({"widget": "CheckBox"})}},
            ],
        },
        {
            "id": "Evenements_Collectifs",
            "columns": [
                {"id": "Date_Debut", "fields": {"label": "Date de début", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Date_Fin", "fields": {"label": "Date de fin", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Creneau", "fields": {"label": "Créneau", "type": "Choice"}},
                {"id": "Type_Evenement", "fields": {"label": "Type d'événement", "type": "Ref:Types_Evenements"}},
                {"id": "Intitule", "fields": {"label": "Intitulé", "type": "Text"}},
                {"id": "Tout_Le_Service", "fields": {"label": "Tout le service", "type": "Bool"}},
                {"id": "Agents_Concernes", "fields": {"label": "Agents concernés", "type": "ChoiceList"}},
            ],
        },
        {
            "id": "Parametres",
            "columns": [
                {"id": "Cle", "fields": {"label": "Clé", "type": "Text"}},
                {"id": "Valeur", "fields": {"label": "Valeur", "type": "Numeric"}},
                {"id": "Description", "fields": {"label": "Description", "type": "Text"}},
            ],
        },
        {
            "id": "Jours_Feries",
            "columns": [
                {"id": "Date", "fields": {"label": "Date", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Libelle", "fields": {"label": "Libellé", "type": "Text"}},
                {"id": "Annee", "fields": {"label": "Année", "type": "Int"}},
            ],
        },
        {
            "id": "Vacances_Scolaires",
            "columns": [
                {"id": "Libelle", "fields": {"label": "Libellé", "type": "Text"}},
                {"id": "Zone", "fields": {"label": "Zone scolaire", "type": "Text"}},
                {"id": "Date_Debut", "fields": {"label": "Date de début", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Date_Fin", "fields": {"label": "Date de fin", "type": "Date", "widgetOptions": date_opts}},
                {"id": "Annee", "fields": {"label": "Année", "type": "Int"}},
            ],
        },
        {
            "id": "Planning_HTML",
            "columns": [
                {"id": "Titre", "fields": {"label": "Titre", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Html", "fields": {"label": "Planning (HTML)", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Html_Direction", "fields": {"label": "Planning lecture seule (HTML)", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Referentiel_UI_JSON", "fields": {"label": "Référentiel UI (JSON)", "type": "Text", "untieColIdFromLabel": True}},
            ],
        },
        {
            "id": "Vues_Agents_HTML",
            "columns": [
                {"id": "Cle", "fields": {"label": "Clé", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Situation_du_jour_HTML_unifie_", "fields": {"label": "Situation du jour (HTML)", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Aide_et_legende_HTML_", "fields": {"label": "Aide et légende (HTML)", "type": "Text", "untieColIdFromLabel": True}},
            ],
        },
        {
            "id": "Lecteurs_Externes",
            "columns": [
                {"id": "Email", "fields": {"label": "Email", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Nom", "fields": {"label": "Nom", "type": "Text", "untieColIdFromLabel": True}},
                {
                    "id": "Actif",
                    "fields": {
                        "label": "Actif",
                        "type": "Bool",
                        "untieColIdFromLabel": True,
                        "widgetOptions": json.dumps({"widget": "CheckBox"}),
                    },
                },
            ],
        },
        {
            "id": "Acces_Gestionnaires",
            "columns": [
                {"id": "Titre", "fields": {"label": "Titre", "type": "Text"}},
                {"id": "Description", "fields": {"label": "Description", "type": "Text"}},
                {"id": "Synthese_Html", "fields": {"label": "Synthèse annuelle (HTML)", "type": "Text"}},
                {"id": "Accueil_Gestionnaires_HTML", "fields": {"label": "Accueil gestionnaires (HTML)", "type": "Text"}},
            ],
        },
        {
            "id": "Parametres_Synthese",
            "columns": [
                {"id": "Code", "fields": {"label": "Code", "type": "Text"}},
                {"id": "Libelle", "fields": {"label": "Type de jour", "type": "Text"}},
                {"id": "Famille", "fields": {"label": "Famille", "type": "Text"}},
                {
                    "id": "Afficher_Synthese",
                    "fields": {
                        "label": "Afficher dans la synthèse",
                        "type": "Bool",
                        "widgetOptions": json.dumps({"widget": "CheckBox"}),
                    },
                },
                {"id": "Ordre", "fields": {"label": "Ordre", "type": "Int"}},
            ],
        },
        {
            "id": "Permanences_PAP",
            "columns": [
                {"id": "Date", "fields": {"label": "Date", "type": "Date", "untieColIdFromLabel": True, "widgetOptions": date_opts}},
                {"id": "Agent", "fields": {"label": "Agent", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Code_Agent", "fields": {"label": "Code agent", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Commentaire", "fields": {"label": "Commentaire", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Designe_Par", "fields": {"label": "Désigné par", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Date_Saisie", "fields": {"label": "Date de saisie", "type": "DateTime:Europe/Paris", "untieColIdFromLabel": True}},
            ],
        },
    ]


def creer_tables_si_absentes(api_url, headers, doc_id):
    """Crée les tables métier manquantes et retourne la liste finale des tables existantes."""
    r_tbls = requests.get(f"{api_url}/docs/{doc_id}/tables", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r_tbls, "liste tables")
    existantes = {t["id"] for t in r_tbls.json().get("tables", [])}

    a_creer = [spec for spec in _definitions_tables_initiales() if spec["id"] not in existantes]
    for spec in a_creer:
        for col in spec.get("columns", []):
            fields = col.setdefault("fields", {})
            if "label" in fields:
                fields.setdefault("untieColIdFromLabel", True)
    if a_creer:
        r_post = requests.post(
            f"{api_url}/docs/{doc_id}/tables",
            headers=headers,
            json={"tables": a_creer},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_post, "création tables")
        print(f"{len(a_creer)} table(s) métier créée(s) : {[t['id'] for t in a_creer]}")
        existantes.update(t["id"] for t in a_creer)
    else:
        print("Toutes les 12 tables métier sont déjà présentes.")
    return existantes


def supprimer_table1_si_presente(api_url, headers, doc_id):
    """Supprime la table vierge Table1 uniquement si les 12 tables métier existent bien."""
    r_tbls = requests.get(f"{api_url}/docs/{doc_id}/tables", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r_tbls, "vérification Table1")
    existantes = {t["id"] for t in r_tbls.json().get("tables", [])}

    manquantes = [t for t in TABLES_METIER if t not in existantes]
    if manquantes:
        raise RuntimeError(f"Suppression de Table1 annulée : tables métier manquantes {manquantes}")

    if "Table1" in existantes:
        r_del = requests.post(
            f"{api_url}/docs/{doc_id}/apply",
            headers=headers,
            json=[["RemoveTable", "Table1"]],
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_del, "apply RemoveTable Table1")
        print("Table initiale 'Table1' supprimée après création des 12 tables métier.")


def _lire_enregistrements(api_url, headers, doc_id, table_id):
    r = requests.get(f"{api_url}/docs/{doc_id}/tables/{table_id}/records", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, f"lecture {table_id}")
    return r.json().get("records", [])


def _colonnes_formules(api_url, headers, doc_id, table_id):
    """Retourne l'ensemble des colonnes formules (isFormula=True) d'une table Grist."""
    r = requests.get(f"{api_url}/docs/{doc_id}/tables/{table_id}/columns", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, f"lecture colonnes {table_id}")
    return {
        c["id"]
        for c in r.json().get("columns", [])
        if bool(c.get("fields", {}).get("isFormula"))
    }


def _filtrer_champs_non_formules(champs, formula_cols):
    """Exclut toute colonne formule avant un POST ou PATCH de records."""
    if not formula_cols:
        return dict(champs)
    return {k: v for k, v in champs.items() if k not in formula_cols}


def _ajouter_enregistrements(api_url, headers, doc_id, table_id, champs_list, formula_cols=None):
    if not champs_list:
        return
    records_clean = []
    for f in champs_list:
        clean = _filtrer_champs_non_formules(f, formula_cols)
        if clean:
            records_clean.append({"fields": clean})
    if not records_clean:
        return
    r = requests.post(
        f"{api_url}/docs/{doc_id}/tables/{table_id}/records",
        headers=headers,
        json={"records": records_clean},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, f"ajout {table_id}")


def peupler_donnees_initiales(
    api_url,
    headers,
    doc_id,
    annee=PLANNING_ANNEE,
    zone_vacances=ZONE_VACANCES,
    sites_service=None,
    agents_initiaux=None,
    inserer_demo=INSERER_DONNEES_DEMO,
):
    """Peuple les référentiels, dates, jours fériés, vacances et agents de manière strictement idempotente."""
    raw_sites = SITES_SERVICE if sites_service is None else list(sites_service)
    sites = [
        {"nom": s["nom"].strip() if isinstance(s, dict) else str(s or "").strip()}
        for s in raw_sites
        if (s.get("nom") if isinstance(s, dict) else s)
    ]
    agents = AGENTS_INITIAUX if agents_initiaux is None else list(agents_initiaux)

    # 1. Parametres (seuils par demi-journée Encadrants/Agents, WE et validation)
    params_existants = {
        rec["fields"].get("Cle") for rec in _lire_enregistrements(api_url, headers, doc_id, "Parametres")
    }
    params_attendus = [
        {
            "Cle": "seuil_encadrants_min",
            "Valeur": SEUIL_ENCADRANTS_MIN,
            "Description": "Seuil minimum d'encadrants présents par demi-journée (jours ouvrés)",
        },
        {
            "Cle": "seuil_agents_hors_encadrants_min",
            "Valeur": SEUIL_AGENTS_HORS_ENCADRANTS_MIN,
            "Description": "Seuil minimum d'agents présents hors encadrants par demi-journée (jours ouvrés)",
        },
        {
            "Cle": "seuil_permanence_we",
            "Valeur": SEUIL_PERMANENCE_WE,
            "Description": "Seuil minimum de permanence week-end et jours fériés",
        },
        {
            "Cle": "validation_conges_active",
            "Valeur": 1 if VALIDATION_CONGES_ACTIVE else 0,
            "Description": "Validation hiérarchique des absences et rythmes (0 = saisie prévisionnelle libre, 1 = validation requise)",
        },
    ]
    _ajouter_enregistrements(
        api_url, headers, doc_id, "Parametres",
        [p for p in params_attendus if p["Cle"] not in params_existants],
    )

    # 1 bis. Parametres_Synthese (synchronisation idempotente non destructive de Afficher_Synthese)
    ps_formula_cols = _colonnes_formules(api_url, headers, doc_id, "Parametres_Synthese")
    ps_existants = {
        str(rec["fields"].get("Code") or "").strip(): rec
        for rec in _lire_enregistrements(api_url, headers, doc_id, "Parametres_Synthese")
    }
    ps_a_ajouter = []
    ps_a_patcher = []
    for code, libelle, famille, ordre in PARAMETRES_SYNTHESE_DEFAULTS:
        if code not in ps_existants:
            ps_a_ajouter.append({
                "Code": code,
                "Libelle": libelle,
                "Famille": famille,
                "Afficher_Synthese": code not in PARAMETRES_SYNTHESE_DEFAULT_FALSE,
                "Ordre": ordre,
            })
        else:
            rec = ps_existants[code]
            flds = rec.get("fields", {})
            diff_ps = _filtrer_champs_non_formules({
                k: v for k, v in (("Libelle", libelle), ("Famille", famille), ("Ordre", ordre))
                if flds.get(k) != v
            }, ps_formula_cols)
            if diff_ps:
                ps_a_patcher.append({
                    "id": rec["id"],
                    "fields": diff_ps,
                })
    _ajouter_enregistrements(api_url, headers, doc_id, "Parametres_Synthese", ps_a_ajouter, formula_cols=ps_formula_cols)
    if ps_a_patcher:
        r_ps_patch = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/Parametres_Synthese/records",
            headers=headers,
            json={"records": ps_a_patcher},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_ps_patch, "maj Parametres_Synthese")

    # 2. Referentiel_Codes
    ref_formula_cols = _colonnes_formules(api_url, headers, doc_id, "Referentiel_Codes")
    codes_existants = {
        rec["fields"].get("Code") for rec in _lire_enregistrements(api_url, headers, doc_id, "Referentiel_Codes")
    }
    _ajouter_enregistrements(
        api_url, headers, doc_id, "Referentiel_Codes",
        [
            {"Code": c, "Libelle": lib, "Categorie": cat, "Couleur": col, "Description": desc}
            for c, lib, cat, col, desc in REFERENTIEL_CODES_INITIAUX
            if c not in codes_existants
        ],
        formula_cols=ref_formula_cols,
    )

    # 3. Types_Evenements (tous Compte_Absent=False par défaut)
    types_existants = {
        rec["fields"].get("Nom") for rec in _lire_enregistrements(api_url, headers, doc_id, "Types_Evenements")
    }
    _ajouter_enregistrements(
        api_url, headers, doc_id, "Types_Evenements",
        [
            {"Nom": nom, "Description": desc, "Couleur": col, "Compte_Absent": bool(ca)}
            for nom, desc, col, ca in TYPES_EVENEMENTS_INITIAUX
            if nom not in types_existants
        ],
    )

    # 4. Jours_Feries pour l'année configurée
    feries_existants = {
        rec["fields"].get("Date") for rec in _lire_enregistrements(api_url, headers, doc_id, "Jours_Feries")
    }
    _ajouter_enregistrements(
        api_url, headers, doc_id, "Jours_Feries",
        [
            {"Date": jf["Date"], "Libelle": jf["Libelle"], "Annee": jf["Annee"]}
            for jf in calculer_jours_feries(annee)
            if jf["Date"] not in feries_existants
        ],
    )

    # 5. Vacances_Scolaires (Zones A/B/C 2026-2028, repli propre vide hors plage)
    vacances_prevues = obtenir_vacances_scolaires(annee, zone_vacances)
    if vacances_prevues:
        vac_existantes = {
            (rec["fields"].get("Libelle"), rec["fields"].get("Zone"), rec["fields"].get("Annee"))
            for rec in _lire_enregistrements(api_url, headers, doc_id, "Vacances_Scolaires")
        }
        _ajouter_enregistrements(
            api_url, headers, doc_id, "Vacances_Scolaires",
            [
                v for v in vacances_prevues
                if (v["Libelle"], v["Zone"], v["Annee"]) not in vac_existantes
            ],
        )
    elif zone_vacances:
        print(
            f"Note : aucun calendrier scolaire intégré pour {annee} ({zone_vacances}). "
            "Complétez directement la table 'Vacances_Scolaires' dans Grist."
        )

    # 6. Dates quotidiennes dans Planning (365 ou 366 jours)
    dates_existantes = {
        rec["fields"].get("Date") for rec in _lire_enregistrements(api_url, headers, doc_id, TABLE_PLANNING)
    }
    _ajouter_enregistrements(
        api_url, headers, doc_id, TABLE_PLANNING,
        [{"Date": ts} for ts in generer_dates_annee(annee) if ts not in dates_existantes],
    )

    # 7. Lignes témoins Planning_HTML, Vues_Agents_HTML et Acces_Gestionnaires (Lecteurs_Externes reste vide par défaut)
    if not _lire_enregistrements(api_url, headers, doc_id, "Planning_HTML"):
        _ajouter_enregistrements(
            api_url, headers, doc_id, "Planning_HTML",
            [{"Titre": f"Planning partagé {annee}"}],
        )
    if not _lire_enregistrements(api_url, headers, doc_id, "Vues_Agents_HTML"):
        _ajouter_enregistrements(
            api_url, headers, doc_id, "Vues_Agents_HTML",
            [{"Cle": "vues_agents"}],
        )
    if not _lire_enregistrements(api_url, headers, doc_id, "Acces_Gestionnaires"):
        _ajouter_enregistrements(
            api_url, headers, doc_id, "Acces_Gestionnaires",
            [{"Titre": "Espace Gestionnaires", "Description": "Table témoin de contrôle d'accès gestionnaires"}],
        )

    # 8. Agents et Synthese (dont la ligne technique 'Tous les agents')
    agents_existants = _lire_enregistrements(api_url, headers, doc_id, "Agents")
    noms_existants = {rec["fields"].get("Nom") for rec in agents_existants}
    agents_a_inserer = []
    for ag in agents:
        if ag["Nom"] not in noms_existants:
            fiche = {
                "Nom": ag["Nom"],
                "Email": ag.get("Email", ""),
                "Initiales": ag.get("Initiales", ""),
                "Code": ag.get("Code", ""),
                "Brigade": ag.get("Brigade", sites[0]["nom"] if sites else ""),
                "Actif": bool(ag.get("Actif", True)),
                "Est_Gestionnaire": bool(ag.get("Est_Gestionnaire", False)),
                "Est_Encadrant": bool(ag.get("Est_Encadrant", ag.get("est_encadrant", False))),
                "Ordre_Affichage": int(ag.get("Ordre_Affichage", 100)),
                "Quotite_Travail": ag.get("Quotite_Travail", "100 %"),
                "Rythme_Actif": ag.get("Rythme_Actif", "5 jours (temps plein classique)"),
                "Jour_JOP_Actif": ag.get("Jour_JOP_Actif", ""),
                "Demi_Jour_JOP_Actif": ag.get("Demi_Jour_JOP_Actif", ""),
                "TP_Jours_Actif": ag.get("TP_Jours_Actif", ""),
                "Demande_Rythme": ag.get("Rythme_Actif", "5 jours (temps plein classique)"),
                "Statut_Validation_Rythme": "Validé",
            }
            agents_a_inserer.append(fiche)
    if "Tous les agents" not in noms_existants:
        agents_a_inserer.append({
            "Nom": "Tous les agents",
            "Email": "",
            "Initiales": "TOUS",
            "Code": "TOUS",
            "Brigade": "",
            "Actif": False,
            "Est_Gestionnaire": False,
            "Est_Encadrant": False,
            "Ordre_Affichage": 999,
            "Quotite_Travail": "100 %",
            "Rythme_Actif": "5 jours (temps plein classique)",
            "Demande_Rythme": "5 jours (temps plein classique)",
            "Statut_Validation_Rythme": "Validé",
        })
    _ajouter_enregistrements(api_url, headers, doc_id, "Agents", agents_a_inserer)

    syn_existantes = {
        rec["fields"].get("Agent") for rec in _lire_enregistrements(api_url, headers, doc_id, TABLE_SYNTHESE)
    }
    _ajouter_enregistrements(
        api_url, headers, doc_id, TABLE_SYNTHESE,
        [
            {"Agent": ag["Nom"], "Initiales": ag.get("Initiales", ""), "Code_Agent": ag.get("Code", "")}
            for ag in agents
            if ag["Nom"] not in syn_existantes
        ],
    )

    # 9. Données de démonstration optionnelles (uniquement si tables vides)
    if inserer_demo and agents:
        if not _lire_enregistrements(api_url, headers, doc_id, "Demandes_Periodes"):
            premier = agents[0]["Nom"]
            deuxieme = agents[1]["Nom"] if len(agents) > 1 else premier
            _ajouter_enregistrements(
                api_url, headers, doc_id, "Demandes_Periodes",
                [
                    {
                        "Date_Debut": date_to_ts(annee, 2, 15),
                        "Date_Fin": date_to_ts(annee, 2, 19),
                        "Agent": premier,
                        "Creneau": "Journée entière",
                        "Motif_Conge": "CA",
                        "Statut_Validation": "Validée",
                        "Commentaire": "Congés d'hiver (exemple)",
                    },
                    {
                        "Date_Debut": date_to_ts(annee, 3, 10),
                        "Date_Fin": date_to_ts(annee, 3, 10),
                        "Agent": deuxieme,
                        "Creneau": "Journée entière",
                        "Activite_Libre": "Formation",
                        "Statut_Validation": "Validée",
                        "Commentaire": "Session de démonstration",
                    },
                ],
            )

        if not _lire_enregistrements(api_url, headers, doc_id, "Evenements_Collectifs"):
            types_recs = _lire_enregistrements(api_url, headers, doc_id, "Types_Evenements")
            type_reunion = next(
                (r["id"] for r in types_recs if r["fields"].get("Nom") == "Réunion de service"),
                types_recs[0]["id"] if types_recs else None,
            )
            if type_reunion:
                _ajouter_enregistrements(
                    api_url, headers, doc_id, "Evenements_Collectifs",
                    [{
                        "Date_Debut": date_to_ts(annee, 1, 14),
                        "Date_Fin": date_to_ts(annee, 1, 14),
                        "Creneau": "Matin uniquement",
                        "Type_Evenement": type_reunion,
                        "Intitule": "Réunion de rentrée (exemple)",
                        "Tout_Le_Service": True,
                    }],
                )


def initialiser_classeur(api_url=None, headers=None, doc_id=DOC_ID, annee=PLANNING_ANNEE):
    """Point d'entrée complet : obtient/crée le document, crée les 13 tables et peuple les référentiels."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    doc_cible = obtenir_ou_creer_document(api_url, headers, doc_id=doc_id)
    creer_tables_si_absentes(api_url, headers, doc_cible)
    supprimer_table1_si_presente(api_url, headers, doc_cible)
    peupler_donnees_initiales(api_url, headers, doc_cible, annee=annee)
    print(f"Initialisation du classeur terminée (DOC_ID={doc_cible}, année={annee}).")
    return doc_cible


if __name__ == "__main__":
    initialiser_classeur()
