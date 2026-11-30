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

    // Caméras : [caméra, libellé, capteur de mouvement (ou null), type]
    // type "eufy" = caméra Eufy sur batterie (intégration eufy_security + go2rtc, voir README) :
    // le direct et la photo réveillent la caméra puis l'arrêtent. Laisse vide pour une caméra classique.
    cameras: [
      // ["camera.jardin", "Jardin", "binary_sensor.jardin_motion", ""],
    ],

    // Apple TV vues par HA mais pas encore appairées : [nom en minuscules, libellé affiché]
    appleTvs: [],
    // Lecteurs multimédia à ne pas afficher
    hiddenMedia: [],
  },

  // Carte « Système » (service local sysmon.py, optionnel)
  system: {
    url: "http://127.0.0.1:8766",
    tdp: { cpu: 120, gpu: 300 },               // puissance max (W) du CPU et du GPU, pour les jauges
    fanCount: { cpu: 1 },                      // nombre de ventilateurs CPU branchés sur la même sonde
    fanMax: { cpu: null, pump: null },         // vitesse max (tr/min) pour afficher le % des pics
  },
};
