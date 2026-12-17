# Planning partagé pour Grist

Application de gestion de planning d'équipe construite dans [Grist](https://www.getgrist.com/), compatible avec La Suite numérique. Elle couvre les présences, les congés, le télétravail, les rythmes de travail, les astreintes, les permanences et les opérations collectives d'un service.

## Besoin métier

Les services territoriaux ont besoin d'une vision partagée des présences et des absences, sans les conflits d'édition d'un tableur partagé. L'application remplace les classeurs bureautiques par des pages web intégrées à Grist. Elle garantit la confidentialité des commentaires individuels, des arrêts maladie et des arbitrages de la hiérarchie.

Chaque service adapte l'outil à sa situation, par un simple fichier de configuration :

- l'année du planning, au choix ;
- les jours fériés, calculés automatiquement pour n'importe quelle année ;
- les vacances scolaires de la zone A, B ou C, ou aucune ;
- un service sur un seul site ou sur plusieurs sites, chaque site ayant ses propres seuils d'effectif minimal, le matin et l'après-midi ;
- les activités qui comptent comme une absence dans les effectifs (par exemple un congé oui, une formation non), réglables dans la page « ⚙️ Paramètres ».

## Ce que couvre le planning

Le planning s'organise en deux espaces, accessibles depuis le navigateur sans rien installer.

Les agents consultent la situation du jour et le planning de l'équipe, déclarent leurs congés, leur télétravail et leurs activités (y compris en lot), règlent leur rythme de travail ou leur temps partiel récurrent, et suivent leurs compteurs personnels.

Les encadrants arbitrent les demandes de congés et les week-ends ou jours fériés travaillés, surveillent les seuils d'effectif par demi-journée, planifient les permanences « Prêt à partir » (`PAP`) et les opérations collectives, saisissent pour un tiers, gèrent l'annuaire des agents et les paramètres, et exportent le planning vers Excel.

Une vue anonymisée (absences regroupées en `ABS` ou `1/2 ABS`) peut être ouverte en lecture seule à des personnes extérieures au service, par exemple la direction.

Le détail des tables, des dix-huit pages, des compteurs et des droits d'accès figure dans [docs/architecture_et_securite.md](docs/architecture_et_securite.md). Trois guides s'adressent aux utilisateurs : [guide général](docs/guide_utilisateur_planning_grist.md), [mode d'emploi des agents](docs/tutoriel_agents_editeurs.md) et [mode d'emploi des encadrants](docs/tutoriel_gestionnaires_proprietaires.md).

## Droits d'accès en bref

Quatre profils existent, définis par les règles d'accès natives de Grist : le propriétaire technique (modifie la structure et dépose l'archive d'export), l'encadrant (pilote et arbitre), l'agent (ne voit que ses propres saisies et compteurs, plus le planning collectif) et le lecteur externe (vue anonymisée seulement). Un compte inconnu ou inactif n'a aucun accès. Une sauvegarde des règles est enregistrée avant chaque application, avec une commande de restauration. Voir [docs/architecture_et_securite.md](docs/architecture_et_securite.md).

## Déploiement pour un service

L'installation de Python et l'exécution du script de déploiement ne concernent **que la personne qui initialise le classeur une première fois**. Une fois le document créé dans Grist, aucun agent ni encadrant n'a besoin d'installer Python ou d'utiliser GitHub : tout le monde accède au planning directement depuis son navigateur web.

<details>
<summary>Parcours rapide (si vous utilisez déjà Git et Python)</summary>

```bash
git clone https://github.com/a-maurin/grist-planning-partage.git
cd grist-planning-partage
python3 -m pip install --user -r requirements.txt
cp config_local.example.py config_local.py
# Renseignez GRIST_API_URL, GRIST_API_KEY, DOC_ID et vos paramètres de service dans config_local.py
python3 deployer_planning.py
```

Les variables `GRIST_API_URL` et `GRIST_API_KEY` peuvent aussi être fournies via un fichier `.env` ou des variables d'environnement. Si vous laissez `DOC_ID` sur son marqueur par défaut, renseignez `ORG_ID`, `WORKSPACE_NAME` et `DOC_NAME` pour que le script crée le document automatiquement.

</details>

### Prérequis

Sur votre instance Grist (ou La Suite numérique), la personne qui déploie doit disposer du rôle `Propriétaire` sur le document cible et générer sa clé API personnelle. L'instance Grist doit autoriser les widgets personnalisés (`custom-widget-builder` et `renderhtml`).

Sur le poste utilisé pour le déploiement initial, Python 3.10 ou supérieur suffit (aucun droit administrateur n'est indispensable sous Windows).

### Déploiement pas à pas sur un document Grist vierge

#### Étape 1 : télécharger les fichiers du projet (sans utiliser Git)

Sur cette page GitHub, cliquez en haut à droite sur le bouton vert `<> Code`, puis sélectionnez `Download ZIP`. Enregistrez l'archive sur votre ordinateur.

Faites un clic droit sur le fichier ZIP téléchargé puis choisissez **Extraire tout...** (sous Windows) vers un dossier simple, par exemple `C:\grist-planning-partage`. Ouvrez ensuite le dossier extrait et vérifiez que vous voyez bien le fichier `deployer_planning.py` directement à l'intérieur : GitHub crée parfois un dossier imbriqué `grist-planning-partage-main\grist-planning-partage-main\`, et c'est dans le dossier contenant `deployer_planning.py` que vous travaillerez.

#### Étape 2 : installer Python (poste de déploiement uniquement)

Téléchargez Python 3.10 ou supérieur depuis [python.org/downloads](https://www.python.org/downloads/) puis lancez l'installeur.

Sur le tout premier écran de l'assistant Windows, **cochez la case `Add python.exe to PATH`** en bas de la fenêtre. Si votre poste professionnel est verrouillé sans droits administrateur, **décochez la case `Use admin privileges when installing py.exe`**, puis cliquez sur `Install Now`.

#### Étape 3 : créer un document Grist vierge et relever trois informations

Connectez-vous à votre instance Grist, cliquez sur *Ajouter nouveau* puis sur *Créer un document vide*, et donnez-lui un nom (par exemple « Planning partagé »). Vous en êtes automatiquement `Propriétaire`.

Relevez les deux premières informations dans la barre d'adresse de votre navigateur en suivant cet exemple :

```text
https://grist.numerique.gouv.fr/o/mon-service/AbCdEf123456/Mon-Planning
\_____________________________/               \__________/
     Adresse de l'instance                       DOC_ID
  (ajoutez /api à la fin)
```

Dans cet exemple fictif, `GRIST_API_URL` vaut `"https://grist.numerique.gouv.fr/api"` (toujours avec `/api` à la fin) et `DOC_ID` vaut `"AbCdEf123456"`. L'identifiant `DOC_ID` figure aussi dans le menu *Paramètres du document* de Grist.

Récupérez ensuite votre clé API personnelle (`GRIST_API_KEY`) : cliquez sur votre icône de profil en haut à droite de Grist, ouvrez *Paramètres du profil*, descendez jusqu'à la section *Clé API*, cliquez sur *Créer* si aucune clé n'existe encore, puis copiez la suite de caractères affichée.

#### Étape 4 : préparer le fichier `config_local.py`

Dans le dossier qui contient `deployer_planning.py`, faites une copie du fichier [config_local.example.py](config_local.example.py) et renommez cette copie exactement en `config_local.py`.

Attention au piège fréquent sous Windows : si les extensions de fichiers sont masquées, le Bloc-notes ou l'Explorateur peuvent créer un fichier nommé `config_local.py.txt` sans afficher le `.txt`. Dans l'Explorateur Windows, ouvrez *Affichage* → *Afficher* → cochez *Extensions de noms de fichiers* (ou *Affichage* → *Extensions de noms de fichiers* sous Windows 10) pour vous assurer que le nom se termine bien par `.py`.

Ouvrez `config_local.py` avec le Bloc-notes (clic droit → *Ouvrir avec* → *Bloc-notes*) et adaptez les valeurs entre guillemets :

1. **Connexion et document cible** : renseignez `GRIST_API_URL`, `GRIST_API_KEY` et `DOC_ID` avec les trois valeurs relevées à l'étape 3 (vous pouvez aussi copier l'adresse complète du classeur dans `DOC_URL`). Tant que `DOC_ID` est renseigné, vous n'avez pas besoin de modifier `ORG_ID`, `WORKSPACE_NAME` ni `DOC_NAME`.
2. **Identité du service et calendrier** : adaptez `SERVICE_NOM`, `SERVICE_SLUG`, `EMAIL_PLACEHOLDER`, `PLANNING_ANNEE` et `ZONE_VACANCES` (`"Zone A"`, `"Zone B"`, `"Zone C"` ou `""` pour ne pas afficher de vacances scolaires).
3. **Sites et seuils d'effectifs** : laissez `SITES_SERVICE = []` si le service tient sur un seul site, ou listez chaque site avec son seuil d'effectif minimal ; ajustez `SEUIL_EFFECTIF_GLOBAL`, `SEUIL_PERMANENCE_WE` et `VALIDATION_CONGES_ACTIVE`.
4. **Équipe initiale et données de démonstration** : remplacez les fiches fictives de `AGENTS_INITIAUX` par les membres de votre équipe (en attribuant `"Est_Encadrant": True` à au moins un responsable), puis passez `INSERER_DONNEES_DEMO` à `False` si vous souhaitez démarrer sur un planning entièrement vierge.

Enregistrez le fichier en encodage UTF-8 (c'est le format par défaut du Bloc-notes récent ; en cas de doute, passez par *Fichier* → *Enregistrer sous* et vérifiez *Encodage : UTF-8*). Ne partagez jamais et ne transmettez jamais votre fichier `config_local.py` : il contient votre clé API personnelle et reste ignoré par Git.

#### Étape 5 : installer les composants requis et lancer le déploiement

Ouvrez une fenêtre de commandes directement dans le dossier contenant `deployer_planning.py`. Sous Windows, cliquez dans la barre d'adresse tout en haut de l'Explorateur de fichiers, tapez `cmd` puis appuyez sur `Entrée`. Sous macOS ou Linux, ouvrez le Terminal et placez-vous dans le dossier avec `cd <chemin_du_dossier>`.

Installez d'abord les composants Python nécessaires (`requests` et `openpyxl`) :

```bash
python -m pip install --user -r requirements.txt
```

Sous Windows, si `python` n'est pas reconnu, utilisez `py -m pip install --user -r requirements.txt`. Sous macOS ou Linux, utilisez `python3 -m pip install --user -r requirements.txt`.

Sur Debian ou Ubuntu récents (Python 3.12+, erreur `externally-managed-environment`), créez et activez un environnement virtuel isolé avant l'installation :

```bash
python3 -m venv ~/.venvs/grist-planning
source ~/.venvs/grist-planning/bin/activate
python -m pip install -r requirements.txt
```

Lancez ensuite le script de déploiement :

```bash
python deployer_planning.py
```

Utilisez `py deployer_planning.py` (Windows) ou `python3 deployer_planning.py` (macOS ou Linux) selon la commande qui a fonctionné juste avant. Les six étapes `[1/6]` à `[6/6]` défilent en quelques secondes jusqu'au message `Déploiement terminé avec succès sur le document ...`.

Le script peut être relancé sans risque, car il ne recrée que ce qui manque. Il crée les dix-sept tables, supprime `Table1`, calcule les onze jours fériés de l'année, importe les vacances scolaires (Zones A/B/C, complétables directement dans Grist pour toute année ultérieure), configure les formules réactives, déploie les dix-huit vues et la Fiche `Ressources_Gestionnaires` par résolution dynamique des noms et applique les règles ACL après sauvegarde. Relancez-le en cas d'interruption ou après un ajustement de `config_local.py`.

#### Étape 6 : partager le document dans Grist

Actualisez l'onglet de votre document dans Grist : les dix-huit pages apparaissent dans le menu de gauche. Partagez enfin le document avec les membres de votre équipe en leur attribuant le rôle `Éditeur` (les droits d'encadrement sont pilotés directement dans Grist via la case `Est_Encadrant` de la page « 👥 Gestion des agents », et les éventuels lecteurs externes via le rôle `Lecteur` associé à la table `Lecteurs_Externes`).

#### Étape 7 : mettre l'outil d'export à disposition des encadrants (facultatif)

Pour que les encadrants puissent exporter le planning vers Excel, déposez l'archive portable Windows dans le document, avec le compte `Propriétaire` : `python deployer_planning.py` ne la dépose pas. Les commandes de fabrication et de dépôt sont dans [docs/export_excel_portable.md](docs/export_excel_portable.md).

### En cas de blocage fréquent

- **La commande `python` n'est pas reconnue** : fermez puis rouvrez la fenêtre `cmd` après l'installation de Python, essayez `py` à la place de `python` sous Windows, ou relancez l'installeur Python en vérifiant que `Add python.exe to PATH` est bien coché.
- **Erreur `externally-managed-environment` sous Linux (Debian/Ubuntu récents)** : utilisez un environnement virtuel isolé avec `python3 -m venv ~/.venvs/grist-planning` puis `source ~/.venvs/grist-planning/bin/activate`, avant de lancer `python -m pip install -r requirements.txt` et `python deployer_planning.py`.
- **Le script ne lit pas vos paramètres** : vérifiez que le fichier s'appelle bien `config_local.py` (et non `config_local.py.txt`) en affichant les extensions de fichiers dans l'Explorateur Windows, et qu'il se trouve dans le même dossier que `deployer_planning.py`.
- **Erreur `SyntaxError` au lancement** : une erreur de ponctuation s'est glissée dans `config_local.py` (guillemet `"` oublié, virgule `,` manquante en fin de ligne, crochet `[ ]` ou accolade `{ }` supprimé). Comparez la ligne indiquée par le message d'erreur avec [config_local.example.py](config_local.example.py).
- **Erreur `401`, `403` ou accès refusé** : vérifiez que `GRIST_API_URL` se termine bien par `/api`, que `GRIST_API_KEY` a été copiée en entier sans espace avant ou après, et que votre compte Grist possède bien le rôle `Propriétaire` sur le document cible.
- **Blocage proxy ou certificat SSL (`SSLError`, `ProxyError`) sur réseau d'entreprise** : certains réseaux professionnels filtrent les connexions Python sortantes. Demandez à votre support informatique les paramètres de proxy (`HTTPS_PROXY`) ou le certificat racine (`REQUESTS_CA_BUNDLE`), ou effectuez ce déploiement unique depuis un poste disposant d'un accès direct à votre instance Grist.

## Export Excel et archive portable Windows

L'export produit un classeur Excel (vue annuelle, vue trimestrielle A3 imprimable, synthèse annuelle). Les encadrants l'obtiennent sans installer Python : ils téléchargent l'archive `Export_Planning_partage_portable.zip` depuis la page « 🛡️ Espace Encadrants » de Grist, l'extraient et lancent `Export_Planning_partage.exe`. Au premier lancement, la console demande l'adresse Grist, l'identifiant du document, l'année et la clé API personnelle.

Le mainteneur du projet génère l'archive sous Windows avec `build_portable_windows.bat`, puis la dépose dans Grist avec `configurer_ressources_gestionnaires.py`. La procédure complète, pour l'utilisation comme pour la fabrication, est dans [docs/export_excel_portable.md](docs/export_excel_portable.md).

Sur un poste équipé de Python, l'export se lance aussi directement :

```bash
python3 export_planning_partage.py
```

## Tests automatisés hors ligne

La suite de tests unitaires s'exécute entièrement hors ligne à partir de la configuration exemple (sans aucun appel réseau) :

```bash
GRIST_USE_EXAMPLE_CONFIG=1 python3 -m pytest tests/ -m "not integration" -v
```

Elle couvre la conformité de licence et de confidentialité, le calcul multi-années des jours fériés et des vacances scolaires, l'évaluation des formules multi-sites, `Compte_Absent` et `PAP`, l'idempotence complète de `deployer_planning.py` et `configurer_ressources_gestionnaires.py` sur serveur Grist simulé, les ACL (dont `Est_Encadrant`, `Lecteurs_Externes` et `Ressources_Gestionnaires`), les widgets HTML/JS et l'export Excel portable console.

## Auteur et licence

Auteur initial : **Aguirre MAURIN** (`aguirre.maurin@ofb.gouv.fr`) — 2026.

Ce projet est distribué sous licence **GNU General Public License v3.0 ou ultérieure (`GPL-3.0-or-later`)**, assortie d'une **clause additionnelle explicite au titre de la section 7(b)** imposant la préservation des mentions raisonnables de droit d'auteur et d'attribution dans le code source, la documentation et le pied de page de l'interface « Aide et légende ».

Consultez [LICENSE](LICENSE) pour le texte intégral non modifié de la GNU GPL v3 et [NOTICE](NOTICE) pour les mentions d'attribution et la formulation complète de la clause additionnelle section 7(b).
