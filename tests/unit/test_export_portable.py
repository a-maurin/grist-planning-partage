# -*- coding: utf-8 -*-
"""Tests unitaires hors ligne du module portable (DPAPI et résolution dynamique)."""

import json
import os
import sys
from unittest.mock import MagicMock

import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import export_planning_partage as epp
import export_planning_portable as portable


def test_dpapi_protect_unprotect_uses_flags_and_localfree(monkeypatch):
    monkeypatch.setattr(sys, "platform", "win32")

    freed_ptrs = []
    fake_crypt32 = MagicMock()
    fake_kernel32 = MagicMock()

    def fake_protect(p_in, descr, ent, resv, prompt, flags, p_out):
        assert flags == portable.CRYPTPROTECT_UI_FORBIDDEN == 0x1
        # Simule un buffer chiffré retourné par CryptProtectData
        import ctypes
        data = b"cipher-demo"
        buf = ctypes.create_string_buffer(data, len(data))
        out_struct = portable._DATA_BLOB.from_address(ctypes.addressof(p_out._obj))
        out_struct.cbData = len(data)
        out_struct.pbData = ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))
        fake_protect._keepalive = buf
        return 1

    def fake_unprotect(p_in, descr, ent, resv, prompt, flags, p_out):
        assert flags == portable.CRYPTPROTECT_UI_FORBIDDEN == 0x1
        import ctypes
        data = b"secret-api-key"
        buf = ctypes.create_string_buffer(data, len(data))
        out_struct = portable._DATA_BLOB.from_address(ctypes.addressof(p_out._obj))
        out_struct.cbData = len(data)
        out_struct.pbData = ctypes.cast(buf, ctypes.POINTER(ctypes.c_char))
        fake_unprotect._keepalive = buf
        return 1

    fake_crypt32.CryptProtectData.side_effect = fake_protect
    fake_crypt32.CryptUnprotectData.side_effect = fake_unprotect
    fake_kernel32.LocalFree.side_effect = lambda ptr: freed_ptrs.append(ptr) or 0

    monkeypatch.setattr(portable, "_get_dpapi_dlls", lambda: (fake_crypt32, fake_kernel32))

    token = portable.dpapi_protect("secret-api-key")
    assert isinstance(token, str) and len(token) > 0
    plain = portable.dpapi_unprotect(token)
    assert plain == "secret-api-key"
    assert len(freed_ptrs) == 2


def test_credentials_dpapi_and_plaintext_migration_on_windows(tmp_path, monkeypatch):
    cfg_dir = str(tmp_path / "cfg")
    os.makedirs(cfg_dir, exist_ok=True)
    monkeypatch.setattr(portable, "get_config_dir", lambda: cfg_dir)
    monkeypatch.setattr(sys, "platform", "win32")
    monkeypatch.delenv("GRIST_DOC_ID", raising=False)

    monkeypatch.setattr(portable, "dpapi_protect", lambda s: f"ENC:{s}")
    monkeypatch.setattr(portable, "dpapi_unprotect", lambda s: s.removeprefix("ENC:"))

    portable.save_stored_credentials(
        "https://grist.exemple.fr/api",
        "cle-secrete-demo",
        {"name": "Alice MARTIN", "email": "alice.martin@exemple.fr"},
        doc_id="docDemo123",
    )

    cfg_file = portable.get_config_file_path()
    saved = json.loads(open(cfg_file, encoding="utf-8").read())
    assert "api_key" not in saved
    assert saved["api_key_dpapi"] == "ENC:cle-secrete-demo"
    assert saved["api_key_protection"] == "dpapi"
    assert saved["doc_id"] == "docDemo123"

    url, key = portable.load_stored_credentials()
    assert url == "https://grist.exemple.fr/api"
    assert key == "cle-secrete-demo"
    assert os.environ.get("GRIST_DOC_ID") == "docDemo123"

    # Repli transparent sur un ancien fichier JSON en clair
    with open(cfg_file, "w", encoding="utf-8") as f:
        json.dump({"api_url": "https://grist.exemple.fr/api", "api_key": "legacy-plain"}, f)
    url2, key2 = portable.load_stored_credentials()
    assert url2 == "https://grist.exemple.fr/api"
    assert key2 == "legacy-plain"


def test_dynamic_doc_id_and_api_url_resolution(monkeypatch):
    monkeypatch.setenv("GRIST_DOC_ID", "dynDocId999")
    monkeypatch.setenv("GRIST_API_URL", "https://custom.exemple.fr")

    called_urls = []

    def fake_get(url, headers=None, timeout=None, **kwargs):
        called_urls.append(url)
        resp = MagicMock(status_code=200)
        resp.json.return_value = {"records": []}
        return resp

    monkeypatch.setattr("requests.get", fake_get)
    epp.load_data_from_grist(api_key="demo-key")
    epp.load_pending_demands_from_grist(api_key="demo-key")

    assert any("https://custom.exemple.fr/api/docs/dynDocId999/tables/Planning/records" == u for u in called_urls)
    assert any("https://custom.exemple.fr/api/docs/dynDocId999/tables/Demandes_Periodes/records" == u for u in called_urls)
