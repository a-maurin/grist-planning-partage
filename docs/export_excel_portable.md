# Export Excel du planning et archive portable Windows

L'export produit un classeur Excel (`.xlsx`) du planning partagé, avec trois onglets : vue linéaire annuelle, vue trimestrielle imprimable en A3 et synthèse annuelle. Il tient compte des activités comptées comme absentes, des seuils d'effectifs par demi-journée et des permanences `PAP`.

Deux usages sont décrits ci-dessous : l'utilisation de l'archive par un encadrant, puis sa fabrication par le mainteneur du projet.

## 1. Utiliser l'archive portable (encadrants)

L'archive fonctionne sur tout poste Windows 64 bits, sans Python et sans droits administrateur.

1. Dans Grist, ouvrez la page « 🛡️ Espace Encadrants » et téléchargez `Export_Planning_partage_portable.zip` depuis le bloc « 📦 Outil d'export Excel portable (Windows) ».
2. Faites un clic droit sur le fichier téléchargé, puis « Extraire tout... » vers un dossier de votre choix (par exemple Documents). Ne lancez pas le programme depuis l'archive compressée et ne déplacez pas `Export_Planning_partage.exe` hors de son dossier.
3. Double-cliquez sur `Export_Planning_partage.exe`. Si Windows affiche « Windows a protégé votre ordinateur », cliquez sur « Informations complémentaires » puis « Exécuter quand même ».
4. Au premier lancement, la console demande l'adresse du serveur Grist, l'identifiant du document, l'année du planning (quatre chiffres) et votre clé API personnelle. Cette clé se récupère dans votre profil Grist, rubrique « Clé API ». Un clic droit dans la console colle le contenu du presse-papiers.
5. Acceptez ou refusez la mémorisation de la clé. Si vous acceptez, elle est chiffrée avec le coffre utilisateur de Windows et stockée dans votre profil. Sur un poste partagé, répondez « n » : aucune clé n'est alors enregistrée.
6. Le programme génère le classeur Excel à côté du programme (ou dans le Bureau ou Documents si le dossier est en lecture seule), puis l'ouvre dans Excel. Aux lancements suivants, seuls l'avancement et le résultat s'affichent.

En cas d'erreur, le message reste affiché jusqu'à l'appui sur Entrée. Sur un réseau d'entreprise, une erreur de certificat ou de proxy peut bloquer la connexion : demandez alors les réglages à votre support informatique.

Sans l'archive, la même fonction est disponible sur un poste équipé de Python avec `python3 export_planning_partage.py`, ou avec `lancer_export_planning_partage.bat` sous Windows.

## 2. Générer l'archive portable (mainteneur)

Cette opération se fait sous Windows, une seule fois par version de l'outil.

Prérequis : Python 3.10 ou supérieur, puis les bibliothèques nécessaires, installées sans droits administrateur :

```bat
python -m pip install --user pyinstaller requests openpyxl truststore
```

Compilation, depuis le dossier du projet :

```bat
build_portable_windows.bat
```

Le script vérifie les bibliothèques, compile le programme avec PyInstaller en mode `--onedir` (un dossier, sans fenêtre Tkinter), ajoute la notice [LISEZ-MOI.txt](../LISEZ-MOI.txt), puis crée `Export_Planning_partage_portable.zip`. Il avertit si l'archive dépasse 10 Mo, plafond de dépôt dans une pièce jointe Grist.

Dépôt de l'archive dans Grist, avec le compte propriétaire (`OWNER`) du document :

```bat
python configurer_ressources_gestionnaires.py --zip Export_Planning_partage_portable.zip --version "1.0"
```

Une archive déjà déposée n'est jamais écrasée, sauf avec l'option `--remplacer-pj`. Une fois déposée, elle apparaît dans le bloc « 📦 Outil d'export Excel portable (Windows) » de la page « 🛡️ Espace Encadrants ».
