# Maison · verre dépoli

Un fond d'écran **interactif** pour Windows ([Lively Wallpaper](https://www.rocksdanister.com/lively/)) qui affiche et pilote **Home Assistant** en direct, avec en bonus un tableau de bord matériel façon HWiNFO.

Style « verre dépoli » (cartes translucides sur fond animé). La disposition, les couleurs et la taille se règlent dans un seul fichier, et l'affichage s'adapte à tout écran (1080p, 1440p, 4K, ultra-large). Tout est en français.

## Ce qu'il affiche

| Carte | Contenu |
|---|---|
| **Accueil** (`hero`) | Heure, date, météo actuelle et prévisions sur 5 jours |
| **Maison** (`home`) | Alarme (armer domicile/absent, désarmer en maintenant), garage, aspirateur robot, présence |
| **Serveur** (`server`) | CPU, mémoire, réseau, disques et conteneurs Docker d'un serveur Linux, via SSH |
| **Lumières** (`lights`) | Lumière principale avec variateur, boutons de scènes, état des lampes |
| **Volets** (`covers`) | Volet principal (monter, stop, descendre), tout ouvrir ou tout fermer en maintenant, liste des volets |
| **Climat** (`climate`) | Thermostats ou climatiseurs : température, consigne +/−, marche/arrêt |
| **En cours** (`now`) | Pochette, titre, progression et contrôles de la musique du PC et des lecteurs HA |
| **Médias** (`media`) | Lecteurs multimédia et caméras. Clic sur une caméra : direct de 60 s. Bouton 📷 : photo |
| **Système** (`system`) | CPU, GPU, RAM, disques, réseau du PC : courbes, pics datés, puissance vs TDP, ventilateurs animés à la vraie vitesse |

Les commandes sensibles (garage, désarmement, tous les volets) demandent de **maintenir** le bouton pour éviter les clics accidentels.

## Dépendances

### Indispensables

| Quoi | Version | Sert à |
|---|---|---|
| Windows | 10 ou 11 | Les polices Segoe UI Variable de Windows 11 rendent mieux. Windows 10 utilise Segoe UI |
| [Lively Wallpaper](https://www.rocksdanister.com/lively/) | 2.0 ou plus (testé en 2.2.1) | Affiche la page comme fond d'écran et lui transmet la souris |
| Home Assistant | 2023.9 ou plus | Source de toutes les données. Le fond s'y connecte en direct (WebSocket) avec un jeton d'accès |

Le PC doit pouvoir joindre Home Assistant à l'adresse indiquée dans `config.js`, en `http://` sur le réseau local par exemple. Rien n'est à installer côté Home Assistant.

### Optionnelles (carte Système, musique du PC, serveur)

| Quoi | Version | Sert à | Sans elle |
|---|---|---|---|
| [Python](https://www.python.org/downloads/) | 3.10 ou plus (testé en 3.13) | Faire tourner `sysmon.py`, le petit service local qui mesure le PC | Les cartes Système et Serveur affichent « Service de mesures arrêté » ; le reste fonctionne |
| `psutil` (Python) | 5.9 ou plus | Charge CPU par cœur, RAM, débits disque et réseau, remplissage des disques | `sysmon.py` ne démarre pas |
| [HWiNFO](https://www.hwinfo.com/) | 7 ou 8, version gratuite | Température et puissance CPU, ventilateurs et pompe, activité de chaque disque, puissance GPU précise | Pas de température ni de puissance CPU, pas de ventilateurs |
| `nvidia-smi` | Installé avec le pilote NVIDIA | Charge, température, VRAM, fréquence et ventilateur du GPU | Pour un GPU AMD ou Intel, les infos GPU viennent de HWiNFO, sans VRAM totale |
| `winrt-*` (Python) | Voir `requirements.txt` | Musique en cours sur le PC (Spotify, Chrome, Edge, Firefox, VLC…) avec pochette et contrôles | La carte En cours ne montre que les lecteurs de Home Assistant |
| Client OpenSSH | Inclus dans Windows 10/11 | Carte Serveur | Carte Serveur vide (« Aucun serveur configuré ») |
| Sur le serveur : Linux + `python3` | Python 3.6 ou plus | Le script de mesure, envoyé par SSH et exécuté en mémoire (rien n'est installé) | — |
| Sur le serveur : Docker | Tout | Nombre de conteneurs et top 3 par CPU. L'utilisateur SSH doit être dans le groupe `docker` | La ligne conteneurs affiche « – » |
| [eufy_security](https://github.com/fuatakgun/eufy_security) + **go2rtc** (+ filtre nginx, optionnel) | — | Direct et photo des caméras Eufy sur batterie ; lecture directe sans conversion (voir plus bas) | Les autres caméras fonctionnent sans |

`installer-demarrage.ps1` installe tout seul les modules Python (`psutil`, `winrt-*`).

## Installation

### 1. Récupérer les fichiers

Bouton vert **Code > Download ZIP** sur GitHub, puis dézippe où tu veux.

### 2. Créer un jeton Home Assistant

Dans Home Assistant : clic sur ton profil (en bas à gauche) > onglet **Sécurité** > **Jetons d'accès longue durée** > **Créer un jeton**. Copie-le, il ne s'affiche qu'une fois.

### 3. Configurer

1. Dans le dossier `wallpaper`, copie `config.example.js` en `config.js`.
2. Ouvre `config.js` avec un éditeur de texte (Bloc-notes, VS Code…) et remplis :
   - `url` : l'adresse de ton Home Assistant (ex. `http://192.168.1.10:8123`) ;
   - `token` : le jeton créé à l'étape 2 ;
   - les **entités** à afficher. Leurs identifiants sont dans Home Assistant > Paramètres > Appareils et services > **Entités**.
3. Tout ce que tu laisses à `null` ou vide est masqué. Une carte sans rien affiche « À configurer : … ».

> `config.js` contient ton jeton : ne le partage pas et ne le publie pas (il est exclu de git).

### 4. Ajouter le fond d'écran dans Lively

1. Copie le dossier `wallpaper` dans `%LOCALAPPDATA%\Lively Wallpaper\Library\wallpapers\` et renomme-le par exemple `maison-verre`.
2. Ferme Lively (clic droit sur l'icône près de l'horloge > Quitter), puis relance-le.
3. Le fond « Maison - verre dépoli » apparaît dans la bibliothèque : clic dessus, choisis l'écran.

Après une modification de `config.js` dans le dossier de Lively, réapplique le fond (clic dessus dans la bibliothèque) pour qu'il la prenne en compte.

Réglages Lively conseillés (**Paramètres**) :
- **Bureau > Interaction avec le fond d'écran : Souris**. Sans ça, les boutons ne réagissent pas.
- **Performances > Quand une application est en plein écran : Continuer**, si tu veux qu'il reste à jour pendant un jeu sur l'autre écran.

### 5. *(Optionnel)* Carte Système

**a. HWiNFO** (températures, puissances, ventilateurs) :
1. Installe HWiNFO et lance-le en mode **Sensors-only**.
2. Pour qu'il démarre avec Windows : clic droit sur l'icône HWiNFO près de l'horloge > **Settings**, puis coche **Auto Start**, **Show Sensors on Startup** et **Minimize Sensors on Startup**.
3. Dans la fenêtre des capteurs, bouton **Sensor Settings** (roue dentée en bas) > onglet **HWiNFO Gadget** > coche **Enable reporting to Gadget**.
4. Toujours dans cet onglet, sélectionne une par une les valeurs ci-dessous et coche **Report value in Gadget** pour chacune.

| Valeur HWiNFO (exemples de noms) | Pour |
|---|---|
| `CPU (Tctl/Tdie)` (AMD) ou `CPU Package` (Intel) | Température CPU |
| `CPU Package Power` (AMD et Intel) ou `CPU PPT` | Puissance CPU |
| Ventilateurs de la carte mère : `CPU`, `Pump`/`AIO`, etc. | Ventilateurs animés et pompe |
| `GPU Fan1`, `GPU Fan2` | Ventilateurs du GPU |
| `GPU Power` (NVIDIA) ou `Total Board Power` (AMD) | Puissance GPU |
| `Total Activity` de chaque disque | Témoin d'activité des disques |
| *(GPU AMD ou Intel uniquement)* `GPU Temperature`, `GPU Utilization`/`GPU D3D Usage`, `GPU Clock`, `GPU Memory Allocated` | Toute la partie GPU |

> Un ventilateur dont le nom contient « CPU » va dans le bloc CPU, un nom contenant « Pump », « Pompe » ou « AIO » devient la pompe, et tout ce qui est sous le capteur du GPU va au GPU. Renomme les valeurs dans HWiNFO (clic droit > Rename) si besoin.

**b. Le service `sysmon.py`** : fais un clic droit sur `sysmon\installer-demarrage.ps1` > **Exécuter avec PowerShell**. Le script :
- installe les modules Python ;
- lance le service ;
- le fait démarrer avec Windows.

Il affiche « OK » si tout va bien. Le service écoute seulement en local (`127.0.0.1:8766`).

**c. Dans `config.js`, section `system`** :
- `tdp` : puissance max de ton CPU et de ton GPU, en watts. Elle sert à l'échelle des jauges et aux % des pics.
- `fanCount` : nombre de ventilateurs CPU branchés sur la même prise. Ils sont dessinés autant de fois.
- `fanMax` : vitesse max en tr/min, pour afficher le % des pics.

### 6. *(Optionnel)* Carte Serveur

Pour suivre un serveur Linux (NAS, mini-PC…) :

1. Il faut une connexion SSH **par clé**, sans mot de passe, avec un alias dans `%USERPROFILE%\.ssh\config`, par exemple :
   ```
   Host monserveur
       HostName 192.168.1.20
       User moi
   ```
   Vérifie avec `ssh monserveur` : ça doit se connecter sans rien demander.
2. Copie `sysmon\sysmon.config.example.json` en `sysmon\sysmon.config.json`, mets ton alias dans `ssh_host` et les points de montage à afficher dans `mounts`.
3. Relance `installer-demarrage.ps1`.

## Personnalisation

Tout se règle dans `config.js` (fond d'écran) et `sysmon.config.json` (service de mesures), sans toucher au code.

### Disposition : `layout`

La grille fait **24 colonnes**. `layout` liste les cartes dans l'ordre, avec leur largeur. Chaque rangée doit totaliser 24 :

```js
layout: [
  ["hero", 12], ["home", 12],                                    // rangée 1
  ["lights", 6], ["covers", 6], ["climate", 6], ["now", 6],      // rangée 2
  ["system", 24],                                                // rangée 3
],
```

Une carte absente de la liste est masquée. Ici, pas de carte Serveur ni Médias. Les hauteurs des rangées s'ajustent toutes seules pour remplir l'écran.

### Taille : `size` et `scale`

- `size: 1.1` agrandit tout de 10 %, `size: 0.9` réduit.
- `scale: "auto"` (par défaut) adapte le fond à la hauteur de l'écran. Un nombre (ex. `0.75`) force l'échelle.

### Couleurs et style : `theme`

| Clé | Effet |
|---|---|
| `accent` | Couleur chaude : lumières allumées, pics, consignes |
| `cool` | Couleur froide : volets, courbes réseau |
| `ok` / `bad` | Vert (lecture, alarme armée) / rouge (alertes) |
| `background` | Couleur du fond |
| `blobs` | Les 4 taches de couleur animées du fond (couleurs CSS, transparence comprise) |
| `glass` | Opacité des cartes : `0.5` plus transparent, `2` plus opaque |
| `blur` | `0` = cartes transparentes sans effet de verre. Toute autre valeur = verre dépoli (peint avec le fond, sans coût pour le GPU) |
| `radius` | Arrondi des cartes, en px |
| `animate` | `false` = fond fixe, un peu moins de CPU |
| `grain` | Léger grain sur le fond |
| `fps` | Images par seconde des ventilateurs et de l'égaliseur (20 par défaut). C'est ce réglage qui compte le plus pour la charge |

Exemple de thème « forêt » : `accent: "#f5c26b", cool: "#7fd1a8", background: "#07130e", blobs: ["rgba(40,140,90,.5)", "rgba(20,110,120,.4)", "rgba(160,170,60,.25)", "rgba(30,90,60,.3)"]`.

### Contenu des cartes : `entities`

Noms affichés (`alarmName`, `garageName`, `spotsName`, `spotsArea`, `mainCoverName`…), listes de volets, thermostats, caméras et scènes : voir les commentaires de `config.example.js`.

### Capteurs HWiNFO : `hwinfo` (dans `sysmon.config.json`)

Si une valeur n'apparaît pas (température CPU, puissance…) alors qu'elle est cochée dans HWiNFO, son nom est peut-être différent chez toi. Chaque clé est une expression régulière, insensible à la casse :

```json
"hwinfo": {
  "cpu_temp": "Tctl|Tdie|CPU Package",
  "cpu_power": "CPU Package Power|CPU PPT"
}
```

Clés disponibles :
- CPU : `cpu_temp`, `cpu_clock`, `cpu_power` ;
- GPU : `gpu_sensor` (nom du capteur GPU), `gpu_load`, `gpu_temp`, `gpu_power`, `gpu_clock`, `gpu_vram`, `gpu_fan` ;
- ventilateurs : `pump`, `cpu_fan`.

Pour voir les noms exacts : ouvre `http://127.0.0.1:8766/stats` dans un navigateur, liste `hwinfo`.

### Aller plus loin

Le fond est une seule page, `wallpaper/index.html` : HTML, CSS et JavaScript sans dépendance ni compilation. Les couleurs de base sont des variables CSS en haut du fichier (`:root`). Tu peux le modifier et recharger le fond dans Lively.

### Performances

Mesuré dans Lively sur un écran 2560×1440 à 100 Hz (RTX 5070 Ti, Ryzen 7 7800X3D), fond visible et animé :

| | GPU | CPU (un seul cœur) |
|---|---|---|
| Avant | 13,3 % | 58 à 66 % |
| Maintenant | 0,3 % | 7 à 10 % |

Le coût vient du nombre d'images redessinées. Si tu modifies la page :
- pas d'animation CSS infinie ni de boucle `requestAnimationFrame` : une seule suffit à redessiner l'écran à sa fréquence maximale. Tout ce qui bouge passe par l'horloge unique (`setInterval` à `LOOK.fps`) ;
- pas de `backdrop-filter` sur les cartes : le verre est peint dans le canvas du fond, une fois par seconde.

Pour mettre le fond en pause pendant un jeu : Lively > Paramètres > Performances > règles par application. Le fond s'arrête alors complètement (0 % GPU) et reste figé tant que la fenêtre du jeu est visible, sur tous les écrans, puis se remet à jour. `LivelyInfo.json` doit contenir `"Arguments": "--pause-event true"`.

`outils/mesure.py` mesure les fonds Lively en cours. `outils/banc.py` compare des variantes CSS/JS de la page dans Edge (Python, `psutil`, `websockets`, carte NVIDIA).

## Caméras Eufy sur batterie

Pour une caméra de l'intégration [eufy_security](https://github.com/fuatakgun/eufy_security), mets `"eufy"` en 4e valeur dans `cameras`. Le direct et la photo réveillent alors la caméra puis l'arrêtent (60 s maximum), pour préserver la batterie.

Cette intégration a besoin d'un serveur **go2rtc** sur la machine de Home Assistant (API sur le port 1984, RTSP sur le port 8554), par exemple le conteneur Docker `alexxit/go2rtc`. Le go2rtc intégré à Home Assistant ne suffit pas, car il utilise d'autres ports.

Les autres caméras s'affichent directement, sans réglage particulier.

### Direct sans conversion (optionnel, recommandé pour les caméras Eufy)

Par défaut, Home Assistant convertit la vidéo en images JPEG pour le fond d'écran : ffmpeg occupe alors presque un cœur du serveur pendant tout le direct. Avec cette option, le fond lit la vidéo H.265 directement depuis go2rtc et le PC la décode avec sa carte graphique. Le serveur ne fait plus que relayer.

Mesuré sur un mini-PC Intel N100 : CPU à ~38 % pendant un direct converti, ~16 % en lecture directe (~10 % au repos). Le direct est aussi plus fluide (~15 images/s).

> **Sécurité : n'ouvre jamais go2rtc lui-même au réseau.** Son API crée un flux à partir de n'importe quelle adresse qu'on lui envoie, commandes `exec:` comprises : n'importe quel appareil du réseau pourrait exécuter des commandes sur ton serveur. Le fond se connecte donc à un **filtre** qui n'accepte que tes caméras, avec un jeton secret, et refuse tout le reste.

1. Dans `extras/go2rtc-filtre/`, adapte `filtre.conf.template` : noms des flux (pour Eufy : les numéros de série, visibles dans l'interface go2rtc ou dans `rtsp://…/NUMERO` des journaux HA) et l'adresse du PC (une seule IP plutôt que tout le réseau, réservée dans ta box).
2. Adapte `compose.yaml` (adresse locale du serveur) et crée le jeton comme indiqué en tête du fichier. Garde l'API de go2rtc sur `127.0.0.1`. Le `go2rtc.yaml` fourni ferme les chemins inutiles de l'API (`allow_paths`) : si l'intégration Eufy ne pousse plus le flux, regarde dans ses journaux quel chemin manque.
3. Lance `docker compose up -d`, puis vérifie depuis le PC :
   - sans jeton → `404` : `curl -i "http://IP_DU_SERVEUR:1985/api/ws?src=CAMERA_1"` ;
   - avec le jeton → `101 Switching Protocols` : `curl -i -H "Connection: Upgrade" -H "Upgrade: websocket" -H "Sec-WebSocket-Version: 13" -H "Sec-WebSocket-Key: dGVzdA==" "http://IP_DU_SERVEUR:1985/api/ws?src=CAMERA_1&token=TON_JETON"` ;
   - depuis une autre machine du réseau, avec le jeton → `404`. Si elle obtient `101`, le filtrage par IP ne marche pas : c'est le cas avec **Docker Desktop** et **Docker rootless**, qui masquent l'IP du client. Le jeton reste alors la seule protection.
4. Dans `config.js` : ajoute le nom du flux en 5e valeur de chaque caméra, et renseigne `go2rtc: { url: "ws://IP_DU_SERVEUR:1985", token: "…" }`.

Si le filtre ne répond pas, le fond repasse tout seul par Home Assistant. Le jeton circule en clair sur le réseau local (comme le jeton Home Assistant) : n'utilise pas ce filtre à travers Internet sans tunnel chiffré.

### Conseils de sécurité

- **Jeton Home Assistant** : crée un utilisateur dédié au fond d'écran, **non administrateur**, et génère le jeton avec lui. Il est stocké en clair dans `config.js` sur le PC.
- **Alarme** : exige un code pour la désarmer, pour que le jeton seul ne suffise pas.
- **Caméras sur batterie** : le fond coupe le direct au bout de 60 s, quand Lively le met en pause ou si la page se ferme. Ajoute quand même un filet côté Home Assistant : une automatisation qui lance `eufy_security.stop_p2p_livestream` quand une caméra reste en `streaming` plus de 3 minutes.
- **Service de mesures** (`sysmon.py`) : il n'accepte que la page du fond d'écran (et les pages servies en local), et refuse les autres sites web.

## Problèmes fréquents

- **« Token refusé »** en haut à droite : le jeton est faux ou a été supprimé. Recrée-le.
- **« Reconnexion… »** permanent : l'`url` est fausse, ou Home Assistant n'est pas joignable depuis le PC.
- **Les boutons ne réagissent pas** : active l'interaction souris dans Lively (étape 4).
- **Carte Système vide** : `sysmon.py` ne tourne pas. Lance `python sysmon.py` dans le dossier `sysmon` pour voir l'erreur.
- **Pas de température CPU ou de ventilateurs** : HWiNFO doit être ouvert, avec les valeurs cochées dans l'onglet Gadget (étape 5a). Si elles sont bien cochées, ajuste `hwinfo` dans `sysmon.config.json`.
- **Texte trop petit ou trop grand** : règle `size` dans `config.js`.

## Licence

MIT
