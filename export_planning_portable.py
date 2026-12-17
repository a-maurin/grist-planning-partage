# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Exporteur portable et autonome du planning partagé (mode console).

Ce programme est conçu pour être compilé en exécutable Windows (.exe) autonome (< 10 Mo).
Au premier lancement sur le poste de travail de l'encadrant, il demande en console l'adresse
Grist, l'identifiant du document, l'année du planning et la clé API Grist personnelle, la
valide en direct, puis l'enregistre chiffrée via Windows DPAPI dans le profil (%APPDATA%).
Aux lancements suivants, il extrait les données directement, dépose le classeur Excel à côté
de l'exécutable et l'ouvre dans Excel.
"""

import base64
import ctypes
import datetime
import getpass
import json
import os
import re
import shutil
import subprocess
import sys
import traceback

try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass
import requests

import export_planning_partage as epp
from export_planning_partage import (
    GristAuthError,
    create_planning_partage_final,
    load_absence_rules_from_grist,
    load_data_from_grist,
    load_pending_demands_from_grist,
    load_vacances_from_grist,
)
from config import (
    APPDATA_DIR_NAME,
    DOC_ID,
    DOC_ID_PLACEHOLDER,
    EXPORT_FILENAME,
    GRIST_API_URL,
    PLANNING_ANNEE,
    SERVICE_NOM,
    normaliser_grist_api_url,
)

DEFAULT_GRIST_URL = GRIST_API_URL or "https://grist.exemple.fr/api"
DEFAULT_FILENAME = EXPORT_FILENAME
DEFAULT_PLANNING_YEAR = PLANNING_ANNEE
MIN_PLANNING_YEAR = 2025
MAX_PLANNING_YEAR = 2099
CRYPTPROTECT_UI_FORBIDDEN = 0x1
REQUEST_TIMEOUT = 20


class _DATA_BLOB(ctypes.Structure):
    """Structure Windows DATA_BLOB pour les appels DPAPI."""

    _fields_ = [
        ("cbData", ctypes.c_uint32),
        ("pbData", ctypes.POINTER(ctypes.c_char)),
    ]


def _get_dpapi_dlls():
    """Retourne les bibliothèques Windows crypt32 et kernel32 pour DPAPI."""
    if sys.platform != "win32":
        raise RuntimeError("DPAPI n'est disponible que sous Windows.")
    return ctypes.windll.crypt32, ctypes.windll.kernel32


def dpapi_protect(secret_text):
    """Chiffre une chaîne via Windows DPAPI (CryptProtectData) et retourne du base64."""
    crypt32, kernel32 = _get_dpapi_dlls()
    raw_bytes = str(secret_text).encode("utf-8")
    buf_in = ctypes.create_string_buffer(raw_bytes, len(raw_bytes))
    blob_in = _DATA_BLOB(len(raw_bytes), ctypes.cast(buf_in, ctypes.POINTER(ctypes.c_char)))
    blob_out = _DATA_BLOB()

    if not crypt32.CryptProtectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(blob_out),
    ):
        raise OSError("Échec du chiffrement DPAPI (CryptProtectData).")

    try:
        protected_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        return base64.b64encode(protected_bytes).decode("ascii")
    finally:
        if blob_out.pbData:
            kernel32.LocalFree(blob_out.pbData)


def dpapi_unprotect(encoded_b64):
    """Déchiffre une chaîne base64 protégée par Windows DPAPI (CryptUnprotectData)."""
    crypt32, kernel32 = _get_dpapi_dlls()
    protected_bytes = base64.b64decode(str(encoded_b64).encode("ascii"))
    buf_in = ctypes.create_string_buffer(protected_bytes, len(protected_bytes))
    blob_in = _DATA_BLOB(len(protected_bytes), ctypes.cast(buf_in, ctypes.POINTER(ctypes.c_char)))
    blob_out = _DATA_BLOB()

    if not crypt32.CryptUnprotectData(
        ctypes.byref(blob_in),
        None,
        None,
        None,
        None,
        CRYPTPROTECT_UI_FORBIDDEN,
        ctypes.byref(blob_out),
    ):
        raise OSError("Échec du déchiffrement DPAPI (CryptUnprotectData).")

    try:
        plain_bytes = ctypes.string_at(blob_out.pbData, blob_out.cbData)
        return plain_bytes.decode("utf-8")
    finally:
        if blob_out.pbData:
            kernel32.LocalFree(blob_out.pbData)


def _get_default_grist_url():
    """Résout dynamiquement l'URL de l'API Grist."""
    return normaliser_grist_api_url(os.environ.get("GRIST_API_URL") or DEFAULT_GRIST_URL)


def _get_active_doc_id():
    """Résout dynamiquement l'identifiant du document Grist."""
    return str(os.environ.get("GRIST_DOC_ID") or DOC_ID).strip()


def validate_planning_year(raw_value):
    """Valide un millésime saisi sur 4 chiffres (2025 à 2099)."""
    cleaned = str(raw_value or "").strip()
    if not re.fullmatch(r"\d{4}", cleaned):
        raise ValueError("Veuillez saisir une année valide sur 4 chiffres (entre 2025 et 2099).")
    year_int = int(cleaned)
    if not (MIN_PLANNING_YEAR <= year_int <= MAX_PLANNING_YEAR):
        raise ValueError("Veuillez saisir une année valide sur 4 chiffres (entre 2025 et 2099).")
    return year_int


def log_error_to_file(error_text):
    """Enregistre le rapport d'anomalie dans journal_export.log."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"\n{'='*70}\n[{timestamp}] Incident d'exécution :\n{error_text}\n"
    target_paths = [
        os.path.join(get_app_dir(), "journal_export.log"),
        os.path.join(os.path.expanduser("~"), "journal_export.log"),
    ]
    for p in target_paths:
        try:
            with open(p, "a", encoding="utf-8") as f:
                f.write(entry)
            return p
        except Exception:
            continue
    return None


def _is_interactive_stdin():
    """Indique si l'entrée standard est interactive (évite tout blocage sous pytest)."""
    try:
        return bool(getattr(sys.stdin, "isatty", lambda: False)())
    except Exception:
        return False


def pause_before_exit(message="Appuyez sur Entrée pour fermer cette fenêtre...", interactive=None):
    """Met la console en pause avant fermeture uniquement en session interactive."""
    should_pause = _is_interactive_stdin() if interactive is None else bool(interactive)
    if not should_pause:
        return
    try:
        input(f"\n{message}")
    except (EOFError, KeyboardInterrupt):
        pass


def show_console_error(title, message, pause=True, interactive=None):
    """Affiche une erreur lisible dans la console et met en pause si interactif."""
    print(f"\n[ERREUR] {title}")
    print(message)
    if pause:
        pause_before_exit(interactive=interactive)


def get_app_dir():
    """Retourne le dossier où réside l'exécutable ou le script."""
    if getattr(sys, "frozen", False):
        return os.path.dirname(os.path.abspath(sys.executable))
    return os.path.dirname(os.path.abspath(__file__))


def _get_windows_known_folders():
    """Résout les dossiers Bureau et Documents redirigés sous Windows via SHGetFolderPathW."""
    folders = []
    if sys.platform != "win32":
        return folders
    try:
        from ctypes import wintypes
        CSIDL_DESKTOPDIRECTORY = 0x0010
        CSIDL_PERSONAL = 0x0005
        SHGFP_TYPE_CURRENT = 0
        buf = ctypes.create_unicode_buffer(wintypes.MAX_PATH)
        for csidl in (CSIDL_DESKTOPDIRECTORY, CSIDL_PERSONAL):
            if ctypes.windll.shell32.SHGetFolderPathW(0, csidl, 0, SHGFP_TYPE_CURRENT, buf) == 0:
                if buf.value:
                    folders.append(buf.value)
    except Exception:
        pass
    return folders


def get_target_directory():
    """Retourne le dossier de sauvegarde Excel avec repli sur Bureau/Documents si lecture seule."""
    app_dir = get_app_dir()
    test_path = os.path.join(app_dir, f".write_test_{os.getpid()}")
    try:
        with open(test_path, "w", encoding="utf-8") as f:
            f.write("test")
        os.remove(test_path)
        return app_dir
    except Exception:
        pass

    home = os.path.expanduser("~")
    candidates = list(_get_windows_known_folders())
    for env_var in ("OneDrive", "OneDriveCommercial"):
        od_base = os.environ.get(env_var)
        if od_base:
            candidates.extend([
                os.path.join(od_base, "Bureau"),
                os.path.join(od_base, "Desktop"),
                os.path.join(od_base, "Documents"),
            ])
    candidates.extend([
        os.path.join(home, "Desktop"),
        os.path.join(home, "Bureau"),
        os.path.join(home, "Documents"),
        home,
    ])

    seen = set()
    for c in candidates:
        norm_c = os.path.normpath(c)
        if norm_c in seen or not os.path.exists(norm_c):
            continue
        seen.add(norm_c)
        try:
            test_path = os.path.join(norm_c, f".write_test_{os.getpid()}")
            with open(test_path, "w", encoding="utf-8") as f:
                f.write("test")
            os.remove(test_path)
            return norm_c
        except Exception:
            continue
    return app_dir


def get_config_dir():
    """Retourne le dossier de configuration personnel de l'utilisateur."""
    if sys.platform == "win32":
        base = os.environ.get("APPDATA") or os.path.expanduser("~")
        cfg_dir = os.path.join(base, APPDATA_DIR_NAME)
    else:
        cfg_dir = os.path.join(os.path.expanduser("~"), ".config", APPDATA_DIR_NAME)
    os.makedirs(cfg_dir, exist_ok=True)
    return cfg_dir


def get_config_file_path():
    """Chemin complet vers le fichier d'identifiants de l'utilisateur."""
    return os.path.join(get_config_dir(), "grist_credentials.json")


def load_stored_credentials():
    """Lit les identifiants stockés dans la session de l'utilisateur (DPAPI ou clair historique)."""
    path = get_config_file_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            url = data.get("api_url") or _get_default_grist_url()
            saved_doc_id = str(data.get("doc_id") or "").strip()
            if saved_doc_id and saved_doc_id != DOC_ID_PLACEHOLDER and not os.environ.get("GRIST_DOC_ID"):
                os.environ["GRIST_DOC_ID"] = saved_doc_id
            if data.get("api_key_dpapi"):
                key = dpapi_unprotect(data["api_key_dpapi"])
                if key:
                    return url.rstrip("/"), key.strip()
            key = data.get("api_key")
            if key:
                return url.rstrip("/"), key.strip()
        except Exception:
            pass
    return None, None


def load_stored_year(default=DEFAULT_PLANNING_YEAR):
    """Lit l'année de planning mémorisée ou retourne l'année par défaut."""
    path = get_config_file_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw_year = data.get("planning_year")
            if raw_year is not None:
                return validate_planning_year(raw_year)
        except Exception:
            pass
    return default


def load_stored_doc_id(default=None):
    """Lit le DOC_ID mémorisé dans la session ou retourne la valeur active par défaut."""
    fallback = str(default or _get_active_doc_id()).strip()
    path = get_config_file_path()
    if os.path.exists(path):
        try:
            with open(path, "r", encoding="utf-8") as f:
                data = json.load(f)
            raw_doc_id = str(data.get("doc_id") or "").strip()
            if raw_doc_id and raw_doc_id != DOC_ID_PLACEHOLDER:
                return raw_doc_id
        except Exception:
            pass
    return fallback


def save_stored_credentials(api_url, api_key, user_info=None, doc_id=None, year=None):
    """Enregistre les identifiants dans la session de l'utilisateur (chiffrés DPAPI sous Windows)."""
    path = get_config_file_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clean_key = api_key.strip()
    payload = {
        "api_url": normaliser_grist_api_url(api_url),
        "updated_at": datetime.datetime.now().isoformat(),
    }
    if sys.platform == "win32":
        payload["api_key_dpapi"] = dpapi_protect(clean_key)
        payload["api_key_protection"] = "dpapi"
    else:
        payload["api_key"] = clean_key
    clean_doc_id = str(doc_id or "").strip()
    if clean_doc_id and clean_doc_id != DOC_ID_PLACEHOLDER:
        payload["doc_id"] = clean_doc_id
    if year is not None:
        payload["planning_year"] = int(year)
    if user_info:
        payload["user_name"] = user_info.get("name", "")
        payload["user_email"] = user_info.get("email", "")
    with open(path, "w", encoding="utf-8") as f:
        json.dump(payload, f, ensure_ascii=False, indent=2)


def clear_stored_credentials():
    """Supprime le fichier d'identifiants obsolète."""
    path = get_config_file_path()
    if os.path.exists(path):
        try:
            os.remove(path)
        except Exception:
            pass


def verify_grist_key(api_url, api_key):
    """Vérifie la validité d'une clé auprès de Grist et extrait l'identité de l'utilisateur."""
    headers = {"Authorization": f"Bearer {api_key.strip()}"}
    try:
        resp = requests.get(f"{api_url.rstrip('/')}/profile/user", headers=headers, timeout=REQUEST_TIMEOUT)
        if resp.status_code == 200:
            return True, resp.json()
        if resp.status_code in (401, 403):
            return False, "Clé d'API Grist non autorisée ou expirée."
        return False, f"Réponse inattendue du serveur Grist (code {resp.status_code})."
    except requests.exceptions.Timeout:
        return False, f"Délai d'attente dépassé ({REQUEST_TIMEOUT} s) lors de la connexion à Grist. Vérifiez votre réseau, VPN ou proxy."
    except requests.exceptions.SSLError as e:
        return False, f"Erreur de certificat sécurisé (SSL/TLS) vers Grist. Vérifiez la connexion ou le proxy d'entreprise ({e})."
    except requests.exceptions.RequestException as e:
        return False, f"Impossible de joindre le serveur Grist ({e})."


def _read_api_key_input(prompt_text):
    """Lit la clé API via getpass en terminal interactif, avec repli propre sur input()."""
    if _is_interactive_stdin():
        try:
            return getpass.getpass(prompt_text).strip()
        except Exception:
            pass
    return input(prompt_text).strip()


def prompt_credentials_console(
    initial_message="",
    initial_url=None,
    initial_doc_id=None,
    initial_year=None,
):
    """Invite console guidée pour renseigner URL, DOC_ID, année et clé API Grist."""
    print("\n============================================================")
    print(f"  Export du planning partagé — {SERVICE_NOM} (Mode console)")
    print("============================================================")
    if initial_message:
        print(f"\n[ATTENTION] {initial_message}")

    default_url = normaliser_grist_api_url(initial_url or _get_default_grist_url())
    profile_base = default_url[:-4] if default_url.endswith("/api") else default_url
    default_doc = str(initial_doc_id or _get_active_doc_id()).strip()
    default_year = initial_year if initial_year is not None else load_stored_year()

    print(
        f"\nRécupérez votre clé API personnelle dans la rubrique « Clé API » "
        f"de votre profil Grist ({profile_base}/o/docs/profile)."
    )
    print(
        "Astuce Windows : après avoir copié la clé dans votre navigateur, "
        "un simple clic droit dans cette fenêtre console permet de la coller."
    )
    print("Appuyez sur Entrée pour conserver la valeur proposée entre crochets.\n")

    try:
        raw_url = input(f"URL API Grist [{default_url}] : ").strip()
        api_url = normaliser_grist_api_url(raw_url or default_url)

        raw_doc = input(f"Identifiant du document (DOC_ID) [{default_doc}] : ").strip()
        doc_id = raw_doc or default_doc

        while True:
            raw_year = input(f"Année du planning (4 chiffres) [{default_year}] : ").strip()
            candidate_year = raw_year or str(default_year)
            try:
                year = validate_planning_year(candidate_year)
                break
            except ValueError as err_year:
                print(f"  -> {err_year}")

        while True:
            api_key = _read_api_key_input(
                "Clé API Grist (clic droit pour coller sous Windows, saisie masquée ; Entrée pour annuler) : "
            )
            if not api_key:
                print("Opération annulée : aucune clé API renseignée.")
                return None, None, None, None

            print("Vérification de la clé auprès de Grist...")
            valid, info_or_err = verify_grist_key(api_url, api_key)
            if valid:
                user_name = info_or_err.get("name", "Utilisateur")
                user_email = info_or_err.get("email", "")
                print(f"Accès validé : {user_name} ({user_email})")
                remember = input(
                    "Mémoriser ces identifiants sur ce poste via le coffre Windows DPAPI ? [O/n] : "
                ).strip().lower()
                if remember not in ("n", "non", "no"):
                    save_stored_credentials(
                        api_url,
                        api_key,
                        info_or_err,
                        doc_id=doc_id,
                        year=year,
                    )
                    print("Identifiants mémorisés de manière chiffrée dans votre profil Windows.")
                else:
                    print("Identifiants non enregistrés sur ce poste.")
                return api_url, api_key, year, doc_id

            print(f"  -> Échec de validation : {info_or_err}")
            retry = input("Voulez-vous ressaisir votre clé API ? [O/n] : ").strip().lower()
            if retry in ("n", "non", "no"):
                return None, None, None, None
    except (EOFError, KeyboardInterrupt):
        print("\nOpération interrompue par l'utilisateur.")
        return None, None, None, None


def is_empty_data(data):
    """Vérifie si les données sont vides (compatible liste, dictionnaire ou DataFrame)."""
    if data is None:
        return True
    if hasattr(data, "empty"):
        return bool(data.empty)
    try:
        return len(data) == 0
    except Exception:
        return not bool(data)


def open_file_externally(filepath):
    """Ouvre le classeur Excel généré avec l'application par défaut."""
    if sys.platform == "win32":
        os.startfile(filepath)
    elif sys.platform == "darwin":
        subprocess.run(["open", filepath])
    else:
        subprocess.run(["xdg-open", filepath])


def extract_and_generate_with_progress(parent, api_url, api_key, archive_file, year=DEFAULT_PLANNING_YEAR):
    """Télécharge les données Grist et génère le classeur Excel avec suivi en console."""
    print(f"[1/3] Connexion à Grist et récupération du planning {year}...")
    df, agents = load_data_from_grist(api_url, api_key)

    print("[2/3] Chargement des vacances scolaires, codes de service et demandes...")
    vacances_list = load_vacances_from_grist(api_url, api_key)
    absence_rules = load_absence_rules_from_grist(api_url, api_key)
    pending_demands = load_pending_demands_from_grist(api_url, api_key)

    if is_empty_data(df):
        return df, agents

    print("[3/3] Génération des feuilles et mise en page du classeur Excel...")
    create_planning_partage_final(
        df,
        agents,
        archive_file,
        vacances_list=vacances_list,
        absence_rules=absence_rules,
        pending_demands=pending_demands,
    )
    return df, agents


def _appliquer_cible_grist(api_url, doc_id):
    """Propage dynamiquement l'URL API et le DOC_ID actifs vers l'environnement et le module d'export."""
    if api_url:
        os.environ["GRIST_API_URL"] = normaliser_grist_api_url(api_url)
    clean_doc = str(doc_id or "").strip()
    if clean_doc and clean_doc != DOC_ID_PLACEHOLDER:
        os.environ["GRIST_DOC_ID"] = clean_doc
        epp.DOC_ID = clean_doc


def _run_export(root=None):
    """Orchestre les étapes de récupération, génération et ouverture du planning."""
    api_url, api_key = load_stored_credentials()
    planning_year = load_stored_year()
    doc_id = load_stored_doc_id()

    if not api_key:
        api_url, api_key, planning_year, doc_id = prompt_credentials_console(
            initial_url=api_url,
            initial_doc_id=doc_id,
            initial_year=planning_year,
        )
        if not api_key:
            return

    _appliquer_cible_grist(api_url, doc_id)

    app_dir = get_app_dir()
    target_dir = get_target_directory()
    target_file = os.path.join(target_dir, DEFAULT_FILENAME)
    archives_dir = os.path.join(target_dir, "archives")
    try:
        os.makedirs(archives_dir, exist_ok=True)
    except Exception:
        archives_dir = target_dir
    timestamp = datetime.datetime.now().strftime("%Y%m%d_%H%M%S")
    archive_file = os.path.join(archives_dir, f"Planning_partage_{timestamp}.xlsx")

    while True:
        try:
            df, agents = extract_and_generate_with_progress(
                root, api_url, api_key, archive_file, year=planning_year
            )
            break
        except GristAuthError:
            clear_stored_credentials()
            api_url, api_key, planning_year, doc_id = prompt_credentials_console(
                initial_message="Votre clé d'accès Grist enregistrée a expiré ou a été révoquée.",
                initial_url=api_url,
                initial_doc_id=doc_id,
                initial_year=planning_year,
            )
            if not api_key:
                return
            _appliquer_cible_grist(api_url, doc_id)
        except requests.exceptions.Timeout:
            show_console_error(
                "Délai de connexion dépassé",
                f"Le serveur Grist ({api_url or _get_default_grist_url()}) n'a pas répondu dans le délai imparti ({REQUEST_TIMEOUT} secondes).\n"
                "Vérifiez votre connexion réseau, votre VPN ou le proxy d'entreprise puis relancez l'application.",
            )
            return
        except requests.exceptions.SSLError as e:
            show_console_error(
                "Erreur de certificat sécurisé",
                f"La vérification sécurisée (SSL/TLS) vers {api_url or _get_default_grist_url()} a échoué.\n"
                "Si vous êtes sur le réseau de l'établissement, vérifiez le VPN ou signalez ce message au support informatique.\n"
                f"Détail technique : {e}",
            )
            return
        except requests.exceptions.RequestException as e:
            show_console_error(
                "Erreur de connexion",
                f"Impossible de contacter le serveur Grist ({api_url or _get_default_grist_url()}).\n"
                "Vérifiez votre connexion au réseau ou au VPN puis relancez l'application.\n"
                f"Détail technique : {e}",
            )
            return
        except Exception as e:
            show_console_error(
                "Erreur d'extraction",
                f"Une erreur est survenue lors de la récupération des plannings sur Grist :\n{e}",
            )
            return

    if is_empty_data(df):
        show_console_error(
            "Aucune donnée",
            "Aucune ligne de planning n'a été trouvée sur la table Grist Planning.",
        )
        return

    # Copie vers le fichier principal avec gestion du verrouillage Excel
    while True:
        try:
            shutil.copyfile(archive_file, target_file)
            break
        except PermissionError:
            print(
                f"\n[ATTENTION] Le fichier suivant est verrouillé dans Excel :\n  {target_file}"
            )
            if not _is_interactive_stdin():
                show_console_error(
                    "Fichier verrouillé sous Excel",
                    f"Fermez {target_file} dans Excel puis relancez l'export.",
                    pause=False,
                )
                return
            try:
                rep = input(
                    "Fermez ce classeur dans Excel puis appuyez sur Entrée pour réessayer (ou tapez 'q' pour annuler) : "
                ).strip().lower()
            except (EOFError, KeyboardInterrupt):
                return
            if rep in ("q", "quitter", "n", "non"):
                return
        except Exception as e:
            show_console_error(
                "Erreur d'enregistrement",
                f"Une erreur est survenue lors de la finalisation du fichier Excel :\n{e}",
            )
            return

    print(f"\nExportation terminée : {target_file}")
    if target_dir != app_dir:
        print("(Enregistré sur votre Bureau/Documents car le dossier du programme est protégé en écriture)")

    try:
        open_file_externally(target_file)
    except Exception:
        print("Ouverture automatique d'Excel indisponible : ouvrez manuellement le fichier ci-dessus.")


def main():
    """Point d'entrée principal pour l'exécution de l'export en mode console."""
    print(f"Export du planning partagé — {SERVICE_NOM}")
    try:
        _run_export()
    except Exception as exc:
        tb = traceback.format_exc()
        log_path = log_error_to_file(tb)
        detail = f"Une défaillance inattendue est survenue au lancement :\n{exc}\n"
        if log_path:
            detail += f"Consultez le fichier journal pour plus d'informations :\n{log_path}"
        show_console_error("Erreur critique d'export", detail)


if __name__ == "__main__":
    main()
