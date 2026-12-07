# Planning partagé pour Grist

Solution complète de gestion de planning d'équipe, de congés, de rythmes de travail et d'opérations collectives déployée sur [Grist](https://www.getgrist.com/) et compatible avec La Suite numérique.

## Besoin métier

Les équipes et services territoriaux ont besoin d'une vision partagée des présences, absences, télétravails, astreintes et opérations collectives sans conflits d'édition de tableurs partagés. L'application remplace les classeurs bureautiques par des interfaces web intégrées dans Grist, tout en garantissant la confidentialité des commentaires individuels, arrêts maladie et arbitrages hiérarchiques.

L'outil s'adapte à tout service grâce à une configuration centralisée : année cible configurable, calendrier des jours fériés calculé automatiquement pour toute année, vacances scolaires Zones A, B ou C, organisation mono-site ou multi-sites (`0`, `1` ou `N` implantations avec seuils d'effectifs dédiés) et paramétrage dynamique des activités comptées comme absentes (`Compte_Absent`).

## Architecture technique

Le classeur Grist repose sur treize tables créées automatiquement par script, avec deux tables principales intemporelles (`Planning` et `Synthese`) pour éviter tout millésime figé dans le schéma :

- `Planning` : calendrier annuel quotidien avec calcul réactif `Etat_Agents` (JSON), effectifs présents globaux, `Effectifs_Par_Site` (JSON multi-sites), alertes de seuils et opérations collectives du jour ;
- `Synthese` : compteurs annuels par agent et par code (`CA`, `CA n-1`, `FRAC`, `RT`, `JOP`, `RC`, `TP`, `ASA`, `AM`, `ST`, `DT`, `JFT`, `ASEN`, `ASIE`, `JTEL`, `FORM`) calculés directement depuis `Planning.Etat_Agents` ;
- `Agents` : annuaire des agents, implantations, droits gestionnaire, quotités, cycles JOP et grilles de temps partiel récurrent ;
- `Demandes_Periodes` : déclarations de congés, télétravails et activités (y compris la pose et la suppression en lot des congés, absences, télétravail et temps partiels) avec détection des chevauchements, audit automatique et demandes d'annulation ;
- `Parametres_Synthese` : activation ou masquage des compteurs affichés dans « 📊 Ma synthèse » et « 📈 Synthèse annuelle » ;
- `Referentiel_Codes`, `Types_Evenements`, `Evenements_Collectifs`, `Parametres`, `Jours_Feries`, `Vacances_Scolaires`, `Planning_HTML` et `Acces_Gestionnaires`.

Dix-huit pages organisées en deux espaces composent l'interface (sept pages côté agents et onze pages sous l'espace gestionnaires), sans aucun identifiant numérique de vue codé en dur :

- Espace agents : « 📍 Situation du jour », « 📅 Planning partagé » (vue interactive pleine page avec filtres d'en-tête figés sur `Date`, `Effectif`, `Opérations / Réunions` et chaque agent, réinitialisation rapide, ancrage du défilement et panneau de saisie intégré avec pose en lot multi-motifs), « 👤 Mon espace » (semainier individuel et suivi « 📋 Mes saisies » avec suppression en lot filtrable par motif), « 📝 Déclarer une activité ou un congé », « ⏱️ Mon rythme de travail », « 📊 Ma synthèse » (compteurs individuels filtrés `> 0`, rythme actif, demandes en attente et récapitulatif mensuel imprimable) et « ❓ Aide et légende ».
- Espace gestionnaires : « 🛡️ Espace Gestionnaires » (tableau de bord synthétique), « ⚖️ Arbitrages » (frise chronologique multi-sites pour les congés, arbitrage permanent des week-ends et jours fériés travaillés `ST`/`DT`/`JFT`, conflits opérationnels, seuils de sécurité, rythmes et bascule du mode prévisionnel), « 🗂️ Historique des saisies » (détection des chevauchements et export CSV UTF-8), « 🛠️ Saisie pour un tiers », « 📌 Événements et opérations », « 👥 Gestion des agents », « 📈 Synthèse annuelle », « ⚙️ Paramètres » (seuils, case `Compte_Absent` par type d'activité et section « 📊 Compteurs affichés dans la synthèse »), « 🏷️ Légende des codes de service », « 🎉 Jours fériés » et « 🎒 Vacances scolaires ».

Les guides détaillés figurent dans [docs/guide_utilisateur_planning_grist.md](docs/guide_utilisateur_planning_grist.md), [docs/tutoriel_agents_editeurs.md](docs/tutoriel_agents_editeurs.md) et [docs/tutoriel_gestionnaires_proprietaires.md](docs/tutoriel_gestionnaires_proprietaires.md).

## Modèle de sécurité et de cloisonnement

La sécurité repose sur les règles d'accès granulaires natives de Grist via l'attribut utilisateur `user.Agent` relié à la table `Agents` (`Email`, `Actif`, `Est_Gestionnaire`). Aucune adresse courriel nominative n'est figée dans les formules ACL :

- Propriétaire (`user.Access == OWNER`) : seul habilité à modifier la structure du classeur (`-S` bloqué pour tout autre utilisateur) ;
- Gestionnaire (`user.Agent.Actif and user.Agent.Est_Gestionnaire`) : dispose des pleins pouvoirs (`+R+U+C+D`) sur le pilotage, l'arbitrage, l'annuaire et les référentiels ;
- Agent actif (`user.Agent.Actif`) : consulte le planning collectif en lecture seule, lit les compteurs activés dans `Parametres_Synthese`, ne voit que ses propres déclarations dans `Demandes_Periodes` et ses propres compteurs dans `Synthese`, dépose ses congés/activités et propose ses changements de rythme ;
- Compte extérieur ou inactif : accès totalement bloqué (`-R-U-C-D`).

Avant chaque application des règles, une sauvegarde JSON horodatée est enregistrée localement dans `sauvegardes_acl/` (ignoré par Git). En cas d'anomalie, la restauration s'effectue automatiquement ou manuellement via :

```bash
python3 configurer_droits_planning.py --restaurer sauvegardes_acl/<fichier.json>
```

## Installation et déploiement clé en main

L'installation de Python et l'exécution du script de déploiement ne concernent **que la personne qui initialise le classeur une première fois**. Une fois le document créé dans Grist, aucun agent ni gestionnaire n'a besoin d'installer Python ou d'utiliser GitHub : tout le monde accède au planning directement depuis son navigateur web.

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
3. **Sites et seuils d'effectifs** : laissez `SITES_SERVICE = []` pour un service mono-site, ou listez vos implantations avec leur seuil minimal ; ajustez `SEUIL_EFFECTIF_GLOBAL`, `SEUIL_PERMANENCE_WE` et `VALIDATION_CONGES_ACTIVE`.
4. **Équipe initiale et données de démonstration** : remplacez les fiches fictives de `AGENTS_INITIAUX` par les membres de votre équipe (en attribuant `"Est_Gestionnaire": True` à au moins un responsable), puis passez `INSERER_DONNEES_DEMO` à `False` si vous souhaitez démarrer sur un planning entièrement vierge.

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

Utilisez `py deployer_planning.py` (Windows) ou `python3 deployer_planning.py` (macOS ou Linux) selon la commande qui a fonctionné juste avant. Les cinq étapes `[1/5]` à `[5/5]` défilent en quelques secondes jusqu'au message `Déploiement terminé avec succès sur le document ...`.

Le script est strictement idempotent : il crée les douze tables, supprime `Table1`, calcule les onze jours fériés de l'année, importe les vacances scolaires (Zones A/B/C de 2026 à 2028, complétables directement dans Grist pour toute année ultérieure), configure les formules réactives, déploie les dix-sept vues par résolution dynamique des noms et applique les règles ACL après sauvegarde. Vous pouvez le relancer sans risque en cas d'interruption ou après un ajustement de `config_local.py`.

#### Étape 6 : partager le document dans Grist

Actualisez l'onglet de votre document dans Grist : les dix-sept pages apparaissent dans le menu de gauche. Partagez enfin le document avec les membres de votre équipe en leur attribuant le rôle `Éditeur` (les droits d'encadrement sont ensuite pilotés directement dans Grist via la case `Est_Gestionnaire` de la page « 👥 Gestion des agents »).

### En cas de blocage fréquent

- **La commande `python` n'est pas reconnue** : fermez puis rouvrez la fenêtre `cmd` après l'installation de Python, essayez `py` à la place de `python` sous Windows, ou relancez l'installeur Python en vérifiant que `Add python.exe to PATH` est bien coché.
- **Erreur `externally-managed-environment` sous Linux (Debian/Ubuntu récents)** : utilisez un environnement virtuel isolé avec `python3 -m venv ~/.venvs/grist-planning` puis `source ~/.venvs/grist-planning/bin/activate`, avant de lancer `python -m pip install -r requirements.txt` et `python deployer_planning.py`.
- **Le script ne lit pas vos paramètres** : vérifiez que le fichier s'appelle bien `config_local.py` (et non `config_local.py.txt`) en affichant les extensions de fichiers dans l'Explorateur Windows, et qu'il se trouve dans le même dossier que `deployer_planning.py`.
- **Erreur `SyntaxError` au lancement** : une erreur de ponctuation s'est glissée dans `config_local.py` (guillemet `"` oublié, virgule `,` manquante en fin de ligne, crochet `[ ]` ou accolade `{ }` supprimé). Comparez la ligne indiquée par le message d'erreur avec [config_local.example.py](config_local.example.py).
- **Erreur `401`, `403` ou accès refusé** : vérifiez que `GRIST_API_URL` se termine bien par `/api`, que `GRIST_API_KEY` a été copiée en entier sans espace avant ou après, et que votre compte Grist possède bien le rôle `Propriétaire` sur le document cible.
- **Blocage proxy ou certificat SSL (`SSLError`, `ProxyError`) sur réseau d'entreprise** : certains réseaux professionnels filtrent les connexions Python sortantes. Demandez à votre support informatique les paramètres de proxy (`HTTPS_PROXY`) ou le certificat racine (`REQUESTS_CA_BUNDLE`), ou effectuez ce déploiement unique depuis un poste disposant d'un accès direct à votre instance Grist.

## Export Excel et version portable Windows

Un export bureautique complet (onglets linéaire annuel, trimestriel A3 imprimable et synthèse annuelle, prenant en compte la règle dynamique `Compte_Absent`) s'exécute en ligne de commande :

```bash
python3 export_planning_partage.py
```

Pour diffuser un exécutable Windows autonome (sans Python ni droits administrateur sur les postes utilisateurs), utilisez le script de compilation PyInstaller en mode `--onedir` avec `truststore` (certificats TLS système Windows), délais réseau bornés (`20` s) et option de non-mémorisation de la clé API sur poste partagé :

```bat
build_portable_windows.bat
```

L'archive `Export_Planning_partage_portable.zip` produite embarque automatiquement la notice [LISEZ-MOI.txt](LISEZ-MOI.txt). Au premier lancement, la fenêtre de configuration pré-remplit l'adresse Grist et l'identifiant du document issus de votre configuration tout en permettant de les ajuster.

## Tests automatisés hors ligne

La suite de tests unitaires s'exécute entièrement hors ligne à partir de la configuration exemple (sans aucun appel réseau) :

```bash
GRIST_USE_EXAMPLE_CONFIG=1 python3 -m pytest tests/ -m "not integration" -v
```

Elle couvre la conformité de licence et de confidentialité, le calcul multi-années des jours fériés et des vacances scolaires, l'évaluation des formules multi-sites et `Compte_Absent`, l'idempotence complète de `deployer_planning.py` sur un serveur Grist simulé, les widgets HTML/JS (y compris exécution dans Chrome headless lorsqu'il est installé sur le poste) et l'export Excel portable.

## Auteur et licence

Auteur initial : **Aguirre MAURIN** (`aguirre.maurin@ofb.gouv.fr`) — 2026.

Ce projet est distribué sous licence **GNU General Public License v3.0 ou ultérieure (`GPL-3.0-or-later`)**, assortie d'une **clause additionnelle explicite au titre de la section 7(b)** imposant la préservation des mentions raisonnables de droit d'auteur et d'attribution dans le code source, la documentation et le pied de page de l'interface « Aide et légende ».

Consultez [LICENSE](LICENSE) pour le texte intégral non modifié de la GNU GPL v3 et [NOTICE](NOTICE) pour les mentions d'attribution et la formulation complète de la clause additionnelle section 7(b).
