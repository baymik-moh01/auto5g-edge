# vehicles/ — simulateur et agents vehicules (Member 2)

Proprietaire : Member 2.
Contrats de reference : `contracts/simulation.md`, `contracts/api.md`, `contracts/network.md`.
Execution reelle : VM2 (UERANSIM, agents vehicules). Developpement : n'importe quel PC, sans 5G.

## Contenu
| Fichier | Role |
|---|---|
| `src/simulator.py` | Mouvement d'un vehicule. Aucun reseau, deterministe, teste. |
| `src/agent.py` | Agent reseau : telemetrie, securite, polling et ACK des commandes. |
| `mocks/mock_api.py` | Faux Edge conforme a api.md v1.0 (dev et tests uniquement). |
| `tests/` | Tests du simulateur, du mock, de l'agent et du binding IP source. |
| `run_local_demo.sh` | Demo locale : mock + 2 agents, sans 5G. |
| `requirements.txt` | Dependances Python. |

## Installation (depuis la racine du depot)
```bash
python3 -m venv .venv
source .venv/bin/activate
pip install -r vehicles/requirements.txt
```
Sur VM2, seul `requests` est necessaire pour lancer un agent.

## Tests
```bash
python3 -m pytest vehicles/tests -q
```

## Demo locale sans 5G
```bash
./vehicles/run_local_demo.sh
```
Le mock ecoute sur `http://127.0.0.1:8000` (page interactive : `/docs`). Dans un autre terminal :
```bash
curl -X POST localhost:8000/mock/commands -H 'content-type: application/json' \
     -d '{"vehicle_id":"CAR-01","action":"SLOW_DOWN"}'
curl localhost:8000/vehicles
curl localhost:8000/events
```

## Lancer un agent seul
Un processus par vehicule (un UE par vehicule).
```bash
EDGE_URL=http://<edge-n6>:8000 \
SAFETY_SOURCE_IP=<ip-session-safety> TELEMETRY_SOURCE_IP=<ip-session-telemetry> \
python3 vehicles/src/agent.py --vehicle CAR-01
```
- Sans IP source : pas de binding (usage local).
- Avec IP source : le socket est lie a cette IP. Si l'IP n'existe pas, la requete echoue et est comptee en erreur. Pas de repli sur le reseau de management.
- Baseline V1 : les deux IP sont identiques (meme session Telemetry).
- Reset entre deux runs : arreter puis relancer les agents et Edge ensemble.

## Modele d'acceleration (exige par simulation.md)
Valeurs par defaut, modifiables dans `VehicleConfig`. A garder identiques pendant les runs comparatifs.

| Parametre | Valeur | Consequence |
|---|---|---|
| Deceleration | 5,0 m/s² | 10 -> 3 m/s en 1,4 s ; 10 -> 0 en 2,0 s |
| Acceleration (RESUME) | 2,0 m/s² | 3 -> 10 m/s en 3,5 s ; 0 -> 10 en 5,0 s |
| Rampe | lineaire, sans depassement de la cible | |
| Batterie | -0,01 %/s, plancher 0 | |

Statut publie :
- `STOPPED` si la vitesse est 0.
- `SLOWING` si la vitesse depasse la cible (freinage en cours).
- `MOVING` sinon, y compris pendant une reprise.

## Execution des commandes
- `RECEIVED` est envoye des la reception.
- `COMPLETED` est envoye quand la vitesse cible est atteinte.
- Une commande dont la cible est deja atteinte est completee au pas suivant.
- Une nouvelle commande remplace la commande en cours, qui est rapportee `FAILED` (reason `superseded`).
- Cible > 0 impossible car le vehicule est bloque au bord : `FAILED` (reason `boundary_reached`).
- Pas de `COMPLETED` dans les 15 s apres reception : `FAILED` (reason `timeout`). Mesure locale, car les horloges des VM ne sont pas synchronisees. Edge reste la reference pour les delais.
- Deduplication par `command_id` : un doublon n'est jamais re-execute, seuls les ACK manquants sont renvoyes.

## Hypotheses et limites
- Les IP source viennent de variables d'environnement. Elles seront decouvertes depuis les interfaces TUN a l'etape UERANSIM.
- Le binding par IP source ne suffit pas : la route doit sortir par la bonne interface TUN (routes par politique ou namespaces). A verifier par capture.
- Les routes `/mock/*` ne font pas partie du contrat.
- Tous les tests actuels sont sans 5G. Ils ne prouvent rien sur UERANSIM.
