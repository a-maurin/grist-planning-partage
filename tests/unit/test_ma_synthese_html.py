# -*- coding: utf-8 -*-
"""Tests unitaires pour le widget '📊 Ma synthèse' (neutre, intemporel et mono-site compatible)."""

import os
import re
import shutil
import subprocess
import sys

import pytest

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))

from widgets.ma_synthese_html import generer_widget_ma_synthese


def test_ma_synthese_structure_et_tables_intemporelles():
    """Le widget utilise par défaut les tables intemporelles Planning et Synthese sans millésime figé."""
    spec = generer_widget_ma_synthese(agents_choices=["Alice DUPONT", "Bob MARTIN"])
    assert isinstance(spec, dict)
    assert "_html" in spec and "_js" in spec
    combined = spec["_html"] + "\n" + spec["_js"]
    for interdit in ("2027", "SD21", "Dijon", "Montbard", "Planning_2027", "Synthese_2027"):
        assert interdit not in combined, f"Référence interdite : {interdit}"
    assert '"planningTable": "Planning"' in spec["_js"]
    assert '"syntheseTable": "Synthese"' in spec["_js"]
    assert 'id="cardsGrid"' in spec["_html"]
    assert 'id="monthlyTable"' in spec["_html"]
    assert 'id="managerPickerWrap"' in spec["_html"]
    assert 'id="pendingCard"' in spec["_html"]
    assert 'id="btnPrint"' in spec["_html"]
    assert "showAllCols" not in combined
    assert 'fetchTable("Permanences_PAP")' in spec["_js"]
    assert '{ key: "PAP", label: "PAP", hl: "hl-pap" }' in spec["_js"]
    m_cols = re.search(r"const MONTHLY_COLS = \[(.*?)\];", spec["_js"], re.DOTALL)
    assert m_cols is not None
    monthly_keys = re.findall(r'key:\s*"([A-Z0-9_]+)"', m_cols.group(1))
    assert len(monthly_keys) == 26
    assert "PAP" in monthly_keys


def test_ma_synthese_syntaxe_js_valide(tmp_path):
    """Vérifie la syntaxe JavaScript du widget via node --check."""
    node_bin = shutil.which("node")
    if not node_bin:
        pytest.skip("Node.js introuvable.")

    spec = generer_widget_ma_synthese(agents_choices=["Alice DUPONT"])
    js_file = tmp_path / "ma_synthese.js"
    js_file.write_text(spec["_js"], encoding="utf-8")
    proc = subprocess.run([node_bin, "--check", str(js_file)], capture_output=True, text=True)
    assert proc.returncode == 0, f"Erreur JS : {proc.stderr}"


def test_ma_synthese_reconciliation_compteurs_et_acl_navigateur(tmp_path):
    """Vérifie dans Chromium le rendu agent, le filtrage > 0, Parametres_Synthese et le mode mono-site."""
    chrome_bin = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome_bin:
        pytest.skip("Navigateur Chromium/Chrome introuvable.")

    spec = generer_widget_ma_synthese(
        agents_choices=["Alice DUPONT", "Bob MARTIN"],
        planning_table="Planning",
        synthese_table="Synthese",
    )

    mock_grist = """<script>
window.grist = {
  ready: function() {},
  docApi: {
    fetchTable: function(name) {
      if (name === "Agents") {
        return Promise.resolve({
          id: [1],
          Nom: ["Alice DUPONT"],
          Code: ["ADU"],
          Brigade: [""],
          Actif: [true],
          Est_Connecte: [true],
          Est_Encadrant: [false],
          Quotite_Travail: ["80 %"],
          Rythme_Actif: ["4,5 jours (1 repos toutes les deux semaines)"],
          Jour_JOP_Actif: ["Vendredi"],
          Demi_Jour_JOP_Actif: ["Journée entière"],
          Date_Premier_JOP_Actif: [1830902400],
          TP_Jours_Actif: ['["Mercredi_M","Mercredi_AM"]'],
          Validation_Conges_Active: [true]
        });
      }
      if (name === "Synthese") {
        return Promise.resolve({
          id: [10],
          Agent: ["Alice DUPONT"],
          Code_Agent: ["ADU"],
          CA: [2], CAEX: [0.5], CAMA: [0], FRAC: [0], CET: [0], Total_Conges: [2.5],
          RTT: [1], JOP: [1], RC: [0], REC: [0], RJOP: [0], RHN: [0], JSOL: [0], TP: [1],
          ASA: [1], MO: [1.5], CM: [0], CPAT: [0], ADOP: [0],
          ST: [0], DT: [0], JFT: [0],
          ASEN: [0], ASIE: [0],
          TT_FLOT: [2], FORM: [1]
        });
      }
      if (name === "Planning") {
        return Promise.resolve({
          id: [1, 2, 3, 4, 5, 6, 7, 8, 9, 10, 11],
          Date: [
            Date.UTC(2028, 0, 3) / 1000,
            Date.UTC(2028, 0, 4) / 1000,
            Date.UTC(2028, 0, 5) / 1000,
            Date.UTC(2028, 1, 7) / 1000,
            Date.UTC(2028, 1, 8) / 1000,
            Date.UTC(2028, 2, 6) / 1000,
            Date.UTC(2028, 2, 7) / 1000,
            Date.UTC(2028, 3, 3) / 1000,
            Date.UTC(2028, 3, 4) / 1000,
            Date.UTC(2028, 4, 2) / 1000,
            Date.UTC(2028, 4, 3) / 1000,
          ],
          ADU_Matin: ["CA", "CA", "1/2 CAEX", "RTT", "JOP", "TP", "ASA", "MO", "1/2 MO", "TT_FLOT", "FORM"],
          ADU_ApresMidi: ["CA", "CA", "", "RTT", "JOP", "TP", "ASA", "MO", "TT_FLOT", "TT_FLOT", ""]
        });
      }
      if (name === "Demandes_Periodes") {
        return Promise.resolve({
          id: [100],
          Agent: ["Alice DUPONT"],
          Date_Debut: [Date.UTC(2028, 6, 12) / 1000],
          Date_Fin: [Date.UTC(2028, 6, 14) / 1000],
          Creneau: ["Journée entière"],
          Motif: ["CA"],
          Statut_Validation: ["En attente"]
        });
      }
      if (name === "Parametres_Synthese") {
        return Promise.resolve({
          id: [1, 2],
          Code: ["FRAC", "CA"],
          Afficher_Synthese: [false, true]
        });
      }
      return Promise.resolve({ id: [] });
    }
  }
};
</script>"""

    test_html = (
        "<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>"
        + mock_grist
        + "</head><body>"
        + spec["_html"]
        + "<script>"
        + spec["_js"]
        + "</script></body></html>"
    )
    html_file = tmp_path / "test_ma_synthese.html"
    html_file.write_text(test_html, encoding="utf-8")

    proc = subprocess.run(
        [chrome_bin, "--headless", "--no-sandbox", "--disable-gpu", "--dump-dom", f"file://{html_file}"],
        capture_output=True,
        text=True,
        timeout=20,
    )
    assert proc.returncode == 0, proc.stderr
    dom = proc.stdout
    rendered_dom = re.sub(r"<script\b[^>]*>.*?</script>", "", dom, flags=re.DOTALL)
    assert "Ma synthèse 2028 — Alice DUPONT" in rendered_dom
    assert "Récapitulatif mensuel 2028" in rendered_dom
    assert "2,5 j" in rendered_dom
    assert "1,5 j" in rendered_dom
    assert "Mercredi (journée)" in rendered_dom
    assert "12/07/2028 → 14/07/2028" in rendered_dom
    assert 'id="managerPickerWrap" class="manager-picker hidden"' in rendered_dom
    # Compatibilité mono-site : Brigade vide -> aucun badge vide
    assert 'class="pill pill-site"' not in rendered_dom
    for col_label in ["CA", "CAEX", "RTT", "JOP", "TP", "ASA", "MO", "TT_FLOT", "FORM"]:
        assert f"<th>{col_label}</th>" in rendered_dom, f"Colonne activée > 0 absente : {col_label}"
    for zero_label in ["CA-FRAC", "CAMA", "CET", "RC", "REC", "RJOP", "RHN", "JSOL", "CM", "CPAT", "ADOP", "ST", "DT", "JFT", "ASEN", "ASIE"]:
        assert f"<th>{zero_label}</th>" not in rendered_dom, f"Colonne à 0 ne doit pas apparaître : {zero_label}"
    assert "Sujétions week-end et fériés" not in rendered_dom
    assert "Astreintes" not in rendered_dom
    assert "<th>BTSA</th>" not in rendered_dom
    assert "Activité BTSA" not in rendered_dom


def test_ma_synthese_tout_a_zero_et_demande_en_attente(tmp_path):
    """Vérifie le message sobre si tous les compteurs valent 0, tout en gardant les demandes en attente."""
    chrome_bin = shutil.which("google-chrome") or shutil.which("chromium")
    if not chrome_bin:
        pytest.skip("Navigateur Chromium/Chrome introuvable.")

    spec = generer_widget_ma_synthese(
        agents_choices=["Alice DUPONT"],
        planning_table="Planning",
        synthese_table="Synthese",
    )
    mock_grist = """<script>
window.grist = {
  ready: function() {},
  docApi: {
    fetchTable: function(name) {
      if (name === "Agents") {
        return Promise.resolve({
          id: [1], Nom: ["Alice DUPONT"], Code: ["ADU"], Brigade: ["Site Nord"],
          Actif: [true], Est_Connecte: [true], Est_Encadrant: [false],
          Quotite_Travail: ["100 %"], Rythme_Actif: ["5 jours"]
        });
      }
      if (name === "Synthese") {
        return Promise.resolve({
          id: [10], Agent: ["Alice DUPONT"], Code_Agent: ["ADU"],
          CA: [0], CAEX: [0], CAMA: [0], FRAC: [0], CET: [0], Total_Conges: [0],
          RTT: [0], JOP: [0], RC: [0], REC: [0], RJOP: [0], RHN: [0], JSOL: [0], TP: [0],
          ASA: [0], MO: [0], CM: [0], CPAT: [0], ADOP: [0],
          ST: [0], DT: [0], JFT: [0], ASEN: [0], ASIE: [0],
          TT_FLOT: [0], FORM: [0]
        });
      }
      if (name === "Demandes_Periodes") {
        return Promise.resolve({
          id: [101], Agent: ["Alice DUPONT"],
          Date_Debut: [Date.UTC(2028, 7, 10) / 1000],
          Date_Fin: [Date.UTC(2028, 7, 11) / 1000],
          Creneau: ["Journée entière"], Motif: ["CA"], Statut_Validation: ["En attente"]
        });
      }
      return Promise.resolve({ id: [] });
    }
  }
};
</script>"""
    test_html = (
        "<!DOCTYPE html><html lang='fr'><head><meta charset='utf-8'>"
        + mock_grist + "</head><body>" + spec["_html"] + "<script>" + spec["_js"] + "</script></body></html>"
    )
    html_file = tmp_path / "test_ma_synthese_zero.html"
    html_file.write_text(test_html, encoding="utf-8")
    proc = subprocess.run(
        [chrome_bin, "--headless", "--no-sandbox", "--disable-gpu", "--dump-dom", f"file://{html_file}"],
        capture_output=True, text=True, timeout=20,
    )
    assert proc.returncode == 0, proc.stderr
    dom = proc.stdout
    assert 'id="emptyCountersCard" class="panel-card"' in dom
    assert "Aucun jour comptabilisé pour le moment." in dom
    assert 'id="cardsGrid" class="cards-grid hidden"' in dom
    assert 'id="monthlyPanel" class="panel-card hidden"' in dom
    assert 'id="pendingCard" class="panel-card"' in dom
    assert "10/08/2028 → 11/08/2028" in dom
    assert "Site Nord" in dom
