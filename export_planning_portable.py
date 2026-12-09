# SPDX-FileCopyrightText: 2026 Aguirre MAURIN <aguirre.maurin@ofb.gouv.fr>
# SPDX-License-Identifier: GPL-3.0-or-later
# -*- coding: utf-8 -*-
"""
Exporteur portable et autonome du planning partagé.

Ce programme est conçu pour être compilé en exécutable Windows (.exe) autonome.
Au premier lancement sur le poste de travail de l'agent, il demande la clé d'API Grist
personnelle, la valide en direct, et l'enregistre dans le profil Windows (%APPDATA%).
Aux lancements suivants, il extrait les données silencieusement en arrière-plan,
dépose le classeur Excel à côté de l'exécutable et l'ouvre directement.
"""

import os
import sys
import json
import base64
import ctypes
import shutil
import threading
import time
import datetime
import webbrowser
import subprocess
import traceback
try:
    import truststore
    truststore.inject_into_ssl()
except Exception:
    pass
import requests
import tkinter as tk
from tkinter import messagebox, ttk

from export_planning_partage import (
    load_data_from_grist,
    load_vacances_from_grist,
    load_absence_rules_from_grist,
    load_pending_demands_from_grist,
    create_planning_partage_final,
    GristAuthError,
)
from config import (
    APPDATA_DIR_NAME,
    DOC_ID,
    DOC_ID_PLACEHOLDER,
    EXPORT_FILENAME,
    GRIST_API_URL,
    SERVICE_NOM,
    normaliser_grist_api_url,
)

DEFAULT_GRIST_URL = GRIST_API_URL or "https://grist.exemple.fr/api"
DEFAULT_FILENAME = EXPORT_FILENAME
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


def log_error_to_file(error_text):
    """Enregistre le rapport d'anomalie dans journal_export.log."""
    timestamp = datetime.datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    entry = f"\n{'='*70}\n[{timestamp}] Incident d'exécution :\n{error_text}\n"
    target_paths = [
        os.path.join(get_app_dir(), "journal_export.log"),
        os.path.join(os.path.expanduser("~"), "journal_export.log")
    ]
    for p in target_paths:
        try:
            with open(p, "a", encoding="utf-8") as f:
                f.write(entry)
            return p
        except Exception:
            continue
    return None


def show_critical_error_popup(title, message):
    """Affiche une boîte de dialogue d'erreur même si Tkinter n'est pas initialisé."""
    shown = False
    try:
        root = tk._default_root
        if root is not None:
            messagebox.showerror(title, message, parent=root)
            shown = True
        else:
            temp_root = tk.Tk()
            temp_root.withdraw()
            messagebox.showerror(title, message, parent=temp_root)
            temp_root.destroy()
            shown = True
    except Exception:
        pass

    if not shown and sys.platform == "win32":
        try:
            import ctypes
            ctypes.windll.user32.MessageBoxW(0, message, title, 0x10)
        except Exception:
            pass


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
        import ctypes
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
        home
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
    """Chemin complet vers le fichier d'identifiants de l'agent."""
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


def save_stored_credentials(api_url, api_key, user_info=None, doc_id=None):
    """Enregistre les identifiants dans la session de l'utilisateur (chiffrés DPAPI sous Windows)."""
    path = get_config_file_path()
    os.makedirs(os.path.dirname(path), exist_ok=True)
    clean_key = api_key.strip()
    payload = {
        "api_url": api_url.rstrip("/"),
        "updated_at": datetime.datetime.now().isoformat()
    }
    if sys.platform == "win32":
        payload["api_key_dpapi"] = dpapi_protect(clean_key)
        payload["api_key_protection"] = "dpapi"
    else:
        payload["api_key"] = clean_key
    clean_doc_id = str(doc_id or "").strip()
    if clean_doc_id and clean_doc_id != DOC_ID_PLACEHOLDER:
        payload["doc_id"] = clean_doc_id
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
    """Vérifie la validité d'une clé auprès de Grist et extrait l'identité de l'agent."""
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


class ProgressWindow:
    """Fenêtre discrète affichant une barre d'attente animée pendant l'extraction."""

    def __init__(self, parent=None, title=f"Export du planning partagé — {SERVICE_NOM}"):
        self.active = False
        self.win = None
        try:
            is_parent_viewable = False
            if parent is not None and isinstance(parent, tk.Misc):
                try:
                    is_parent_viewable = bool(parent.winfo_viewable())
                except Exception:
                    is_parent_viewable = False

            self.win = tk.Toplevel(parent) if (parent and is_parent_viewable) else tk.Tk()
            self.win.title(title)
            w = 420
            h = 130
            x = max(0, (self.win.winfo_screenwidth() // 2) - (w // 2))
            y = max(0, (self.win.winfo_screenheight() // 2) - (h // 2))
            self.win.geometry(f"{w}x{h}+{x}+{y}")
            self.win.resizable(False, False)
            if parent and is_parent_viewable:
                self.win.transient(parent)
            self.win.lift()
            self.win.focus_force()

            padding_frame = ttk.Frame(self.win, padding=20)
            padding_frame.pack(fill=tk.BOTH, expand=True)

            self.label = ttk.Label(
                padding_frame,
                text="Extraction du planning 2027 en cours...",
                font=("Arial", 10, "bold")
            )
            self.label.pack(anchor=tk.W, pady=(0, 10))

            self.pb = ttk.Progressbar(padding_frame, mode="indeterminate", length=380)
            self.pb.pack(fill=tk.X, pady=(0, 5))
            self.pb.start(10)
            self.win.update()
            self.active = True
        except Exception:
            self.active = False

    def update_status(self, text):
        if not self.active:
            return
        try:
            self.label.config(text=text)
            self.win.update()
        except Exception:
            pass

    def close(self):
        if not self.active:
            return
        try:
            self.pb.stop()
            self.win.destroy()
        except Exception:
            pass
        finally:
            self.active = False


def prompt_credentials_dialog(parent=None, initial_message=""):
    """Affiche une fenêtre graphique pour la saisie et la validation de la clé d'API Grist."""
    result = {"api_url": None, "api_key": None, "doc_id": None}

    is_parent_viewable = False
    if parent is not None and isinstance(parent, tk.Misc):
        try:
            is_parent_viewable = bool(parent.winfo_viewable())
        except Exception:
            is_parent_viewable = False

    win = tk.Toplevel(parent) if (parent and is_parent_viewable) else tk.Tk()
    win.title(f"Configuration du planning partagé — {SERVICE_NOM}")
    w = 560
    h = 490
    x = max(0, (win.winfo_screenwidth() // 2) - (w // 2))
    y = max(0, (win.winfo_screenheight() // 2) - (h // 2))
    win.geometry(f"{w}x{h}+{x}+{y}")
    win.resizable(False, False)
    if parent and is_parent_viewable:
        win.transient(parent)
    win.lift()
    win.focus_force()
    try:
        win.grab_set()
    except Exception:
        pass

    padding_frame = ttk.Frame(win, padding=20)
    padding_frame.pack(fill=tk.BOTH, expand=True)

    title_label = ttk.Label(
        padding_frame,
        text="Configuration de votre accès au planning partagé",
        font=("Arial", 12, "bold")
    )
    title_label.pack(anchor=tk.W, pady=(0, 10))

    intro_text = (
        "Pour exporter le planning partagé directement depuis Grist, veuillez renseigner "
        "votre clé d'API personnelle.\n\n"
        "Cette clé sera mémorisée uniquement dans votre profil Windows personnel et ne sera "
        "plus demandée lors des prochains lancements."
    )
    if initial_message:
        intro_text = f"{initial_message}\n\n{intro_text}"

    desc_label = ttk.Label(padding_frame, text=intro_text, wraplength=490, justify=tk.LEFT)
    desc_label.pack(anchor=tk.W, pady=(0, 15))

    # Lien pour ouvrir Grist
    link_frame = ttk.Frame(padding_frame)
    link_frame.pack(fill=tk.X, pady=(0, 10))

    def open_grist_profile():
        base_url = (_get_default_grist_url() if not url_entry.get().strip() else normaliser_grist_api_url(url_entry.get().strip())).rstrip("/")
        webbrowser.open(base_url.removesuffix("/api") + "/profile")

    btn_link = ttk.Button(
        link_frame,
        text="Ouvrir mon profil Grist dans le navigateur pour obtenir ma clé",
        command=open_grist_profile
    )
    btn_link.pack(anchor=tk.W)

    # Champs éditables URL Grist et DOC_ID (pré-remplis depuis config.py)
    cfg_frame = ttk.Frame(padding_frame)
    cfg_frame.pack(fill=tk.X, pady=(4, 6))

    ttk.Label(cfg_frame, text="URL de l'API Grist :", font=("Arial", 9, "bold")).pack(anchor=tk.W, pady=(0, 3))
    url_entry = ttk.Entry(cfg_frame, width=58)
    url_entry.insert(0, _get_default_grist_url())
    url_entry.pack(fill=tk.X, pady=(0, 6))

    ttk.Label(cfg_frame, text="Identifiant du document Grist (DOC_ID) :", font=("Arial", 9, "bold")).pack(anchor=tk.W, pady=(0, 3))
    doc_entry = ttk.Entry(cfg_frame, width=58)
    active_doc_id = _get_active_doc_id()
    doc_entry.insert(0, "" if active_doc_id == DOC_ID_PLACEHOLDER else active_doc_id)
    doc_entry.pack(fill=tk.X)

    # Champ de saisie de la clé
    key_frame = ttk.Frame(padding_frame)
    key_frame.pack(fill=tk.X, pady=(8, 12))

    ttk.Label(key_frame, text="Clé d'API Grist :", font=("Arial", 9, "bold")).pack(anchor=tk.W, pady=(0, 5))
    key_entry = ttk.Entry(key_frame, show="*", width=55)
    key_entry.pack(fill=tk.X, side=tk.LEFT, expand=True)

    def toggle_show():
        if key_entry.cget("show") == "*":
            key_entry.config(show="")
            btn_show.config(text="Masquer")
        else:
            key_entry.config(show="*")
            btn_show.config(text="Afficher")

    btn_show = ttk.Button(key_frame, text="Afficher", width=9, command=toggle_show)
    btn_show.pack(side=tk.RIGHT, padx=(8, 0))

    # Option de mémorisation sur le poste
    remember_var = tk.BooleanVar(value=True)
    remember_chk = ttk.Checkbutton(
        padding_frame,
        text="Mémoriser ma clé API sur ce poste (décocher sur un poste partagé)",
        variable=remember_var
    )
    remember_chk.pack(anchor=tk.W, pady=(0, 10))

    # Statut d'information
    status_label = ttk.Label(padding_frame, text="", foreground="red")
    status_label.pack(anchor=tk.W, pady=(0, 10))

    # Boutons d'action
    btn_frame = ttk.Frame(padding_frame)
    btn_frame.pack(fill=tk.X, side=tk.BOTTOM)

    def on_validate():
        entered_url = normaliser_grist_api_url(url_entry.get().strip() or _get_default_grist_url())
        entered_doc = doc_entry.get().strip() or _get_active_doc_id()
        entered_key = key_entry.get().strip()
        if not entered_key:
            status_label.config(text="Veuillez coller votre clé d'API.", foreground="red")
            return
        if not entered_doc or entered_doc == DOC_ID_PLACEHOLDER:
            status_label.config(text="Veuillez renseigner l'identifiant du document Grist (DOC_ID).", foreground="red")
            return

        status_label.config(text="Vérification auprès de Grist...", foreground="blue")
        win.update()

        valid, info_or_err = verify_grist_key(entered_url, entered_key)
        if valid:
            user_name = info_or_err.get("name", "Agent")
            user_email = info_or_err.get("email", "")
            if remember_var.get():
                save_stored_credentials(entered_url, entered_key, info_or_err, doc_id=entered_doc)
                memo_msg = "Votre clé a été mémorisée de manière protégée dans votre profil Windows."
            else:
                memo_msg = "Votre clé ne sera pas enregistrée sur ce poste."
            result["api_url"] = entered_url
            result["api_key"] = entered_key
            result["doc_id"] = entered_doc
            os.environ["GRIST_DOC_ID"] = entered_doc
            os.environ["GRIST_API_URL"] = entered_url
            messagebox.showinfo(
                "Accès validé",
                f"Bienvenue {user_name} ({user_email}).\n\n"
                f"Votre accès a été validé avec succès. {memo_msg}\n"
                "L'exportation du planning va maintenant démarrer.",
                parent=win
            )
            win.destroy()
        else:
            status_label.config(text=str(info_or_err), foreground="red")

    def on_cancel():
        win.destroy()

    win.protocol("WM_DELETE_WINDOW", on_cancel)

    btn_cancel = ttk.Button(btn_frame, text="Annuler", command=on_cancel)
    btn_cancel.pack(side=tk.RIGHT, padx=(5, 0))

    btn_ok = ttk.Button(btn_frame, text="Valider et continuer", command=on_validate)
    btn_ok.pack(side=tk.RIGHT)

    key_entry.focus_set()
    win.wait_window(win)

    return result["api_url"], result["api_key"]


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


def extract_and_generate_with_progress(parent, api_url, api_key, archive_file):
    """Télécharge les données et crée l'archive Excel avec animation d'attente."""
    progress = ProgressWindow(parent=parent)
    worker_result = {
        "df": None,
        "agents": None,
        "vacances_list": None,
        "absence_rules": None,
        "pending_demands": None,
        "error": None,
    }

    def _pump_ui():
        if progress.active and progress.win is not None:
            try:
                progress.win.update()
            except Exception:
                pass
        if isinstance(parent, tk.Misc):
            try:
                parent.update()
            except Exception:
                pass

    def fetch_task():
        try:
            df, agents = load_data_from_grist(api_url, api_key)
            vacances_list = load_vacances_from_grist(api_url, api_key)
            absence_rules = load_absence_rules_from_grist(api_url, api_key)
            pending_demands = load_pending_demands_from_grist(api_url, api_key)
            worker_result["df"] = df
            worker_result["agents"] = agents
            worker_result["vacances_list"] = vacances_list
            worker_result["absence_rules"] = absence_rules
            worker_result["pending_demands"] = pending_demands
        except Exception as e:
            worker_result["error"] = e

    t_fetch = threading.Thread(target=fetch_task)
    t_fetch.start()
    while t_fetch.is_alive():
        _pump_ui()
        t_fetch.join(timeout=0.04)

    if worker_result["error"]:
        progress.close()
        raise worker_result["error"]

    df = worker_result["df"]
    agents = worker_result["agents"]
    vacances_list = worker_result["vacances_list"]
    absence_rules = worker_result["absence_rules"]
    pending_demands = worker_result["pending_demands"]
    if is_empty_data(df):
        progress.close()
        return df, agents

    progress.update_status("Génération des feuilles et mise en page du classeur...")

    def generate_task():
        try:
            create_planning_partage_final(
                df,
                agents,
                archive_file,
                vacances_list=vacances_list,
                absence_rules=absence_rules,
                pending_demands=pending_demands,
            )
        except Exception as e:
            worker_result["error"] = e

    t_gen = threading.Thread(target=generate_task)
    t_gen.start()
    while t_gen.is_alive():
        _pump_ui()
        t_gen.join(timeout=0.04)

    progress.close()
    if worker_result["error"]:
        raise worker_result["error"]

    return df, agents


def _run_export(root):
    """Orchestre les étapes de récupération, génération et ouverture du planning."""
    api_url, api_key = load_stored_credentials()

    if not api_key:
        api_url, api_key = prompt_credentials_dialog(parent=root)
        if not api_key:
            return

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
            df, agents = extract_and_generate_with_progress(root, api_url, api_key, archive_file)
            break
        except GristAuthError:
            clear_stored_credentials()
            api_url, api_key = prompt_credentials_dialog(
                parent=root,
                initial_message="Votre clé d'accès Grist enregistrée a expiré ou a été révoquée."
            )
            if not api_key:
                return
        except requests.exceptions.Timeout:
            messagebox.showerror(
                "Délai de connexion dépassé",
                f"Le serveur Grist ({api_url}) n'a pas répondu dans le délai imparti ({REQUEST_TIMEOUT} secondes).\n\n"
                "Veuillez vérifier votre connexion réseau, votre VPN ou le proxy d'entreprise puis relancer l'application.",
                parent=root
            )
            return
        except requests.exceptions.SSLError as e:
            messagebox.showerror(
                "Erreur de certificat sécurisé",
                f"La vérification sécurisée (SSL/TLS) vers {api_url} a échoué.\n\n"
                "Si vous êtes sur le réseau de l'établissement, vérifiez le VPN ou signalez ce message au support informatique.\n\n"
                f"Détail technique : {e}",
                parent=root
            )
            return
        except requests.exceptions.RequestException as e:
            messagebox.showerror(
                "Erreur de connexion",
                f"Impossible de contacter le serveur Grist ({api_url}).\n\n"
                "Veuillez vérifier votre connexion au réseau ou au VPN puis relancer l'application.\n\n"
                f"Détail technique : {e}",
                parent=root
            )
            return
        except Exception as e:
            messagebox.showerror(
                "Erreur d'extraction",
                f"Une erreur est survenue lors de la récupération des plannings sur Grist :\n\n{e}",
                parent=root
            )
            return

    if is_empty_data(df):
        messagebox.showwarning(
            "Aucune donnée",
            "Aucune ligne de planning n'a été trouvée sur la table Grist Planning.",
            parent=root
        )
        return

    # Copie vers le fichier principal avec gestion du verrouillage Excel
    while True:
        try:
            shutil.copyfile(archive_file, target_file)
            break
        except PermissionError:
            retry = messagebox.askretrycancel(
                "Fichier verrouillé sous Excel",
                f"Le fichier suivant ne peut pas être mis à jour car il est actuellement ouvert dans Excel :\n\n"
                f"{target_file}\n\n"
                "Veuillez fermer ce classeur dans Excel puis cliquer sur « Réessayer ».",
                parent=root
            )
            if not retry:
                return
        except Exception as e:
            messagebox.showerror(
                "Erreur d'enregistrement",
                f"Une erreur est survenue lors de la finalisation du fichier Excel :\n\n{e}",
                parent=root
            )
            return

    # Ouverture directe du fichier dans Excel
    opened = False
    try:
        open_file_externally(target_file)
        opened = True
    except Exception:
        pass

    if not opened or target_dir != app_dir:
        msg = f"Le planning a été exporté avec succès dans le fichier :\n\n{target_file}"
        if target_dir != app_dir:
            msg += "\n\n(Enregistré sur votre bureau car le dossier du programme est protégé en écriture)"
        messagebox.showinfo("Exportation terminée", msg, parent=root)


def main():
    """Point d'entrée principal pour l'exécution de l'export."""
    try:
        root = tk.Tk()
        root.withdraw()
        try:
            _run_export(root)
        finally:
            try:
                root.destroy()
            except Exception:
                pass
    except Exception as exc:
        tb = traceback.format_exc()
        log_path = log_error_to_file(tb)
        detail = f"Une défaillance inattendue est survenue au lancement :\n\n{exc}\n\n"
        if log_path:
            detail += f"Consultez le fichier journal pour plus d'informations :\n{log_path}"
        show_critical_error_popup("Erreur critique d'export", detail)


if __name__ == "__main__":
    main()
