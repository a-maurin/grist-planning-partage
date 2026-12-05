# -*- coding: utf-8 -*-
"""
Tests unitaires pour la formule du widget de synthèse annuelle (Acces_Gestionnaires.Synthese_Html).
Vérifie la syntaxe Python, l'absence de chevrons bruts (anti-WAF), la conformité DOMPurify,
la neutralité du template base64, la compatibilité mono-site et le filtrage Parametres_Synthese.
"""

import ast
import base64
import datetime
import os
import re
import sys
from types import SimpleNamespace

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(os.path.abspath(__file__)))))
from widgets.formule_synthese_html import FORMULE_SYNTHESE_HTML


class _Table:
    def __init__(self, rows):
        self._rows = list(rows)
        self.all = list(rows)

    def lookupRecords(self, **kwargs):
        return [r for r in self._rows if all(getattr(r, k, None) == v for k, v in kwargs.items())]

    def lookupOne(self, **kwargs):
        res = self.lookupRecords(**kwargs)
        return res[0] if res else None


def _eval_synthese(agents, synthese_rows, planning_rows=None, parametres_synthese=None):
    ns = {
        "Agents": _Table(agents),
        "Synthese": _Table(synthese_rows),
        "Planning": _Table(planning_rows or [SimpleNamespace(Date=datetime.date(2028, 1, 1))]),
    }
    if parametres_synthese is not None:
        ns["Parametres_Synthese"] = _Table(parametres_synthese)
    wrapped = "def _eval():\n" + "\n".join("    " + line for line in FORMULE_SYNTHESE_HTML.splitlines()) + "\n"
    exec(compile(wrapped, "<FORMULE_SYNTHESE_HTML>", "exec"), ns)
    return ns["_eval"]()


def test_formule_synthese_syntaxe_python_et_anti_waf():
    """Vérifie que le code Python compile sans erreur et ne contient aucun chevron < brut (anti-WAF)."""
    indented = "\n".join("    " + line for line in FORMULE_SYNTHESE_HTML.splitlines())
    tree = ast.parse("def _grist_formula():\n" + indented)
    assert tree is not None
    assert "<" not in FORMULE_SYNTHESE_HTML


def test_formule_synthese_conformite_dompurify_et_neutralite_template():
    """Vérifie DOMPurify dans le JS et l'absence de toute référence interne ou millésime figé dans le base64."""
    m = re.search(r"base64\.b64decode\(['\"]([A-Za-z0-9+/=]+)['\"]\)", FORMULE_SYNTHESE_HTML)
    assert m is not None, "Template base64 introuvable dans la formule."

    template_html = base64.b64decode(m.group(1)).decode("utf-8")
    for interdit in ("SD21", "Dijon", "Montbard", "2027", "Synthese_2027", "Planning_2027"):
        assert interdit not in template_html, f"Référence interdite dans le template base64 : {interdit}"

    sm = re.search(r"<script>(.*?)</script>", template_html, re.DOTALL)
    assert sm is not None, "Bloc script introuvable dans le template."
    js_source = sm.group(1)

    for balise in ("<span", "</span>", "<tr", "</tr>", "<td", "</td>", "<div", "</div>"):
        assert balise not in js_source

    assert "document.createElement" in js_source
    assert "textContent" in js_source
    assert "appendChild" in js_source
    assert 'id="search-input"' in template_html
    assert 'id="drawer"' in template_html


def test_synthese_annuelle_mono_site_sans_filtre_ni_badge_vide():
    """En configuration mono-site (Brigade vide), aucune barre de filtre ni badge vide n'est générée."""
    agents = [
        SimpleNamespace(
            Nom="Alice DUPONT", Code="ADU", Initiales="AD", Brigade="",
            Quotite_Travail="100 %", Ordre_Affichage=1, Actif=True,
            Rythme_Actif="5 jours", Jour_JOP_Actif="", Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
        ),
        SimpleNamespace(
            Nom="Bob MARTIN", Code="BMA", Initiales="BM", Brigade="",
            Quotite_Travail="80 %", Ordre_Affichage=2, Actif=True,
            Rythme_Actif="5 jours", Jour_JOP_Actif="", Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
        ),
    ]
    syn = [
        SimpleNamespace(Agent="Alice DUPONT", Code_Agent="ADU", CA=5, JTEL=10),
        SimpleNamespace(Agent="Bob MARTIN", Code_Agent="BMA", CA=3, JTEL=4),
    ]
    html = _eval_synthese(agents, syn)
    assert "Synthèse annuelle 2028" in html
    assert 'class="filter-group"' not in html
    assert 'class="badge-brigade' not in html
    assert "Alice DUPONT" in html
    assert "Bob MARTIN" in html


def test_synthese_annuelle_multi_sites_et_filtrage_parametres_synthese():
    """En multi-sites, génère les boutons d'implantation dynamiquement et filtre les colonnes via Parametres_Synthese."""
    agents = [
        SimpleNamespace(
            Nom="Alice DUPONT", Code="ADU", Initiales="AD", Brigade="Site Nord",
            Quotite_Travail="100 %", Ordre_Affichage=1, Actif=True,
            Rythme_Actif="5 jours", Jour_JOP_Actif="", Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
        ),
        SimpleNamespace(
            Nom="Bob MARTIN", Code="BMA", Initiales="BM", Brigade="Site Sud",
            Quotite_Travail="100 %", Ordre_Affichage=2, Actif=True,
            Rythme_Actif="5 jours", Jour_JOP_Actif="", Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
        ),
    ]
    syn = [
        SimpleNamespace(Agent="Alice DUPONT", Code_Agent="ADU", CA=5, RT=2, JTEL=10, FORM=1),
        SimpleNamespace(Agent="Bob MARTIN", Code_Agent="BMA", CA=3, RT=1, JTEL=0, FORM=2),
    ]
    params = [
        SimpleNamespace(Code="CA", Afficher_Synthese=True),
        SimpleNamespace(Code="RT", Afficher_Synthese=False),
        SimpleNamespace(Code="JTEL", Afficher_Synthese=True),
        SimpleNamespace(Code="FORM", Afficher_Synthese=False),
    ]
    html = _eval_synthese(agents, syn, parametres_synthese=params)
    assert 'data-filter="Site Nord"' in html
    assert 'data-filter="Site Sud"' in html
    assert 'title="Congé Annuel"' in html
    assert 'title="Télétravail"' in html
    assert 'title="Congé RTT"' not in html
    assert 'title="Formation reçue"' not in html
    assert "BTSA" not in html


def test_synthese_template_base64_neutre_et_sans_btsa():
    import base64
    import re

    m = re.search(r"base64\.b64decode\('([^']+)'\)", FORMULE_SYNTHESE_HTML)
    assert m is not None
    tpl = base64.b64decode(m.group(1)).decode("utf-8")
    assert "btsa" not in tpl.lower()
    for terme_interne in ("SD21", "Dijon", "Montbard", "2027", "Synthese_2027", "Planning_2027"):
        assert terme_interne not in tpl
