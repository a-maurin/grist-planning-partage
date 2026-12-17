# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Chargeur centralisé de configuration pour le planning partagé Grist.

Ordre de priorité :
1. Valeurs génériques de « config_local.example.py » ;
2. Surcharge par « config_local.py » si présent (sauf si GRIST_USE_EXAMPLE_CONFIG=1) ;
3. Fichier local « .env » (variables manquantes dans os.environ) et variables d'environnement.
"""

import importlib.util
import json
import os
import re
import unicodedata

_BASE_DIR = os.path.dirname(os.path.abspath(__file__))

TABLE_PLANNING = "Planning"
TABLE_SYNTHESE = "Synthese"
DOC_ID_PLACEHOLDER = "REMPLACER_PAR_ID_DOCUMENT"


def _charger_module_depuis_chemin(nom_module, chemin_fichier):
    """Charge un module Python à partir d'un chemin explicite."""
    spec = importlib.util.spec_from_file_location(nom_module, chemin_fichier)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


def slugifier_identifiant(texte, defaut="service"):
    """Normalise un libellé en identifiant ASCII sûr (minuscules et underscores)."""
    brut = unicodedata.normalize("NFKD", str(texte or "")).encode("ascii", "ignore").decode("ascii")
    propre = re.sub(r"[^a-zA-Z0-9]+", "_", brut).strip("_").lower()
    return propre or defaut


def cle_seuil_site(nom_site):
    """Retourne la clé Parametres normalisée pour le seuil d'effectif d'un site."""
    return f"seuil_effectif_site_{slugifier_identifiant(nom_site, 'site')}"


_exemple = _charger_module_depuis_chemin(
    "config_local_example", os.path.join(_BASE_DIR, "config_local.example.py")
)

_CLES_EXPORTEES = (
    "GRIST_API_URL",
    "GRIST_API_KEY",
    "ORG_ID",
    "WORKSPACE_NAME",
    "DOC_NAME",
    "DOC_ID",
    "DOC_URL",
    "SERVICE_NOM",
    "SERVICE_SLUG",
    "EMAIL_PLACEHOLDER",
    "PLANNING_ANNEE",
    "ZONE_VACANCES",
    "SITES_SERVICE",
    "SEUIL_ENCADRANTS_MIN",
    "SEUIL_AGENTS_HORS_ENCADRANTS_MIN",
    "SEUIL_PERMANENCE_WE",
    "VALIDATION_CONGES_ACTIVE",
    "AGENTS_INITIAUX",
    "INSERER_DONNEES_DEMO",
)


def _charger_dotenv(chemin_env):
    """Charge un fichier .env simple (KEY=VALUE) sans écraser os.environ."""
    if not os.path.exists(chemin_env):
        return
    with open(chemin_env, "r", encoding="utf-8") as fichier:
        for ligne in fichier:
            propre = ligne.strip()
            if not propre or propre.startswith("#") or "=" not in propre:
                continue
            cle, valeur = propre.split("=", 1)
            cle = cle.strip()
            if cle.startswith("export "):
                cle = cle[7:].strip()
            valeur = valeur.strip()
            if len(valeur) >= 2 and valeur[0] == valeur[-1] and valeur[0] in ("'", '"'):
                valeur = valeur[1:-1]
            if cle:
                os.environ.setdefault(cle, valeur)


_charger_dotenv(os.path.join(_BASE_DIR, ".env"))

_valeurs = {cle: getattr(_exemple, cle) for cle in _CLES_EXPORTEES}

if os.environ.get("GRIST_USE_EXAMPLE_CONFIG") != "1":
    try:
        import config_local as _local

        for cle in _CLES_EXPORTEES:
            if hasattr(_local, cle):
                _valeurs[cle] = getattr(_local, cle)
        if not hasattr(_local, "SEUIL_AGENTS_HORS_ENCADRANTS_MIN") and hasattr(_local, "SEUIL_EFFECTIF_GLOBAL"):
            _valeurs["SEUIL_AGENTS_HORS_ENCADRANTS_MIN"] = max(
                0, int(getattr(_local, "SEUIL_EFFECTIF_GLOBAL")) - int(_valeurs["SEUIL_ENCADRANTS_MIN"])
            )
    except ImportError:
        pass

if os.environ.get("GRIST_API_URL"):
    _valeurs["GRIST_API_URL"] = os.environ["GRIST_API_URL"]
if os.environ.get("GRIST_API_KEY"):
    _valeurs["GRIST_API_KEY"] = os.environ["GRIST_API_KEY"]
if os.environ.get("GRIST_DOC_ID"):
    _valeurs["DOC_ID"] = os.environ["GRIST_DOC_ID"]
if os.environ.get("GRIST_DOC_URL"):
    _valeurs["DOC_URL"] = os.environ["GRIST_DOC_URL"]
if os.environ.get("GRIST_ORG_ID"):
    org_env = os.environ["GRIST_ORG_ID"].strip()
    _valeurs["ORG_ID"] = int(org_env) if org_env.isdigit() else org_env
if os.environ.get("PLANNING_ANNEE"):
    annee_env = os.environ["PLANNING_ANNEE"].strip()
    if annee_env.isdigit():
        _valeurs["PLANNING_ANNEE"] = int(annee_env)

def normaliser_grist_api_url(url):
    """Normalise l'URL de l'API Grist en retirant les '/' finaux et en ajoutant '/api' si absent."""
    cleaned = str(url or "").strip().rstrip("/")
    if not cleaned:
        return ""
    if not cleaned.endswith("/api"):
        cleaned = f"{cleaned}/api"
    return cleaned


def verifier_reponse_grist(resp, contexte=""):
    """Affiche le corps renvoyé par l'API Grist en cas d'erreur HTTP avant de lever."""
    status = getattr(resp, "status_code", None)
    if isinstance(status, int) and status >= 400:
        corps = (getattr(resp, "text", "") or "").strip()
        prefixe = f"Erreur API Grist ({contexte}) " if contexte else "Erreur API Grist "
        print(f"{prefixe}[HTTP {status}] : {corps}")
    resp.raise_for_status()
    return resp


GRIST_API_URL = normaliser_grist_api_url(_valeurs["GRIST_API_URL"])
GRIST_API_KEY = _valeurs["GRIST_API_KEY"] or ""
ORG_ID = _valeurs["ORG_ID"]
WORKSPACE_NAME = _valeurs["WORKSPACE_NAME"]
DOC_NAME = _valeurs["DOC_NAME"]
DOC_ID = _valeurs["DOC_ID"]
DOC_URL = (_valeurs["DOC_URL"] or "").rstrip("/")
SERVICE_NOM = str(_valeurs["SERVICE_NOM"] or "Mon service").strip()
SERVICE_SLUG = slugifier_identifiant(_valeurs["SERVICE_SLUG"] or SERVICE_NOM, "service")
EMAIL_PLACEHOLDER = str(_valeurs["EMAIL_PLACEHOLDER"] or "prenom.nom@exemple.fr").strip()
PLANNING_ANNEE = int(_valeurs["PLANNING_ANNEE"])
ZONE_VACANCES = str(_valeurs["ZONE_VACANCES"] or "").strip()

def _normaliser_sites_service(sites_bruts):
    """Normalise SITES_SERVICE (chaînes ou dictionnaires) en liste de {'nom': ...}."""
    resultat = []
    for site in sites_bruts or []:
        if isinstance(site, dict):
            nom = str(site.get("nom", "")).strip()
        else:
            nom = str(site or "").strip()
        if nom:
            resultat.append({"nom": nom})
    return resultat


SITES_SERVICE = _normaliser_sites_service(_valeurs["SITES_SERVICE"])
SITES_NOMS = [site["nom"] for site in SITES_SERVICE]

SEUIL_ENCADRANTS_MIN = max(0, int(_valeurs["SEUIL_ENCADRANTS_MIN"]))
SEUIL_AGENTS_HORS_ENCADRANTS_MIN = max(0, int(_valeurs["SEUIL_AGENTS_HORS_ENCADRANTS_MIN"]))
SEUIL_EFFECTIF_GLOBAL = SEUIL_ENCADRANTS_MIN + SEUIL_AGENTS_HORS_ENCADRANTS_MIN
SEUIL_PERMANENCE_WE = max(0, int(_valeurs["SEUIL_PERMANENCE_WE"]))
VALIDATION_CONGES_ACTIVE = bool(_valeurs["VALIDATION_CONGES_ACTIVE"])
AGENTS_INITIAUX = list(_valeurs["AGENTS_INITIAUX"] or [])
INSERER_DONNEES_DEMO = bool(_valeurs["INSERER_DONNEES_DEMO"])

EXPORT_FILENAME = f"Planning_partage_{SERVICE_SLUG}_{PLANNING_ANNEE}.xlsx"
APPDATA_DIR_NAME = f"Grist_Planning_{SERVICE_SLUG}"


def get_grist_credentials():
    """Retourne le couple (api_url, api_key) depuis l'environnement, .env ou config_local.py."""
    api_url = normaliser_grist_api_url(os.environ.get("GRIST_API_URL") or GRIST_API_URL)
    api_key = os.environ.get("GRIST_API_KEY") or GRIST_API_KEY
    if api_url and api_key:
        return api_url, api_key

    config_paths = [
        os.path.expanduser("~/.gemini/config/mcp_config.json"),
        os.path.expanduser("~/.gemini/antigravity/mcp_config.json"),
        os.path.expanduser("~/.gemini/antigravity-ide/mcp_config.json"),
    ]
    for cp in config_paths:
        if os.path.exists(cp):
            try:
                with open(cp, "r", encoding="utf-8") as fichier:
                    cfg = json.load(fichier)
                env = cfg.get("mcpServers", {}).get("grist", {}).get("env", {})
                if env.get("GRIST_API_URL") and env.get("GRIST_API_KEY"):
                    return normaliser_grist_api_url(env["GRIST_API_URL"]), env["GRIST_API_KEY"]
            except Exception:
                pass

    raise RuntimeError(
        "Identifiants Grist introuvables. Renseignez GRIST_API_URL et GRIST_API_KEY "
        "dans .env, config_local.py ou vos variables d'environnement."
    )
