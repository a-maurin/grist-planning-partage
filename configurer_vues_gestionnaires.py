# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Déploiement idempotent des 11 pages de l'Espace Encadrants dans Grist (zéro ID numérique en dur).

Toutes les tables, colonnes, vues et sections sont résolues dynamiquement par leur nom.
Les widgets encadrants (Lot 3) se branchent automatiquement sans modification de ce script.
"""

import json
import requests

from config import DOC_ID, PLANNING_ANNEE, SERVICE_NOM, get_grist_credentials, verifier_reponse_grist
from configurer_vues_agents import (
    REQUEST_TIMEOUT,
    _lire_table,
    _resoudre_contenu_widget,
    appliquer_layout_vue,
    assurer_section,
    assurer_vue_et_page,
    construire_options_custom_builder,
    construire_options_renderhtml,
    maj_colonnes_formules_rest,
    nettoyer_pages_tables_brutes,
    realigner_pages,
    resoudre_tables_et_colonnes,
)

VUE_ESPACE_ENCADRANTS = "🛡️ Espace Encadrants"
VUE_ESPACE_GESTIONNAIRES = VUE_ESPACE_ENCADRANTS
ANCIENS_NOMS_ESPACE_ENCADRANTS = (
    "🛡️ Espace Gestionnaires",
    "🛡 Espace Gestionnaires",
    "🛡️ Espace gestionnaires",
)
VUE_ARBITRAGE = "\u2696\ufe0f Arbitrages"
ANCIENS_NOMS_ARBITRAGE = ("\u2696\ufe0f Arbitrage des congés", "⚖ Arbitrage des congés")
VUE_HISTORIQUE = "🗂️ Historique des saisies"
VUE_SAISIE_TIERS = "🛠️ Saisie pour un tiers"
VUE_EVENEMENTS = "📌 Événements et opérations"
VUE_GESTION_AGENTS = "👥 Gestion des agents"
VUE_SYNTHESE = "📈 Synthèse annuelle"
VUE_PARAMETRES = "⚙️ Paramètres"
VUE_LEGENDE_CODES = "🏷️ Légende des codes de service"
VUE_JOURS_FERIES = "🎉 Jours fériés"
VUE_VACANCES = "🎒 Vacances scolaires"

DESC_SECTION_TYPES_EVENEMENTS = (
    "Types d'activités et d'événements collectifs. Cocher « Compte absent » retranche l'agent "
    "des effectifs présents (journée ou demi-journée) tout en conservant une déclaration directe "
    "sans validation hiérarchique."
)
DESC_SECTION_PARAMETRES_SYNTHESE = (
    "Cochez les types de jours autorisés dans Ma synthèse et Synthèse annuelle. "
    "Les codes décochés sont masqués immédiatement."
)


def _synchroniser_champs_parametres_synthese(api_url, headers, doc_id, sec_id, cols_ref):
    """Expose Code, Libelle, Famille, Afficher_Synthese et masque la colonne technique Ordre."""
    visible_col_order = [
        cols_ref[("Parametres_Synthese", cid)]
        for cid in ("Code", "Libelle", "Famille", "Afficher_Synthese")
        if ("Parametres_Synthese", cid) in cols_ref
    ]
    ordre_col_ref = cols_ref.get(("Parametres_Synthese", "Ordre"))

    all_fields = _lire_table(api_url, headers, doc_id, "_grist_Views_section_field")
    sec_fields = [f for f in all_fields if f["fields"].get("parentId") == sec_id]
    existing_by_colref = {f["fields"].get("colRef"): f["id"] for f in sec_fields}

    to_create = [
        {"fields": {"parentId": sec_id, "colRef": cref, "parentPos": float(pos)}}
        for pos, cref in enumerate(visible_col_order, start=1)
        if cref not in existing_by_colref
    ]
    if to_create:
        r_add = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section_field/records",
            headers=headers,
            json={"records": to_create},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_add, "création champs Parametres_Synthese")

    if ordre_col_ref and ordre_col_ref in existing_by_colref:
        r_del = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section_field/data/delete",
            headers=headers,
            json=[existing_by_colref[ordre_col_ref]],
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_del, "masquage colonne Ordre Parametres_Synthese")


def configurer_vues_gestionnaires(api_url=None, headers=None, doc_id=DOC_ID, annee=PLANNING_ANNEE):
    """Déploie de manière idempotente les 11 pages de l'Espace Encadrants."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    # 1. Formules HTML hébergées par Acces_Gestionnaires (REST /columns, sans /apply)
    formule_synthese = _resoudre_contenu_widget(
        "widgets.formule_synthese_html", "FORMULE_SYNTHESE_HTML",
        lambda: f'return "<div>Synthèse annuelle {SERVICE_NOM} {annee}</div>"',
    )
    formule_accueil_ges = _resoudre_contenu_widget(
        "widgets.formule_synthese_html", "FORMULE_ACCUEIL_GESTIONNAIRES_HTML",
        lambda: f'return "<div>Tableau de bord encadrants — {SERVICE_NOM}</div>"',
    )

    maj_colonnes_formules_rest(
        api_url,
        headers,
        doc_id,
        "Acces_Gestionnaires",
        [
            ("Synthese_Html", formule_synthese),
            ("Accueil_Gestionnaires_HTML", formule_accueil_ges),
        ],
    )

    tables_ref, cols_ref = resoudre_tables_et_colonnes(api_url, headers, doc_id)
    t_ges = tables_ref["Acces_Gestionnaires"]
    t_ev = tables_ref["Evenements_Collectifs"]
    t_params = tables_ref["Parametres"]
    t_params_syn = tables_ref.get("Parametres_Synthese")
    t_types = tables_ref["Types_Evenements"]
    t_codes = tables_ref["Referentiel_Codes"]
    t_feries = tables_ref["Jours_Feries"]
    t_vacances = tables_ref["Vacances_Scolaires"]

    # 2. Widgets interactifs gestionnaires (avec repli propre avant Lot 3)
    html_arbitrage = _resoudre_contenu_widget(
        "widgets.arbitrage_conges_html", "generer_widget_arbitrage_conges",
        lambda: "<!doctype html><html><body><h1>Arbitrages</h1></body></html>",
    )
    html_historique = _resoudre_contenu_widget(
        "widgets.historique_gestionnaires_html", "generer_widget_historique_gestionnaires",
        lambda: "<!doctype html><html><body><h1>Historique des saisies</h1></body></html>",
    )
    html_tiers = _resoudre_contenu_widget(
        "widgets.formulaire_html", "generer_widget_formulaire_tiers",
        lambda: "<!doctype html><html><body><h1>Saisie pour un tiers</h1></body></html>",
    )
    html_evenement = _resoudre_contenu_widget(
        "widgets.formulaire_html", "generer_widget_formulaire_evenement",
        lambda: "<!doctype html><html><body><h1>Enregistrer un événement collectif</h1></body></html>",
    )
    html_gestion_agents = _resoudre_contenu_widget(
        "widgets.gestion_agents_html", "generer_widget_gestion_agents",
        lambda: "<!doctype html><html><body><h1>Gestion des agents</h1></body></html>",
    )

    resultats = {}

    # Page 7 : Espace Encadrants (parent)
    v_acc = assurer_vue_et_page(
        api_url, headers, doc_id, VUE_ESPACE_ENCADRANTS, page_pos=5.0, indentation=0,
        anciens_noms=ANCIENS_NOMS_ESPACE_ENCADRANTS,
    )
    s_acc = assurer_section(
        api_url, headers, doc_id, v_acc, t_ges, "custom", "🛡️ Tableau de bord encadrants",
        options=construire_options_renderhtml(cols_ref[("Acces_Gestionnaires", "Accueil_Gestionnaires_HTML")]),
    )
    sec_ids_acc = [s_acc]
    layout_acc = {"children": [{"size": 100, "leaf": s_acc}], "collapsed": []}
    t_res_ges = tables_ref.get("Ressources_Gestionnaires")
    if t_res_ges:
        secs_v_acc = _lire_table(api_url, headers, doc_id, "_grist_Views_section")
        sec_fiche_res = next(
            (
                s for s in secs_v_acc
                if s["fields"].get("parentId") == v_acc
                and s["fields"].get("tableRef") == t_res_ges
                and s["fields"].get("parentKey") == "single"
            ),
            None,
        )
        if sec_fiche_res is not None and sec_fiche_res["id"] != s_acc:
            s_res_id = sec_fiche_res["id"]
            layout_acc = {
                "children": [
                    {"size": 72, "leaf": s_acc},
                    {"size": 28, "leaf": s_res_id},
                ],
                "collapsed": [],
            }
            sec_ids_acc.append(s_res_id)
    appliquer_layout_vue(api_url, headers, doc_id, v_acc, layout_acc)
    resultats[VUE_ESPACE_ENCADRANTS] = {"view_id": v_acc, "section_ids": sec_ids_acc}

    # Pages 8 à 10 et 12 : Widgets pleine page adossés à Acces_Gestionnaires
    for nom_vue, pos, titre_sec, html_code, anciens in (
        (VUE_ARBITRAGE, 5.1, VUE_ARBITRAGE, html_arbitrage, ANCIENS_NOMS_ARBITRAGE),
        (VUE_HISTORIQUE, 5.2, VUE_HISTORIQUE, html_historique, None),
        (VUE_SAISIE_TIERS, 5.3, "Formulaire de saisie pour un tiers", html_tiers, None),
        (VUE_GESTION_AGENTS, 5.5, VUE_GESTION_AGENTS, html_gestion_agents, None),
    ):
        vid = assurer_vue_et_page(
            api_url, headers, doc_id, nom_vue, page_pos=pos, indentation=1, anciens_noms=anciens,
        )
        sid = assurer_section(
            api_url, headers, doc_id, vid, t_ges, "custom", titre_sec,
            options=construire_options_custom_builder(html_code, access="full"),
        )
        appliquer_layout_vue(api_url, headers, doc_id, vid, {"children": [{"size": 100, "leaf": sid}], "collapsed": []})
        resultats[nom_vue] = {"view_id": vid, "section_ids": [sid]}

    # Page 11 : Événements et opérations (grille + formulaire)
    v_ev = assurer_vue_et_page(api_url, headers, doc_id, VUE_EVENEMENTS, page_pos=5.4, indentation=1)
    s_ev_tbl = assurer_section(
        api_url, headers, doc_id, v_ev, t_ev, "record", "📋 Récapitulatif annuel des événements et opérations",
    )
    s_ev_form = assurer_section(
        api_url, headers, doc_id, v_ev, t_ev, "custom", "Enregistrer un événement ou une opération",
        options=construire_options_custom_builder(html_evenement, access="full"),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_ev, {
        "children": [{"type": "hsplit", "children": [{"size": 60, "leaf": s_ev_tbl}, {"size": 40, "leaf": s_ev_form}]}],
        "collapsed": [],
    })
    resultats[VUE_EVENEMENTS] = {"view_id": v_ev, "section_ids": [s_ev_tbl, s_ev_form]}

    # Page 13 : Synthèse annuelle (RenderHTML)
    v_syn = assurer_vue_et_page(api_url, headers, doc_id, VUE_SYNTHESE, page_pos=5.6, indentation=1)
    s_syn = assurer_section(
        api_url, headers, doc_id, v_syn, t_ges, "custom", VUE_SYNTHESE,
        options=construire_options_renderhtml(cols_ref[("Acces_Gestionnaires", "Synthese_Html")]),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_syn, {"children": [{"size": 100, "leaf": s_syn}], "collapsed": []})
    resultats[VUE_SYNTHESE] = {"view_id": v_syn, "section_ids": [s_syn]}

    # Page 14 : Paramètres (Seuils d'effectifs + Types d'événements + Compteurs affichés dans la synthèse)
    v_par = assurer_vue_et_page(api_url, headers, doc_id, VUE_PARAMETRES, page_pos=5.7, indentation=1)
    s_par = assurer_section(api_url, headers, doc_id, v_par, t_params, "record", "Seuils d'effectifs de sécurité")
    s_types = assurer_section(
        api_url, headers, doc_id, v_par, t_types, "record", "Types d'événements et opérations",
        description=DESC_SECTION_TYPES_EVENEMENTS,
    )
    if t_params_syn:
        ordre_col_ref = cols_ref.get(("Parametres_Synthese", "Ordre"))
        sort_spec = json.dumps([ordre_col_ref]) if ordre_col_ref else "[]"
        s_ps = assurer_section(
            api_url, headers, doc_id, v_par, t_params_syn, "record",
            "📊 Compteurs affichés dans la synthèse",
            description=DESC_SECTION_PARAMETRES_SYNTHESE,
            sort_col_refs=sort_spec,
        )
        _synchroniser_champs_parametres_synthese(api_url, headers, doc_id, s_ps, cols_ref)
        appliquer_layout_vue(api_url, headers, doc_id, v_par, {
            "children": [{
                "type": "vsplit",
                "children": [
                    {"size": 30, "leaf": s_par},
                    {"size": 35, "leaf": s_types},
                    {"size": 35, "leaf": s_ps},
                ],
            }],
            "collapsed": [],
        })
        resultats[VUE_PARAMETRES] = {"view_id": v_par, "section_ids": [s_par, s_types, s_ps]}
    else:
        appliquer_layout_vue(api_url, headers, doc_id, v_par, {
            "children": [{"type": "vsplit", "children": [{"size": 45, "leaf": s_par}, {"size": 55, "leaf": s_types}]}],
            "collapsed": [],
        })
        resultats[VUE_PARAMETRES] = {"view_id": v_par, "section_ids": [s_par, s_types]}

    # Pages 15 à 17 : Référentiels natifs (Légende des codes, Jours fériés, Vacances scolaires)
    for nom_vue, pos, table_ref in (
        (VUE_LEGENDE_CODES, 5.8, t_codes),
        (VUE_JOURS_FERIES, 5.9, t_feries),
        (VUE_VACANCES, 6.0, t_vacances),
    ):
        vid = assurer_vue_et_page(api_url, headers, doc_id, nom_vue, page_pos=pos, indentation=1)
        sid = assurer_section(api_url, headers, doc_id, vid, table_ref, "record", nom_vue)
        appliquer_layout_vue(api_url, headers, doc_id, vid, {"children": [{"size": 100, "leaf": sid}], "collapsed": []})
        resultats[nom_vue] = {"view_id": vid, "section_ids": [sid]}

    # Retirer les éventuelles pages de tables brutes et réaligner l'ordre/indentation des 11 pages encadrants
    nettoyer_pages_tables_brutes(api_url, headers, doc_id)
    realigner_pages(api_url, headers, doc_id, [
        (resultats[VUE_ESPACE_ENCADRANTS]["view_id"], 5.0, 0),
        (resultats[VUE_ARBITRAGE]["view_id"], 5.1, 1),
        (resultats[VUE_HISTORIQUE]["view_id"], 5.2, 1),
        (resultats[VUE_SAISIE_TIERS]["view_id"], 5.3, 1),
        (resultats[VUE_EVENEMENTS]["view_id"], 5.4, 1),
        (resultats[VUE_GESTION_AGENTS]["view_id"], 5.5, 1),
        (resultats[VUE_SYNTHESE]["view_id"], 5.6, 1),
        (resultats[VUE_PARAMETRES]["view_id"], 5.7, 1),
        (resultats[VUE_LEGENDE_CODES]["view_id"], 5.8, 1),
        (resultats[VUE_JOURS_FERIES]["view_id"], 5.9, 1),
        (resultats[VUE_VACANCES]["view_id"], 6.0, 1),
    ])

    print(f"Vues Espace Encadrants déployées avec succès ({len(resultats)} pages).")
    return resultats


if __name__ == "__main__":
    configurer_vues_gestionnaires()
