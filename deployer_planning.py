# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Orchestrateur clé en main pour déployer ou mettre à jour le planning partagé Grist.

Enchaîne de manière idempotente :
1. Création / initialisation du document, des 13 tables et des référentiels (creer_planning_partage) ;
2. Configuration des colonnes calculées, formules multi-sites et triggers (configurer_colonnes) ;
3. Déploiement des 7 pages de l'espace agents (configurer_vues_agents) ;
4. Déploiement des 11 pages de l'espace gestionnaires (configurer_vues_gestionnaires) ;
5. Sauvegarde et application des règles ACL dynamiques (configurer_droits_planning).
"""

import argparse

from config import DOC_ID, PLANNING_ANNEE, get_grist_credentials
from configurer_colonnes import configurer_colonnes
from configurer_droits_planning import configurer_droits_planning
from configurer_ressources_gestionnaires import configurer_ressources_gestionnaires
from configurer_vues_agents import configurer_vues_agents
from configurer_vues_gestionnaires import configurer_vues_gestionnaires
from creer_planning_partage import initialiser_classeur


def deployer_planning(doc_id=DOC_ID, annee=PLANNING_ANNEE, skip_acl=False):
    """Déploie intégralement le classeur Grist depuis zéro ou le met à jour sur place."""
    api_url, api_key = get_grist_credentials()
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    print(f"=== [1/5] Initialisation du classeur et des référentiels ({annee}) ===")
    doc_cible = initialiser_classeur(api_url=api_url, headers=headers, doc_id=doc_id, annee=annee)

    print("=== [2/5] Configuration des colonnes, formules et triggers ===")
    nb_ops = configurer_colonnes(api_url=api_url, headers=headers, doc_id=doc_cible)

    print("=== [3/5] Déploiement des vues agents ===")
    vues_agents = configurer_vues_agents(api_url=api_url, headers=headers, doc_id=doc_cible, annee=annee)

    print("=== [4/6] Déploiement des vues gestionnaires ===")
    vues_ges = configurer_vues_gestionnaires(api_url=api_url, headers=headers, doc_id=doc_cible, annee=annee)

    print("=== [5/6] Déploiement de la table et Fiche Ressources_Gestionnaires ===")
    ressources_ges = configurer_ressources_gestionnaires(api_url=api_url, headers=headers, doc_id=doc_cible)

    acl_info = None
    if skip_acl:
        print("=== [6/6] Règles ACL ignorées (--skip-acl) ===")
    else:
        print("=== [6/6] Sauvegarde et application des règles ACL ===")
        acl_info = configurer_droits_planning(api_url=api_url, headers=headers, doc_id=doc_cible, annee=annee)

    print(f"\nDéploiement terminé avec succès sur le document {doc_cible}.")
    return {
        "doc_id": doc_cible,
        "nb_ops_colonnes": nb_ops,
        "vues_agents": vues_agents,
        "vues_gestionnaires": vues_ges,
        "ressources_gestionnaires": ressources_ges,
        "acl": acl_info,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(description="Déploie ou met à jour le planning partagé Grist.")
    parser.add_argument("--doc-id", default=DOC_ID, help="Identifiant du document Grist cible (optionnel).")
    parser.add_argument("--annee", type=int, default=PLANNING_ANNEE, help="Année cible du planning.")
    parser.add_argument("--skip-acl", action="store_true", help="Ne pas appliquer les règles ACL.")
    args = parser.parse_args(argv)
    return deployer_planning(doc_id=args.doc_id, annee=args.annee, skip_acl=args.skip_acl)


if __name__ == "__main__":
    main()
