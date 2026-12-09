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
- Routage, isolation et tunNetmask à valider
  dans la tâche 2.4.
- Les configurations V2/V3 nécessitent le support
  de la tranche Safety côté Core.
