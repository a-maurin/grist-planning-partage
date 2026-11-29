# Planning partagé pour Grist

Solution complète de gestion de planning d'équipe, de congés, de rythmes de travail et d'opérations collectives déployée sur [Grist](https://www.getgrist.com/) et compatible avec La Suite numérique.

## Besoin métier

Les équipes et services territoriaux ont besoin d'une vision partagée des présences, absences, télétravails, astreintes et opérations collectives sans conflits d'édition de tableurs partagés. L'application remplace les classeurs bureautiques par des interfaces web intégrées dans Grist, tout en garantissant la confidentialité des commentaires individuels, arrêts maladie et arbitrages hiérarchiques.

L'outil s'adapte à tout service grâce à une configuration centralisée : année cible configurable, calendrier des jours fériés calculé automatiquement pour toute année, vacances scolaires Zones A, B ou C, organisation mono-site ou multi-sites (`0`, `1` ou `N` implantations avec seuils d'effectifs dédiés) et paramétrage dynamique des activités comptées comme absentes (`Compte_Absent`).

## Architecture technique

Le classeur Grist repose sur douze tables créées automatiquement par script, avec deux tables principales intemporelles (`Planning` et `Synthese`) pour éviter tout millésime figé dans le schéma :

- `Planning` : calendrier annuel quotidien avec calcul réactif `Etat_Agents` (JSON), effectifs présents globaux, `Effectifs_Par_Site` (JSON multi-sites), alertes de seuils et opérations collectives du jour ;
- `Synthese` : compteurs annuels par agent et par code (`CA`, `CA n-1`, `FRAC`, `RT`, `JOP`, `RC`, `TP`, `ASA`, `AM`, `ST`, `DT`, `JFT`, `ASEN`, `ASIE`, `JTEL`, `FORM`, `BTSA`) calculés directement depuis `Planning.Etat_Agents` ;
- `Agents` : annuaire des agents, implantations, droits gestionnaire, quotités, cycles JOP et grilles de temps partiel récurrent ;
- `Demandes_Periodes` : déclarations de congés, télétravails et activités avec détection des chevauchements, audit automatique et demandes d'annulation ;
- `Referentiel_Codes`, `Types_Evenements`, `Evenements_Collectifs`, `Parametres`, `Jours_Feries`, `Vacances_Scolaires`, `Planning_HTML` et `Acces_Gestionnaires`.

Dix-sept pages organisées en deux espaces composent l'interface (six pages côté agents et onze pages sous l'espace gestionnaires), sans aucun identifiant numérique de vue codé en dur :

- Espace agents : « 📍 Situation du jour », « 📅 Planning partagé » (vue interactive pleine page avec filtres d'en-tête figés sur `Date`, `Effectif`, `Opérations / Réunions` et chaque agent, réinitialisation rapide et ancrage du défilement), « 👤 Mon espace » (semainier individuel et suivi « 📋 Mes saisies »), « 📝 Déclarer une activité ou un congé », « ⏱️ Mon rythme de travail » et « ❓ Aide et légende ».
- Espace gestionnaires : « 🛡️ Espace Gestionnaires » (tableau de bord synthétique), « ⚖️ Arbitrage des congés » (frise chronologique multi-sites, conflits opérationnels, seuils de sécurité, rythmes et bascule du mode prévisionnel), « 🗂️ Historique des saisies » (détection des chevauchements et export CSV UTF-8), « 🛠️ Saisie pour un tiers », « 📌 Événements et opérations », « 👥 Gestion des agents », « 📈 Synthèse annuelle », « ⚙️ Paramètres » (seuils et case `Compte_Absent` par type d'activité), « 🏷️ Légende des codes de service », « 🎉 Jours fériés » et « 🎒 Vacances scolaires ».

Les guides détaillés figurent dans [docs/guide_utilisateur_planning_grist.md](docs/guide_utilisateur_planning_grist.md), [docs/tutoriel_agents_editeurs.md](docs/tutoriel_agents_editeurs.md) et [docs/tutoriel_gestionnaires_proprietaires.md](docs/tutoriel_gestionnaires_proprietaires.md).

## Modèle de sécurité et de cloisonnement

La sécurité repose sur les règles d'accès granulaires natives de Grist via l'attribut utilisateur `user.Agent` relié à la table `Agents` (`Email`, `Actif`, `Est_Gestionnaire`). Aucune adresse courriel nominative n'est figée dans les formules ACL :

- Propriétaire (`user.Access == OWNER`) : seul habilité à modifier la structure du classeur (`-S` bloqué pour tout autre utilisateur) ;
- Gestionnaire (`user.Agent.Actif and user.Agent.Est_Gestionnaire`) : dispose des pleins pouvoirs (`+R+U+C+D`) sur le pilotage, l'arbitrage, l'annuaire et les référentiels ;
- Agent actif (`user.Agent.Actif`) : consulte le planning collectif en lecture seule, ne voit que ses propres déclarations dans `Demandes_Periodes` et ses propres compteurs dans `Synthese`, dépose ses congés/activités et propose ses changements de rythme ;
- Compte extérieur ou inactif : accès totalement bloqué (`-R-U-C-D`).

Avant chaque application des règles, une sauvegarde JSON horodatée est enregistrée localement dans `sauvegardes_acl/` (ignoré par Git). En cas d'anomalie, la restauration s'effectue automatiquement ou manuellement via :

```bash
python3 configurer_droits_planning.py --restaurer sauvegardes_acl/<fichier.json>
```

## Installation et déploiement clé en main

### Prérequis

Sur votre instance Grist (ou La Suite numérique), le déploiement requiert un compte administrateur disposant du rôle `Propriétaire` et d'une clé API Grist personnelle. L'instance doit autoriser les widgets personnalisés (`custom-widget-builder` et `renderhtml`).

Sur le poste d'administration, Python 3.10 ou supérieur suffit. Installez les dépendances :

```bash
pip install -r requirements.txt
```

### Déploiement pas à pas sur un document Grist vierge

1. Copiez [config_local.example.py](config_local.example.py) vers `config_local.py` (ignoré par Git).
2. Renseignez la connexion API (`GRIST_API_URL`, `GRIST_API_KEY`, qui peuvent aussi être placés dans un fichier `.env` ou des variables d'environnement), l'identification de la cible (`ORG_ID`, `WORKSPACE_NAME`, `DOC_NAME`, et `DOC_ID` si vous ciblez un document vierge déjà créé ; laissez le marqueur par défaut pour créer le document automatiquement), le nom du service (`SERVICE_NOM`, `SERVICE_SLUG`), l'année (`PLANNING_ANNEE`), la zone de vacances scolaires (`ZONE_VACANCES` : `Zone A`, `Zone B`, `Zone C` ou `""`), vos sites (`SITES_SERVICE` : `[]` en mono-site ou liste de sites avec seuils) et l'annuaire initial (`AGENTS_INITIAUX`).
3. Lancez l'orchestrateur unique depuis la racine du dépôt :

```bash
python3 deployer_planning.py
```

Le script est strictement idempotent : il crée les douze tables, supprime `Table1`, calcule les onze jours fériés de l'année, importe les vacances scolaires (Zones A/B/C de 2026 à 2028, complétables directement dans Grist pour toute année ultérieure), configure les formules réactives, déploie les dix-sept vues par résolution dynamique des noms et applique les règles ACL après sauvegarde.
4. Partagez enfin le document dans Grist avec les membres de votre équipe en leur attribuant le rôle `Éditeur` (les droits d'encadrement sont pilotés par la case `Est_Gestionnaire` dans « 👥 Gestion des agents »).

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
