# Guide d'utilisation du planning partagé Grist

Ce guide présente le fonctionnement du planning partagé déployé sur Grist. L'outil remplace les anciens classeurs partagés pour offrir une consultation simultanée sans verrouillage, une déclaration guidée des congés et des activités, ainsi qu'un suivi en temps réel des effectifs présents.

## 1. Fiche pratique pour les agents

### Consulter la situation du jour

La page « 📍 Situation du jour » s'affiche dès l'ouverture et présente l'état des présences, du télétravail, des activités comptées comme absentes, des congés et des repos du service pour une date donnée. Une barre de navigation permet d'avancer jour par jour, de choisir une date sur le calendrier ou de revenir à la journée en cours. Les événements collectifs planifiés sur la date sélectionnée apparaissent en haut de l'écran, suivis des colonnes de répartition des agents avec indication des créneaux fractionnés (matin ou après-midi) et des commentaires éventuels au survol.

### Consulter le planning collectif

La vue « 📅 Planning partagé » affiche l'ensemble de l'année configurée avec une colonne par agent actif. Les contrôles situés en tête de page permettent de filtrer l'affichage par implantation (lorsque le service est multi-sites), d'accéder directement à un mois et de revenir à la date du jour. Une ligne de filtres d'en-tête figée permet en outre de filtrer en direct sur `Date`, `Effectif`, `Opérations / Réunions` et chaque colonne d'agent, avec réinitialisation en un clic et maintien de la position de lecture grâce à l'ancrage du défilement. Les périodes de vacances scolaires paramétrées sont mises en évidence sur la colonne des dates. Un tiroir latéral intégré permet de saisir directement une absence ou une activité tout en gardant le planning sous les yeux.

### Gérer son emploi du temps dans Mon espace

La page « 👤 Mon espace » regroupe votre suivi individuel côte à côte sur un seul écran :
1. Le semainier interactif (à gauche) affiche votre planning semaine par semaine du lundi au dimanche avec le bilan hebdomadaire des présences, repos et absences.
2. Le bloc guidé « 📋 Mes saisies » (à droite) rassemble toutes vos déclarations personnelles sous forme de cartes lisibles avec filtres rapides (`Tout`, `Congés`, `Activités`, `En attente`, `Refusées`), menu de tri, barre de recherche et bouton **Supprimer en lot** (filtrable par motif, à partir d'une date donnée et éventuellement par jour de la semaine) pour les congés, absences, télétravail et temps partiels supprimables. Vous pouvez y modifier ou supprimer directement une activité, une saisie en attente ou une absence posée en mode prévisionnel libre, ou demander l'annulation d'un congé déjà validé.

### Consulter sa synthèse personnelle

La page « 📊 Ma synthèse », accessible sous « 👤 Mon espace », présente à chaque agent ses compteurs annuels validés par famille (`> 0` et activés dans `Parametres_Synthese`), son rythme de travail actif, ses demandes encore en attente et un récapitulatif mensuel imprimable réconcilié avec la synthèse annuelle. Les gestionnaires y disposent d'un sélecteur pour consulter la fiche individuelle de n'importe quel agent actif.

### Déclarer une activité ou un congé

Le formulaire de déclaration est disponible dans « 📅 Planning partagé » et sur la page dédiée « 📝 Déclarer une activité ou un congé ». Votre identité est détectée automatiquement via votre session Grist.

Les week-ends et jours fériés sont exclus automatiquement sur les périodes de plusieurs jours, sauf lorsque vous cochez explicitement l'option pour un week-end ou férié travaillé (codes `ST`, `DT`, `JFT`, `ASEN`, `ASIE` inclus d'office). Les dépôts qui se chevauchent avec une saisie existante sur la même demi-journée sont détectés et contrôlés avant enregistrement.

Concernant les natures de saisie :
1. L'onglet « Congé et télétravail » regroupe les congés (`CA`, `CA n-1`, `RT`, `FRAC`, `RH`, `JOP`, `RC`), le télétravail (`JTEL`) et les absences (`ASA`, `AM`, `TP`). Pour tous les motifs de cet onglet (hors retour à présent), l'option « Poser en lot (récurrence sur la période) » permet d'indiquer la fréquence (chaque semaine, toutes les 2, 3 ou 4 semaines) et le premier jour à poser : la date de fin se pré-remplit jusqu'au 31 décembre de l'année du planning, en ignorant automatiquement les jours fériés, JOP, temps partiels et saisies existantes sur le même créneau. Sur une plage de plusieurs jours, les repos cycliques JOP et les demi-journées de temps partiel récurrent sont préservés automatiquement pour les congés annuels, RTT, fractionnements, repos compensateurs et ASA.
2. L'onglet « Activité et mission » propose la liste des activités configurées par votre service (`Formation`, `Réunion de service`, missions de terrain, appui technique, travaux de week-end et astreintes). Les activités courantes et les astreintes (`ASEN`, `ASIE`) sont validées d'office ; celles cochées « Compte absent » dans les paramètres par l'encadrement retranchent l'agent des effectifs présents (journée ou demi-journée) tout en restant en déclaration directe. En revanche, les week-ends et jours fériés travaillés (`ST`, `DT`, `JFT`) saisis par un agent passent systématiquement en statut « En attente » pour arbitrage gestionnaire (y compris en mode prévisionnel libre) et apparaissent en pointillés (`ST ?`, `DT ?`, `JFT ?`) jusqu'à décision.
3. Pour revenir à présent sur une saisie simple d'une journée, cliquez dessus dans « 📅 Planning partagé » (ou dans « 📋 Mes saisies ») puis sur **Supprimer**. Le bouton contextuel **Déclarer présent ce créneau** (dans le tiroir du Planning partagé) et l'onglet **Présence exceptionnelle** (dans le formulaire autonome) sont réservés aux cas particuliers : travailler un JOP ou un temps partiel, ne pas participer à un événement collectif ou libérer une journée isolée dans une plage multi-jours (et, en mode gestionnaire, libérer ponctuellement un créneau déjà validé).

### Régler son rythme de travail et son temps partiel récurrent

La page « ⏱️ Mon rythme de travail » affiche à gauche votre rythme actif et, à droite, le formulaire de demande de changement :
1. Choisissez votre rythme annuel (5 jours classiques, 4,5 jours avec demi-journée hebdomadaire, 4,5 jours avec un jour toutes les deux semaines ou 4 jours hebdomadaires).
2. Si votre quotité de travail est inférieure à 100 %, une grille hebdomadaire du lundi au vendredi (matin et après-midi) s'affiche automatiquement pour déclarer vos demi-journées fixes de temps partiel.
3. En mode validation hiérarchique, la demande est transmise aux gestionnaires ; en mode saisie prévisionnelle libre, elle s'applique immédiatement.

### Consulter la légende et l'aide

La page « ❓ Aide et légende » présente en lecture seule un mode d'emploi succinct ainsi que la légende complète des codes classés par famille, avec l'indication dynamique du décompte présent ou absent pour chacun d'eux.

## 2. Fiche pratique pour les gestionnaires et l'encadrement

Les fonctions d'administration sont regroupées sous le dossier « 🛡️ Espace Gestionnaires », invisible et inaccessible aux agents sans droits d'encadrement.

### Tableau de bord gestionnaires

La page parente « 🛡️ Espace Gestionnaires » résume en temps réel le mode de validation actif, le nombre de congés en attente, les vœux de week-ends et jours fériés travaillés (`ST`, `DT`, `JFT`) en attente, les demandes d'annulation, les demandes de rythme ou temps partiel, les chevauchements détectés et les effectifs actifs répartis par implantation.

### Arbitrer les congés, les week-ends/fériés travaillés et les rythmes

La page « ⚖️ Arbitrages » réunit en un écran unique toute l'instruction :
1. L'onglet « Congés à arbitrer » affiche la frise chronologique par implantation avec les effectifs projetés, les conflits éventuels avec des opérations collectives ou les seuils de sécurité, le panneau comparatif par ancienneté de dépôt et les boutons de validation, refus avec motif ou traitement des annulations (avec fonction de retour arrière sur les décisions récentes).
2. L'onglet « WE et fériés » (ouvert directement lorsque le mode prévisionnel libre est actif) regroupe les candidatures `ST`, `DT` et `JFT` avec deux modes d'affichage (« À arbitrer » avec pastilles `Conflit` ou `Sans conflit` selon le seuil de permanence, et « Tous les WE et fériés » pour revoir une date déjà validée). Le panneau comparatif trie les candidats par équité annuelle (`ST + DT + JFT` validés) puis date de dépôt, affiche la ventilation par site (en configuration multi-sites), la portée (`WE complet (ST + DT)` ou journée seule), les astreintes ou absences sur le même week-end et un bouton rapide « Valider tout le week-end » lorsqu'il n'y a pas de conflit.
3. L'onglet « Rythmes et temps partiel » affiche côte à côte la situation actuelle et le souhait demandé pour chaque agent en attente, avec validation ou refus en un clic.
4. Le bandeau supérieur permet de basculer à tout moment entre le mode saisie prévisionnelle libre (applicable aux congés et rythmes uniquement ; les `ST`, `DT` et `JFT` restent toujours soumis à arbitrage) et le mode validation hiérarchique active.

### Consulter l'historique, saisir pour un tiers et gérer les opérations

La page « 🗂️ Historique des saisies » offre une vue filtrable sur toutes les déclarations de l'année (recherche libre, filtre par agent, type, statut et case « Chevauchements uniquement »), un tri par clic sur les en-têtes de colonnes, la modification et la suppression directe ainsi qu'un export CSV UTF-8.

Les pages « 🛠️ Saisie pour un tiers » et « 📌 Événements et opérations » permettent respectivement de déclarer au nom d'un agent indisponible et de programmer des opérations ou réunions collectives.

### Gérer les agents et les paramètres annuels

La page « 👥 Gestion des agents » permet d'ajouter un nouvel arrivant (en créant automatiquement sa fiche `Agents` et sa ligne `Synthese`), de modifier son implantation, son ordre d'affichage, sa quotité, son rythme ou son temps partiel, et de désactiver un agent parti tout en conservant son historique annuel. Lors de l'ajout d'un nouvel agent, pensez également à l'inviter dans le menu Grist « Partager le document » avec le rôle Éditeur.

La page « 📈 Synthèse annuelle » présente le bilan chiffré de l'ensemble des compteurs activés avec export imprimable et fiche détaillée en panneau latéral. Les pages « ⚙️ Paramètres » (seuils d'effectifs, case `Compte_Absent` sur les types d'activités et section « 📊 Compteurs affichés dans la synthèse » pilotant « 📊 Ma synthèse » et « 📈 Synthèse annuelle »), « 🏷️ Légende des codes de service », « 🎉 Jours fériés » et « 🎒 Vacances scolaires » complètent les réglages annuels. L'export vers Excel s'effectue via `export_planning_partage.py` ou l'exécutable portable Windows (`--onedir`).
