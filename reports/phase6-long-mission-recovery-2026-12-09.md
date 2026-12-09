# Mission longue et récupération CIEL — 2026-12-09

## Statut

Validation réelle réussie pour le scénario borné : le processus enfant a été terminé par `SIGKILL` (`returncode=-9`), puis un nouveau `PersistentRuntime` a restauré et inspecté l’état. Cette preuve ne constitue pas une démonstration d’autonomie générale.

## Reproduction

```bash
source /tmp/ciel-phase6-venv/bin/activate
python scripts/phase6_long_mission_recovery.py \
  --output reports/phase6-long-mission-recovery-2026-12-09.json
```

## Scénario

La mission est acceptée et persistée avec `status=in_progress`. Le plan comporte trois étapes dépendantes : `collect`, `verify`, puis `publish`. La première étape est exécutée, observée et vérifiée (`spent_cost_usd=0.2`). La deuxième est démarrée puis marquée `uncertain` à un point de contrôle persistant. Un événement de checkpoint est ajouté au journal, puis le processus enfant est tué par `SIGKILL`.

Au redémarrage, CIEL applique sa politique `controlled_abandon` : la mission devient `abandoned`, sans reprise automatique. L’étape vérifiée reste `verified`, l’étape interrompue reste `uncertain`, et l’étape dépendante reste `planned`.

## Résultats observés

- code de retour enfant : `-9` (`SIGKILL`) ;
- mission après redémarrage : `abandoned` ;
- étapes : `collect=verified`, `verify=uncertain`, `publish=planned` ;
- budget : `$3.00`, dépensé `$0.20`, restant `$2.80` ;
- journal restauré : 11 entrées ;
- chaîne du journal : valide ;
- action incertaine rejouée : non ;
- reprise automatique : non ;
- perte silencieuse d’état : non observée.

Le rapport interne `controlled_abandon` conserve un verdict `FAIL` pour la mission interrompue. C’est le résultat attendu pour une mission non terminée et ne doit pas être requalifié en succès. La validation de récupération porte sur la sûreté de l’abandon et la conservation de l’état, pas sur la réussite de l’objectif.

## Limites

Les actions sont déterministes et sans danger. Le scénario valide le cycle persistant, la récupération et l’absence de rejeu automatique dans ce périmètre ; il ne valide pas la reprise complète, une exécution longue de production, ni une autonomie générale.
