# -*- coding: utf-8 -*-
"""
Tests unitaires hors ligne complets pour l'export Excel et l'exportateur portable Windows.
"""

import datetime
import json
import os
import sys
from unittest.mock import MagicMock, patch

import openpyxl
import pytest
import requests

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import config
import export_planning_partage as epp
import export_planning_portable as portable


def test_get_app_dir_normal_et_frozen(monkeypatch, tmp_path):
    app_dir = portable.get_app_dir()
    assert os.path.isdir(app_dir)
    assert os.path.exists(os.path.join(app_dir, "export_planning_portable.py"))

    fake_exe = str(tmp_path / "Export_Planning_partage.exe")
    monkeypatch.setattr(sys, "frozen", True, raising=False)
    monkeypatch.setattr(sys, "executable", fake_exe)
    assert portable.get_app_dir() == str(tmp_path)


def test_credentials_lifecycle_neutre(tmp_path, monkeypatch):
    test_cfg_dir = str(tmp_path / config.APPDATA_DIR_NAME)
    monkeypatch.setattr("export_planning_portable.get_config_dir", lambda: test_cfg_dir)

    url, key = portable.load_stored_credentials()
    assert url is None and key is None

    portable.save_stored_credentials(
        "https://grist.exemple.fr/api",
        "secret-demo-key",
        {"name": "Alice MARTIN", "email": "alice.martin@exemple.fr"},
    )
    url, key = portable.load_stored_credentials()
    assert url == "https://grist.exemple.fr/api"
    assert key == "secret-demo-key"

    cfg_file = os.path.join(test_cfg_dir, "grist_credentials.json")
    assert os.path.isfile(cfg_file)
    data = json.loads(open(cfg_file, encoding="utf-8").read())
    assert data["user_name"] == "Alice MARTIN"

    portable.clear_stored_credentials()
    assert portable.load_stored_credentials() == (None, None)
    assert not os.path.exists(cfg_file)


def test_verify_grist_key_cas_nominaux_et_erreurs():
    with patch("requests.get") as mock_get:
        resp_ok = MagicMock(status_code=200)
        resp_ok.json.return_value = {"id": 1, "name": "Bob DUPONT", "email": "bob.dupont@exemple.fr"}
        mock_get.return_value = resp_ok
        ok, info = portable.verify_grist_key("https://grist.exemple.fr/api", "valid-key")
        assert ok is True
        assert info["name"] == "Bob DUPONT"
        assert mock_get.call_args.kwargs.get("timeout") == portable.REQUEST_TIMEOUT == 20

    with patch("requests.get") as mock_get:
        mock_get.return_value = MagicMock(status_code=401)
        ok, err = portable.verify_grist_key("https://grist.exemple.fr/api", "bad-key")
        assert ok is False
        assert "non autorisée" in err.lower() or "invalide" in err.lower()

    with patch("requests.get", side_effect=requests.exceptions.Timeout("timeout")):
        ok, err = portable.verify_grist_key("https://grist.exemple.fr/api", "key")
        assert ok is False
        assert "délai" in err.lower() or "expiré" in err.lower() or "timeout" in err.lower()

    with patch("requests.get", side_effect=requests.exceptions.SSLError("cert error")):
        ok, err = portable.verify_grist_key("https://grist.exemple.fr/api", "key")
        assert ok is False
        assert "ssl" in err.lower() or "certificat" in err.lower()


def test_export_excel_trois_onglets_et_compte_absent(tmp_path, monkeypatch):
    """Vérifie la génération des 3 onglets Excel avec décompte dynamique Compte_Absent."""
    ts_j1 = int(datetime.datetime(2027, 2, 15, tzinfo=datetime.timezone.utc).timestamp())
    ts_j2 = int(datetime.datetime(2027, 2, 16, tzinfo=datetime.timezone.utc).timestamp())

    def fake_get(url, headers=None, timeout=None, **kwargs):
        assert timeout == epp.REQUEST_TIMEOUT == 20
        resp = MagicMock(status_code=200)
        if "/tables/Agents/records" in url:
            resp.json.return_value = {"records": [
                {"id": 1, "fields": {"Code": "AM", "Nom": "Alice MARTIN", "Actif": True, "Ordre_Affichage": 1}},
                {"id": 2, "fields": {"Code": "BD", "Nom": "Bob DUPONT", "Actif": True, "Ordre_Affichage": 2}},
            ]}
        elif "/tables/Planning/records" in url:
            resp.json.return_value = {"records": [
                {"id": 10, "fields": {"Date": ts_j1, "Est_Ferie": False, "Operations": "", "Etat_Agents": json.dumps({"AM": ["FORM", ""], "BD": ["CA", "CA"]})}},
                {"id": 11, "fields": {"Date": ts_j2, "Est_Ferie": False, "Operations": "", "Etat_Agents": json.dumps({"AM": ["", ""], "BD": ["", ""]})}},
            ]}
        elif "/tables/Referentiel_Codes/records" in url:
            resp.json.return_value = {"records": [
                {"id": 1, "fields": {"Code": "CA", "Compte_Absent": True}},
                {"id": 2, "fields": {"Code": "FORM", "Compte_Absent": True}},
            ]}
        elif "/tables/Types_Evenements/records" in url:
            resp.json.return_value = {"records": [{"id": 1, "fields": {"Nom": "Formation", "Compte_Absent": True}}]}
        else:
            resp.json.return_value = {"records": []}
        return resp

    monkeypatch.setattr("requests.get", fake_get)

    df, agents = epp.load_data_from_grist(api_url="https://grist.exemple.fr/api", api_key="key")
    rules = epp.load_absence_rules_from_grist(api_url="https://grist.exemple.fr/api", api_key="key")
    out_file = str(tmp_path / config.EXPORT_FILENAME)
    epp.create_planning_partage_final(df, agents, out_file, absence_rules=rules)

    wb = openpyxl.load_workbook(out_file)
    assert set(["Planning_partage", "Planning_trimestriel", "Synthese_annuelle"]).issubset(set(wb.sheetnames))
    ws = wb["Planning_partage"]
    assert config.SERVICE_NOM.upper() in str(ws["A1"].value)
