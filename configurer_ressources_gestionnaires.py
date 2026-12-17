# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Configuration idempotente de la table dédiée 'Ressources_Gestionnaires' et de son bloc
Fiche natif dans '🛡️ Espace Encadrants' pour la diffusion interne de
Export_Planning_partage_portable.zip aux encadrants.
"""

import argparse
import datetime
import json
from pathlib import Path
import requests

from config import DOC_ID, get_grist_credentials


REQUEST_TIMEOUT = 20
UPLOAD_TIMEOUT = 120
TABLE_RESSOURCES_GESTIONNAIRES = "Ressources_Gestionnaires"
TITRE_EXPORT_PORTABLE = "Outil d'export Excel portable (Windows)"
CONSIGNES_EXPORT_PORTABLE = (
    "1. Téléchargez Export_Planning_partage_portable.zip directement depuis le champ « Archive portable (.zip) » ci-dessous.\n"
    "2. Décompressez l'archive dans un dossier local de votre poste Windows.\n"
    "3. Lancez Export_Planning_partage.exe depuis le dossier extrait (fenêtre console guidée).\n"
    "4. Archive réservée à l'encadrement : ne pas diffuser hors encadrants."
)

NOMS_ESPACE_ENCADRANTS = (
    "🛡️ Espace Encadrants",
    "🛡️ Espace Gestionnaires",
    "🛡 Espace Gestionnaires",
    "🛡️ Espace gestionnaires",
)

COLONNES_RESSOURCES_GESTIONNAIRES = [
    {"id": "Titre", "fields": {"label": "Ressource", "type": "Text", "untieColIdFromLabel": True}},
    {"id": "Version", "fields": {"label": "Version", "type": "Text", "untieColIdFromLabel": True}},
    {"id": "Date_Maj", "fields": {"label": "Date de mise à jour", "type": "Date", "untieColIdFromLabel": True}},
    {"id": "Consignes", "fields": {"label": "Consignes d'utilisation", "type": "Text", "untieColIdFromLabel": True}},
    {"id": "Fichier_ZIP", "fields": {"label": "Archive portable (.zip)", "type": "Attachments", "untieColIdFromLabel": True}},
]

TITRE_SECTION_FICHE = "📦 Outil d'export Excel portable (Windows)"
DESC_SECTION_FICHE = "Téléchargement direct de l'archive portable Windows réservé aux encadrants."


def _verifier_reponse_grist(resp, contexte):
    """Journalise le code HTTP, l'URL et un extrait de réponse avant raise_for_status()."""
    status = getattr(resp, "status_code", 200)
    if status >= 400:
        extrait = (getattr(resp, "text", "") or "").strip()[:500]
        url = getattr(resp, "url", "")
        print(f"[ERREUR GRIST] {contexte} -> HTTP {status} ({url}) : {extrait}")
    resp.raise_for_status()
    return resp


def _json_ou_none(resp):
    """Décode la réponse JSON en tolérant un corps vide ou JSON null (ex. PATCH .../columns)."""
    texte = (getattr(resp, "text", None) or "").strip()
    if not texte or texte == "null":
        return None
    try:
        return resp.json()
    except ValueError:
        return None


def _layout_contient_leaf(node, sec_id):
    """Indique si une section figure déjà dans l'arborescence layoutSpec d'une vue."""
    if isinstance(node, dict):
        if node.get("leaf") == sec_id:
            return True
        return any(_layout_contient_leaf(v, sec_id) for v in node.values())
    if isinstance(node, list):
        return any(_layout_contient_leaf(item, sec_id) for item in node)
    return False


def assurer_table_ressources_gestionnaires(api_url, headers, doc_id=DOC_ID):
    """Crée la table Ressources_Gestionnaires ou complète ses colonnes manquantes de façon idempotente."""
    r_tbls = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Tables/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_tbls, "Lecture _grist_Tables (Ressources_Gestionnaires)")
    tbl = next(
        (t for t in r_tbls.json().get("records", []) if t["fields"].get("tableId") == TABLE_RESSOURCES_GESTIONNAIRES),
        None,
    )

    if tbl is None:
        print(f"Création de la table dédiée '{TABLE_RESSOURCES_GESTIONNAIRES}'...")
        r_create = requests.post(
            f"{api_url}/docs/{doc_id}/tables",
            headers=headers,
            json={"tables": [{"id": TABLE_RESSOURCES_GESTIONNAIRES, "columns": COLONNES_RESSOURCES_GESTIONNAIRES}]},
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_create, f"Création table {TABLE_RESSOURCES_GESTIONNAIRES}")
        r_tbls = requests.get(
            f"{api_url}/docs/{doc_id}/tables/_grist_Tables/records",
            headers=headers,
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_tbls, "Relecture _grist_Tables après création")
        tbl = next(
            t for t in r_tbls.json().get("records", [])
            if t["fields"].get("tableId") == TABLE_RESSOURCES_GESTIONNAIRES
        )
        return tbl["id"], tbl["fields"].get("primaryViewId")

    r_cols = requests.get(
        f"{api_url}/docs/{doc_id}/tables/{TABLE_RESSOURCES_GESTIONNAIRES}/columns",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_cols, f"Lecture colonnes {TABLE_RESSOURCES_GESTIONNAIRES}")
    existing_cols = {c["id"]: c.get("fields", {}) for c in r_cols.json().get("columns", [])}

    a_creer = [col for col in COLONNES_RESSOURCES_GESTIONNAIRES if col["id"] not in existing_cols]
    if a_creer:
        r_add_cols = requests.post(
            f"{api_url}/docs/{doc_id}/tables/{TABLE_RESSOURCES_GESTIONNAIRES}/columns",
            headers=headers,
            json={"columns": a_creer},
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_add_cols, f"Ajout colonnes {TABLE_RESSOURCES_GESTIONNAIRES}")
        _json_ou_none(r_add_cols)

    a_patcher = []
    for col in COLONNES_RESSOURCES_GESTIONNAIRES:
        cid = col["id"]
        if cid in existing_cols:
            cur = existing_cols[cid]
            target = col["fields"]
            if (
                cur.get("label") != target["label"]
                or cur.get("type") != target["type"]
                or cur.get("untieColIdFromLabel") is not True
            ):
                a_patcher.append({"id": cid, "fields": target})
    if a_patcher:
        r_patch_cols = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/{TABLE_RESSOURCES_GESTIONNAIRES}/columns",
            headers=headers,
            json={"columns": a_patcher},
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_patch_cols, f"Mise à jour colonnes {TABLE_RESSOURCES_GESTIONNAIRES}")
        _json_ou_none(r_patch_cols)

    return tbl["id"], tbl["fields"].get("primaryViewId")


def masquer_page_brute_ressources(api_url, headers, primary_view_id=None, doc_id=DOC_ID):
    """Supprime de _grist_Pages la page brute auto-générée de Ressources_Gestionnaires."""
    view_refs = set()
    if primary_view_id and primary_view_id > 0:
        view_refs.add(primary_view_id)

    r_views = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_views, "Lecture _grist_Views (masquage page brute)")
    for v in r_views.json().get("records", []):
        if v["fields"].get("name") == TABLE_RESSOURCES_GESTIONNAIRES:
            view_refs.add(v["id"])

    if not view_refs:
        return []

    r_pages = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Pages/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_pages, "Lecture _grist_Pages (masquage page brute)")
    page_ids = [
        p["id"]
        for p in r_pages.json().get("records", [])
        if p["fields"].get("viewRef") in view_refs
    ]
    if page_ids:
        r_del = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Pages/data/delete",
            headers=headers,
            json=page_ids,
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_del, f"Suppression page brute {TABLE_RESSOURCES_GESTIONNAIRES}")
    return page_ids


def assurer_enregistrement_export_portable(api_url, headers, version=None, doc_id=DOC_ID):
    """Crée l'enregistrement témoin de l'export portable s'il est absent, sans écraser l'existant."""
    r_recs = requests.get(
        f"{api_url}/docs/{doc_id}/tables/{TABLE_RESSOURCES_GESTIONNAIRES}/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_recs, f"Lecture enregistrements {TABLE_RESSOURCES_GESTIONNAIRES}")
    records = r_recs.json().get("records", [])
    existant = next(
        (r for r in records if r.get("fields", {}).get("Titre") == TITRE_EXPORT_PORTABLE),
        None,
    )
    if existant is not None:
        return existant

    fields = {
        "Titre": TITRE_EXPORT_PORTABLE,
        "Version": version or "",
        "Consignes": CONSIGNES_EXPORT_PORTABLE,
    }
    r_post = requests.post(
        f"{api_url}/docs/{doc_id}/tables/{TABLE_RESSOURCES_GESTIONNAIRES}/records",
        headers=headers,
        json={"records": [{"fields": fields}]},
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_post, f"Création enregistrement {TABLE_RESSOURCES_GESTIONNAIRES}")
    created = r_post.json().get("records", [])
    if created and "fields" in created[0]:
        return created[0]
    rec_id = created[0]["id"] if created else 1
    return {"id": rec_id, "fields": fields}


def configurer_fiche_espace_gestionnaires(api_url, headers, table_ref, doc_id=DOC_ID):
    """Expose Ressources_Gestionnaires en bloc Fiche natif (parentKey='single') dans Espace Encadrants."""
    r_views = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_views, "Lecture _grist_Views (vue Espace Encadrants)")
    views = r_views.json().get("records", [])
    view_ges = next(
        (v for v in views if v["fields"].get("name") in NOMS_ESPACE_ENCADRANTS),
        None,
    )
    if view_ges is None:
        raise RuntimeError("Vue '🛡️ Espace Encadrants' introuvable dans _grist_Views.")
    view_id = view_ges["id"]

    r_tcols = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Tables_column/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_tcols, "Lecture _grist_Tables_column (Ressources_Gestionnaires)")
    col_refs = {
        c["fields"].get("colId"): c["id"]
        for c in r_tcols.json().get("records", [])
        if c["fields"].get("parentId") == table_ref
    }
    ordered_col_refs = [
        col_refs[c["id"]]
        for c in COLONNES_RESSOURCES_GESTIONNAIRES
        if c["id"] in col_refs
    ]

    r_secs = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_secs, "Lecture _grist_Views_section (vue Espace Encadrants)")
    secs = r_secs.json().get("records", [])

    sec_fiche = next(
        (
            s for s in secs
            if s["fields"].get("parentId") == view_id
            and s["fields"].get("tableRef") == table_ref
            and s["fields"].get("parentKey") == "single"
        ),
        None,
    )
    if sec_fiche is None:
        r_sc = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
            headers=headers,
            json={"records": [{
                "fields": {
                    "parentId": view_id,
                    "tableRef": table_ref,
                    "parentKey": "single",
                    "title": TITRE_SECTION_FICHE,
                    "description": DESC_SECTION_FICHE,
                    "defaultWidth": 100,
                    "borderWidth": 1,
                }
            }]},
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_sc, "Création section Fiche Ressources_Gestionnaires")
        sec_fiche_id = r_sc.json()["records"][0]["id"]
    else:
        sec_fiche_id = sec_fiche["id"]
        cur_f = sec_fiche.get("fields", {})
        if cur_f.get("title") != TITRE_SECTION_FICHE or cur_f.get("description") != DESC_SECTION_FICHE:
            r_sp = requests.patch(
                f"{api_url}/docs/{doc_id}/tables/_grist_Views_section/records",
                headers=headers,
                json={"records": [{
                    "id": sec_fiche_id,
                    "fields": {"title": TITRE_SECTION_FICHE, "description": DESC_SECTION_FICHE},
                }]},
                timeout=REQUEST_TIMEOUT,
            )
            _verifier_reponse_grist(r_sp, "Mise à jour section Fiche Ressources_Gestionnaires")

    r_fields = requests.get(
        f"{api_url}/docs/{doc_id}/tables/_grist_Views_section_field/records",
        headers=headers,
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_fields, "Lecture _grist_Views_section_field")
    existing_col_refs = {
        f["fields"].get("colRef")
        for f in r_fields.json().get("records", [])
        if f["fields"].get("parentId") == sec_fiche_id
    }
    to_add_fields = [
        {"fields": {"parentId": sec_fiche_id, "colRef": cref, "parentPos": float(pos)}}
        for pos, cref in enumerate(ordered_col_refs, start=1)
        if cref not in existing_col_refs
    ]
    if to_add_fields:
        r_af = requests.post(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views_section_field/records",
            headers=headers,
            json={"records": to_add_fields},
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_af, "Ajout champs section Fiche Ressources_Gestionnaires")

    raw_layout = view_ges["fields"].get("layoutSpec")
    try:
        layout_obj = json.loads(raw_layout) if raw_layout else {"children": [], "collapsed": []}
    except Exception:
        layout_obj = {"children": [], "collapsed": []}

    if not _layout_contient_leaf(layout_obj, sec_fiche_id):
        children = layout_obj.get("children") or []
        if len(children) == 1 and isinstance(children[0], dict) and "leaf" in children[0]:
            nouveau_layout = {
                "children": [
                    {"size": 72, "leaf": children[0]["leaf"]},
                    {"size": 28, "leaf": sec_fiche_id},
                ],
                "collapsed": layout_obj.get("collapsed", []),
            }
        else:
            children.append({"size": 28, "leaf": sec_fiche_id})
            nouveau_layout = {
                "children": children,
                "collapsed": layout_obj.get("collapsed", []),
            }
        r_lay = requests.patch(
            f"{api_url}/docs/{doc_id}/tables/_grist_Views/records",
            headers=headers,
            json={"records": [{"id": view_id, "fields": {"layoutSpec": json.dumps(nouveau_layout)}}]},
            timeout=REQUEST_TIMEOUT,
        )
        _verifier_reponse_grist(r_lay, "Mise à jour layoutSpec vue Espace Encadrants")

    return sec_fiche_id


def resoudre_chemin_zip(chemin_zip=None):
    """Résout le chemin de l'archive portable Windows (racine ou dist/)."""
    if chemin_zip:
        p = Path(chemin_zip)
        if not p.is_file():
            raise FileNotFoundError(f"Archive introuvable : {p}")
        return p

    for candidat in (
        Path("Export_Planning_partage_portable.zip"),
        Path("dist/Export_Planning_partage_portable.zip"),
    ):
        if candidat.is_file():
            return candidat

    raise FileNotFoundError(
        "Aucune archive Export_Planning_partage_portable.zip trouvée à la racine ni dans dist/."
    )


def _afficher_aide_depot_manuel(chemin_path):
    """Affiche la procédure de dépôt manuel dans la Fiche Grist si l'envoi API échoue."""
    print(
        "[REPLI MANUEL] Le téléversement API a échoué (plafond serveur de 10 Mo « Attachments may not exceed 10.0MB », pare-feu ou proxy), "
        "mais la table Ressources_Gestionnaires, l'enregistrement et le bloc Fiche restent opérationnels.\n"
        f"Pour déposer '{chemin_path.name}' manuellement dans Grist :\n"
        "  1. Ouvrez la page '🛡️ Espace Encadrants' dans Grist.\n"
        "  2. Dans la Fiche '📦 Outil d'export Excel portable (Windows)', déposez l'archive dans le champ 'Archive portable (.zip)'.\n"
        "  3. Renseignez éventuellement la version et la date du jour."
    )


def televerser_archive_portable(
    api_url,
    headers,
    record,
    chemin_zip,
    version=None,
    remplacer_pj=False,
    doc_id=DOC_ID,
):
    """Téléverse l'archive ZIP via POST /attachments et la lie au champ Fichier_ZIP si autorisé."""
    pj_actuelle = record.get("fields", {}).get("Fichier_ZIP")
    a_deja_pj = isinstance(pj_actuelle, list) and len(pj_actuelle) > 1
    if a_deja_pj and not remplacer_pj:
        print(
            "Une pièce jointe est déjà présente sur Ressources_Gestionnaires.Fichier_ZIP : "
            "conservation sans écrasement (utilisez --remplacer-pj pour remplacer)."
        )
        return {"uploaded": False, "skipped_existing": True, "attachment_id": None}

    chemin_path = Path(chemin_zip)
    auth_headers = {k: v for k, v in headers.items() if k.lower() != "content-type"}
    url_upload = f"{api_url}/docs/{doc_id}/attachments"

    try:
        with chemin_path.open("rb") as fh:
            resp = requests.post(
                url_upload,
                headers=auth_headers,
                files={"upload": (chemin_path.name, fh, "application/zip")},
                timeout=UPLOAD_TIMEOUT,
            )
    except requests.RequestException as exc:
        print(f"[ERREUR GRIST] Téléversement {chemin_path.name} ({url_upload}) -> erreur réseau : {exc}")
        _afficher_aide_depot_manuel(chemin_path)
        return {"uploaded": False, "error": str(exc), "manual_fallback": True}

    status = getattr(resp, "status_code", 200)
    if status >= 400:
        extrait = (getattr(resp, "text", "") or "").strip()[:500]
        resp_url = getattr(resp, "url", "") or url_upload
        print(f"[ERREUR GRIST] Téléversement {chemin_path.name} -> HTTP {status} ({resp_url}) : {extrait}")
        _afficher_aide_depot_manuel(chemin_path)
        return {"uploaded": False, "status_code": status, "error": extrait, "manual_fallback": True}

    data = _json_ou_none(resp)
    if not isinstance(data, list) or not data or not isinstance(data[0], int):
        print(f"[ERREUR GRIST] Réponse inattendue sur POST /attachments : {data!r}")
        _afficher_aide_depot_manuel(chemin_path)
        return {"uploaded": False, "error": f"Réponse inattendue: {data!r}", "manual_fallback": True}

    att_id = data[0]
    patch_fields = {
        "Fichier_ZIP": ["L", att_id],
        "Date_Maj": datetime.date.today().isoformat(),
    }
    if version is not None:
        patch_fields["Version"] = version

    r_patch = requests.patch(
        f"{api_url}/docs/{doc_id}/tables/{TABLE_RESSOURCES_GESTIONNAIRES}/records",
        headers=headers,
        json={"records": [{"id": record["id"], "fields": patch_fields}]},
        timeout=REQUEST_TIMEOUT,
    )
    _verifier_reponse_grist(r_patch, f"Liaison pièce jointe {att_id} sur {TABLE_RESSOURCES_GESTIONNAIRES}")
    print(f"Archive '{chemin_path.name}' téléversée (attachment_id={att_id}) et liée à la Fiche.")
    return {"uploaded": True, "skipped_existing": False, "attachment_id": att_id}


def configurer_ressources_gestionnaires(
    api_url=None,
    headers=None,
    doc_id=DOC_ID,
    zip_path=None,
    upload_zip=False,
    version=None,
    remplacer_pj=False,
):
    """Déploie de façon idempotente la table, la Fiche Espace Encadrants et optionnellement l'archive ZIP."""
    if not api_url or not headers:
        api_url, api_key = get_grist_credentials()
        headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}

    table_ref, primary_view_id = assurer_table_ressources_gestionnaires(api_url, headers, doc_id=doc_id)
    masquer_page_brute_ressources(api_url, headers, primary_view_id=primary_view_id, doc_id=doc_id)
    record = assurer_enregistrement_export_portable(api_url, headers, version=version, doc_id=doc_id)
    sec_fiche_id = configurer_fiche_espace_gestionnaires(api_url, headers, table_ref, doc_id=doc_id)

    upload_result = None
    if zip_path is not None or upload_zip:
        chemin_resolu = resoudre_chemin_zip(zip_path)
        upload_result = televerser_archive_portable(
            api_url,
            headers,
            record,
            chemin_resolu,
            version=version,
            remplacer_pj=remplacer_pj,
            doc_id=doc_id,
        )

    return {
        "table_ref": table_ref,
        "section_id": sec_fiche_id,
        "record_id": record["id"],
        "upload": upload_result,
    }


def main(argv=None):
    parser = argparse.ArgumentParser(
        description="Configure Ressources_Gestionnaires et la Fiche export portable dans 🛡️ Espace Encadrants."
    )
    parser.add_argument("--doc-id", default=DOC_ID, help="Identifiant du document Grist cible.")
    parser.add_argument("--zip", dest="zip_path", default=None, help="Chemin vers Export_Planning_partage_portable.zip à téléverser.")
    parser.add_argument("--upload-zip", action="store_true", help="Téléverse l'archive par défaut (racine ou dist/).")
    parser.add_argument("--version", default=None, help="Numéro ou libellé de version à renseigner.")
    parser.add_argument("--remplacer-pj", action="store_true", help="Autorise le remplacement d'une pièce jointe déjà liée.")
    args = parser.parse_args(argv)

    return configurer_ressources_gestionnaires(
        doc_id=args.doc_id,
        zip_path=args.zip_path,
        upload_zip=args.upload_zip,
        version=args.version,
        remplacer_pj=args.remplacer_pj,
    )


if __name__ == "__main__":
    main()
