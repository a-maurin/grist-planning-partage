# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Déploiement idempotent des 7 pages de l'espace agents dans Grist (zéro ID numérique en dur).

Toutes les tables, colonnes, vues, sections et entrées de menu sont résolues dynamiquement
par leur nom. Les modules de widgets complets (Lot 3) sont chargés automatiquement lorsqu'ils
sont présents, avec repli neutre minimal pour garantir le découplage et les tests hors ligne.
"""

import json
import requests

from config import (
    DOC_ID,
    PLANNING_ANNEE,
    SERVICE_NOM,
    TABLE_PLANNING,
    TABLE_SYNTHESE,
    get_grist_credentials,
    verifier_reponse_grist,
)

REQUEST_TIMEOUT = 20

RENDER_HTML_URL = "https://gristlabs.github.io/grist-widget/renderhtml/index.html?tags=script"
CUSTOM_WIDGET_BUILDER_URL = "https://gristlabs.github.io/grist-widget/custom-widget-builder/index.html"

VUE_SITUATION = "📍 Situation du jour"
VUE_PLANNING = "📅 Planning partagé"
VUE_MON_ESPACE = "👤 Mon espace"
VUE_DECLARER = "📝 Déclarer une activité ou un congé"
VUE_RYTHME = "⏱️ Mon rythme de travail"
VUE_MA_SYNTHESE = "📊 Ma synthèse"
VUE_AIDE = "❓ Aide et légende"

# Pages créées automatiquement par Grist à la création des tables brutes, à retirer du menu latéral
TABLES_BRUTES_A_MASQUER = frozenset({
    "Table1",
    "Acces_Gestionnaires",
    "Planning",
    "Synthese",
    "Agents",
    "Demandes_Periodes",
    "Referentiel_Codes",
    "Types_Evenements",
    "Evenements_Collectifs",
    "Parametres",
    "Parametres_Synthese",
    "Jours_Feries",
    "Vacances_Scolaires",
    "Planning_HTML",
    "Vues_Agents_HTML",
    "Lecteurs_Externes",
    "Permanences_PAP",
    "Ressources_Gestionnaires",
})


def construire_options_renderhtml(col_ref, access="read table"):
    """Construit le JSON d'options pour une section RenderHTML branchée sur une colonne formule."""
    return json.dumps({
        "customView": json.dumps({
            "mode": "url",
            "url": RENDER_HTML_URL,
            "access": access,
            "columnsMapping": {"Html": col_ref},
        })
    })


def construire_options_custom_builder(widget_spec, access="full"):
    """Construit le JSON d'options pour une section custom-widget-builder (dict _html/_js ou str)."""
    if isinstance(widget_spec, dict) and "_html" in widget_spec:
        widget_opts = {"_html": widget_spec["_html"], "_js": widget_spec.get("_js", "")}
    else:
        widget_opts = {"_html": str(widget_spec), "_js": ""}
    return json.dumps({
        "customView": json.dumps({
            "mode": "url",
            "url": CUSTOM_WIDGET_BUILDER_URL,
            "access": access,
            "widgetOptions": widget_opts,
        }, ensure_ascii=False)
    }, ensure_ascii=False)


def _resoudre_contenu_widget(module_path, attr_name, fallback_callable):
    """Charge un générateur ou une formule depuis widgets/ si disponible, sinon utilise le repli."""
    try:
        mod = __import__(module_path, fromlist=[attr_name])
        val = getattr(mod, attr_name)
        return val() if callable(val) else val
    except Exception:
        return fallback_callable()


def _lire_table(api_url, headers, doc_id, table_id):
    r = requests.get(f"{api_url}/docs/{doc_id}/tables/{table_id}/records", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r, f"lecture {table_id}")
    return r.json().get("records", [])


def assurer_tables_lecture_externe(api_url, headers, doc_id):
    """Crée de façon idempotente Lecteurs_Externes (vide par défaut) et Vues_Agents_HTML (1 ligne) via REST."""
    r_tbls = requests.get(f"{api_url}/docs/{doc_id}/tables", headers=headers, timeout=REQUEST_TIMEOUT)
    verifier_reponse_grist(r_tbls, "liste tables (lecture externe)")
    existantes = {t["id"] for t in r_tbls.json().get("tables", [])}

    tables_a_creer = []
    if "Lecteurs_Externes" not in existantes:
        tables_a_creer.append({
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
        })
    if "Vues_Agents_HTML" not in existantes:
        tables_a_creer.append({
            "id": "Vues_Agents_HTML",
            "columns": [
                {"id": "Cle", "fields": {"label": "Clé", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Situation_du_jour_HTML_unifie_", "fields": {"label": "Situation du jour (HTML)", "type": "Text", "untieColIdFromLabel": True}},
                {"id": "Aide_et_legende_HTML_", "fields": {"label": "Aide et légende (HTML)", "type": "Text", "untieColIdFromLabel": True}},
            ],
        })

    if tables_a_creer:
        r_create = requests.post(
            f"{api_url}/docs/{doc_id}/tables",
            headers=headers,
            json={"tables": tables_a_creer},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_create, "création tables techniques lecture externe")

    # Initialiser exactement 1 ligne témoin dans Vues_Agents_HTML (Lecteurs_Externes reste vide par défaut)
    recs_vues = _lire_table(api_url, headers, doc_id, "Vues_Agents_HTML")
    if not recs_vues:
        r_cols = requests.get(
            f"{api_url}/docs/{doc_id}/tables/Vues_Agents_HTML/columns",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_cols, "lecture colonnes Vues_Agents_HTML")
        formula_cols = {
            c["id"] for c in r_cols.json().get("columns", [])
            if c.get("fields", {}).get("isFormula") is True
        }
        fields_init = {k: v for k, v in {"Cle": "vues_agents"}.items() if k not in formula_cols}
        r_ins = requests.post(
            f"{api_url}/docs/{doc_id}/tables/Vues_Agents_HTML/records",
            headers=headers,
            json={"records": [{"fields": fields_init}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_ins, "initialisation ligne Vues_Agents_HTML")

    nettoyer_pages_tables_brutes(api_url, headers, doc_id)


def maj_colonnes_formules_rest(api_url, headers, doc_id, table_id, colonnes_formules):
    """Crée ou met à jour les colonnes formules d'une table via REST /columns uniquement si modifiées (sans /apply)."""
    r_cols = requests.get(
        f"{api_url}/docs/{doc_id}/tables/{table_id}/columns",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_cols, f"lecture colonnes {table_id}")
    existantes = {c["id"]: c.get("fields", {}) for c in r_cols.json().get("columns", [])}

    a_creer = []
    a_patcher = []
    for item in colonnes_formules:
        if len(item) == 3:
            col_id, formula, label = item
        else:
            col_id, formula = item
            label = None
        if col_id not in existantes:
            fields = {"type": "Text", "isFormula": True, "formula": formula}
            if label:
                fields["label"] = label
                fields["untieColIdFromLabel"] = True
            a_creer.append({"id": col_id, "fields": fields})
            continue
        cur = existantes[col_id]
        if cur.get("isFormula") is True and cur.get("formula") == formula:
            continue
        fields = {"isFormula": True, "formula": formula}
        if label:
            fields["label"] = label
            fields["untieColIdFromLabel"] = True
        a_patcher.append({"id": col_id, "fields": fields})

    if a_creer:
        r_post = requests.post(
            f"{api_url}/docs/{doc_id}/tables/{table_id}/columns",
            headers=headers,
            json={"columns": a_creer},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_post, f"POST colonnes {table_id}")

    if a_patcher:
        r_patch = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/{table_id}/columns",
            headers=headers,
            json={"columns": a_patcher},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_patch, f"PATCH colonnes {table_id}")
    return len(a_creer) + len(a_patcher)


def resoudre_tables_et_colonnes(api_url, headers, doc_id):
    """Retourne les dictionnaires table_id -> tableRef et (table_id, col_id) -> colRef."""
    tables_recs = _lire_table(api_url, headers, doc_id, "_grist_Tables")
    cols_recs = _lire_table(api_url, headers, doc_id, "_grist_Tables_column")

    tables_ref = {r["fields"].get("tableId"): r["id"] for r in tables_recs}
    id_to_table = {tid: tname for tname, tid in tables_ref.items()}
    cols_ref = {}
    for rec in cols_recs:
        tname = id_to_table.get(rec["fields"].get("parentId"))
        col_id = rec["fields"].get("colId")
        if tname and col_id:
            cols_ref[(tname, col_id)] = rec["id"]
    return tables_ref, cols_ref


def assurer_vue_et_page(api_url, headers, doc_id, nom_vue, page_pos, indentation=0, anciens_noms=None):
    """Retrouve, renomme (si un ancien nom existe) ou crée une vue et garantit son entrée de menu dans _grist_Pages."""
    views = _lire_table(api_url, headers, doc_id, "_grist_Views")
    view_rec = next((v for v in views if v["fields"].get("name") == nom_vue), None)
    if not view_rec and anciens_noms:
        view_rec = next((v for v in views if v["fields"].get("name") in anciens_noms), None)
        if view_rec:
            r_ren = requests.patch(
                f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
                headers=headers,
                json={"records": [{"id": view_rec["id"], "fields": {"name": nom_vue}}]},
                timeout=REQUEST_TIMEOUT,
            )
            verifier_reponse_grist(r_ren, f"renommage vue {nom_vue}")
    if view_rec:
        view_id = view_rec["id"]
    else:
        r_v = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
            headers=headers,
            json={"records": [{"fields": {"name": nom_vue, "type": "empty", "layoutSpec": ""}}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_v, f"création vue {nom_vue}")
        view_id = r_v.json()["records"][0]["id"]

    pages = _lire_table(api_url, headers, doc_id, "_grist_Pages")
    page_rec = next((p for p in pages if p["fields"].get("viewRef") == view_id), None)
    if page_rec:
        r_p = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
            headers=headers,
            json={"records": [{"id": page_rec["id"], "fields": {"pagePos": page_pos, "indentation": indentation}}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_p, f"maj page {nom_vue}")
    else:
        r_p = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
            headers=headers,
            json={"records": [{"fields": {"viewRef": view_id, "pagePos": page_pos, "indentation": indentation}}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_p, f"création page {nom_vue}")

    return view_id


def nettoyer_pages_tables_brutes(api_url, headers, doc_id):
    """Retire de _grist_Pages les pages par défaut des tables brutes sans supprimer les tables."""
    views = _lire_table(api_url, headers, doc_id, "_grist_Views")
    view_name_by_id = {v["id"]: v["fields"].get("name", "") for v in views}
    pages = _lire_table(api_url, headers, doc_id, "_grist_Pages")
    ids_a_supprimer = [
        p["id"] for p in pages
        if view_name_by_id.get(p["fields"].get("viewRef")) in TABLES_BRUTES_A_MASQUER
    ]
    if not ids_a_supprimer:
        return []
    # Grist interdit de vider entièrement _grist_Pages : conserver au moins une page
    if len(ids_a_supprimer) >= len(pages):
        return []
    r_del = requests.post(
        f"{api_url}/docs/{doc_id}/tables/_grist_Pages/data/delete",
        headers=headers,
        json=ids_a_supprimer,
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_del, "suppression pages tables brutes _grist_Pages")
    return ids_a_supprimer


def realigner_pages(api_url, headers, doc_id, ordre_pages):
    """Réapplique proprement pagePos et indentation pour une liste de (view_id, page_pos, indentation)."""
    pages = _lire_table(api_url, headers, doc_id, "_grist_Pages")
    page_id_by_view = {p["fields"].get("viewRef"): p["id"] for p in pages}
    updates = []
    for view_id, page_pos, indentation in ordre_pages:
        pid = page_id_by_view.get(view_id)
        if pid is not None:
            updates.append({"id": pid, "fields": {"pagePos": page_pos, "indentation": indentation}})
    if updates:
        r_upd = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
            headers=headers,
            json={"records": updates},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_upd, "réalignement _grist_Pages")


def assurer_section(api_url, headers, doc_id, view_id, table_ref, parent_key, titre, options="", description="", sort_col_refs=None):
    """Retrouve ou crée une section sur une vue par (view_id, parentKey, title/tableRef)."""
    sections = _lire_table(api_url, headers, doc_id, "_grist_Views_section")
    sec = next(
        (
            s for s in sections
            if s["fields"].get("parentId") == view_id
            and s["fields"].get("parentKey") == parent_key
            and (s["fields"].get("title") == titre or s["fields"].get("tableRef") == table_ref)
        ),
        None,
    )
    fields = {
        "parentId": view_id,
        "tableRef": table_ref,
        "parentKey": parent_key,
        "title": titre,
        "options": options,
    }
    if description:
        fields["description"] = description
    if sort_col_refs is not None:
        fields["sortColRefs"] = sort_col_refs

    if sec:
        sec_id = sec["id"]
        ancien_table_ref = sec["fields"].get("tableRef")
        r_u = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
            headers=headers,
            json={"records": [{"id": sec_id, "fields": fields}]},
            timeout=REQUEST_TIMEOUT,
        )
        verifier_reponse_grist(r_u, f"maj section {titre}")
        if ancien_table_ref and ancien_table_ref != table_ref:
            # Nettoyage des champs orphelins rattachés à l'ancienne table (ex. Planning_HTML -> Vues_Agents_HTML)
            all_fields = _lire_table(api_url, headers, doc_id, "_grist_Views_section_field")
            cols_table = {
                c["id"] for c in _lire_table(api_url, headers, doc_id, "_grist_Tables_column")
                if c["fields"].get("parentId") == table_ref
            }
            orphelins = [
                f["id"] for f in all_fields
                if f["fields"].get("parentId") == sec_id and f["fields"].get("colRef") not in cols_table
            ]
            if orphelins:
                r_del_f = requests.post(
                    f"{api_url}/docs/{doc_id}/tables/_grist_Views_section_field/data/delete",
                    headers=headers,
                    json=orphelins,
                    timeout=REQUEST_TIMEOUT,
                )
                verifier_reponse_grist(r_del_f, f"nettoyage champs orphelins section {titre}")
        return sec_id

    r_s = requests.post(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
        headers=headers,
        json={"records": [{"fields": {
            **fields,
            "defaultWidth": 100,
            "borderWidth": 1,
            "theme": "",
            "chartType": "",
            "layoutSpec": "",
            "filterSpec": "",
            "sortColRefs": sort_col_refs if sort_col_refs is not None else "[]",
            "linkSrcSectionRef": 0,
            "linkSrcColRef": 0,
            "linkTargetColRef": 0,
            "embedId": "",
            "shareOptions": "",
        }}]},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_s, f"création section {titre}")
    return r_s.json()["records"][0]["id"]


def appliquer_layout_vue(api_url, headers, doc_id, view_id, layout_dict):
    """Met à jour la disposition (layoutSpec) d'une vue Grist."""
    r_l = requests.patch(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
        headers=headers,
        json={"records": [{"id": view_id, "fields": {"layoutSpec": json.dumps(layout_dict)}}]},
        timeout=REQUEST_TIMEOUT,
    )
    verifier_reponse_grist(r_l, f"layout vue {view_id}")


def configurer_vues_agents(api_url=None, headers=None, doc_id=DOC_ID, annee=PLANNING_ANNEE):
    """Déploie de manière idempotente les 7 pages de l'espace agents."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    # 0. Garantir la présence des tables techniques Lecteurs_Externes (vide) et Vues_Agents_HTML (1 ligne)
    assurer_tables_lecture_externe(api_url, headers, doc_id)

    # 1. Mise à jour des colonnes HTML de Planning_HTML, Vues_Agents_HTML et Agents via REST /columns (sans /apply)
    formule_planning = _resoudre_contenu_widget(
        "widgets.formule_infobulles", "FORMULE_PLANNING_COLLECTIF",
        lambda: f'return "<div>Planning partagé {SERVICE_NOM} {annee}</div>"',
    )
    formule_planning_direction = _resoudre_contenu_widget(
        "widgets.formule_infobulles", "FORMULE_PLANNING_DIRECTION",
        lambda: f'return "<div>Planning partagé {SERVICE_NOM} {annee}</div>"',
    )
    formule_situation = _resoudre_contenu_widget(
        "widgets.formule_infobulles", "FORMULE_SITUATION_JOUR_HTML",
        lambda: f'return "<div>Situation du jour — {SERVICE_NOM}</div>"',
    )
    formule_aide = _resoudre_contenu_widget(
        "widgets.formule_aide_legende", "FORMULE_AIDE_LEGENDE_HTML",
        lambda: 'return "<div>Aide et légende</div>"',
    )
    formule_semainier = _resoudre_contenu_widget(
        "widgets.formule_semainier", "FORMULE_SEMAINIER_HTML",
        lambda: 'return "<div>Semainier individuel</div>"',
    )

    maj_colonnes_formules_rest(
        api_url,
        headers,
        doc_id,
        "Planning_HTML",
        [
            ("Html", formule_planning, "Planning (HTML)"),
            ("Html_Direction", formule_planning_direction, "Planning lecture seule (HTML)"),
        ],
    )
    maj_colonnes_formules_rest(
        api_url,
        headers,
        doc_id,
        "Vues_Agents_HTML",
        [
            ("Situation_du_jour_HTML_unifie_", formule_situation, "Situation du jour (HTML)"),
            ("Aide_et_legende_HTML_", formule_aide, "Aide et légende (HTML)"),
        ],
    )
    maj_colonnes_formules_rest(
        api_url,
        headers,
        doc_id,
        "Agents",
        [("Semainier_HTML", formule_semainier)],
    )

    tables_ref, cols_ref = resoudre_tables_et_colonnes(api_url, headers, doc_id)
    t_plan_html = tables_ref["Planning_HTML"]
    t_vues_agents = tables_ref["Vues_Agents_HTML"]
    t_agents = tables_ref["Agents"]
    t_demandes = tables_ref["Demandes_Periodes"]
    t_synthese = tables_ref[TABLE_SYNTHESE]

    # 2. Génération des widgets interactifs (ou replis minimaux avant Lot 3)
    html_planning_interactif = _resoudre_contenu_widget(
        "widgets.planning_interactif_html", "generer_widget_planning_interactif",
        lambda: f"<!doctype html><html><body><h1>Planning partagé {annee}</h1></body></html>",
    )
    html_mes_saisies = _resoudre_contenu_widget(
        "widgets.mes_saisies_html", "generer_widget_mes_saisies",
        lambda: f"<!doctype html><html><body><h1>Mes saisies {annee}</h1></body></html>",
    )
    html_formulaire = _resoudre_contenu_widget(
        "widgets.formulaire_html", "generer_widget_formulaire_demande",
        lambda: "<!doctype html><html><body><h1>Déclarer une activité ou un congé</h1></body></html>",
    )
    html_rythme = _resoudre_contenu_widget(
        "widgets.rythme_html", "generer_widget_rythme",
        lambda: "<!doctype html><html><body><h1>Mon rythme de travail</h1></body></html>",
    )
    try:
        from widgets.ma_synthese_html import generer_widget_ma_synthese
        html_ma_synthese = generer_widget_ma_synthese(
            planning_table=TABLE_PLANNING,
            synthese_table=TABLE_SYNTHESE,
        )
    except Exception:
        html_ma_synthese = "<!doctype html><html><body><h1>Ma synthèse</h1></body></html>"

    resultats = {}

    # Page 1 : Situation du jour (adossée à Vues_Agents_HTML pour isoler Planning_HTML)
    v_sit = assurer_vue_et_page(api_url, headers, doc_id, VUE_SITUATION, page_pos=1.0, indentation=0)
    s_sit = assurer_section(
        api_url, headers, doc_id, v_sit, t_vues_agents, "custom", VUE_SITUATION,
        options=construire_options_renderhtml(cols_ref[("Vues_Agents_HTML", "Situation_du_jour_HTML_unifie_")]),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_sit, {"children": [{"size": 100, "leaf": s_sit}], "collapsed": []})
    resultats[VUE_SITUATION] = {"view_id": v_sit, "section_ids": [s_sit]}

    # Page 2 : Planning partagé (widget interactif pleine page)
    v_plan = assurer_vue_et_page(api_url, headers, doc_id, VUE_PLANNING, page_pos=2.0, indentation=0)
    s_plan = assurer_section(
        api_url, headers, doc_id, v_plan, t_plan_html, "custom", VUE_PLANNING,
        options=construire_options_custom_builder(html_planning_interactif, access="full"),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_plan, {"children": [{"size": 100, "leaf": s_plan}], "collapsed": []})
    resultats[VUE_PLANNING] = {"view_id": v_plan, "section_ids": [s_plan]}

    # Page 3 : Mon espace (semainier à gauche + Mes saisies à droite)
    v_esp = assurer_vue_et_page(api_url, headers, doc_id, VUE_MON_ESPACE, page_pos=3.0, indentation=0)
    s_sem = assurer_section(
        api_url, headers, doc_id, v_esp, t_agents, "custom", "📅 Mon semainier interactif",
        options=construire_options_renderhtml(cols_ref[("Agents", "Semainier_HTML")]),
    )
    s_saisies = assurer_section(
        api_url, headers, doc_id, v_esp, t_demandes, "custom", f"📋 Mes saisies {annee}",
        options=construire_options_custom_builder(html_mes_saisies, access="full"),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_esp, {
        "children": [{"type": "hsplit", "children": [{"size": 52, "leaf": s_sem}, {"size": 48, "leaf": s_saisies}]}],
        "collapsed": [],
    })
    resultats[VUE_MON_ESPACE] = {"view_id": v_esp, "section_ids": [s_sem, s_saisies]}

    # Page 4 : Déclarer une activité ou un congé (sous Mon espace)
    v_decl = assurer_vue_et_page(api_url, headers, doc_id, VUE_DECLARER, page_pos=3.1, indentation=1)
    s_decl = assurer_section(
        api_url, headers, doc_id, v_decl, t_demandes, "custom", "Déclarer une absence ou une mission",
        options=construire_options_custom_builder(html_formulaire, access="full"),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_decl, {"children": [{"size": 100, "leaf": s_decl}], "collapsed": []})
    resultats[VUE_DECLARER] = {"view_id": v_decl, "section_ids": [s_decl]}

    # Page 5 : Mon rythme de travail (sous Mon espace)
    v_ryth = assurer_vue_et_page(api_url, headers, doc_id, VUE_RYTHME, page_pos=3.2, indentation=1)
    s_ryth = assurer_section(
        api_url, headers, doc_id, v_ryth, t_agents, "custom", VUE_RYTHME,
        options=construire_options_custom_builder(html_rythme, access="full"),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_ryth, {"children": [{"size": 100, "leaf": s_ryth}], "collapsed": []})
    resultats[VUE_RYTHME] = {"view_id": v_ryth, "section_ids": [s_ryth]}

    # Page 6 : Ma synthèse (sous Mon espace)
    v_masyn = assurer_vue_et_page(api_url, headers, doc_id, VUE_MA_SYNTHESE, page_pos=3.3, indentation=1)
    s_masyn = assurer_section(
        api_url, headers, doc_id, v_masyn, t_synthese, "custom", VUE_MA_SYNTHESE,
        options=construire_options_custom_builder(html_ma_synthese, access="full"),
        description="Synthèse individuelle des compteurs, du rythme actif et de la répartition mensuelle.",
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_masyn, {"children": [{"size": 100, "leaf": s_masyn}], "collapsed": []})
    resultats[VUE_MA_SYNTHESE] = {"view_id": v_masyn, "section_ids": [s_masyn]}

    # Page 7 : Aide et légende (adossée à Vues_Agents_HTML pour isoler Planning_HTML)
    v_aide = assurer_vue_et_page(api_url, headers, doc_id, VUE_AIDE, page_pos=4.0, indentation=0)
    s_aide = assurer_section(
        api_url, headers, doc_id, v_aide, t_vues_agents, "custom", VUE_AIDE,
        options=construire_options_renderhtml(cols_ref[("Vues_Agents_HTML", "Aide_et_legende_HTML_")]),
    )
    appliquer_layout_vue(api_url, headers, doc_id, v_aide, {"children": [{"size": 100, "leaf": s_aide}], "collapsed": []})
    resultats[VUE_AIDE] = {"view_id": v_aide, "section_ids": [s_aide]}

    # Retirer les pages par défaut des tables brutes et réaligner l'ordre/indentation des 7 pages agents
    nettoyer_pages_tables_brutes(api_url, headers, doc_id)
    realigner_pages(api_url, headers, doc_id, [
        (v_sit, 1.0, 0),
        (v_plan, 2.0, 0),
        (v_esp, 3.0, 0),
        (v_decl, 3.1, 1),
        (v_ryth, 3.2, 1),
        (v_masyn, 3.3, 1),
        (v_aide, 4.0, 0),
    ])

    print(f"Vues agents déployées avec succès ({len(resultats)} pages).")
    return resultats


if __name__ == "__main__":
    configurer_vues_agents()
