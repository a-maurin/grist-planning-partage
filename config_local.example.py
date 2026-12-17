# -*- coding: utf-8 -*-
"""
Modèle de configuration locale pour le planning partagé Grist.

Copiez ce fichier vers « config_local.py » (ignoré par Git) et adaptez les valeurs
à votre instance Grist et à votre service avant d'exécuter « python3 deployer_planning.py ».
"""

# Paramètres de connexion à l'API Grist (peuvent aussi être fournis par .env ou l'environnement)
GRIST_API_URL = "https://grist.exemple.fr/api"
GRIST_API_KEY = ""

# Identification de l'organisation, de l'espace de travail et du document Grist
# Si DOC_ID est laissé vide ou au marqueur d'exemple, creer_planning_partage.py
# crée le document automatiquement dans l'espace de travail configuré.
ORG_ID = 0
WORKSPACE_NAME = "Planning partagé"
DOC_NAME = "Planning partagé"
DOC_ID = "REMPLACER_PAR_ID_DOCUMENT"
DOC_URL = "https://grist.exemple.fr/o/mon-service/XXXXXXXXXXXX/Planning-partage"

# Identité du service (utilisée dans les titres, exports Excel/CSV et profil portable)
SERVICE_NOM = "Mon service"
SERVICE_SLUG = "mon_service"
EMAIL_PLACEHOLDER = "prenom.nom@exemple.fr"

# Année cible et calendrier scolaire français ("Zone A", "Zone B", "Zone C" ou "" pour désactiver)
PLANNING_ANNEE = 2027
ZONE_VACANCES = "Zone A"

# Implantations / sites du service (0, 1 ou N sites configurables)
# Les chaînes simples ("Site Nord") et les dictionnaires ({"nom": "Site Nord"}) sont acceptés.
# Laissez une liste vide [] pour un service mono-site sans filtre d'implantation.
SITES_SERVICE = [
    "Site Nord",
    "Site Sud",
]

# Seuils d'effectifs par demi-journée (min matin/après-midi) et mode de validation initial
# SEUIL_ENCADRANTS_MIN peut valoir 0 pour une équipe sans encadrants distincts.
SEUIL_ENCADRANTS_MIN = 1
SEUIL_AGENTS_HORS_ENCADRANTS_MIN = 2
SEUIL_PERMANENCE_WE = 2
VALIDATION_CONGES_ACTIVE = False

# Annuaire initial importé dans la table Agents lors de l'initialisation
# Adaptez ces fiches fictives aux membres de votre équipe avant mise en production.
AGENTS_INITIAUX = [
    {
        "Nom": "Alice MARTIN",
        "Email": "alice.martin@exemple.fr",
        "Initiales": "A.MA",
        "Code": "AM",
        "Brigade": "Site Nord",
        "Actif": True,
        "Est_Gestionnaire": True,
        # Compte administrateur technique / OWNER : laissé à False pour ne pas fausser le comptage d'encadrants
        "Est_Encadrant": False,
        "Quotite_Travail": "100 %",
        "Rythme_Actif": "5 jours (temps plein classique)",
        "Ordre_Affichage": 1,
    },
    {
        "Nom": "Bob DUPONT",
        "Email": "bob.dupont@exemple.fr",
        "Initiales": "B.DU",
        "Code": "BD",
        "Brigade": "Site Nord",
        "Actif": True,
        "Est_Gestionnaire": True,
        "Est_Encadrant": True,
        "Quotite_Travail": "100 %",
        "Rythme_Actif": "4,5 jours (1/2 repos par semaine)",
        "Jour_JOP_Actif": "Vendredi",
        "Demi_Jour_JOP_Actif": "Après-midi",
        "Ordre_Affichage": 2,
    },
    {
        "Nom": "Claire BERNARD",
        "Email": "claire.bernard@exemple.fr",
        "Initiales": "C.BE",
        "Code": "CB",
        "Brigade": "Site Nord",
        "Actif": True,
        "Est_Gestionnaire": False,
        "Est_Encadrant": False,
        "Quotite_Travail": "80 %",
        "Rythme_Actif": "5 jours (temps plein classique)",
        "TP_Jours_Actif": '["Mercredi_M", "Mercredi_AM"]',
        "Ordre_Affichage": 3,
    },
    {
        "Nom": "David LEROY",
        "Email": "david.leroy@exemple.fr",
        "Initiales": "D.LE",
        "Code": "DL",
        "Brigade": "Site Sud",
        "Actif": True,
        "Est_Gestionnaire": False,
        "Est_Encadrant": False,
        "Quotite_Travail": "100 %",
        "Rythme_Actif": "4 jours (1 repos par semaine)",
        "Jour_JOP_Actif": "Mercredi",
        "Ordre_Affichage": 4,
    },
    {
        "Nom": "Emma MOREAU",
        "Email": "emma.moreau@exemple.fr",
        "Initiales": "E.MO",
        "Code": "EM",
        "Brigade": "Site Sud",
        "Actif": True,
        "Est_Gestionnaire": False,
        "Est_Encadrant": False,
        "Quotite_Travail": "100 %",
        "Rythme_Actif": "5 jours (temps plein classique)",
        "Ordre_Affichage": 5,
    },
]

# Peupler quelques saisies et événements de démonstration lors de la création initiale
INSERER_DONNEES_DEMO = True
