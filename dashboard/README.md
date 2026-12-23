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
├── tests/
│   ├── validate_mocks.py validation des mocks
│   └── fake_api.py       API Edge factice pour valider le dashboard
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

Les mocks sont **synthétiques** (champ `_synthetic`) et suivent exactement le schéma de `GET /vehicles` et `GET /events` du contrat v1.0. Leurs timestamps conservent les millisecondes.

## Lancer en mode réel

Le dashboard est servi par FastAPI (aucun conteneur frontend séparé). Les URLs sont relatives : `GET /vehicles` et `GET /events`, interrogées toutes les 500 ms.

1. Démarrer l’API Edge avec le dossier `dashboard/` monté en fichiers statiques.
2. Ouvrir l’URL de management publiée par le Groupe 1 dans `contracts/network.md`, **sans** paramètre `?mock=`.
3. Le badge indique « API connectée » tant que les réponses arrivent.

## Comportements à connaître

- **Véhicule « stale »** : si `last_update` ne change plus pendant 2 s, le véhicule est grisé et cesse de bouger.
- **API indisponible** : un badge rouge s’affiche et la page réessaie toutes les 500 ms. Le dernier état connu est conservé, puis les véhicules deviennent stale.
- **Conversions** : `y` est inversé pour l’écran (y = 0 en bas de la carte) ; vitesse affichée en km/h = `speed_mps × 3,6`.
- **Alerte de collision** : reflète uniquement le dernier événement `COLLISION_RISK` reçu d’Edge (heure, message, commande associée et son statut réel). Si `last_command` du véhicule ne correspond plus à cette commande, le dernier statut connu est lu dans les événements `COMMAND_*` ; sinon « aucun statut reçu ». Le dashboard ne déclare jamais un risque « résolu » ; le contrat v1.0 ne définit pas d’événement de fin de risque.
- **Indicateurs d’activité** : affichés « inconnu (donnée périmée) » si le véhicule est stale ou si l’API est indisponible.
- **Snapshot vide** : un `GET /vehicles` réussi mais vide efface tous les véhicules ; en cas d’échec réseau, le dernier état connu est conservé.
- **Requêtes** : un seul cycle de polling à la fois. Au changement de source ou après un échec, le cycle en cours est réglé (réponse, erreur ou délai de 1,5 s) avant d’en démarrer un autre ; les résultats d’une source abandonnée sont ignorés.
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

## Validation reproductible (sans 5G)

```bash
python3 tests/validate_mocks.py        # mocks : millisecondes, arrêt en limite de carte, ordre des événements (doit afficher OK)
python3 tests/fake_api.py 8765         # API factice + dashboard sur http://localhost:8765/
curl localhost:8765/_mode/<mode>       # ok | risk | risk_done | risk_nocmd | empty | down | slow
curl localhost:8765/_stats             # max_concurrent par endpoint (doit valoir 1)
```

Le numéro de port est un argument : en choisir un libre (8000 est souvent occupé).

| Correction | Mode | Résultat attendu |
|---|---|---|
| D03 | `risk_nocmd` | Bannière « Aucune commande associée », jamais « commande en cours » |
| D03 | `risk_done` | Bannière toujours visible, commande `COMPLETED` affichée |
| D06 | `slow`, puis changer de source plusieurs fois | `/_stats` ≤ 1 ; l’état final correspond à la dernière source |
| D07 | `ok` puis `down` | Après 2 s : « inconnu (donnée périmée) » à la place de oui/non |
| D08 | `ok` puis `empty` | Tous les véhicules disparaissent ; avec `down`, ils restent |

## Limites connues

- Validé en local avec l’API FastAPI Edge et les agents véhicules, **sans réseau 5G** : l’intégration sur le réseau 5G réel et le packaging Docker ne sont pas couverts par ces validations.
- Pas de WebSocket : le polling suffit pour le MVP.
- Aucun test automatisé du rendu navigateur pour l’instant (les tests Pytest de l’API Edge sont côté `edge/tests/`).
