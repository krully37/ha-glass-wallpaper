// Copie ce fichier en « config.js » (même dossier) puis remplis-le.
// config.js contient ton token : ne le partage jamais (il est ignoré par git).
//
// Les identifiants d'entités se trouvent dans Home Assistant :
// Paramètres > Appareils et services > Entités (colonne « ID d'entité »).
// Toute entrée laissée à null (ou liste vide) masque simplement l'élément correspondant.

window.HA_CONFIG = {
  // Adresse de Home Assistant, vue depuis le PC
  url: "http://homeassistant.local:8123",
  // Profil (en bas à gauche) > Sécurité > Jetons d'accès longue durée > Créer un jeton
  token: "COLLE_TON_TOKEN_ICI",

  entities: {
    weather: "weather.forecast_home",          // météo (intégration Met.no par défaut)
    person: "person.moi",                      // présence

    // Carte « Maison » (chacun est optionnel)
    alarm: null,                               // ex. "alarm_control_panel.alarme"
    alarmName: "Alarme",
    garage: null,                              // switch.* ou cover.* (s'active en maintenant le bouton)
    garageName: "Garage",
    vacuum: null,                              // ex. "vacuum.robot"
    vacuumName: null,                          // null = nom donné dans HA

    // Carte « Lumières »
    spots: null,                               // lumière principale (avec variateur), ex. "light.bureau"
    spotsName: null,                           // null = nom donné dans HA
    spotsArea: "Bureau",                       // petit texte à droite du titre
    spotsIndiv: [],                            // lampes affichées en pastilles (allumée / hors ligne)
    scripts: [                                 // boutons de scènes : [script, libellé, icône (sun ou moon)]
      // ["script.plein_jour", "Plein jour", "sun"],
      // ["script.veilleuse", "Veilleuse", "moon"],
    ],

    // Carte « Volets »
    mainCover: null,                           // volet mis en avant, ex. "cover.bureau"
    mainCoverName: null,
    covers: [                                  // autres volets : [entité, libellé]
      // ["cover.salon", "Salon"],
      // ["cover.chambre", "Chambre"],
    ],

    // Carte « Climat » : [entité, libellé] (6 tuiles tiennent bien)
    climates: [
      // ["climate.salon", "Salon"],
    ],

    // Caméras : [caméra, libellé, capteur de mouvement (ou null), type, flux go2rtc]
    // type "eufy" = caméra Eufy sur batterie (intégration eufy_security + go2rtc, voir README) :
    // le direct et la photo réveillent la caméra puis l'arrêtent. Laisse vide pour une caméra classique.
    // flux go2rtc (optionnel) = nom du flux dans go2rtc (pour Eufy : le numéro de série), voir « go2rtc » plus bas.
    cameras: [
      // ["camera.jardin", "Jardin", "binary_sensor.jardin_motion", ""],
      // ["camera.entree", "Entrée", null, "eufy", "T8170XXXXXXXXXXX"],
    ],

    // Apple TV vues par HA mais pas encore appairées : [nom en minuscules, libellé affiché]
    appleTvs: [],
    // Lecteurs multimédia à ne pas afficher
    hiddenMedia: [],
  },

  // ---------- Disposition ----------
  // [carte, largeur] dans l'ordre d'affichage. La grille fait 24 colonnes : chaque rangée doit totaliser 24.
  // Cartes : hero (heure + météo), home (maison), server, lights, covers, climate, now (en cours), media, system.
  // Retire une ligne pour masquer la carte. Exemple sans serveur : ["hero", 12], ["home", 12], …
  layout: [
    ["hero", 10], ["home", 7], ["server", 7],
    ["lights", 4], ["covers", 6], ["climate", 5], ["now", 5], ["media", 4],
    ["system", 24],
  ],

  // ---------- Taille ----------
  // Le fond est dessiné pour 1440 px de haut et s'adapte tout seul (1080p, 4K, ultra-large).
  size: 1,          // 1.1 = tout 10 % plus grand, 0.9 = plus petit
  scale: "auto",    // ou un nombre fixe (ex. 0.75) pour forcer l'échelle

  // ---------- Thème ----------
  theme: {
    accent: "#ffd27f",       // couleur chaude (lumières allumées, pics, consignes…)
    cool: "#8ec5ff",         // couleur froide (volets, réseau, CPU…)
    ok: "#7fe3b8",           // vert (lecture, alarme armée)
    bad: "#ff8f8f",          // rouge (alertes)
    background: "#090c1a",   // fond derrière les taches de couleur
    blobs: ["rgba(88,86,214,.55)", "rgba(46,144,210,.45)", "rgba(190,82,160,.32)", "rgba(40,190,170,.25)"], // 4 taches animées
    glass: 1,                // opacité des cartes (0.5 = plus transparent, 2 = plus opaque)
    blur: 30,                // verre dépoli derrière les cartes (0 = aucun)
    radius: 28,              // arrondi des cartes, en px
    animate: true,           // false = fond fixe (un peu moins de CPU)
    fps: 20,                 // images/s des ventilateurs et de l'égaliseur
    grain: true,             // léger grain sur le fond
  },

  // ---------- Direct vidéo via go2rtc (optionnel, voir README « Direct sans conversion ») ----------
  // Lit la vidéo des caméras directement depuis go2rtc au lieu de la faire convertir par Home Assistant.
  // NE JAMAIS pointer vers go2rtc lui-même : uniquement vers un filtre qui exige le jeton (voir README).
  // go2rtc: { url: "ws://192.168.1.10:1985", token: "COLLE_LE_JETON_DU_FILTRE" },
  go2rtc: null,

  // Carte « Système » (service local sysmon.py, optionnel)
  system: {
    url: "http://127.0.0.1:8766",
    tdp: { cpu: 120, gpu: 300 },               // puissance max (W) du CPU et du GPU, pour les jauges
    fanCount: { cpu: 1 },                      // nombre de ventilateurs CPU branchés sur la même sonde
    fanMax: { cpu: null, pump: null },         // vitesse max (tr/min) pour afficher le % des pics
  },
};
