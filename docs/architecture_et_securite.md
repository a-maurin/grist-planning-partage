# Architecture, pages et sécurité du planning partagé

Ce document détaille le contenu du classeur Grist créé par `deployer_planning.py`. Pour une vue d'ensemble, voir le [README](../README.md).

## Tables du classeur

Le classeur comporte dix-sept tables, créées automatiquement par le script de déploiement. Les deux tables principales, `Planning` et `Synthese`, ne contiennent aucune année dans leur nom ni dans leur structure : la même base sert donc d'une année à l'autre.

Tables de calcul et de saisie :

- `Planning` : une ligne par jour de l'année. Elle calcule la situation de chaque agent (`Etat_Agents`), les effectifs présents sur la journée, le matin et l'après-midi, les effectifs par site (`Effectifs_Par_Site`), les alertes de seuil et les opérations collectives du jour.
- `Synthese` : les compteurs annuels de chaque agent, calculés à partir de `Planning.Etat_Agents` et de `Permanences_PAP`. Elle gère aussi les codes de repos du calendrier (`Repos`, `JF`, `RH`).
- `Demandes_Periodes` : les déclarations de congés, de télétravail et d'activités, y compris la pose et la suppression en lot, avec détection des chevauchements, historique des modifications et demandes d'annulation.
- `Permanences_PAP` : les permanences des agents « Prêt à partir » (`PAP`), par demi-journée. Elles alimentent la situation du jour, le planning collectif, la vue direction et les compteurs.
- `Evenements_Collectifs` et `Types_Evenements` : les réunions et opérations collectives, avec leurs types.

Tables de référence et de paramétrage :

- `Agents` : annuaire des agents (implantation, droit d'encadrement `Est_Encadrant`, quotité, cycle `JOP`, grille de temps partiel récurrent).
- `Parametres` : paramètres du service (seuils d'effectifs, validation des congés, mode prévisionnel).
- `Parametres_Synthese` : choix des compteurs affichés dans « 📊 Ma synthèse » et « 📈 Synthèse annuelle ». Les congés sensibles (`MO`, `CM`, `CPAT`, `ADOP`) sont masqués par défaut.
- `Referentiel_Codes` : codes d'activité, libellés, couleurs, et case indiquant si l'activité compte comme une absence dans les effectifs.
- `Jours_Feries` et `Vacances_Scolaires` : calendrier de l'année.
- `Acces_Gestionnaires` : accès des encadrants.

Tables d'affichage et de partage :

- `Planning_HTML` et `Vues_Agents_HTML` : mises en forme du planning pour les pages web intégrées. `Planning_HTML` contient la colonne `Html_Direction`, anonymisée (`ABS` ou `1/2 ABS`, permanences `PAP` comprises).
- `Lecteurs_Externes` : liste des personnes extérieures autorisées à consulter la seule vue anonymisée. Elle est vide par défaut.
- `Ressources_Gestionnaires` : héberge l'archive portable Windows destinée aux encadrants.

## Compteurs de synthèse

Les compteurs couvrent notamment les congés (`CA`, `CA n-1`, `CA-FRAC`, `CAEX`, `CAMA`, `RTT`, `JOP`, `CET`), les récupérations (`REC`, `RJOP`, `RHN`, `JSOL`), le temps partiel et les absences réglementées (`TP`, `ASA`, `MO`, `CM`, `CPAT`, `ADOP`), les sujétions (`ST`, `DT`, `JFT`, `ASEN`, `ASIE`, `PAP`), le télétravail (`TT_FLOT` abrégé `TT`, et `1/2 TT`) et la formation (`FORM`). Chaque encadrant peut activer ou masquer chaque compteur dans « ⚙️ Paramètres ».

## Pages de l'interface

L'interface comporte dix-huit pages, sans identifiant de vue inscrit en dur dans le code.

Espace agents (sept pages) :

- « 📍 Situation du jour » : qui est présent, absent ou en télétravail aujourd'hui.
- « 📅 Planning partagé » : planning de l'équipe en pleine page, avec filtres figés en tête (date, effectif, opérations, agent), remise à zéro rapide et panneau de saisie intégré. La pose en lot de plusieurs motifs est possible, et les encadrants peuvent arbitrer directement.
- « 👤 Mon espace » : semainier individuel et suivi « 📋 Mes saisies », avec suppression en lot filtrable par motif.
- « 📝 Déclarer une activité ou un congé ».
- « ⏱️ Mon rythme de travail ».
- « 📊 Ma synthèse » : compteurs individuels non nuls, rythme actif, demandes en attente et récapitulatif mensuel imprimable.
- « ❓ Aide et légende ».

Espace encadrants (onze pages) :

- « 🛡️ Espace Encadrants » : tableau de bord et bloc de téléchargement de l'outil d'export Excel portable.
- « ⚖️ Arbitrages » : frise chronologique des congés par site, arbitrage des week-ends et jours fériés travaillés (`ST`, `DT`, `JFT`), conflits opérationnels, seuils par demi-journée, rythmes `JOP` et `TP`, bascule du mode prévisionnel.
- « 🗂️ Historique des saisies » : détection des chevauchements, suppression en lot, export CSV UTF-8.
- « 🛠️ Saisie pour un tiers ».
- « 📌 Événements et opérations ».
- « 👥 Gestion des agents ».
- « 📈 Synthèse annuelle ».
- « ⚙️ Paramètres » : seuils par demi-journée, activités comptées comme absentes, compteurs affichés dans la synthèse.
- « 🏷️ Légende des codes de service ».
- « 🎉 Jours fériés ».
- « 🎒 Vacances scolaires ».

## Profils et droits d'accès

Les droits reposent sur les règles d'accès natives de Grist. Elles s'appuient sur deux attributs utilisateur : `user.Agent` (lié à `Agents` par l'adresse courriel, avec `Actif` et `Est_Encadrant`) et `user.LecteurExterne` (lié à `Lecteurs_Externes`). Aucune adresse courriel n'est inscrite dans les règles.

| Profil | Ce qu'il peut faire |
| --- | --- |
| Propriétaire technique (`user.Access == OWNER`) | Seul à modifier la structure du classeur et à déposer ou remplacer l'archive portable dans `Ressources_Gestionnaires`. |
| Encadrant actif (`Actif` et `Est_Encadrant`) | Rôle Grist `Éditeur`. Lecture et écriture sur le pilotage, les arbitrages, `Permanences_PAP`, `Lecteurs_Externes`, l'annuaire et les référentiels. Lecture seule sur `Ressources_Gestionnaires`, pour télécharger l'archive. |
| Agent actif (`Actif`) | Lecture du planning collectif et de `Permanences_PAP`, des compteurs activés dans `Parametres_Synthese`, de ses seules déclarations et de ses seuls compteurs. Il dépose ses congés et activités et propose ses changements de rythme. |
| Lecteur externe actif (rôle Grist `Lecteur`) | Lecture de la seule vue anonymisée `Planning_HTML.Html_Direction`. Aucun accès à `Vues_Agents_HTML`, `Planning`, `Demandes_Periodes`, `Synthese`, `Agents` ni `Ressources_Gestionnaires`. |
| Compte extérieur ou inactif | Aucun accès. |

Avant chaque application des règles, une sauvegarde JSON horodatée est enregistrée dans `sauvegardes_acl/` (dossier ignoré par Git). En cas d'anomalie, la restauration se fait automatiquement ou à la main :

```bash
python3 configurer_droits_planning.py --restaurer sauvegardes_acl/<fichier.json>
```
