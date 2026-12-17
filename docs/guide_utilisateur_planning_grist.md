# Guide d'utilisation du planning partagé Grist

Ce guide présente le fonctionnement du planning partagé déployé sur Grist. L'outil remplace les anciens classeurs partagés pour offrir une consultation simultanée sans verrouillage, une déclaration guidée des congés et des activités, le suivi des permanences « Prêt à partir » (`PAP`) ainsi qu'un calcul en temps réel des effectifs présents par demi-journée.

## 1. Fiche pratique pour les agents

### Consulter la situation du jour

La page « 📍 Situation du jour » s'affiche dès l'ouverture et présente l'état des présences, des permanences `PAP`, du télétravail (`TT` / `1/2 TT`), des activités comptées comme absentes, des congés et des repos (`Repos`, `JF`, `RH`) du service pour une date donnée. Une barre de navigation permet d'avancer jour par jour, de choisir une date sur le calendrier ou de revenir à la journée en cours. Les événements collectifs planifiés sur la date sélectionnée apparaissent en haut de l'écran, suivis des colonnes de répartition des agents avec indication des créneaux fractionnés (matin ou après-midi) et des commentaires éventuels au survol.

### Consulter le planning collectif

La vue « 📅 Planning partagé » affiche l'ensemble de l'année configurée avec une colonne par agent actif. Les contrôles situés en tête de page permettent de filtrer l'affichage par implantation (lorsque le service est multi-sites), d'accéder directement à un mois et de revenir à la date du jour. Une ligne de filtres d'en-tête figée permet en outre de filtrer en direct sur `Date`, `Effectif` (affiché par demi-journée matin et après-midi), `Opérations / Réunions` et chaque colonne d'agent, avec réinitialisation en un clic et maintien de la position de lecture grâce à l'ancrage du défilement. Les périodes de vacances scolaires paramétrées sont mises en évidence sur la colonne des dates, et les permanences `PAP` apparaissent directement sur les créneaux concernés. Un tiroir latéral intégré permet de saisir directement une absence ou une activité (et, pour les encadrants, d'arbitrer directement une demande en attente) tout en gardant le planning sous les yeux.

### Gérer son emploi du temps dans Mon espace

La page « 👤 Mon espace » regroupe votre suivi individuel côte à côte sur un seul écran :
1. Le semainier interactif (à gauche) affiche votre planning semaine par semaine du lundi au dimanche avec le bilan hebdomadaire des présences, repos et absences.
2. Le bloc guidé « 📋 Mes saisies » (à droite) rassemble toutes vos déclarations personnelles sous forme de cartes lisibles avec filtres rapides (`Tout`, `Congés`, `Activités`, `En attente`, `Refusées`), menu de tri, barre de recherche et bouton **Supprimer en lot** (filtrable par motif, à partir d'une date donnée et éventuellement par jour de la semaine) pour les congés, absences, télétravail et temps partiels supprimables. Vous pouvez y modifier ou supprimer directement une activité, une saisie en attente ou une absence posée en mode prévisionnel libre, ou demander l'annulation d'un congé déjà validé.

### Consulter sa synthèse personnelle

La page « 📊 Ma synthèse », accessible sous « 👤 Mon espace », présente à chaque agent ses compteurs annuels validés par famille parmi les 26 compteurs sur 7 familles (`> 0` et activés dans `Parametres_Synthese`, les codes `MO`, `CM`, `CPAT` et `ADOP` restant masqués par défaut), son rythme de travail actif (`JOP` et grille `TP`), ses demandes encore en attente et un récapitulatif mensuel imprimable réconcilié avec la synthèse annuelle. Les encadrants y disposent d'un sélecteur pour consulter la fiche individuelle de n'importe quel agent actif.

### Déclarer une activité ou un congé

Le formulaire de déclaration est disponible dans « 📅 Planning partagé » et sur la page dédiée « 📝 Déclarer une activité ou un congé ». Votre identité est détectée automatiquement via votre session Grist.

Les week-ends et jours fériés sont exclus automatiquement sur les périodes de plusieurs jours, sauf lorsque vous cochez explicitement l'option pour un week-end ou férié travaillé (codes `ST`, `DT`, `JFT`, `ASEN`, `ASIE` inclus d'office). Les dépôts qui se chevauchent avec une saisie existante sur la même demi-journée sont détectés et contrôlés avant enregistrement.

Concernant les natures de saisie :
1. L'onglet « Congé et télétravail » regroupe les congés annuels et assimilés (`CA`, `CA n-1`, `CA-FRAC`, `CAEX`, `CAMA`), les RTT et récupérations (`RTT`, `CET`, `REC`, `RJOP`, `RHN`, `JSOL`), les repos (`JOP`, `TP`), le télétravail flottant (`TT_FLOT`, affiché `TT` ou `1/2 TT` sur le planning) et les autorisations ou arrêts (`ASA`, `MO`, `CM`, `CPAT`, `ADOP`). Pour tous les motifs de cet onglet (hors retour à présent), l'option « Poser en lot (récurrence sur la période) » permet d'indiquer la fréquence (chaque semaine, toutes les 2, 3 ou 4 semaines) et le premier jour à poser : la date de fin se pré-remplit jusqu'au 31 décembre de l'année du planning, en ignorant automatiquement les jours fériés, JOP, temps partiels et saisies existantes sur le même créneau. Sur une plage de plusieurs jours, les repos cycliques `JOP` et les demi-journées de temps partiel récurrent (`TP`) sont préservés automatiquement.
2. L'onglet « Activité et mission » propose la liste des activités configurées par votre service (`FORM`, réunions de service, missions de terrain, appui technique, travaux de week-end et astreintes). Les activités courantes et les astreintes (`ASEN`, `ASIE`) sont validées d'office ; celles cochées « Compte absent » dans les paramètres par l'encadrement retranchent l'agent des effectifs présents (journée ou demi-journée) tout en restant en déclaration directe. En revanche, les week-ends et jours fériés travaillés (`ST`, `DT`, `JFT`) saisis par un agent passent systématiquement en statut « En attente » pour arbitrage encadrant (y compris en mode prévisionnel libre) et apparaissent en pointillés (`ST ?`, `DT ?`, `JFT ?`) jusqu'à décision.
3. Pour revenir à présent sur une saisie simple d'une journée, cliquez dessus dans « 📅 Planning partagé » (ou dans « 📋 Mes saisies ») puis sur **Supprimer**. Le bouton contextuel **Déclarer présent ce créneau** (dans le tiroir du Planning partagé) et l'onglet **Présence exceptionnelle** (dans le formulaire autonome) sont réservés aux cas particuliers : travailler un `JOP` ou un temps partiel `TP`, ne pas participer à un événement collectif ou libérer une journée isolée dans une plage multi-jours (et, en mode encadrant, libérer ponctuellement un créneau déjà validé).

### Régler son rythme de travail et son temps partiel récurrent

La page « ⏱️ Mon rythme de travail » affiche à gauche votre rythme actif et, à droite, le formulaire de demande de changement :
1. Choisissez votre rythme annuel (5 jours classiques, 4,5 jours avec demi-journée hebdomadaire, 4,5 jours avec un jour toutes les deux semaines ou 4 jours hebdomadaires) : ce réglage pilote exclusivement les repos cycliques `JOP`.
2. Si votre quotité de travail est inférieure à 100 %, une grille hebdomadaire du lundi au vendredi (matin et après-midi) s'affiche automatiquement pour déclarer séparément vos demi-journées fixes de temps partiel (`TP`).
3. En mode validation hiérarchique, la demande est transmise aux encadrants ; en mode saisie prévisionnelle libre, elle s'applique immédiatement.

### Consulter la légende et l'aide

La page « ❓ Aide et légende » présente en lecture seule un mode d'emploi succinct ainsi que la légende complète des codes classés par famille, avec l'indication dynamique du décompte présent ou absent pour chacun d'eux.

## 2. Fiche pratique pour l'encadrement

Les fonctions d'administration sont regroupées sous le dossier « 🛡️ Espace Encadrants », piloté par la case `Est_Encadrant` (invisible et inaccessible aux agents sans droit d'encadrement ; le rôle `OWNER` reste réservé au compte technique pour la structure `-S`).

### Tableau de bord encadrants et outil d'export portable

La page parente « 🛡️ Espace Encadrants » résume en temps réel le mode de validation actif, le nombre de congés en attente, les vœux de week-ends et jours fériés travaillés (`ST`, `DT`, `JFT`) en attente, les demandes d'annulation, les demandes de rythme ou temps partiel, les chevauchements détectés et les effectifs actifs répartis par implantation.

Sous ce tableau de bord, le bloc Fiche natif **« 📦 Outil d'export Excel portable (Windows) »** (`Ressources_Gestionnaires`) permet aux encadrants actifs de télécharger directement l'archive autonome `Export_Planning_partage_portable.zip` (< 10 Mo, mode console guidé sans Tkinter, clé API chiffrée via Windows DPAPI). Seul le compte technique `OWNER` peut y déposer ou remplacer l'archive.

### Arbitrer les congés, les week-ends/fériés travaillés et les rythmes

La page « ⚖️ Arbitrages » réunit en un écran unique toute l'instruction (les demandes en attente peuvent également être arbitrées directement depuis le tiroir latéral de « 📅 Planning partagé ») :
1. L'onglet « Congés à arbitrer » affiche la frise chronologique par implantation avec les effectifs projetés par demi-journée (matin et après-midi), les conflits éventuels avec des opérations collectives ou les seuils de sécurité, le panneau comparatif par ancienneté de dépôt et les boutons de validation, refus avec motif ou traitement des annulations (avec fonction de retour arrière sur les décisions récentes).
2. L'onglet « WE et fériés » (ouvert directement lorsque le mode prévisionnel libre est actif) regroupe les candidatures `ST`, `DT` et `JFT` avec deux modes d'affichage (« À arbitrer » avec pastilles `Conflit` ou `Sans conflit` selon le seuil de permanence, et « Tous les WE et fériés » pour revoir une date déjà validée). Le panneau comparatif trie les candidats par équité annuelle (`ST + DT + JFT` validés) puis date de dépôt, affiche la ventilation par site (en configuration multi-sites), la portée (`WE complet (ST + DT)` ou journée seule), les astreintes ou absences sur le même week-end et un bouton rapide « Valider tout le week-end » lorsqu'il n'y a pas de conflit.
3. L'onglet « Rythmes et temps partiel » affiche côte à côte la situation actuelle (`JOP` et `TP`) et le souhait demandé pour chaque agent en attente, avec validation ou refus en un clic.
4. Le bandeau supérieur permet de basculer à tout moment entre le mode saisie prévisionnelle libre (applicable aux congés et rythmes uniquement ; les `ST`, `DT` et `JFT` restent toujours soumis à arbitrage) et le mode validation hiérarchique active.

### Consulter l'historique, saisir pour un tiers, gérer les opérations et les PAP

La page « 🗂️ Historique des saisies » offre une vue filtrable sur toutes les déclarations de l'année (recherche libre, filtre par agent, type, statut et case « Chevauchements uniquement »), un tri par clic sur les en-têtes de colonnes, la modification, la suppression individuelle ou **en lot** ainsi qu'un export CSV UTF-8.

Les pages « 🛠️ Saisie pour un tiers » et « 📌 Événements et opérations » permettent respectivement de déclarer au nom d'un agent indisponible et de programmer des opérations, réunions collectives ou créneaux de permanence `PAP` (`Permanences_PAP`).

### Gérer les agents, les lecteurs externes et les paramètres annuels

La page « 👥 Gestion des agents » permet d'ajouter un nouvel arrivant (en créant automatiquement sa fiche `Agents` et sa ligne `Synthese`), de modifier son implantation, son ordre d'affichage, sa quotité, son rythme, son temps partiel ou son statut `Est_Encadrant`, et de désactiver un agent parti tout en conservant son historique annuel. Lors de l'ajout d'un nouvel agent, pensez également à l'inviter dans le menu Grist « Partager le document » avec le rôle `Éditeur`.

Pour accorder une consultation anonymisée à un responsable extérieur au service (libellé « Lecteur externe »), enregistrez son adresse dans la table `Lecteurs_Externes` (vide par défaut) et attribuez-lui le rôle `Lecteur` dans Grist : il n'accède qu'à la vue anonymisée `Planning_HTML.Html_Direction` (absences masquées en `ABS` / `1/2 ABS`, permanences `PAP` visibles), sans accès aux données nominatives d'absences ni aux autres vues.

La page « 📈 Synthèse annuelle » présente le bilan chiffré des 26 compteurs activés sur 7 familles avec export imprimable et fiche détaillée en panneau latéral. Les pages « ⚙️ Paramètres » (seuils d'effectifs par demi-journée, case `Compte_Absent` sur les types d'activités et section « 📊 Compteurs affichés dans la synthèse » pilotant « 📊 Ma synthèse » et « 📈 Synthèse annuelle »), « 🏷️ Légende des codes de service », « 🎉 Jours fériés » et « 🎒 Vacances scolaires » complètent les réglages annuels.
