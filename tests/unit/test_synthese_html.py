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
    """Vérifie que le code Python compile sans erreur et ne contient aucun motif WAF interdit."""
    indented = "\n".join("    " + line for line in FORMULE_SYNTHESE_HTML.splitlines())
    tree = ast.parse("def _grist_formula():\n" + indented)
    assert tree is not None
    for motif_interdit in ("<", "getattr(", "<!DOCTYPE", "<!--", "<script"):
        assert motif_interdit not in FORMULE_SYNTHESE_HTML, f"Motif interdit trouvé : {motif_interdit}"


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
        SimpleNamespace(Agent="Alice DUPONT", Code_Agent="ADU", CA=5, TT_FLOT=10),
        SimpleNamespace(Agent="Bob MARTIN", Code_Agent="BMA", CA=3, TT_FLOT=4),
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
        SimpleNamespace(Agent="Alice DUPONT", Code_Agent="ADU", CA=5, RTT=2, TT_FLOT=10, FORM=1),
        SimpleNamespace(Agent="Bob MARTIN", Code_Agent="BMA", CA=3, RTT=1, TT_FLOT=0, FORM=2),
    ]
    params = [
        SimpleNamespace(Code="CA", Afficher_Synthese=True),
        SimpleNamespace(Code="RTT", Afficher_Synthese=False),
        SimpleNamespace(Code="TT_FLOT", Afficher_Synthese=True),
        SimpleNamespace(Code="FORM", Afficher_Synthese=False),
    ]
    html = _eval_synthese(agents, syn, parametres_synthese=params)
    assert 'data-filter="Site Nord"' in html
    assert 'data-filter="Site Sud"' in html
    assert 'title="Congés annuels"' in html
    assert 'title="Télétravail Flottant"' in html
    assert 'title="RTT"' not in html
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
    for col_id in ("d-caex", "d-cama", "d-frac", "d-cet", "d-rtt", "d-rec", "d-rjop", "d-rhn", "d-jsol", "d-mo", "d-cm", "d-cpat", "d-adop", "d-ttflot", "d-pap", "d-total-pap"):
        assert col_id in tpl


def test_formule_synthese_colonne_pap_complete():
    """Vérifie la présence de PAP dans l'en-tête, le corps, le pied de tableau et le tiroir latéral."""
    agents = [
        SimpleNamespace(
            Nom="Alice DUPONT", Code="ADU", Initiales="AD", Brigade="Site Nord",
            Quotite_Travail="100 %", Ordre_Affichage=1, Actif=True,
            Rythme_Actif="5 jours", Jour_JOP_Actif="", Demi_Jour_JOP_Actif="", Date_Premier_JOP_Actif=None,
        ),
    ]
    syn = [
        SimpleNamespace(Agent="Alice DUPONT", Code_Agent="ADU", CA=2, PAP=1),
    ]
    params_on = [SimpleNamespace(Code="PAP", Afficher_Synthese=True)]
    html_on = _eval_synthese(agents, syn, parametres_synthese=params_on)
    assert 'class="grp-pap"' in html_on
    assert 'title="Prêt à partir (PAP)"' in html_on
    assert 'class="val-highlight hl-pap">1</span>' in html_on
    assert 'data-col-key="PAP" data-hl-cls="hl-pap"' in html_on
    assert 'id="d-pap"' in html_on
    assert 'id="d-total-pap"' in html_on
    assert '&quot;PAP&quot;: 1.0' in html_on

    params_off = [SimpleNamespace(Code="PAP", Afficher_Synthese=False)]
    html_off = _eval_synthese(agents, syn, parametres_synthese=params_off)
    assert 'title="Prêt à partir (PAP)"' not in html_off
    assert 'data-col-key="PAP"' not in html_off


def _toutes_formules_grist_depot():
    import configurer_colonnes as cc
    from widgets.formule_aide_legende import FORMULE_AIDE_LEGENDE_HTML
    from widgets.formule_infobulles import (
        FORMULE_PLANNING_COLLECTIF,
        FORMULE_SITUATION_JOUR_HTML,
    )
    from widgets.formule_semainier import FORMULE_SEMAINIER_HTML
    from widgets.formule_synthese_html import FORMULE_ACCUEIL_GESTIONNAIRES_HTML

    return {
        "FORMULE_SYNTHESE_HTML": FORMULE_SYNTHESE_HTML,
        "FORMULE_ACCUEIL_GESTIONNAIRES_HTML": FORMULE_ACCUEIL_GESTIONNAIRES_HTML,
        "FORMULE_ETAT_AGENTS": cc.FORMULE_ETAT_AGENTS,
        "FORMULE_HELPER_COMPTEURS": cc.FORMULE_HELPER_COMPTEURS,
        "FORMULE_REFERENTIEL_COMPTE_ABSENT": cc.FORMULE_REFERENTIEL_COMPTE_ABSENT,
        "FORMULE_EFFECTIFS_PRESENTS": cc.FORMULE_EFFECTIFS_PRESENTS,
        "FORMULE_EFFECTIFS_PRESENTS_ENCADRANTS": cc.FORMULE_EFFECTIFS_PRESENTS_ENCADRANTS,
        "FORMULE_EFFECTIFS_PRESENTS_HORS_ENCADRANTS": cc.FORMULE_EFFECTIFS_PRESENTS_HORS_ENCADRANTS,
        "FORMULE_EFFECTIFS_PAR_SITE": cc.FORMULE_EFFECTIFS_PAR_SITE,
        "FORMULE_ALERTE_EFFECTIFS": cc.FORMULE_ALERTE_EFFECTIFS,
        "FORMULE_PLANNING_AGENTS_PAP": cc.FORMULE_PLANNING_AGENTS_PAP,
        "FORMULE_OPERATIONS": cc.FORMULE_OPERATIONS,
        "FORMULE_STATUT_VALIDATION": cc.FORMULE_STATUT_VALIDATION,
        "FORMULE_TYPE_DEMANDE": cc.FORMULE_TYPE_DEMANDE,
        "FORMULE_ALERTE_CONTROLE": cc.FORMULE_ALERTE_CONTROLE,
        "FORMULE_DECIDE_PAR": cc.FORMULE_DECIDE_PAR,
        "FORMULE_AUTEUR_SAISIE": cc.FORMULE_AUTEUR_SAISIE,
        "FORMULE_PLANNING_COLLECTIF": FORMULE_PLANNING_COLLECTIF,
        "FORMULE_SITUATION_JOUR_HTML": FORMULE_SITUATION_JOUR_HTML,
        "FORMULE_SEMAINIER_HTML": FORMULE_SEMAINIER_HTML,
        "FORMULE_AIDE_LEGENDE_HTML": FORMULE_AIDE_LEGENDE_HTML,
        "SYNTHESE_COMPTEUR_CAEX": 'import json\nreturn json.loads($gristHelper_Compteurs).get("CAEX", 0) if $gristHelper_Compteurs else 0',
    }


def test_formules_grist_aucune_assignation_rec():
    """Vérifie par analyse AST qu'aucune formule Grist ne lie la variable réservée rec."""
    import ast
    import re

    erreurs = []
    for nom, code in _toutes_formules_grist_depot().items():
        sanitized = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", r"__grist_\1", code)
        indented = "\n".join("    " + line for line in sanitized.splitlines())
        tree = ast.parse("def _grist_formula():\n" + indented)
        for node in ast.walk(tree):
            if isinstance(node, ast.Name) and node.id == "rec" and isinstance(node.ctx, (ast.Store, ast.Del)):
                erreurs.append(f"{nom} (ligne {getattr(node, 'lineno', 0) - 1}) : Name(Store/Del)")
            elif isinstance(node, ast.arg) and node.arg == "rec":
                erreurs.append(f"{nom} (ligne {getattr(node, 'lineno', 0) - 1}) : arg")
            elif isinstance(node, ast.ExceptHandler) and node.name == "rec":
                erreurs.append(f"{nom} (ligne {getattr(node, 'lineno', 0) - 1}) : except")
            elif isinstance(node, ast.alias) and node.asname == "rec":
                erreurs.append(f"{nom} (ligne {getattr(node, 'lineno', 0) - 1}) : import as")
            elif isinstance(node, (ast.FunctionDef, ast.AsyncFunctionDef, ast.ClassDef)) and node.name == "rec":
                erreurs.append(f"{nom} (ligne {getattr(node, 'lineno', 0) - 1}) : def/class")

    assert not erreurs, "Liaison interdite de la variable réservée Grist 'rec' : " + "; ".join(erreurs)


def test_formules_grist_aucun_import_manquant():
    """Vérifie par analyse AST qu'aucune formule Grist n'utilise un module standard sans l'importer."""
    import ast
    import re

    std_mods = {"json", "re", "datetime", "math", "collections", "html", "base64", "zlib", "itertools", "functools"}
    erreurs = []
    for nom, code in _toutes_formules_grist_depot().items():
        sanitized = re.sub(r"\$([A-Za-z_][A-Za-z0-9_]*)", r"__grist_\1", code)
        indented = "\n".join("    " + line for line in sanitized.splitlines())
        tree = ast.parse("def _grist_formula():\n" + indented)
        bound = set()
        used_mods = set()
        for node in ast.walk(tree):
            if isinstance(node, ast.Import):
                for alias in node.names:
                    bound.add(alias.asname or alias.name.split(".")[0])
            elif isinstance(node, ast.ImportFrom) and node.module:
                for alias in node.names:
                    bound.add(alias.asname or alias.name)
            elif isinstance(node, ast.Name) and isinstance(node.ctx, ast.Store):
                bound.add(node.id)
            elif isinstance(node, ast.arg):
                bound.add(node.arg)
            elif isinstance(node, ast.Attribute) and isinstance(node.value, ast.Name):
                if node.value.id in std_mods:
                    used_mods.add(node.value.id)
        manquants = sorted(used_mods - bound)
        if manquants:
            erreurs.append(f"{nom} : {manquants}")

    assert not erreurs, "Modules utilisés sans import explicite : " + "; ".join(erreurs)
