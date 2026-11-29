# Mode d'emploi gestionnaires du planning partagé

Ce mémo résume les fonctions d'administration et d'arbitrage réservées à l'encadrement sous le dossier « 🛡️ Espace Gestionnaires » du menu latéral. Pour vos propres congés et activités, reportez-vous au mode d'emploi des agents.

## 1. Tableau de bord et compteurs de l'équipe

La page « 🛡️ Espace Gestionnaires » affiche une synthèse immédiate du mode de validation en cours, des demandes à instruire (congés, annulations, rythmes et temps partiel), des chevauchements éventuels et des effectifs actifs par implantation.

La page « 📈 Synthèse annuelle » présente le détail complet des compteurs de chaque agent actif (`CA`, `CA n-1`, `FRAC`, total congés, `RT`, `JOP`, `RC`, `TP`, `ASA`, `AM`, week-ends et fériés travaillés `ST`/`DT`/`JFT`, astreintes `ASEN`/`ASIE`, télétravail `JTEL`, formation `FORM` et appui technique `BTSA`), avec filtres par implantation, recherche tolérante aux accents, impression et tiroir latéral d'information.

## 2. Arbitrer les congés, les annulations, les rythmes et le temps partiel

La page « ⚖️ Arbitrage des congés » centralise toute l'instruction dans deux onglets situés en haut à gauche :

1. **Congés à arbitrer** : frise chronologique par implantation superposant absences validées, demandes en attente, demandes d'annulation, opérations collectives et vacances scolaires configurées. Le panneau latéral compare les demandes concurrentes par ordre de dépôt, signale les sous-effectifs (seuils global et par implantation) et conflits opérationnels, permet de valider, refuser (avec motif visible par l'agent) ou confirmer une annulation, et autorise le retour arrière via le bandeau de confirmation ou le bouton « Décisions récentes ».
2. **Rythmes et temps partiel** : compare pour chaque agent en attente sa situation active et sa demande (rythme annuel JOP ainsi que grille hebdomadaire de temps partiel pour les quotités inférieures à 100 %), avec boutons directs **Valider** et **Refuser** et possibilité de retour arrière.
3. **Bascule du mode de validation** : le bandeau supérieur permet d'alterner entre le mode « Validation hiérarchique active » et le mode « Saisie prévisionnelle libre » (dans lequel les absences et rythmes saisis s'appliquent d'office comme « Saisie prévisionnelle », sauf les congés déjà arbitrés par un gestionnaire).

## 3. Historique des saisies, saisie pour un tiers et opérations collectives

1. **🗂️ Historique des saisies** : permet de filtrer toutes les déclarations de l'année par agent, par type ou par statut, d'isoler en un clic les doubles saisies via la case « Chevauchements uniquement », de modifier ou supprimer directement une ligne et d'exporter les résultats au format CSV UTF-8.
2. **🛠️ Saisie pour un tiers** : permet d'enregistrer une absence ou une activité au nom de n'importe quel agent actif (avec le même contrôle strict anti-chevauchement).
3. **📌 Événements et opérations** : permet d'ajouter des réunions de service ou opérations collectives ciblant tout le service ou certains agents (lorsqu'aucun agent n'est précisé, le planning affiche l'indication « À préciser » au survol).

## 4. Gérer les agents, les codes et les paramètres

1. **👥 Gestion des agents** : permet de filtrer l'effectif par implantation (en mode multi-sites), d'afficher ou masquer les agents désactivés, d'ajouter un nouvel agent (création simultanée dans `Agents` et `Synthese`), d'ajuster sa quotité, son ordre d'affichage, son rythme, son temps partiel récurrent ou ses droits gestionnaire, et de le désactiver en fin de contrat tout en conservant son historique annuel. Après toute création d'agent, pensez à ouvrir le menu Grist « Partager le document » pour accorder le droit Éditeur à son adresse courriel.
2. **⚙️ Paramètres**, **🏷️ Légende des codes de service**, **🎉 Jours fériés** et **🎒 Vacances scolaires** : permettent d'ajuster les seuils de sécurité d'effectifs (global, permanence week-end et par site), la case `Compte_Absent` sur chaque type d'activité ou d'événement collectif, les libellés des codes, les jours fériés et les périodes de vacances scolaires.

## 5. Exporter vers Excel

L'export vers le classeur Excel (onglets linéaire, trimestriel A3 recto-verso et synthèse annuelle, respectant le paramétrage dynamique `Compte_Absent`) s'exécute via `export_planning_partage.py` ou via l'exécutable portable Windows (`--onedir`) compilé avec `build_portable_windows.bat`.
