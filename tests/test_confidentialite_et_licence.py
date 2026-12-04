# -*- coding: utf-8 -*-
"""
Tests automatisés de confidentialité, de neutralité et de conformité de licence.

Ce module ne contient aucune donnée nominative tierce ni identifiant de production ;
il applique exclusivement des contrôles structurels et génériques sur le dépôt.
"""

import os
import re
import sys

ROOT_DIR = os.path.abspath(os.path.join(os.path.dirname(__file__), ".."))
if ROOT_DIR not in sys.path:
    sys.path.insert(0, ROOT_DIR)

SPDX_COPYRIGHT = "# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>"
SPDX_LICENSE = "# SPDX-License-Identifier: GPL-3.0-or-later"
AUTHOR_NAME = "Aguirre MAURIN"
AUTHOR_EMAIL = "aguirre.maurin@ofb.gouv.fr"
UI_ATTRIBUTION_LINE = "Planning partagé — Aguirre MAURIN — Licence GNU GPL v3"

SKIP_DIRS = {".git", "__pycache__", ".pytest_cache", ".venv", "venv", "env", "build", "dist"}

FORBIDDEN_EXTENSIONS = {".xlsx", ".xltx", ".exe", ".zip", ".grist", ".sqlite", ".sqlite3", ".log", ".pem", ".key"}
FORBIDDEN_FILENAMES = {"config_local.py", ".env", "CHECKLIST_PUBLICATION.md"}

# Fichiers techniques ou d'exemple ne devant jamais recevoir d'en-tête SPDX ni d'attribution auteur
NON_METIER_PYTHON = {
    "config_local.example.py",
    "widgets/__init__.py",
}


def _iter_repo_files():
    """Parcourt tous les fichiers présents dans le dépôt (hors répertoires techniques)."""
    for dirpath, dirnames, filenames in os.walk(ROOT_DIR):
        dirnames[:] = [d for d in sorted(dirnames) if d not in SKIP_DIRS]
        for filename in sorted(filenames):
            full_path = os.path.join(dirpath, filename)
            rel_path = os.path.relpath(full_path, ROOT_DIR).replace(os.sep, "/")
            yield rel_path, full_path


def _is_metier_python(rel_path):
    """Indique si un fichier .py fait partie du code métier devant porter l'en-tête SPDX."""
    if not rel_path.endswith(".py"):
        return False
    if rel_path.startswith("tests/") or rel_path in NON_METIER_PYTHON:
        return False
    return True


def test_license_is_verbatim_gplv3():
    """Vérifie que LICENSE contient le texte intégral non modifié de la GNU GPL v3 (FSF)."""
    license_path = os.path.join(ROOT_DIR, "LICENSE")
    assert os.path.isfile(license_path), "Le fichier LICENSE est absent."
    with open(license_path, "r", encoding="utf-8") as fichier:
        lines = fichier.read().splitlines()

    assert len(lines) == 674, f"LICENSE doit contenir exactement 674 lignes FSF (trouvé {len(lines)})."
    assert lines[0].strip() == "GNU GENERAL PUBLIC LICENSE"
    assert lines[1].strip() == "Version 3, 29 June 2007"
    assert "Free Software Foundation" in lines[3]
    assert "Aguirre" not in "\n".join(lines), "LICENSE ne doit contenir aucun ajout personnalisé."


def test_notice_contains_attribution_and_section_7b():
    """Vérifie que NOTICE porte l'attribution et la clause additionnelle section 7(b)."""
    notice_path = os.path.join(ROOT_DIR, "NOTICE")
    assert os.path.isfile(notice_path), "Le fichier NOTICE est absent."
    content = open(notice_path, "r", encoding="utf-8").read()

    assert AUTHOR_NAME in content
    assert AUTHOR_EMAIL in content
    assert "GPL-3.0-or-later" in content
    assert "7(b)" in content
    assert UI_ATTRIBUTION_LINE in content


def test_no_forbidden_binaries_or_local_files():
    """Vérifie l'absence de fichiers locaux sensibles ou binaires interdits."""
    violations = []
    for rel_path, _ in _iter_repo_files():
        basename = os.path.basename(rel_path)
        _, ext = os.path.splitext(basename.lower())
        if basename in FORBIDDEN_FILENAMES or basename.startswith(".env.") or ext in FORBIDDEN_EXTENSIONS:
            violations.append(rel_path)
    assert not violations, f"Fichiers interdits détectés dans le dépôt : {violations}"


def test_spdx_headers_only_on_business_python_files():
    """Vérifie l'en-tête SPDX sur 2 lignes uniquement sur les fichiers .py métier."""
    for rel_path, full_path in _iter_repo_files():
        if not rel_path.endswith(".py") or rel_path == "tests/test_confidentialite_et_licence.py":
            continue
        lines = open(full_path, "r", encoding="utf-8").read().splitlines()
        if _is_metier_python(rel_path):
            assert len(lines) >= 2, f"Fichier métier trop court : {rel_path}"
            assert lines[0] == SPDX_COPYRIGHT, f"Ligne 1 SPDX manquante ou incorrecte dans {rel_path}"
            assert lines[1] == SPDX_LICENSE, f"Ligne 2 SPDX manquante ou incorrecte dans {rel_path}"
        else:
            joined = "\n".join(lines)
            assert "SPDX-FileCopyrightText" not in joined, f"En-tête SPDX interdit dans {rel_path}"
            assert "SPDX-License-Identifier" not in joined, f"En-tête SPDX interdit dans {rel_path}"


def test_strict_author_attribution_scope_and_no_other_ofb_emails():
    """Garantit le périmètre strict d'attribution auteur et l'absence de tout autre courriel @ofb.gouv.fr."""
    email_ofb_rx = re.compile(r"[a-zA-Z0-9._%+-]+@ofb\.gouv\.fr", re.IGNORECASE)
    author_rx = re.compile(r"aguirre\s+maurin", re.IGNORECASE)

    for rel_path, full_path in _iter_repo_files():
        if rel_path == "tests/test_confidentialite_et_licence.py":
            continue
        try:
            content = open(full_path, "r", encoding="utf-8").read()
        except UnicodeDecodeError:
            continue

        # 1. Aucune adresse @ofb.gouv.fr autre que celle de l'auteur
        ofb_emails = email_ofb_rx.findall(content)
        unauthorized_emails = [e for e in ofb_emails if e.lower() != AUTHOR_EMAIL.lower()]
        assert not unauthorized_emails, f"Adresse(s) @ofb.gouv.fr non autorisée(s) dans {rel_path} : {unauthorized_emails}"

        # 2. Périmètre strict des mentions de l'auteur et de son courriel
        lines = content.splitlines()
        for idx, line in enumerate(lines, 1):
            has_author = bool(author_rx.search(line))
            has_email = AUTHOR_EMAIL.lower() in line.lower()
            if not (has_author or has_email):
                continue

            if rel_path in ("NOTICE", "README.md"):
                continue
            if _is_metier_python(rel_path) and idx == 1 and line == SPDX_COPYRIGHT:
                continue
            if rel_path == "widgets/formule_aide_legende.py" and UI_ATTRIBUTION_LINE in line and not has_email:
                continue

            raise AssertionError(
                f"Mention auteur hors périmètre légal autorisé dans {rel_path}:{idx} -> {line.strip()}"
            )


def test_example_config_is_neutral_and_loadable(monkeypatch):
    """Vérifie que config_local.example.py ne contient aucun secret et se charge proprement."""
    monkeypatch.setenv("GRIST_USE_EXAMPLE_CONFIG", "1")
    monkeypatch.delenv("GRIST_API_KEY", raising=False)
    monkeypatch.delenv("GRIST_DOC_ID", raising=False)

    import importlib
    import config

    importlib.reload(config)

    assert config.GRIST_API_KEY == ""
    assert config.DOC_ID == config.DOC_ID_PLACEHOLDER
    assert config.TABLE_PLANNING == "Planning"
    assert config.TABLE_SYNTHESE == "Synthese"
    assert config.SERVICE_NOM == "Mon service"
    assert config.SERVICE_SLUG == "mon_service"
    assert config.SITES_NOMS == ["Site Nord", "Site Sud"]
    assert config.EXPORT_FILENAME == f"Planning_partage_mon_service_{config.PLANNING_ANNEE}.xlsx"
    assert config.APPDATA_DIR_NAME == "Grist_Planning_mon_service"
    assert len(config.AGENTS_INITIAUX) >= 3
    for agent in config.AGENTS_INITIAUX:
        assert agent["Email"].endswith("@exemple.fr")


def test_aide_legende_ui_attribution_when_present():
    """Vérifie la présence de la ligne d'attribution GPL v3 dans Aide et légende dès le Lot 3."""
    aide_path = os.path.join(ROOT_DIR, "widgets", "formule_aide_legende.py")
    if not os.path.exists(aide_path):
        return
    content = open(aide_path, "r", encoding="utf-8").read()
    assert UI_ATTRIBUTION_LINE in content


def test_neutralite_et_absence_references_internes():
    """Vérifie l'absence totale de références internes ou millésimes figés dans le code et le base64 de synthèse."""
    import base64

    interdits = (
        "SD21",
        "Dijon",
        "Montbard",
        "Planning_2027",
        "Synthese_2027",
        "configurer_semainier_et_espace",
        "configurer_droits_grist",
    )
    for rel_path, full_path in _iter_repo_files():
        if rel_path.startswith("tests/"):
            continue
        if not rel_path.endswith((".py", ".md", ".txt")):
            continue
        content = open(full_path, "r", encoding="utf-8").read()
        for mot in interdits:
            assert mot not in content, f"Référence interne interdite ({mot}) dans {rel_path}"

    # Vérification spécifique du template base64 décodé de widgets/formule_synthese_html.py
    from widgets.formule_synthese_html import FORMULE_SYNTHESE_HTML

    m = re.search(r"base64\.b64decode\(['\"]([A-Za-z0-9+/=]+)['\"]\)", FORMULE_SYNTHESE_HTML)
    assert m is not None
    tpl_html = base64.b64decode(m.group(1)).decode("utf-8")
    for mot in interdits + ("2027",):
        assert mot not in tpl_html, f"Référence interdite ({mot}) dans le template base64 de synthèse"
