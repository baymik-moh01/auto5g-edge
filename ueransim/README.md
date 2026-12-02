# ueransim/ — configurations gNB et UE (Member 2)

Contrats : `contracts/network.md` (PLMN, tranches, DNN, pools). Ces fichiers sont des MODELES : les valeurs `CHANGE_ME_*` viennent du Groupe 1. Ne rien inventer.

## Fichiers
| Fichier | Usage |
|---|---|
| `configs/gnb.yaml` | gNB sur VM2, annonce les deux tranches |
| `configs/ue-car01-baseline.yaml`, `ue-car02-baseline.yaml` | V1 : une session (Telemetry) |
| `configs/ue-car01-two-slices.yaml`, `ue-car02-two-slices.yaml` | V2/V3 : sessions Safety + Telemetry |

## Valeurs du contrat deja renseignees
| Parametre | Valeur |
|---|---|
| PLMN / TAC | MCC 001, MNC 01, TAC 1 |
| Telemetry | SST 1, SD 000001, DNN `auto5g-telemetry` (pool 10.61.0.0/16) |
| Safety | SST 2, SD 000002, DNN `auto5g-safety` (pool 10.60.0.0/16) |
| AMF | port 38412 (adresse a fournir par le Groupe 1) |
| IP locales gNB | 192.168.56.20 (VM2, a verifier avec `ip -4 addr`) |

## A obtenir du Groupe 1
- Adresse N2 de l'AMF.
- SUPI de CAR-01 et CAR-02 (uniques), clef `key`, `op`, type OP ou OPC (en prive).
- Version d'UERANSIM retenue. Les cles `useNamespace` et `nsNamePrefix` n'existent qu'a partir de la v3.3.0 : avec une version plus ancienne, supprimer ces deux lignes.
- Information utile pour eux : le gNB annonce `gtpIp` (192.168.56.20) en N3. L'adresse de l'UPF n'est PAS dans la config du gNB, elle est donnee par le Core.

## Secrets
Le dossier `private/` est ignore par Git. Ne jamais mettre de cle dans `configs/`.
```bash
mkdir -p ueransim/private
cp ueransim/configs/*.yaml ueransim/private/
# editer les fichiers de private/ et remplacer les CHANGE_ME_*
grep -rn CHANGE_ME ueransim/private/    # ne doit plus rien afficher
```

## Lancer (VM2, depuis le dossier de UERANSIM compile)
Ordre : gNB d'abord, puis les UE.
```bash
build/nr-gnb -c <depot>/ueransim/private/gnb.yaml
sudo build/nr-ue -c <depot>/ueransim/private/ue-car01-baseline.yaml
```
Premier objectif : un UE, une session (baseline). Ensuite deux sessions, puis deux UE.

## Resultat attendu (a verifier, pas encore teste)
- Logs du gNB : connexion NGAP a l'AMF reussie.
- Logs de l'UE : enregistrement reussi, session PDU etablie, interface `uesimtun*` creee avec une IP du bon pool.
- Verifier avec `ip -4 addr` et `ip route`.

## Limites
- Rien ici n'a ete teste avec un vrai Core free5GC.
- `tunNetmask` est a revoir a l'etape 2.4 : les pools du contrat sont des /16.
- Modeles verifies uniquement par comparaison avec les exemples officiels de UERANSIM.
