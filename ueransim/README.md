# ueransim/ — configurations gNB et UE (Member 2)

Contrats : `contracts/network.md`.
Les fichiers de `configs/` sont des modèles publics.
Les identifiants et secrets d'authentification réels
sont fournis par le Groupe 1 et conservés dans `private/`.

## Version

UERANSIM v3.3.0 (commit 6bf5a1a9).

## Fichiers

| Fichier | Usage |
|---|---|
| `configs/gnb-baseline.yaml` | V1 : gNB annonçant uniquement Telemetry |
| `configs/gnb-two-slices.yaml` | V2/V3 : gNB annonçant Telemetry et Safety |
| `configs/ue-car01-baseline.yaml` | CAR-01 : une session Telemetry |
| `configs/ue-car02-baseline.yaml` | CAR-02 : une session Telemetry |
| `configs/ue-car01-two-slices.yaml` | CAR-01 : sessions Safety et Telemetry |
| `configs/ue-car02-two-slices.yaml` | CAR-02 : sessions Safety et Telemetry |

## Paramètres réseau

| Paramètre | Valeur |
|---|---|
| PLMN / TAC | MCC 001, MNC 01, TAC 1 |
| Telemetry | SST 1, SD 000001 |
| DNN Telemetry | auto5g-telemetry |
| Pool Telemetry | 10.61.0.0/16 |
| Safety | SST 2, SD 000002 |
| DNN Safety | auto5g-safety |
| Pool Safety | 10.60.0.0/16 |
| AMF externe | 192.168.56.10:31412 SCTP |
| AMF interne | 38412 SCTP |
| IP locale gNB | 192.168.56.20 (VM2) |

L'adresse de l'UPF est communiquée par le Core.
Elle n'est pas configurée directement dans le gNB.

## Profils privés

Les profils baseline de CAR-01 et CAR-02 ont été
fournis par le Groupe 1.

Le dossier `private/` est ignoré par Git.
Ne jamais publier les clés d'authentification.

Les profils V2/V3 devront être préparés après
la configuration de la tranche Safety côté Core.

Vérifier les permissions :

    chmod 600 ueransim/private/ue-*.yaml

## Lancement baseline V1

Depuis le dossier UERANSIM compilé, sur VM2.
Adapter le chemin du dépôt si nécessaire.

Terminal 1 — gNB :

    build/nr-gnb -c ~/auto5g-edge/ueransim/configs/gnb-baseline.yaml

Terminal 2 — CAR-01 :

    sudo build/nr-ue -c ~/auto5g-edge/ueransim/private/ue-car01-baseline.yaml

Terminal 3 — CAR-02 :

    sudo build/nr-ue -c ~/auto5g-edge/ueransim/private/ue-car02-baseline.yaml

Valider d'abord CAR-01 seul, puis ajouter CAR-02.

## Résultats attendus

- Connexion NGAP du gNB à l'AMF.
- Authentification et enregistrement des UE.
- Établissement d'une session PDU par UE en V1.
- Création des interfaces TUN.
- Attribution des IP du pool Telemetry.
- Connectivité via le plan utilisateur 5G.

## État de validation et limites

- UERANSIM v3.3.0 compilé localement.
- Configurations baseline et two-slices préparées.
- Profils privés baseline reçus.
- Intégration réelle avec free5GC encore à réaliser.
- Routage et isolation validés localement avec des interfaces veth.
- Configuration tunNetmask /32 préparée.
- Validation sur les véritables interfaces TUN encore nécessaire.
- Les configurations V2/V3 nécessitent le support
  de la tranche Safety côté Core.

## Lancement automatisé

### Prérequis

- UERANSIM v3.3.0 compilé.
- Infrastructure free5GC opérationnelle.
- Configurations UE privées fournies par le groupe 1.
- Environnement Python `.venv` avec les dépendances des agents.
- Python 3, iproute2, curl et flock.
- Adresse IPv4 et port réels de l'API Edge.

### Baseline V1

Les commandes suivantes sont destinées à VM2,
lors de l'intégration réelle.

Terminal 1 : lancement du gNB.

```bash
./ueransim/scripts/start_gnb.sh baseline
```

Terminal 2 : lancement de CAR-01.

```bash
# Remplacer IP_EDGE et PORT par les valeurs réelles.
export EDGE_URL="http://IP_EDGE:PORT"

sudo EDGE_URL="$EDGE_URL" \
    ./ueransim/scripts/start_vehicle.sh CAR-01 baseline
```

Terminal 3 : lancement de CAR-02.

```bash
# Remplacer IP_EDGE et PORT par les valeurs réelles.
export EDGE_URL="http://IP_EDGE:PORT"

sudo EDGE_URL="$EDGE_URL" \
    ./ueransim/scripts/start_vehicle.sh CAR-02 baseline
```

Chaque script supervise son UE et son agent Python.
Un Ctrl+C déclenche leur arrêt et le nettoyage du routage.

### Mode two-slices

Remplacer baseline par two-slices dans les commandes
précédentes.

Ce mode nécessite les configurations privées suivantes :

- private/ue-car01-two-slices.yaml
- private/ue-car02-two-slices.yaml

Ces configurations ne sont pas encore disponibles.

## Routage des sessions PDU

Le routage automatique d'UERANSIM est désactivé
avec l'option --no-routing-config.

Les interfaces TUN sont identifiées dynamiquement
par leur préfixe et leur pool IPv4.

| Véhicule | Préfixe |
|----------|---------|
| CAR-01 | car01tun |
| CAR-02 | car02tun |

| Tranche | Pool IPv4 |
|---------|-----------|
| Telemetry | 10.61.0.0/16 |
| Safety | 10.60.0.0/16 |

En mode baseline, tous les flux utilisent Telemetry.

En mode two-slices, les flux Safety Position,
Commands et ACK utilisent Safety, tandis que
Telemetry utilise sa session dédiée.

### Tables et priorités réservées

| Véhicule | Tranche | Table | Lookup | Prohibit |
|----------|---------|-------|--------|----------|
| CAR-01 | Telemetry | 2001 | 200 | 201 |
| CAR-01 | Safety | 2002 | 202 | 203 |
| CAR-02 | Telemetry | 2003 | 204 | 205 |
| CAR-02 | Safety | 2004 | 206 | 207 |

Les règles prohibit empêchent le fallback vers
Management lorsque la route dédiée est absente.

Les configurations installées sont enregistrées
dans /run/auto5g, avec isolation par namespace réseau.

## Démarrage synchronisé et arrêt contrôlé

Le lanceur accepte facultativement `START_GATE`, chemin absolu vers
un fichier signal partagé sur VM2. `GATE_TIMEOUT` vaut 180 secondes
par défaut (entier de 1 à 86400). Sans `START_GATE`, le comportement
reste inchangé. Le délai commence après la validation des sessions,
du routage et de la connectivité Edge, et non au lancement du UE.

Créer un répertoire neuf pour chaque expérience, puis partager la valeur
absolue de `RUN` entre les terminaux :

```bash
RUN=$(mktemp -d "$HOME/auto5g-run.XXXXXX")
echo "$RUN"
```

Avec le gNB actif et les variables `EDGE_URL` et `UERANSIM_DIR` adaptées
à VM2, lancer CAR-02 puis CAR-01 dans deux terminaux distincts, en
utilisant le même `RUN` et les profils privés habituels :

```bash
# Terminal CAR-02 (puis CAR-01 dans un autre terminal).
sudo env EDGE_URL="$EDGE_URL" UERANSIM_DIR="$UERANSIM_DIR" \
    START_GATE="$RUN/start.signal" GATE_TIMEOUT=180 \
    bash ueransim/scripts/start_vehicle.sh CAR-02 baseline \
    > "$RUN/car02.log" 2>&1
```

Pour CAR-01, remplacer `CAR-02` par `CAR-01` et `car02.log` par
`car01.log`. Le fichier signal doit être absent avant les lancements.
Dans un troisième terminal, attendre les deux messages READY, vérifier
que les deux lanceurs et sessions sont encore actifs, puis libérer :

```bash
grep 'CAR-01 READY' "$RUN/car01.log" && \
grep 'CAR-02 READY' "$RUN/car02.log" && \
touch "$RUN/start.signal"
```

Chaque lanceur affiche ensuite `START` avec un horodatage UTC et démarre
son agent. Le polling à 100 ms ne garantit pas un démarrage strictement
simultané. Ne pas réutiliser un ancien fichier signal : sa présence
libère immédiatement le gate. Si le délai expire ou si le UE s'arrête
pendant l'attente, le lanceur échoue et déclenche son nettoyage habituel.

Pour arrêter proprement, envoyer SIGTERM au PID exact du lanceur
concerné (et non au processus de suivi des logs) :

```bash
# Identifier les lanceurs actifs et choisir leurs PID exacts.
pgrep -af 'bash ueransim/scripts/start_vehicle.sh CAR-0[12] baseline'
# Remplacer PID_CAR01 et PID_CAR02 par les PID vérifiés.
sudo kill -TERM PID_CAR01 PID_CAR02
```

Le lanceur arrête l'agent, nettoie son routage, puis arrête le UE.
SIGTERM pendant l'attente du gate suit le même chemin de nettoyage.
Voir `docs/phase-6-reproduction-guide.md`, sections 12 et 13, pour
la procédure historique utilisant `start_vehicle_sync.sh`.

## Scripts disponibles

| Script | Responsabilité |
|--------|----------------|
| start_gnb.sh | Lancement du gNB |
| start_vehicle.sh | Supervision UE et agent |
| discover_sessions.py | Découverte des sessions |
| configure_routing.py | Configuration et nettoyage |
| check_routes.py | Vérification du chemin vers Edge |

## Tests locaux reproductibles

Les tests utilisent des namespaces Linux et des
interfaces veth. Ils ne nécessitent pas free5GC.

```bash
./ueransim/tests/validate.sh
```

Le test de cycle de vie nécessite l'environnement Python, mais aucun profil privé : il génère une configuration fictive. Il couvre également la libération du gate, son expiration et SIGTERM pendant l'attente.

Les tests créent et suppriment leurs ressources
réseau de simulation. Ne pas les exécuter pendant
une autre utilisation du laboratoire local.

### Résultats obtenus

- 72 tests Python des véhicules réussis.
- Six scénarios automatisés de routage réussis.
- Séparation locale des flux des deux véhicules.
- Fonctionnement simultané des deux agents.
- Fonctionnement applicatif en mode baseline.
- Protection fail-closed des quatre chemins.
- Commande SLOW_DOWN et ACK via Safety.
- Cycle de lancement et d'arrêt CAR-01 validé
  avec UE simulé et Mock API.
- Nettoyage des règles et interfaces validé.

## Limitations et intégration restante

Les tests locaux ne constituent pas une validation
du protocole 5G ni du plan utilisateur free5GC.

Restent à valider sur l'infrastructure réelle :

- Connexion NGAP du gNB à l'AMF.
- Enregistrement des deux UE.
- Établissement des sessions PDU.
- Trafic utilisateur via UPF et N6.
- Communication avec l'API Edge réelle.
- Commandes automatiques et ACK.
- Séparation effective des deux tranches.

La reconnexion automatique des sessions n'est pas
implémentée. En cas de perte de session, un arrêt
et un redémarrage du véhicule sont nécessaires.

Le journal atomique permet de reprendre un nettoyage interrompu avec `sudo python3 ueransim/scripts/configure_routing.py cleanup --vehicle CAR-01` dans le même namespace. Les modifications concurrentes externes restent hors du verrou.

L’agent tourne sous l’utilisateur sudo (ou nobody si lancé directement en root), sans capacités Linux. Le dépôt et le Python doivent être accessibles à cet utilisateur. Les processus directs reçoivent TERM puis KILL si nécessaire ; un processus bloqué dans le noyau peut nécessiter une intervention.

EDGE_URL doit actuellement contenir une adresse IPv4.

Les tables et priorités réservées doivent être libres
sur VM2 avant le lancement. Les règles réseau
existantes ne doivent pas interférer avec celles
du projet.
