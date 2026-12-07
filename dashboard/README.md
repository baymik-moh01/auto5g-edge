# dashboard
# Dashboard 2D – Auto5G Edge

Page web légère (HTML, CSS, JavaScript, Canvas) qui affiche en temps réel la position de deux véhicules sur une carte de 200 × 200 m, leur vitesse, les alertes de collision et l’historique des commandes.

Le dashboard **n’affiche que des données reçues** de l’API Edge (ou de mocks). Il ne calcule aucun risque, ne génère aucun mouvement et n’invente aucune métrique. Il ne prouve pas la connectivité 5G : `safety_active` et `telemetry_active` signifient seulement « trafic reçu récemment ».

## Contenu

```
dashboard/
├── index.html            structure de la page
├── css/style.css         apparence et mise en page
├── js/app.js             récupération des données, état, dessin
├── mocks/                données synthétiques (normal, conflict, slowdown)
│   └── generate_mocks.py script qui régénère les mocks
├── assets/               réservé aux images
└── docs/screenshots/     captures d’écran
```

## Lancer en mode mock (sans FastAPI ni 5G)

Prérequis : Python 3 et un navigateur.

```bash
cd dashboard
python3 -m http.server 8090
```

Ouvrir ensuite :

| Scénario | URL |
|---|---|
| Normal (aucun conflit) | http://localhost:8090/?mock=normal |
| Conflit (alerte, sans commande) | http://localhost:8090/?mock=conflict |
| Ralentissement (alerte, puis SLOW_DOWN terminé) | http://localhost:8090/?mock=slowdown |

Le menu « Source » en haut de la page permet aussi de changer de mode. Si le port 8090 est occupé, utiliser un autre port.

Pour régénérer les mocks :

```bash
cd dashboard/mocks
python3 generate_mocks.py
```

Les mocks sont **synthétiques** (champ `_synthetic`) et suivent exactement le schéma de `GET /vehicles` et `GET /events` du contrat v1.0.

## Lancer en mode réel

Le dashboard est servi par FastAPI (aucun conteneur frontend séparé). Les URLs sont relatives : `GET /vehicles` et `GET /events`, interrogées toutes les 500 ms.

1. Démarrer l’API Edge avec le dossier `dashboard/` monté en fichiers statiques.
2. Ouvrir l’URL de management publiée par le Groupe 1 dans `contracts/network.md`, **sans** paramètre `?mock=`.
3. Le badge indique « API connectée » tant que les réponses arrivent.

## Comportements à connaître

- **Véhicule « stale »** : si `last_update` ne change plus pendant 2 s, le véhicule est grisé et cesse de bouger.
- **API indisponible** : un badge rouge s’affiche et la page réessaie toutes les 500 ms. Le dernier état connu est conservé, puis les véhicules deviennent stale.
- **Conversions** : `y` est inversé pour l’écran (y = 0 en bas de la carte) ; vitesse affichée en km/h = `speed_mps × 3,6`.
- **Alerte de collision** : affichée quand le dernier événement `COLLISION_RISK` est plus récent que le dernier `COMMAND_COMPLETED`.
- **Lissage visuel** : la position affichée rejoint progressivement la dernière position reçue, sans extrapolation.

## Captures d’écran

### Scénario normal
![Scénario normal](docs/screenshots/normal.png)

### Scénario conflit
![Scénario conflit](docs/screenshots/conflict.png)

### Scénario ralentissement
![Scénario ralentissement](docs/screenshots/slowdown.png)

### Véhicule stale / API indisponible
![État stale](docs/screenshots/stale.png)

### Mode réel (données de l’API Edge)
![Mode réel](docs/screenshots/live.png)

## Limites connues

- Le mode réel n’a pas encore été validé avec l’API Edge du Groupe 1 (à compléter après l’intégration).


