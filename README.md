# Maison · verre dépoli

Un fond d'écran **interactif** pour Windows ([Lively Wallpaper](https://www.rocksdanister.com/lively/)) qui affiche et pilote **Home Assistant** en direct, avec en bonus un tableau de bord matériel façon HWiNFO.

Style « verre dépoli » (cartes translucides sur fond animé), pensé pour un écran 2560×1440. Tout est en français.

## Ce qu'il affiche

| Carte | Contenu |
|---|---|
| **Accueil** | Heure, date, météo actuelle et prévisions sur 5 jours |
| **Maison** | Alarme (armer domicile/absent, désarmer en maintenant), garage, aspirateur robot, présence |
| **Serveur** *(optionnel)* | CPU, mémoire, réseau, disques et conteneurs Docker d'un serveur Linux, via SSH |
| **Lumières** | Lumière principale avec variateur, boutons de scènes, état des lampes |
| **Volets** | Volet principal (monter, stop, descendre), tout ouvrir ou tout fermer en maintenant, liste des volets |
| **Climat** | Jusqu'à 6 thermostats ou climatiseurs : température, consigne +/−, marche/arrêt |
| **En cours** | Pochette, titre, progression et contrôles de la musique du PC (Spotify, navigateur…) et des lecteurs HA |
| **Médias** | Lecteurs multimédia et caméras. Clic sur une caméra : direct de 60 s. Bouton 📷 : photo |
| **Système** *(optionnel)* | CPU, GPU, RAM, disques, réseau du PC : courbes, pics datés, puissance vs TDP, ventilateurs animés à la vraie vitesse |

Les commandes sensibles (garage, désarmement, tous les volets) demandent de **maintenir** le bouton pour éviter les clics accidentels.

## Prérequis

- Windows 10 ou 11
- [Lively Wallpaper](https://www.rocksdanister.com/lively/) (gratuit, Microsoft Store ou GitHub)
- Home Assistant joignable depuis le PC
- *Pour la carte Système :* [Python 3.11+](https://www.python.org/downloads/) ; [HWiNFO](https://www.hwinfo.com/) pour les températures et les ventilateurs ; une carte NVIDIA pour les infos GPU

## Installation

### 1. Récupérer les fichiers

Bouton vert **Code > Download ZIP** sur GitHub, puis dézippe où tu veux.

### 2. Créer un token Home Assistant

Dans Home Assistant : clic sur ton profil (en bas à gauche) > onglet **Sécurité** > **Jetons d'accès longue durée** > **Créer un jeton**. Copie-le, il ne s'affiche qu'une fois.

### 3. Configurer

1. Dans le dossier `wallpaper`, copie `config.example.js` en `config.js`.
2. Ouvre `config.js` avec un éditeur de texte et remplis :
   - `url` : l'adresse de ton Home Assistant (ex. `http://192.168.1.10:8123`) ;
   - `token` : le jeton créé à l'étape 2 ;
   - les **entités** à afficher. Leurs identifiants sont dans Home Assistant > Paramètres > Appareils et services > **Entités**.
3. Tout ce que tu laisses à `null` ou vide est simplement masqué.

> `config.js` contient ton token : ne le partage pas et ne le publie pas (il est exclu de git).

### 4. Ajouter le fond d'écran dans Lively

1. Copie le dossier `wallpaper` dans `%LOCALAPPDATA%\Lively Wallpaper\Library\wallpapers\` et renomme-le par exemple `maison-verre`.
2. Ferme Lively (clic droit sur l'icône près de l'horloge > Quitter), puis relance-le.
3. Le fond « Maison - verre dépoli » apparaît dans la bibliothèque : clic dessus, choisis l'écran.

Réglages Lively conseillés (**Paramètres**) :
- **Bureau > Interaction avec le fond d'écran : Souris**. Sans ça, les boutons ne réagissent pas.
- **Performances > Quand une application est en plein écran : Continuer**, si tu veux qu'il reste à jour pendant un jeu sur l'autre écran.

### 5. *(Optionnel)* Carte Système

1. Dans HWiNFO : lance **Sensors only**, puis **Configure Sensors** > onglet **HWiNFO Gadget** > coche **Enable reporting to Gadget**. Sélectionne ensuite les valeurs utiles une par une, avec **Report value in Gadget** pour chacune :
   - température CPU (Tctl/Tdie ou CPU Package) ;
   - puissance CPU (CPU Package Power ou CPU PPT) ;
   - vitesses des ventilateurs CPU, GPU et pompe ;
   - activité des disques (Total Activity).
2. Fais un clic droit sur `sysmon\installer-demarrage.ps1` > **Exécuter avec PowerShell**. Le script :
   - installe les dépendances Python ;
   - lance le service ;
   - le fait démarrer avec Windows.
3. Dans `config.js`, section `system`, règle `tdp` (puissance max de ton CPU et de ton GPU en watts) et `fanCount` (nombre de ventilateurs CPU sur la même prise).

Le service écoute seulement en local (`127.0.0.1:8766`).

### 6. *(Optionnel)* Carte Serveur

Pour suivre un serveur Linux (NAS, mini-PC…) :

1. Il faut une connexion SSH **par clé**, sans mot de passe, avec un alias dans `%USERPROFILE%\.ssh\config`, par exemple :
   ```
   Host monserveur
       HostName 192.168.1.20
       User moi
   ```
   et `python3` installé sur le serveur.
2. Copie `sysmon\sysmon.config.example.json` en `sysmon\sysmon.config.json`, puis mets ton alias dans `ssh_host` et les points de montage à afficher dans `mounts`.
3. Relance `installer-demarrage.ps1`.

Rien n'est installé sur le serveur : le script de mesure est envoyé par SSH et tourne en mémoire.

## Caméras Eufy sur batterie

Pour une caméra de l'intégration [eufy_security](https://github.com/fuatakgun/eufy_security), mets `"eufy"` en 4e valeur dans `cameras`. Le direct et la photo réveillent alors la caméra puis l'arrêtent (60 s maximum), pour préserver la batterie.

Cette intégration a besoin d'un serveur **go2rtc** sur la machine de Home Assistant (API sur le port 1984, RTSP sur le port 8554). Le go2rtc intégré à Home Assistant ne suffit pas.

Les autres caméras s'affichent directement, sans réglage particulier.

## Problèmes fréquents

- **« Token refusé »** en haut à droite : le token est faux ou a été supprimé. Recrée-le.
- **« Reconnexion… »** permanent : l'`url` est fausse, ou Home Assistant n'est pas joignable depuis le PC.
- **Les boutons ne réagissent pas** : active l'interaction souris dans Lively (étape 4).
- **Carte Système vide** : `sysmon.py` ne tourne pas. Lance `python sysmon.py` dans le dossier `sysmon` pour voir l'erreur.
- **Pas de température CPU ou de ventilateurs** : il faut cocher les valeurs dans HWiNFO Gadget (étape 5), et laisser HWiNFO ouvert.

## Licence

MIT
