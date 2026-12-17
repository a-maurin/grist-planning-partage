# -*- coding: utf-8 -*-
"""Tests unitaires Lot 6 : Ressources_Gestionnaires, Fiche, ACL et garde-fous packaging."""

import ast
import json
from pathlib import Path

import pytest

import configurer_droits_planning as cdp
import configurer_ressources_gestionnaires as crg
import configurer_vues_agents as cva
import configurer_vues_gestionnaires as cvg


ROOT = Path(__file__).resolve().parents[2]


class _FakeResponse:
    def __init__(self, status_code=200, payload=None, text=None, url="https://mock.grist/api"):
        self.status_code = status_code
        self._payload = payload
        self.url = url
        if text is not None:
            self.text = text
        elif payload is None:
            self.text = "null"
        else:
            self.text = json.dumps(payload)

    def json(self):
        if self.text == "null":
            return None
        return json.loads(self.text)

    def raise_for_status(self):
        if self.status_code >= 400:
            raise RuntimeError(f"HTTP {self.status_code}")


class _MockRessourcesServer:
    def __init__(self, doc_id="DOC_RES", view_name="🛡️ Espace Encadrants", patch_cols_returns_null=False):
        self.doc_id = doc_id
        self.patch_cols_returns_null = patch_cols_returns_null
        self.calls = []
        self.tables = {}
        self.meta = {
            "_grist_Tables": [],
            "_grist_Tables_column": [],
            "_grist_Views": [
                {
                    "id": 42,
                    "fields": {
                        "name": view_name,
                        "type": "raw_data",
                        "layoutSpec": json.dumps({"children": [{"size": 100, "leaf": 101}], "collapsed": []}),
                    },
                }
            ],
            "_grist_Pages": [
                {"id": 1, "fields": {"viewRef": 42, "indentation": 0, "pagePos": 5.0}},
            ],
            "_grist_Views_section": [
                {"id": 101, "fields": {"parentId": 42, "tableRef": 99, "parentKey": "custom", "title": "Tableau de bord"}},
            ],
            "_grist_Views_section_field": [],
        }
        self._next_id = 500
        self.attachments_uploaded = []

    def _new_id(self):
        self._next_id += 1
        return self._next_id

    def get(self, url, headers=None, timeout=None, **kwargs):
        self.calls.append(("GET", url, None))
        for meta_name in self.meta:
            if url.endswith(f"/tables/{meta_name}/records"):
                return _FakeResponse(200, {"records": list(self.meta[meta_name])}, url=url)
        tname = crg.TABLE_RESSOURCES_GESTIONNAIRES
        if url.endswith(f"/tables/{tname}/columns"):
            cols = [
                {"id": cid, "fields": dict(f)}
                for cid, f in self.tables[tname]["cols"].items()
            ]
            return _FakeResponse(200, {"columns": cols}, url=url)
        if url.endswith(f"/tables/{tname}/records"):
            return _FakeResponse(200, {"records": list(self.tables[tname]["records"])}, url=url)
        raise AssertionError(f"GET non géré : {url}")

    def post(self, url, headers=None, json=None, files=None, timeout=None, **kwargs):
        self.calls.append(("POST", url, json))
        assert not url.endswith("/apply"), "POST .../apply interdit en mode REST pur"

        if url.endswith("/attachments"):
            att_id = self._new_id()
            self.attachments_uploaded.append((att_id, files["upload"][0]))
            return _FakeResponse(200, [att_id], url=url)

        if url.endswith(f"/docs/{self.doc_id}/tables"):
            created = []
            for spec in json["tables"]:
                tid = spec["id"]
                tref = self._new_id()
                pvid = self._new_id()
                self.tables[tid] = {"id": tref, "cols": {}, "records": []}
                self.meta["_grist_Tables"].append({"id": tref, "fields": {"tableId": tid, "primaryViewId": pvid}})
                self.meta["_grist_Views"].append({"id": pvid, "fields": {"name": tid, "type": "raw_data", "layoutSpec": ""}})
                self.meta["_grist_Pages"].append({"id": self._new_id(), "fields": {"viewRef": pvid, "indentation": 0, "pagePos": 99.0}})
                for col in spec.get("columns", []):
                    self.tables[tid]["cols"][col["id"]] = dict(col["fields"])
                    self.meta["_grist_Tables_column"].append({
                        "id": self._new_id(),
                        "fields": {"parentId": tref, "colId": col["id"], **col["fields"]},
                    })
                created.append({"id": tid})
            return _FakeResponse(200, {"tables": created}, url=url)

        tname = crg.TABLE_RESSOURCES_GESTIONNAIRES
        if url.endswith(f"/tables/{tname}/columns"):
            tref = self.tables[tname]["id"]
            for col in json["columns"]:
                self.tables[tname]["cols"][col["id"]] = dict(col["fields"])
                self.meta["_grist_Tables_column"].append({
                    "id": self._new_id(),
                    "fields": {"parentId": tref, "colId": col["id"], **col["fields"]},
                })
            return _FakeResponse(200, {"columns": json["columns"]}, url=url)

        if url.endswith(f"/tables/{tname}/records"):
            out = []
            for rec in json["records"]:
                rid = self._new_id()
                obj = {"id": rid, "fields": dict(rec["fields"])}
                self.tables[tname]["records"].append(obj)
                out.append(obj)
            return _FakeResponse(200, {"records": out}, url=url)

        if url.endswith("/tables/_grist_Pages/data/delete"):
            ids = set(json)
            self.meta["_grist_Pages"] = [p for p in self.meta["_grist_Pages"] if p["id"] not in ids]
            return _FakeResponse(200, None, url=url)

        for meta_name in ("_grist_Views_section", "_grist_Views_section_field"):
            if url.endswith(f"/tables/{meta_name}/records"):
                out = []
                for rec in json["records"]:
                    rid = self._new_id()
                    obj = {"id": rid, "fields": dict(rec["fields"])}
                    self.meta[meta_name].append(obj)
                    out.append(obj)
                return _FakeResponse(200, {"records": out}, url=url)

        raise AssertionError(f"POST non géré : {url}")

    def patch(self, url, headers=None, json=None, timeout=None, **kwargs):
        self.calls.append(("PATCH", url, json))
        tname = crg.TABLE_RESSOURCES_GESTIONNAIRES
        if url.endswith(f"/tables/{tname}/columns"):
            for col in json["columns"]:
                self.tables[tname]["cols"][col["id"]].update(col["fields"])
            if self.patch_cols_returns_null:
                return _FakeResponse(200, None, text="null", url=url)
            return _FakeResponse(200, {"columns": json["columns"]}, url=url)

        if url.endswith(f"/tables/{tname}/records"):
            for rec in json["records"]:
                for existing in self.tables[tname]["records"]:
                    if existing["id"] == rec["id"]:
                        existing["fields"].update(rec["fields"])
            return _FakeResponse(200, None, url=url)

        for meta_name in ("_grist_Views", "_grist_Views_section"):
            if url.endswith(f"/tables/{meta_name}/records"):
                for rec in json["records"]:
                    for existing in self.meta[meta_name]:
                        if existing["id"] == rec["id"]:
                            existing["fields"].update(rec["fields"])
                return _FakeResponse(200, None, url=url)

        raise AssertionError(f"PATCH non géré : {url}")


@pytest.mark.parametrize("view_name", ["🛡️ Espace Encadrants", "🛡️ Espace Gestionnaires", "🛡 Espace Gestionnaires"])
def test_configurer_ressources_gestionnaires_idempotent_rest(monkeypatch, view_name):
    srv = _MockRessourcesServer(doc_id="DOC_RES", view_name=view_name, patch_cols_returns_null=True)
    monkeypatch.setattr(crg.requests, "get", srv.get)
    monkeypatch.setattr(crg.requests, "post", srv.post)
    monkeypatch.setattr(crg.requests, "patch", srv.patch)

    headers = {"Authorization": "Bearer fake", "Content-Type": "application/json"}
    res1 = crg.configurer_ressources_gestionnaires(
        api_url="https://mock.grist/api", headers=headers, doc_id="DOC_RES", version="1.0"
    )

    assert crg.TABLE_RESSOURCES_GESTIONNAIRES in srv.tables
    cols = srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["cols"]
    assert set(cols.keys()) == {"Titre", "Version", "Date_Maj", "Consignes", "Fichier_ZIP"}
    for col in cols.values():
        assert col["untieColIdFromLabel"] is True

    # Page brute purgée de _grist_Pages
    assert len(srv.meta["_grist_Pages"]) == 1
    assert crg.TABLE_RESSOURCES_GESTIONNAIRES in cva.TABLES_BRUTES_A_MASQUER

    # Fiche native parentKey == "single" intégrée au layoutSpec
    sec_fiches = [s for s in srv.meta["_grist_Views_section"] if s["fields"].get("parentKey") == "single"]
    assert len(sec_fiches) == 1
    assert sec_fiches[0]["id"] == res1["section_id"]
    layout = json.loads(srv.meta["_grist_Views"][0]["fields"]["layoutSpec"])
    assert crg._layout_contient_leaf(layout, res1["section_id"])

    # Simulation d'une colonne déréglée pour tester PATCH .../columns retournant JSON null
    srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["cols"]["Version"]["untieColIdFromLabel"] = False

    res2 = crg.configurer_ressources_gestionnaires(
        api_url="https://mock.grist/api", headers=headers, doc_id="DOC_RES", version="1.0"
    )
    assert res2["section_id"] == res1["section_id"]
    assert res2["record_id"] == res1["record_id"]
    assert len(srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["records"]) == 1
    assert len([s for s in srv.meta["_grist_Views_section"] if s["fields"].get("parentKey") == "single"]) == 1
    assert len(srv.meta["_grist_Views_section_field"]) == 5
    assert srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["cols"]["Version"]["untieColIdFromLabel"] is True


def test_televersement_zip_et_conservation_sans_remplacer_pj(monkeypatch, tmp_path):
    srv = _MockRessourcesServer(doc_id="DOC_RES")
    monkeypatch.setattr(crg.requests, "get", srv.get)
    monkeypatch.setattr(crg.requests, "post", srv.post)
    monkeypatch.setattr(crg.requests, "patch", srv.patch)

    zip_file = tmp_path / "Export_Planning_partage_portable.zip"
    zip_file.write_bytes(b"PK\x03\x04fake-zip-content")

    headers = {"Authorization": "Bearer fake", "Content-Type": "application/json"}
    res1 = crg.configurer_ressources_gestionnaires(
        api_url="https://mock.grist/api",
        headers=headers,
        doc_id="DOC_RES",
        zip_path=str(zip_file),
        version="1.0",
    )
    assert res1["upload"]["uploaded"] is True
    att_1 = res1["upload"]["attachment_id"]
    rec_fields = srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["records"][0]["fields"]
    assert rec_fields["Fichier_ZIP"] == ["L", att_1]

    # Sans --remplacer-pj : la pièce jointe existante est conservée sans nouvel envoi
    res2 = crg.configurer_ressources_gestionnaires(
        api_url="https://mock.grist/api",
        headers=headers,
        doc_id="DOC_RES",
        zip_path=str(zip_file),
        version="1.1",
        remplacer_pj=False,
    )
    assert res2["upload"]["uploaded"] is False
    assert res2["upload"]["skipped_existing"] is True
    assert len(srv.attachments_uploaded) == 1
    assert srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["records"][0]["fields"]["Fichier_ZIP"] == ["L", att_1]

    # Avec --remplacer-pj : remplacement autorisé
    res3 = crg.configurer_ressources_gestionnaires(
        api_url="https://mock.grist/api",
        headers=headers,
        doc_id="DOC_RES",
        zip_path=str(zip_file),
        version="1.2",
        remplacer_pj=True,
    )
    assert res3["upload"]["uploaded"] is True
    assert len(srv.attachments_uploaded) == 2
    assert srv.tables[crg.TABLE_RESSOURCES_GESTIONNAIRES]["records"][0]["fields"]["Fichier_ZIP"] == [
        "L",
        res3["upload"]["attachment_id"],
    ]


def test_configurer_vues_gestionnaires_preserve_fiche_ressources_sans_duplication(monkeypatch):
    """Réexécuter configurer_vues_gestionnaires conserve la section Fiche single dans layoutSpec."""
    layouts_appliques = {}
    t_res_ref = 777
    sec_acc_id = 201
    sec_fiche_id = 305

    monkeypatch.setattr(cvg, "maj_colonnes_formules_rest", lambda *a, **k: None)
    monkeypatch.setattr(
        cvg,
        "resoudre_tables_et_colonnes",
        lambda *a, **k: (
            {
                "Acces_Gestionnaires": 10,
                "Evenements_Collectifs": 11,
                "Parametres": 12,
                "Types_Evenements": 13,
                "Parametres_Synthese": 14,
                "Referentiel_Codes": 15,
                "Jours_Feries": 16,
                "Vacances_Scolaires": 17,
                "Ressources_Gestionnaires": t_res_ref,
            },
            {
                ("Acces_Gestionnaires", "Accueil_Gestionnaires_HTML"): 1001,
                ("Acces_Gestionnaires", "Synthese_Html"): 1002,
                ("Parametres_Synthese", "Ordre"): 1003,
            },
        ),
    )
    monkeypatch.setattr(cvg, "assurer_vue_et_page", lambda *a, **k: 50 if a[3] == cvg.VUE_ESPACE_ENCADRANTS else 60)
    monkeypatch.setattr(cvg, "assurer_section", lambda *a, **k: sec_acc_id if a[3] == 50 else 600)
    monkeypatch.setattr(cvg, "_synchroniser_champs_parametres_synthese", lambda *a, **k: None)
    monkeypatch.setattr(cvg, "nettoyer_pages_tables_brutes", lambda *a, **k: None)
    monkeypatch.setattr(cvg, "realigner_pages", lambda *a, **k: None)
    monkeypatch.setattr(
        cvg,
        "_lire_table",
        lambda api_url, headers, doc_id, table_id: [
            {"id": sec_acc_id, "fields": {"parentId": 50, "tableRef": 10, "parentKey": "custom"}},
            {"id": sec_fiche_id, "fields": {"parentId": 50, "tableRef": t_res_ref, "parentKey": "single"}},
        ]
        if table_id == "_grist_Views_section"
        else [],
    )
    monkeypatch.setattr(
        cvg,
        "appliquer_layout_vue",
        lambda api_url, headers, doc_id, vid, layout: layouts_appliques.__setitem__(vid, layout),
    )

    headers = {"Authorization": "Bearer fake", "Content-Type": "application/json"}
    res1 = cvg.configurer_vues_gestionnaires(api_url="https://mock.grist/api", headers=headers, doc_id="DOC_RES")
    res2 = cvg.configurer_vues_gestionnaires(api_url="https://mock.grist/api", headers=headers, doc_id="DOC_RES")

    assert res1[cvg.VUE_ESPACE_ENCADRANTS]["section_ids"] == [sec_acc_id, sec_fiche_id]
    assert res2[cvg.VUE_ESPACE_ENCADRANTS]["section_ids"] == [sec_acc_id, sec_fiche_id]
    leaves = [c["leaf"] for c in layouts_appliques[50]["children"]]
    assert leaves == [sec_acc_id, sec_fiche_id]


def test_acl_ressources_gestionnaires_et_preservation_tables_sensibles():
    res_ids = {
        (r["tableId"], r["colIds"]): idx + 1
        for idx, r in enumerate(cdp.RESSOURCES_ACL)
    }
    assert ("Ressources_Gestionnaires", "*") in res_ids
    assert ("Permanences_PAP", "*") in res_ids
    assert ("Lecteurs_Externes", "*") in res_ids
    assert ("Vues_Agents_HTML", "*") in res_ids
    assert ("Planning_HTML", "Html_Direction") in res_ids

    regles = cdp.construire_regles_acl(res_ids, annee=2026)
    id_res = res_ids[("Ressources_Gestionnaires", "*")]
    regles_res = sorted(
        [r for r in regles if r["resource"] == id_res],
        key=lambda x: x["rulePos"],
    )
    assert len(regles_res) == 3

    # 1. OWNER : +R+U+C+D
    assert regles_res[0]["aclFormula"] == "user.Access == OWNER"
    assert regles_res[0]["permissionsText"] == "+R+U+C+D"

    # 2. Encadrant actif : +R-U-C-D
    assert regles_res[1]["aclFormula"] == "user.Agent and user.Agent.Actif and user.Agent.Est_Encadrant"
    assert regles_res[1]["permissionsText"] == "+R-U-C-D"

    # 3. Par défaut (agent standard, LecteurExterne, compte inactif) : -R-U-C-D
    assert regles_res[2]["aclFormula"] == ""
    assert regles_res[2]["permissionsText"] == "-R-U-C-D"


def test_garde_fous_spec_bat_et_console_sans_tkinter():
    spec_text = (ROOT / "Export_Planning_partage.spec").read_text(encoding="utf-8")
    assert "console=True" in spec_text
    for mod in ("'tkinter'", "'_tkinter'", "'tcl'", "'tk'"):
        assert mod in spec_text
    for required_mod in ("'decimal'", "'_decimal'", "'_pydecimal'", "'distutils'"):
        assert required_mod not in spec_text

    bat_bytes = (ROOT / "build_portable_windows.bat").read_bytes()
    assert not bat_bytes.startswith(b"\xef\xbb\xbf"), "BOM UTF-8 interdit dans build_portable_windows.bat"
    assert b"\r\n" in bat_bytes and b"\n" not in bat_bytes.replace(b"\r\n", b""), "Fins de ligne CRLF requises"
    assert b"mb > 10" in bat_bytes

    portable_src = (ROOT / "export_planning_portable.py").read_text(encoding="utf-8")
    tree = ast.parse(portable_src)
    imported = set()
    for node in ast.walk(tree):
        if isinstance(node, ast.Import):
            imported.update(alias.name.split(".")[0] for alias in node.names)
        elif isinstance(node, ast.ImportFrom) and node.module:
            imported.add(node.module.split(".")[0])
    assert "tkinter" not in imported
    assert "resana" not in portable_src.lower()
    assert "sd21" not in portable_src.lower()
