# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Configuration automatique des droits d'accès granulaires dans Grist (planning partagé).

Principes de sécurité :
1. Verrouillage de la structure (-S) pour tout utilisateur autre que les propriétaires ;
2. Pilotage dynamique par l'attribut utilisateur user.Agent (Agents.Email, Actif, Est_Encadrant)
   sans aucun courriel figé dans les formules ACL ;
3. Confidentialité stricte entre agents sur Demandes_Periodes, Synthese et les rythmes ;
4. Sauvegarde JSON horodatée dans sauvegardes_acl/ avant toute écriture et restauration possible
   via « python3 configurer_droits_planning.py --restaurer <fichier.json> ».
"""

import datetime
import json
import os
import sys
import requests

from config import (
    DOC_ID,
    PLANNING_ANNEE,
    TABLE_PLANNING,
    TABLE_SYNTHESE,
    get_grist_credentials,
    verifier_reponse_grist,
)
from creer_planning_partage import date_to_ts

REQUEST_TIMEOUT = 20
DOSSIER_SAUVEGARDES = os.path.join(os.path.dirname(os.path.abspath(__file__)), "sauvegardes_acl")

USER_ATTR_AGENT = json.dumps({
    "name": "Agent",
    "tableId": "Agents",
    "lookupColId": "Email",
    "charId": "Email",
})
USER_ATTR_LECTEUR_EXTERNE = json.dumps({
    "name": "LecteurExterne",
    "tableId": "Lecteurs_Externes",
    "lookupColId": "Email",
    "charId": "Email",
})

EST_GESTIONNAIRE = "user.Access == OWNER or (user.Agent and user.Agent.Actif and user.Agent.Est_Encadrant)"
EST_AGENT_ACTIF = "user.Agent and user.Agent.Actif"
EST_LECTEUR_EXTERNE = "user.LecteurExterne and user.LecteurExterne.Actif"
EST_NON_GESTIONNAIRE = "user.Access != OWNER and not (user.Agent and user.Agent.Actif and user.Agent.Est_Encadrant)"
PROPRE_DEMANDE = "user.Agent and user.Agent.Actif and (rec.Courriel_agent == user.Email or rec.Agent == user.Agent.Nom)"
PROPRE_AGENT = "user.Agent and user.Agent.Actif and (rec.Email == user.Email or rec.Nom == user.Agent.Nom)"

COLS_DEMANDE_RYTHME = "Demande_Rythme,Demande_Jour_JOP,Demande_Demi_Jour_JOP,Demande_Date_Premier_JOP,Date_Demande,Demande_TP_Jours"
COLS_RYTHME_ACTIF = "Rythme_Actif,Jour_JOP_Actif,Demi_Jour_JOP_Actif,Date_Premier_JOP_Actif,TP_Jours_Actif,Decide_Par_Rythme,Date_Decision_Rythme"

RESSOURCES_ACL = [
    {"tableId": "*", "colIds": "*"},
    {"tableId": "Referentiel_Codes", "colIds": "*"},
    {"tableId": TABLE_SYNTHESE, "colIds": "*"},
    {"tableId": "Demandes_Periodes", "colIds": "Statut_Validation"},
    {"tableId": "Demandes_Periodes", "colIds": "Annulation_Demandee"},
    {"tableId": "Demandes_Periodes", "colIds": "Derniere_modification"},
    {"tableId": "Demandes_Periodes", "colIds": "*"},
    {"tableId": TABLE_PLANNING, "colIds": "*"},
    {"tableId": "Planning_HTML", "colIds": "Html_Direction"},
    {"tableId": "Planning_HTML", "colIds": "Html,Referentiel_UI_JSON"},
    {"tableId": "Planning_HTML", "colIds": "*"},
    {"tableId": "Vues_Agents_HTML", "colIds": "*"},
    {"tableId": "Lecteurs_Externes", "colIds": "*"},
    {"tableId": "Agents", "colIds": COLS_DEMANDE_RYTHME},
    {"tableId": "Agents", "colIds": "Statut_Validation_Rythme"},
    {"tableId": "Agents", "colIds": COLS_RYTHME_ACTIF},
    {"tableId": "Agents", "colIds": "Est_Connecte"},
    {"tableId": "Agents", "colIds": "*"},
    {"tableId": "Parametres", "colIds": "*"},
    {"tableId": "Parametres_Synthese", "colIds": "*"},
    {"tableId": "Permanences_PAP", "colIds": "*"},
    {"tableId": "Jours_Feries", "colIds": "*"},
    {"tableId": "Vacances_Scolaires", "colIds": "*"},
    {"tableId": "Acces_Gestionnaires", "colIds": "*"},
    {"tableId": "Ressources_Gestionnaires", "colIds": "*"},
    {"tableId": "Evenements_Collectifs", "colIds": "*"},
    {"tableId": "Types_Evenements", "colIds": "*"},
]

CHAMPS_RESSOURCE = ("tableId", "colIds")
CHAMPS_REGLE = ("resource", "permissionsText", "aclFormula", "rulePos", "userAttributes", "memo")


def _lire_table(api_url, headers, doc_id, table_id):
    r = requests.get(f"{api_url}/docs/{doc_id}/tables/{table_id}/records", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, f"lecture {table_id}")
    return r.json().get("records", [])


def _supprimer_lignes(api_url, headers, doc_id, table_id, ids):
    if ids:
        r_del = requests.post(
            f"{api_url}/docs/{doc_id}/tables/{table_id}/data/delete",
            headers=headers,
            json=ids,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_del, f"suppression {table_id}")


def sauvegarder_regles(api_url, headers, doc_id=DOC_ID, dossier=DOSSIER_SAUVEGARDES):
    """Enregistre les ressources et règles ACL courantes dans un fichier JSON horodaté."""
    os.makedirs(dossier, exist_ok=True)
    chemin = os.path.join(dossier, f"acl_{datetime.datetime.now().strftime('%Y%m%d_%H%M%S')}.json")
    contenu = {
        table: _lire_table(api_url, headers, doc_id, table)
        for table in ("_grist_ACLResources", "_grist_ACLRules")
    }
    with open(chemin, "w", encoding="utf-8") as fichier:
        json.dump(contenu, fichier, ensure_ascii=False, indent=2)
    print(f"Sauvegarde des règles ACL : {chemin}")
    return chemin


def purger_anciennes_regles(api_url, headers, doc_id=DOC_ID):
    """Supprime les règles et ressources ACL précédentes sans casser les références de la règle système id=1."""
    regles = _lire_table(api_url, headers, doc_id, "_grist_ACLRules")
    rule_ids = [r["id"] for r in regles if r["id"] > 1]
    _supprimer_lignes(api_url, headers, doc_id, "_grist_ACLRules", rule_ids)

    regles_restantes = _lire_table(api_url, headers, doc_id, "_grist_ACLRules")
    res_protegees = {1} | {
        r["fields"].get("resource")
        for r in regles_restantes
        if r["fields"].get("resource")
    }
    res_ids = [
        r["id"]
        for r in _lire_table(api_url, headers, doc_id, "_grist_ACLResources")
        if r["id"] not in res_protegees
    ]
    _supprimer_lignes(api_url, headers, doc_id, "_grist_ACLResources", res_ids)


def restaurer_regles(api_url, headers, chemin, doc_id=DOC_ID):
    """Restaure des règles ACL à partir d'une sauvegarde JSON horodatée."""
    with open(chemin, "r", encoding="utf-8") as fichier:
        sauvegarde = json.load(fichier)

    purger_anciennes_regles(api_url, headers, doc_id=doc_id)

    existantes_res = _lire_table(api_url, headers, doc_id, "_grist_ACLResources")
    exist_map = {
        (r["fields"].get("tableId", ""), r["fields"].get("colIds", "")): r["id"]
        for r in existantes_res
    }
    mapping_res = {1: 1}
    a_creer_res = []
    for r in sauvegarde.get("_grist_ACLResources", []):
        if r["id"] == 1:
            continue
        cle = (r["fields"].get("tableId", ""), r["fields"].get("colIds", ""))
        if cle in exist_map:
            mapping_res[r["id"]] = exist_map[cle]
        else:
            a_creer_res.append(r)

    if a_creer_res:
        r_res = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLResources/records",
            headers=headers,
            json={"records": [{"fields": {k: r["fields"].get(k, "") for k in CHAMPS_RESSOURCE}} for r in a_creer_res]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_res, "restauration _grist_ACLResources")
        for ancien, nouveau in zip(a_creer_res, r_res.json().get("records", [])):
            mapping_res[ancien["id"]] = nouveau["id"]

    regles_a_injecter = []
    for rec in sauvegarde.get("_grist_ACLRules", []):
        if rec["id"] == 1:
            champs_sys = {}
            if rec["fields"].get("userAttributes") is not None:
                champs_sys["userAttributes"] = rec["fields"]["userAttributes"]
            res_sys = mapping_res.get(rec["fields"].get("resource"))
            if res_sys:
                champs_sys["resource"] = res_sys
            if champs_sys:
                r_uattr = requests.patch(
                    f"{api_url}/docs/{doc_id}/tables/_grist_ACLRules/records",
                    headers=headers,
                    json={"records": [{"id": 1, "fields": champs_sys}]},
                    timeout=REQUEST_TIMEOUT,
                )
                verifier_reponse_grist(r_uattr, "restauration règle système id=1")
            continue
        res_cible = mapping_res.get(rec["fields"].get("resource"))
        if not res_cible:
            continue
        champs = {k: rec["fields"].get(k) for k in CHAMPS_REGLE if rec["fields"].get(k) is not None}
        champs["resource"] = res_cible
        regles_a_injecter.append({"fields": champs})

    if regles_a_injecter:
        r_rules = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLRules/records",
            headers=headers,
            json={"records": regles_a_injecter},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_rules, "restauration _grist_ACLRules")
    print(f"Restauration ACL terminée depuis {chemin} ({len(regles_a_injecter)} règles).")


def construire_regles_acl(res_map, annee=PLANNING_ANNEE):
    """Construit la liste déclarative complète des règles ACL sans aucun courriel en dur."""
    ts_deb = date_to_ts(int(annee), 1, 1)
    ts_fin = date_to_ts(int(annee) + 1, 1, 1)
    r = lambda table_id, col_ids="*": res_map[(table_id, col_ids)]

    regles = [
        # 0. Attribut utilisateur LecteurExterne et structure réservée aux propriétaires
        {
            "resource": r("*"),
            "permissionsText": "",
            "aclFormula": "",
            "rulePos": 0.2,
            "userAttributes": USER_ATTR_LECTEUR_EXTERNE,
            "memo": "Attribut utilisateur user.LecteurExterne (Lecteur externe)",
        },
        {"resource": r("*"), "permissionsText": "-S", "aclFormula": "user.Access != OWNER", "rulePos": 0.5, "memo": "Modification de structure réservée aux propriétaires"},

        # 1. Tables réservées aux encadrants
        {"resource": r("Acces_Gestionnaires"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": 1.0, "memo": "Espace Encadrants"},
        {"resource": r("Acces_Gestionnaires"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": 2.0, "memo": "Accès strictement réservé aux encadrants"},

        # 1 bis. Table Ressources_Gestionnaires : écriture réservée à OWNER, lecture seule aux encadrants actifs
        {"resource": r("Ressources_Gestionnaires"), "permissionsText": "+R+U+C+D", "aclFormula": "user.Access == OWNER", "rulePos": 2.1, "memo": "OWNER : pleins pouvoirs sur Ressources_Gestionnaires et pièces jointes"},
        {"resource": r("Ressources_Gestionnaires"), "permissionsText": "+R-U-C-D", "aclFormula": "user.Agent and user.Agent.Actif and user.Agent.Est_Encadrant", "rulePos": 2.2, "memo": "Encadrants actifs : lecture seule sur Ressources_Gestionnaires"},
        {"resource": r("Ressources_Gestionnaires"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": 2.3, "memo": "Accès refusé par défaut sur Ressources_Gestionnaires"},
    ]

    pos = 3.0
    for table_ges in ("Referentiel_Codes", "Parametres", "Jours_Feries", "Vacances_Scolaires", "Evenements_Collectifs", "Types_Evenements"):
        regles.append({"resource": r(table_ges), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": f"Encadrants pleins pouvoirs sur {table_ges}"})
        regles.append({"resource": r(table_ges), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.5, "memo": f"Masqué aux non-encadrants ({table_ges})"})
        pos += 1.0

    # 2. Planning : lecture seule pour les agents actifs (refusé aux lecteurs externes)
    regles.extend([
        {"resource": r(TABLE_PLANNING), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": f"Encadrants pleins pouvoirs sur {TABLE_PLANNING}"},
        {"resource": r(TABLE_PLANNING), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.3, "memo": f"Lecture seule pour les agents actifs ({TABLE_PLANNING})"},
        {"resource": r(TABLE_PLANNING), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.6, "memo": f"Connexion requise ({TABLE_PLANNING})"},
    ])
    pos += 1.0

    # 2 bis. Planning_HTML : règles par colonne avant la table (Html_Direction lisible par LecteurExterne)
    regles.extend([
        {"resource": r("Planning_HTML", "Html_Direction"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "Encadrants pleins pouvoirs sur Planning_HTML.Html_Direction"},
        {"resource": r("Planning_HTML", "Html_Direction"), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.1, "memo": "Agents actifs : lecture seule sur Planning_HTML.Html_Direction"},
        {"resource": r("Planning_HTML", "Html_Direction"), "permissionsText": "+R-U-C-D", "aclFormula": EST_LECTEUR_EXTERNE, "rulePos": pos + 0.2, "memo": "Lecteurs externes actifs : lecture seule sur Planning_HTML.Html_Direction"},
        {"resource": r("Planning_HTML", "Html_Direction"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.3, "memo": "Accès refusé par défaut sur Planning_HTML.Html_Direction"},

        {"resource": r("Planning_HTML", "Html,Referentiel_UI_JSON"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 0.4, "memo": "Encadrants pleins pouvoirs sur Planning_HTML (Html, Referentiel_UI_JSON)"},
        {"resource": r("Planning_HTML", "Html,Referentiel_UI_JSON"), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.5, "memo": "Agents actifs : lecture seule sur Planning_HTML (Html, Referentiel_UI_JSON)"},
        {"resource": r("Planning_HTML", "Html,Referentiel_UI_JSON"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.6, "memo": "Accès refusé aux lecteurs externes et tiers sur Html et Referentiel_UI_JSON"},

        {"resource": r("Planning_HTML"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 0.7, "memo": "Encadrants pleins pouvoirs sur Planning_HTML"},
        {"resource": r("Planning_HTML"), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.8, "memo": "Lecture seule pour les agents actifs (Planning_HTML)"},
        {"resource": r("Planning_HTML"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.9, "memo": "Connexion requise (Planning_HTML)"},
    ])
    pos += 1.0

    # 2 ter. Lecteurs_Externes et Vues_Agents_HTML
    regles.extend([
        {"resource": r("Lecteurs_Externes"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "OWNER et encadrants actifs : pleins pouvoirs sur Lecteurs_Externes"},
        {"resource": r("Lecteurs_Externes"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.3, "memo": "Accès refusé aux agents, lecteurs externes et tiers sur Lecteurs_Externes"},
    ])
    pos += 1.0
    regles.extend([
        {"resource": r("Vues_Agents_HTML"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "OWNER et encadrants actifs : pleins pouvoirs sur Vues_Agents_HTML"},
        {"resource": r("Vues_Agents_HTML"), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.3, "memo": "Agents actifs : lecture seule sur Vues_Agents_HTML"},
        {"resource": r("Vues_Agents_HTML"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.6, "memo": "Accès refusé aux lecteurs externes et tiers sur Vues_Agents_HTML"},
    ])
    pos += 1.0

    # 2 bis. Parametres_Synthese : lecture seule pour les agents actifs, gestion complète pour les encadrants
    regles.extend([
        {"resource": r("Parametres_Synthese"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "Encadrants pleins pouvoirs sur Parametres_Synthese"},
        {"resource": r("Parametres_Synthese"), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.3, "memo": "Lecture des compteurs actifs pour les agents"},
        {"resource": r("Parametres_Synthese"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.6, "memo": "Connexion requise sur Parametres_Synthese"},
    ])
    pos += 1.0

    # 2 ter. Permanences_PAP : lecture seule pour les agents actifs, gestion complète pour les encadrants
    regles.extend([
        {"resource": r("Permanences_PAP"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "OWNER et encadrants actifs : pleins pouvoirs sur Permanences_PAP"},
        {"resource": r("Permanences_PAP"), "permissionsText": "+R-U-C-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 0.3, "memo": "Agents actifs : lecture seule sur Permanences_PAP"},
        {"resource": r("Permanences_PAP"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.6, "memo": "Accès refusé aux tiers et agents inactifs sur Permanences_PAP"},
    ])
    pos += 1.0

    # 3. Synthese : compteurs individuels pour l'agent connecté
    regles.extend([
        {"resource": r(TABLE_SYNTHESE), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "Encadrants pleins pouvoirs sur Synthese"},
        {"resource": r(TABLE_SYNTHESE), "permissionsText": "+R-U-C-D", "aclFormula": "user.Agent and user.Agent.Actif and (rec.Agent == user.Agent.Nom or rec.Code_Agent == user.Agent.Code)", "rulePos": pos + 0.3, "memo": "Consultation individuelle des compteurs"},
        {"resource": r(TABLE_SYNTHESE), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.6, "memo": "Connexion requise sur Synthese"},
    ])
    pos += 1.0

    # 4. Demandes_Periodes (colonnes sensibles puis table)
    regles.extend([
        {"resource": r("Demandes_Periodes", "Statut_Validation"), "permissionsText": "+R+U", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos, "memo": "Validation réservée aux encadrants"},
        {"resource": r("Demandes_Periodes", "Statut_Validation"), "permissionsText": "+R-U", "aclFormula": PROPRE_DEMANDE, "rulePos": pos + 0.3, "memo": "Lecture du statut de ses propres demandes"},
        {"resource": r("Demandes_Periodes", "Statut_Validation"), "permissionsText": "-R-U", "aclFormula": "", "rulePos": pos + 0.6, "memo": "Connexion requise (Statut_Validation)"},

        {"resource": r("Demandes_Periodes", "Annulation_Demandee"), "permissionsText": "+R+U", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 1.0, "memo": "Encadrants : contrôle complet sur Annulation_Demandee"},
        {"resource": r("Demandes_Periodes", "Annulation_Demandee"), "permissionsText": "+R+U", "aclFormula": PROPRE_DEMANDE, "rulePos": pos + 1.3, "memo": "Agent : droit de demander ou retirer l'annulation de ses propres demandes"},
        {"resource": r("Demandes_Periodes", "Annulation_Demandee"), "permissionsText": "-R-U", "aclFormula": "", "rulePos": pos + 1.6, "memo": "Connexion requise (Annulation_Demandee)"},

        {"resource": r("Demandes_Periodes", "Derniere_modification"), "permissionsText": "+R+U", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 2.0, "memo": "Encadrants : contrôle complet sur Derniere_modification"},
        {"resource": r("Demandes_Periodes", "Derniere_modification"), "permissionsText": "+R+U", "aclFormula": PROPRE_DEMANDE, "rulePos": pos + 2.3, "memo": "Agent : mise à jour de Derniere_modification sur ses propres demandes"},
        {"resource": r("Demandes_Periodes", "Derniere_modification"), "permissionsText": "-R-U", "aclFormula": "", "rulePos": pos + 2.6, "memo": "Connexion requise (Derniere_modification)"},

        {"resource": r("Demandes_Periodes"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 3.0, "memo": "Encadrants pleins pouvoirs sur Demandes_Periodes"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "-C", "aclFormula": f"{EST_NON_GESTIONNAIRE} and (not user.Agent or (newRec.Courriel_agent != user.Email and newRec.Agent != user.Agent.Nom))", "rulePos": pos + 3.1, "memo": "Saisie uniquement en son propre nom"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "-C", "aclFormula": f'{EST_NON_GESTIONNAIRE} and user.Agent and newRec.Statut_Validation != "En attente" and (newRec.Type_Demande == "WE / Férié" or (user.Agent.Validation_Conges_Active and newRec.Type_Demande != "Activité"))', "rulePos": pos + 3.2, "memo": "Un agent ne peut pas valider son propre WE/férié travaillé (ST/DT/JFT, même en prévisionnel) ni son congé lorsque la validation est active"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "-C-U", "aclFormula": f"not newRec.Date_Debut or newRec.Date_Debut < {ts_deb} or newRec.Date_Debut >= {ts_fin} or (newRec.Date_Fin and (newRec.Date_Fin < {ts_deb} or newRec.Date_Fin >= {ts_fin}))", "rulePos": pos + 3.3, "memo": f"Saisie autorisée uniquement sur l'année {annee}"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "-U", "aclFormula": f"{EST_NON_GESTIONNAIRE} and (not user.Agent or (newRec.Courriel_agent != user.Email and newRec.Agent != user.Agent.Nom))", "rulePos": pos + 3.4, "memo": "Interdiction de réassigner une demande à un tiers"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "-U", "aclFormula": f'{EST_NON_GESTIONNAIRE} and user.Agent and newRec.Statut_Validation != "En attente" and (newRec.Type_Demande == "WE / Férié" or (user.Agent.Validation_Conges_Active and newRec.Type_Demande == "Congé"))', "rulePos": pos + 3.5, "memo": "Interdiction de valider un WE/férié travaillé (ST/DT/JFT, même en prévisionnel) ou un congé (lorsque la validation est active) par mise à jour directe"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "+R+U+D", "aclFormula": f'{PROPRE_DEMANDE} and (rec.Statut_Validation == "En attente" or rec.Type_Demande == "Activité" or (not user.Agent.Validation_Conges_Active and rec.Type_Demande != "WE / Férié" and rec.Statut_Validation == "Validée" and rec.Decide_par == "Saisie prévisionnelle"))', "rulePos": pos + 3.6, "memo": "Modification et suppression de ses propres demandes modifiables"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "+R-U-D", "aclFormula": PROPRE_DEMANDE, "rulePos": pos + 3.7, "memo": "Consultation individuelle stricte de ses propres demandes"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "+C-R-U-D", "aclFormula": EST_AGENT_ACTIF, "rulePos": pos + 3.8, "memo": "Création de nouvelles demandes pour les agents actifs"},
        {"resource": r("Demandes_Periodes"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 3.9, "memo": "Connexion requise sur Demandes_Periodes"},
    ])
    pos += 5.0

    # 5. Agents (rythmes, Est_Connecte et table)
    regles.extend([
        {"resource": r("Agents", "Est_Connecte"), "permissionsText": "+R", "aclFormula": "user.Agent and (user.Access == OWNER or user.Agent.Actif) and (rec.Email == user.Email or rec.Nom == user.Agent.Nom)", "rulePos": pos, "memo": "Identification de la session courante"},
        {"resource": r("Agents", "Est_Connecte"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 0.2, "memo": "Masquage de Est_Connecte pour les tiers"},

        {"resource": r("Agents", COLS_DEMANDE_RYTHME), "permissionsText": "+R+U", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 0.5, "memo": "Encadrants : contrôle complet sur les demandes de rythme"},
        {"resource": r("Agents", COLS_DEMANDE_RYTHME), "permissionsText": "+R+U", "aclFormula": PROPRE_AGENT, "rulePos": pos + 0.7, "memo": "Modification de ses propres souhaits de rythme"},

        {"resource": r("Agents", "Statut_Validation_Rythme"), "permissionsText": "+R+U", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 1.0, "memo": "Encadrants : contrôle complet sur Statut_Validation_Rythme"},
        {"resource": r("Agents", "Statut_Validation_Rythme"), "permissionsText": "+U", "aclFormula": f'{PROPRE_AGENT} and (newRec.Statut_Validation_Rythme == "En attente" or (not user.Agent.Validation_Conges_Active and newRec.Statut_Validation_Rythme == "Validé"))', "rulePos": pos + 1.2, "memo": "Soumission d'une demande de rythme ou application directe en mode libre"},

        {"resource": r("Agents", COLS_RYTHME_ACTIF), "permissionsText": "+R+U", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 1.5, "memo": "Encadrants : contrôle complet sur le rythme actif"},
        {"resource": r("Agents", COLS_RYTHME_ACTIF), "permissionsText": "+R+U", "aclFormula": f"{PROPRE_AGENT} and not user.Agent.Validation_Conges_Active", "rulePos": pos + 1.7, "memo": "Synchronisation du rythme actif par déclencheur en mode libre"},

        {"resource": r("Agents"), "permissionsText": "+R+U+C+D", "aclFormula": EST_GESTIONNAIRE, "rulePos": pos + 2.0, "memo": "Encadrants pleins pouvoirs sur Agents"},
        {"resource": r("Agents"), "permissionsText": "+R-U-C-D", "aclFormula": PROPRE_AGENT, "rulePos": pos + 2.3, "memo": "Lecture de sa propre fiche agent"},
        {"resource": r("Agents"), "permissionsText": "-R-U-C-D", "aclFormula": "", "rulePos": pos + 2.6, "memo": "Connexion requise sur Agents"},
    ])
    return regles


def construire_delta_acces_document(agents_records, owner_email="", lecteurs_externes_records=None):
    """Construit le delta /access : everyone révoqué, OWNER technique unique, agents en editors, lecteurs externes en viewers."""
    owner_norm = str(owner_email or "").strip().lower()
    emails = set()
    for rec in agents_records or []:
        fields = rec.get("fields", rec) if isinstance(rec, dict) else {}
        if fields.get("Actif") is False:
            continue
        em = str(fields.get("Email") or "").strip().lower()
        if em and "@" in em:
            emails.add(em)

    viewers = set()
    for rec in lecteurs_externes_records or []:
        fields = rec.get("fields", rec) if isinstance(rec, dict) else {}
        if fields.get("Actif") is False:
            continue
        em = str(fields.get("Email") or "").strip().lower()
        if em and "@" in em and em not in emails and em != owner_norm:
            viewers.add(em)

    users_delta = {"everyone@getgrist.com": None}
    for em in sorted(emails):
        if em != owner_norm:
            users_delta[em] = "editors"
    for em in sorted(viewers):
        users_delta[em] = "viewers"
    if owner_norm:
        users_delta[owner_norm] = "owners"
    return {"users": users_delta}


def configurer_acces_document(api_url, headers, doc_id=DOC_ID, owner_email=""):
    """Applique via REST les droits document : OWNER technique exclusif, agents actifs en editors et lecteurs externes en viewers."""
    agents_records = _lire_table(api_url, headers, doc_id, "Agents")
    try:
        lecteurs_records = _lire_table(api_url, headers, doc_id, "Lecteurs_Externes")
    except Exception:
        lecteurs_records = []
    delta = construire_delta_acces_document(
        agents_records,
        owner_email=owner_email,
        lecteurs_externes_records=lecteurs_records,
    )
    r = requests.patch(
        f"{api_url}/docs/{doc_id}/access",
        headers=headers,
        json={"delta": delta},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r, "configuration accès document")
    return delta


def _assurer_prerequis_lecture_externe(api_url, headers, doc_id):
    """Garantit la présence de Lecteurs_Externes, Vues_Agents_HTML et Planning_HTML.Html_Direction avant les ACL par colonne."""
    try:
        from configurer_vues_agents import assurer_tables_lecture_externe, maj_colonnes_formules_rest
        from widgets.formule_infobulles import FORMULE_PLANNING_DIRECTION
        assurer_tables_lecture_externe(api_url, headers, doc_id)
        maj_colonnes_formules_rest(
            api_url,
            headers,
            doc_id,
            "Planning_HTML",
            [("Html_Direction", FORMULE_PLANNING_DIRECTION, "Planning lecture seule (HTML)")],
        )
    except Exception:
        pass


def configurer_droits_planning(api_url=None, headers=None, doc_id=DOC_ID, annee=PLANNING_ANNEE, dossier_sauvegardes=DOSSIER_SAUVEGARDES):
    """Sauvegarde les règles existantes puis applique le modèle ACL dynamique complet."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    _assurer_prerequis_lecture_externe(api_url, headers, doc_id)
    chemin_sauvegarde = sauvegarder_regles(api_url, headers, doc_id=doc_id, dossier=dossier_sauvegardes)
    try:
        purger_anciennes_regles(api_url, headers, doc_id=doc_id)

        existantes = _lire_table(api_url, headers, doc_id, "_grist_ACLResources")
        res_map = {(rec["fields"].get("tableId", ""), rec["fields"].get("colIds", "")): rec["id"] for rec in existantes}
        a_creer = [r for r in RESSOURCES_ACL if (r["tableId"], r["colIds"]) not in res_map]
        if a_creer:
            r_res = requests.post(
                f"{api_url}/docs/{doc_id}/tables/_grist_ACLResources/records",
                headers=headers,
                json={"records": [{"fields": r} for r in a_creer]},
                timeout=REQUEST_TIMEOUT,
            )
            verifier_reponse_grist(r_res, "création _grist_ACLResources")
            existantes = _lire_table(api_url, headers, doc_id, "_grist_ACLResources")
            res_map = {(rec["fields"].get("tableId", ""), rec["fields"].get("colIds", "")): rec["id"] for rec in existantes}

        # Configuration de l'attribut utilisateur user.Agent sur la règle système id=1
        r_uattr = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLRules/records",
            headers=headers,
            json={"records": [{"id": 1, "fields": {"resource": res_map[("*", "*")], "rulePos": 0.1, "userAttributes": USER_ATTR_AGENT}}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_uattr, "maj userAttributes _grist_ACLRules")

        regles = construire_regles_acl(res_map, annee=annee)
        r_rules = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_ACLRules/records",
            headers=headers,
            json={"records": [{"fields": reg} for reg in regles]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_rules, "création _grist_ACLRules")
        print(f"Règles ACL appliquées avec succès ({len(regles)} règles, sauvegarde : {chemin_sauvegarde}).")
        return {"sauvegarde": chemin_sauvegarde, "nb_regles": len(regles)}
    except Exception:
        print("Échec lors de l'application des règles ACL : restauration automatique de la sauvegarde...")
        restaurer_regles(api_url, headers, chemin_sauvegarde, doc_id=doc_id)
        raise


if __name__ == "__main__":
    api_url, api_key = get_grist_credentials()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    if len(sys.argv) >= 3 and sys.argv[1] == "--restaurer":
        restaurer_regles(api_url, headers, sys.argv[2], doc_id=DOC_ID)
    else:
        configurer_droits_planning(api_url=api_url, headers=headers, doc_id=DOC_ID)
