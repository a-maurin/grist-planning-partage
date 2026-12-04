# Mode d'emploi gestionnaires du planning partagé

Ce mémo résume les fonctions d'administration et d'arbitrage réservées à l'encadrement sous le dossier « 🛡️ Espace Gestionnaires » du menu latéral. Pour vos propres congés et activités, reportez-vous au mode d'emploi des agents.

## 1. Tableau de bord et compteurs de l'équipe

La page « 🛡️ Espace Gestionnaires » affiche une synthèse immédiate du mode de validation en cours, des demandes à instruire (congés, vœux `ST`/`DT`/`JFT`, annulations, rythmes et temps partiel), des chevauchements éventuels et des effectifs actifs par implantation.

La page « 📈 Synthèse annuelle » présente le détail complet des compteurs de chaque agent actif (`CA`, `CA n-1`, `FRAC`, total congés, `RT`, `JOP`, `RC`, `TP`, `ASA`, `AM`, week-ends et fériés travaillés `ST`/`DT`/`JFT`, astreintes `ASEN`/`ASIE`, télétravail `JTEL`, formation `FORM` et appui technique `BTSA`), avec filtres par implantation, recherche tolérante aux accents, impression et tiroir latéral d'information.

## 2. Arbitrer les congés, les week-ends/fériés travaillés, les annulations et les rythmes

La page « ⚖️ Arbitrages » centralise toute l'instruction dans trois onglets situés en haut à gauche :

1. **Congés à arbitrer** : frise chronologique par implantation superposant absences validées, demandes en attente, demandes d'annulation, opérations collectives et vacances scolaires configurées. Le panneau latéral compare les demandes concurrentes par ordre de dépôt, signale les sous-effectifs (seuils global et par implantation) et conflits opérationnels, permet de valider, refuser (avec motif visible par l'agent) ou confirmer une annulation, et autorise le retour arrière via le bandeau de confirmation ou le bouton « Décisions récentes ».
2. **WE et fériés** : dédié aux candidatures `ST`, `DT` et `JFT` (soumises à arbitrage en permanence, y compris en mode prévisionnel libre, contrairement aux astreintes `ASEN`/`ASIE` qui restent directes). Lorsque le mode prévisionnel est actif, la page s'ouvre directement sur cet onglet. Deux filtres distinguent les dates **À arbitrer** (avec pastilles `Conflit` si `validés + en attente > seuil_permanence_we`, ou `Sans conflit`) et **Tous les WE et fériés** (pour revoir une date déjà validée via **Refuser** ou **Repasser en attente**). Le panneau comparatif trie les candidats par équité annuelle (`ST + DT + JFT` validés) puis ancienneté de dépôt, indique le site en configuration multi-sites, la portée (`WE complet (ST + DT)` ou journée seule), les astreintes ou absences sur le week-end, et propose un bouton rapide **Valider tout le week-end** lorsqu'aucun conflit ne dépasse la cible (toute décision reste réversible via « Décisions récentes »).
3. **Rythmes et temps partiel** : compare pour chaque agent en attente sa situation active et sa demande (rythme annuel JOP ainsi que grille hebdomadaire de temps partiel pour les quotités inférieures à 100 %), avec boutons directs **Valider** et **Refuser** et possibilité de retour arrière.
4. **Bascule du mode de validation** : le bandeau supérieur permet d'alterner entre le mode « Validation hiérarchique active » et le mode « Saisie prévisionnelle libre » (dans lequel les congés et rythmes saisis s'appliquent d'office comme « Saisie prévisionnelle », tandis que les vœux `ST`, `DT` et `JFT` restent soumis à arbitrage gestionnaire).

## 3. Historique des saisies, saisie pour un tiers et opérations collectives

1. **🗂️ Historique des saisies** : permet de filtrer toutes les déclarations de l'année par agent, par type ou par statut, d'isoler en un clic les doubles saisies via la case « Chevauchements uniquement », de modifier ou supprimer directement une ligne et d'exporter les résultats au format CSV UTF-8.
2. **🛠️ Saisie pour un tiers** : permet d'enregistrer une absence, une activité ou une présence exceptionnelle (onglet dédié) au nom de n'importe quel agent actif, avec le même contrôle strict anti-chevauchement. Les `ST`, `DT` et `JFT` saisis par un gestionnaire pour un tiers sont validés d'office, tandis que les propres saisies `ST`, `DT` et `JFT` d'un gestionnaire restent en attente d'arbitrage. Dans le tiroir de « 📅 Planning partagé », le bouton contextuel **Déclarer présent ce créneau** permet également en mode gestionnaire de libérer ponctuellement une journée ou demi-journée sur une saisie déjà validée.
3. **📌 Événements et opérations** : permet d'ajouter des réunions de service ou opérations collectives ciblant tout le service ou certains agents (lorsqu'aucun agent n'est précisé, le planning affiche l'indication « À préciser » au survol).

## 4. Gérer les agents, les codes et les paramètres

1. **👥 Gestion des agents** : permet de filtrer l'effectif par implantation (en mode multi-sites), d'afficher ou masquer les agents désactivés, d'ajouter un nouvel agent (création simultanée dans `Agents` et `Synthese`), d'ajuster sa quotité, son ordre d'affichage, son rythme, son temps partiel récurrent ou ses droits gestionnaire, et de le désactiver en fin de contrat tout en conservant son historique annuel. Après toute création d'agent, pensez à ouvrir le menu Grist « Partager le document » pour accorder le droit Éditeur à son adresse courriel.
2. **⚙️ Paramètres**, **🏷️ Légende des codes de service**, **🎉 Jours fériés** et **🎒 Vacances scolaires** : permettent d'ajuster les seuils de sécurité d'effectifs (global, permanence week-end et par site), la case `Compte_Absent` sur chaque type d'activité ou d'événement collectif, les compteurs activés dans « 📊 Ma synthèse » et « 📈 Synthèse annuelle » (section « 📊 Compteurs affichés dans la synthèse »), les libellés des codes, les jours fériés et les périodes de vacances scolaires.

## 5. Exporter vers Excel

L'export vers le classeur Excel (onglets linéaire, trimestriel A3 recto-verso et synthèse annuelle, respectant le paramétrage dynamique `Compte_Absent`) s'exécute via `export_planning_partage.py` ou via l'exécutable portable Windows (`--onedir`) compilé avec `build_portable_windows.bat`.
