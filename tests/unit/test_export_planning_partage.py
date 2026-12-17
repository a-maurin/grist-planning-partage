# -*- coding: utf-8 -*-
"""Tests unitaires hors ligne de l'export Excel (souhaits En attente)."""

import datetime
import os
import sys
from unittest.mock import MagicMock

import openpyxl
import pytest

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), "../.."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

import export_planning_partage as epp


def _build_neutral_df():
    """Construit un jeu de données journalier neutre sur 2026 (aucune donnée réelle)."""
    return [
        {
            "Date": datetime.datetime(2026, 2, 14),  # Samedi
            "Operations": "",
            "Alice MARTIN_Matin": "",
            "Alice MARTIN_AprèsMidi": "",
            "Bob DUPONT_Matin": "CA",
            "Bob DUPONT_AprèsMidi": "CA",
        },
        {
            "Date": datetime.datetime(2026, 2, 15),  # Dimanche
            "Operations": "",
            "Alice MARTIN_Matin": "ST",
            "Alice MARTIN_AprèsMidi": "",
            "Bob DUPONT_Matin": "",
            "Bob DUPONT_AprèsMidi": "",
        },
        {
            "Date": datetime.datetime(2026, 2, 16),  # Lundi
            "Operations": "",
            "Alice MARTIN_Matin": "",
            "Alice MARTIN_AprèsMidi": "",
            "Bob DUPONT_Matin": "",
            "Bob DUPONT_AprèsMidi": "",
        },
    ]


def test_pending_st_dt_jft_rendering_and_priority(tmp_path):
    agents = ["Alice MARTIN", "Bob DUPONT"]
    df = _build_neutral_df()
    pending = {
        (datetime.date(2026, 2, 14), "Alice MARTIN", "Matin"): "ST",
        (datetime.date(2026, 2, 14), "Alice MARTIN", "AprèsMidi"): "ST",
        (datetime.date(2026, 2, 14), "Bob DUPONT", "Matin"): "ST",  # ne doit pas écraser CA validé
        (datetime.date(2026, 2, 15), "Alice MARTIN", "AprèsMidi"): "DT",  # demi-journée mixte avec ST validé
    }

    out = tmp_path / "export_pending.xlsx"
    epp.create_planning_partage_final(df, agents, str(out), vacances_list=[], pending_demands=pending)

    wb = openpyxl.load_workbook(out)
    ws_lin = wb["Planning_partage"]
    assert ws_lin["D3"].value == "ST ?"
    assert ws_lin["E3"].value == "ST ?"
    assert ws_lin["D3"].font.italic is True
    assert ws_lin["D3"].fill.start_color.rgb.endswith("E8F5E9")
    assert ws_lin["D3"].border.left.style == "dashed"

    # Le code validé CA reste prioritaire
    assert ws_lin["F3"].value == "CA"
    assert ws_lin["G3"].value == "CA"

    # Mixte validé matin + attente après-midi sur Planning_trimestriel
    ws_tri = wb["Planning_trimestriel"]
    found_mixed = False
    for row in ws_tri.iter_rows(values_only=True):
        if "ST\nDT ?" in [str(v or "") for v in row]:
            found_mixed = True
            break
    assert found_mixed is True


def test_pending_demands_included_in_presence_and_synthesis(tmp_path):
    agents = ["Alice MARTIN", "Bob DUPONT"]
    df = [
        {
            "Date": datetime.datetime(2026, 3, 7),  # Samedi
            "Operations": "",
            "Alice MARTIN_Matin": "",
            "Alice MARTIN_AprèsMidi": "",
            "Bob DUPONT_Matin": "CA",
            "Bob DUPONT_AprèsMidi": "CA",
        },
        {
            "Date": datetime.datetime(2026, 3, 9),  # Lundi
            "Operations": "",
            "Alice MARTIN_Matin": "",
            "Alice MARTIN_AprèsMidi": "",
            "Bob DUPONT_Matin": "RH",
            "Bob DUPONT_AprèsMidi": "RH",
        },
    ]
    pending = {
        (datetime.date(2026, 3, 7), "Alice MARTIN", "Matin"): "ST",
        (datetime.date(2026, 3, 9), "Bob DUPONT", "Matin"): "JFT",
    }

    out = tmp_path / "export_syn.xlsx"
    epp.create_planning_partage_final(df, agents, str(out), vacances_list=[], pending_demands=pending)
    wb = openpyxl.load_workbook(out)

    # Présence : Alice présente toute la journée le 7/3 (ST ? n'est pas absent), Bob absent (CA) -> 1
    ws_lin = wb["Planning_partage"]
    assert ws_lin["C3"].value == 1

    # Synthèse : ST=1 (1/2 ST), JFT=1 (1/2 JFT) et bloc Dont en attente
    ws_syn = wb["Synthese_annuelle"]
    labels = {ws_syn.cell(row=r, column=1).value: r for r in range(1, ws_syn.max_row + 1)}
    assert "Dont en attente" in labels
    assert "ST ?" in labels
    assert "DT ?" in labels
    assert "JFT ?" in labels
    assert ws_syn.cell(row=labels["ST ?"], column=2).value == 1
    assert ws_syn.cell(row=labels["JFT ?"], column=3).value == 1


def test_load_pending_demands_filters_confidential_and_statuses(monkeypatch):
    ts_sam = int(datetime.datetime(2026, 5, 16, 12, 0, tzinfo=datetime.timezone.utc).timestamp())
    ts_lun = int(datetime.datetime(2026, 5, 18, 12, 0, tzinfo=datetime.timezone.utc).timestamp())

    def fake_get(url, headers=None, timeout=None, **kwargs):
        resp = MagicMock(status_code=200)
        if "/tables/Agents/records" in url:
            resp.json.return_value = {
                "records": [
                    {"id": 10, "fields": {"Nom": "Alice MARTIN", "Code": "AM", "Actif": True}},
                    {"id": 11, "fields": {"Nom": "Bob DUPONT", "Code": "BD", "Actif": True}},
                ]
            }
        elif "/tables/Demandes_Periodes/records" in url:
            resp.json.return_value = {
                "records": [
                    {
                        "id": 1,
                        "fields": {
                            "Agent": 10,
                            "Motif": "ST - Samedi travaillé",
                            "Date_Debut": ts_sam,
                            "Date_Fin": ts_sam,
                            "Creneau": "Journée complète",
                            "Statut_Validation": "En attente",
                            "Est_Valide": False,
                            "Commentaire": "Note confidentielle ignorée",
                        },
                    },
                    {
                        "id": 2,
                        "fields": {
                            "Agent": "Bob DUPONT",
                            "Motif": "AM - Arrêt maladie",
                            "Date_Debut": ts_lun,
                            "Date_Fin": ts_lun,
                            "Creneau": "Journée complète",
                            "Statut_Validation": "En attente",
                            "Est_Valide": False,
                        },
                    },
                    {
                        "id": 3,
                        "fields": {
                            "Agent": "Bob DUPONT",
                            "Motif": "ST",
                            "Date_Debut": ts_sam,
                            "Date_Fin": ts_sam,
                            "Creneau": "Matin",
                            "Statut_Validation": "Validé",
                            "Est_Valide": True,
                        },
                    },
                ]
            }
        else:
            resp.json.return_value = {"records": []}
        return resp

    monkeypatch.setattr("requests.get", fake_get)
    pending = epp.load_pending_demands_from_grist(
        api_url="https://grist.exemple.fr/api",
        api_key="demo-key",
        year=2026,
    )
    assert pending == {
        (datetime.date(2026, 5, 16), "Alice MARTIN", "Matin"): "ST",
        (datetime.date(2026, 5, 16), "Alice MARTIN", "AprèsMidi"): "ST",
    }

    # Vérifie que allowed_codes=None exclut toujours AM et ASA
    pending_all = epp.load_pending_demands_from_grist(
        api_url="https://grist.exemple.fr/api",
        api_key="demo-key",
        year=None,
        allowed_codes=None,
    )
    assert all(code not in epp.CONFIDENTIAL_PENDING_CODES for code in pending_all.values())


def test_load_pending_demands_silent_fallback(monkeypatch):
    def boom(*args, **kwargs):
        raise RuntimeError("Erreur réseau simulée")

    monkeypatch.setattr("requests.get", boom)
    assert epp.load_pending_demands_from_grist(api_url="https://grist.exemple.fr/api", api_key="demo-key") == {}


def test_pending_overrides_default_rh_and_jf_and_updates_counters(tmp_path):
    agents = ["Alice MARTIN"]
    df = [
        {
            "Date": datetime.datetime(2026, 5, 1),  # Férié avec JF par défaut
            "Operations": "JF",
            "Alice MARTIN_Matin": "JF",
            "Alice MARTIN_AprèsMidi": "JF",
        },
        {
            "Date": datetime.datetime(2026, 5, 2),  # Samedi avec RH par défaut
            "Operations": "",
            "Alice MARTIN_Matin": "RH",
            "Alice MARTIN_AprèsMidi": "RH",
        },
    ]
    pending = {
        (datetime.date(2026, 5, 1), "Alice MARTIN", "Matin"): "JFT",
        (datetime.date(2026, 5, 1), "Alice MARTIN", "AprèsMidi"): "JFT",
        (datetime.date(2026, 5, 2), "Alice MARTIN", "Matin"): "ST",
        (datetime.date(2026, 5, 2), "Alice MARTIN", "AprèsMidi"): "ST",
    }

    assert epp._can_override_with_pending("RH", "ST") is True
    assert epp._can_override_with_pending("JF", "JFT") is True
    assert epp._can_override_with_pending("CA", "ST") is False

    totals = epp.calculate_totals(df, agents, pending_demands=pending)
    assert totals["Alice MARTIN"]["JFT"] == 1
    assert totals["Alice MARTIN"]["ST"] == 1
    assert totals["Alice MARTIN"]["JF"] == 0
    assert totals["Alice MARTIN"]["RH"] == 0


def test_format_planning_cell_display_tt_flot_et_repos_we(tmp_path):
    """Vérifie l'abréviation TT_FLOT -> TT dans les grilles et la gestion de Repos en week-end."""
    assert epp.format_planning_cell_display("TT_FLOT") == "TT"
    assert epp.format_planning_cell_display("1/2 TT_FLOT") == "1/2 TT"
    assert epp.format_planning_cell_display("TT_FLOT ?") == "TT ?"
    assert epp.PENDING_OVERRIDABLE_REST_CODES == {"REPOS", "RH", "JF"}
    assert {"MO", "1/2 MO", "CM", "CPAT", "ADOP", "ASA", "1/2 ASA"} == epp.CONFIDENTIAL_PENDING_CODES
    assert epp._can_override_with_pending("Repos", "ST") is True

    df = [
        {
            "Date": datetime.datetime(2026, 5, 2),  # Samedi avec Repos auto
            "Operations": "",
            "Alice MARTIN_Matin": "Repos",
            "Alice MARTIN_AprèsMidi": "Repos",
        },
        {
            "Date": datetime.datetime(2026, 5, 4),  # Lundi en TT_FLOT
            "Operations": "",
            "Alice MARTIN_Matin": "TT_FLOT",
            "Alice MARTIN_AprèsMidi": "1/2 TT_FLOT",
        },
    ]
    out = tmp_path / "export_tt_repos.xlsx"
    epp.create_planning_partage_final(df, ["Alice MARTIN"], str(out), vacances_list=[], pending_demands={})
    wb = openpyxl.load_workbook(out)
    ws_lin = wb["Planning_partage"]
    assert ws_lin["D3"].value == "Repos"
    assert ws_lin["D4"].value == "TT"
    assert ws_lin["E4"].value == "1/2 TT"
    # La synthèse conserve TT_FLOT / 1/2 TT_FLOT
    ws_syn = wb["Synthese_annuelle"]
    syn_labels = [ws_syn.cell(row=r, column=1).value for r in range(1, ws_syn.max_row + 1)]
    assert "TT_FLOT" in syn_labels
    assert "1/2 TT_FLOT" in syn_labels
    assert "Repos" in syn_labels


def test_effectifs_demi_journee_seuil_zero_et_coloration_excel(tmp_path):
    """Vérifie le min(matin, après-midi), seuil_encadrants_min=0 et la coloration d'alerte Excel."""
    agents = ["Bob DUPONT", "Claire BERNARD", "David LEROY"]
    encadrants = {"Bob DUPONT"}
    df = [
        {
            "Date": datetime.datetime(2026, 5, 4),  # Lundi : matin 2 agents, après-midi 1 agent -> alerte (agents=2)
            "Operations": "",
            "Bob DUPONT_Matin": "",
            "Bob DUPONT_AprèsMidi": "",
            "Claire BERNARD_Matin": "",
            "Claire BERNARD_AprèsMidi": "1/2 CA",
            "David LEROY_Matin": "",
            "David LEROY_AprèsMidi": "",
        },
        {
            "Date": datetime.datetime(2026, 5, 5),  # Mardi : Bob absent -> enc=0, ag=2 ; OK si seuil encadrants=0
            "Operations": "",
            "Bob DUPONT_Matin": "CA",
            "Bob DUPONT_AprèsMidi": "CA",
            "Claire BERNARD_Matin": "",
            "Claire BERNARD_AprèsMidi": "",
            "David LEROY_Matin": "",
            "David LEROY_AprèsMidi": "",
        },
    ]

    pres_lun, enc_lun, ag_lun = epp._compute_day_presence_stats(df[0], agents, {}, None, encadrants)
    assert pres_lun == 2.5
    assert enc_lun == 1
    assert ag_lun == 1
    assert epp._is_workday_effectif_alert(df[0], agents, enc_lun, ag_lun, seuils={"encadrants": 1, "agents": 2}) is True

    pres_mar, enc_mar, ag_mar = epp._compute_day_presence_stats(df[1], agents, {}, None, encadrants)
    assert pres_mar == 2.0
    assert enc_mar == 0
    assert ag_mar == 2
    assert epp._is_workday_effectif_alert(df[1], agents, enc_mar, ag_mar, seuils={"encadrants": 0, "agents": 2}) is False
    assert epp._is_workday_effectif_alert(df[1], agents, enc_mar, ag_mar, seuils={"encadrants": 1, "agents": 2}) is True

    out = tmp_path / "export_seuils_demi_journee.xlsx"
    epp.create_planning_partage_final(
        df,
        agents,
        str(out),
        vacances_list=[],
        pending_demands={},
        encadrants=encadrants,
        seuils={"encadrants": 0, "agents": 2},
    )
    wb = openpyxl.load_workbook(out)
    ws_lin = wb["Planning_partage"]
    # Lundi (ligne 3) en alerte (F8CECC), mardi (ligne 4) sans alerte (FAFAFA)
    assert ws_lin["C3"].fill.start_color.rgb.endswith("F8CECC")
    assert ws_lin["C4"].fill.start_color.rgb.endswith("FAFAFA")
