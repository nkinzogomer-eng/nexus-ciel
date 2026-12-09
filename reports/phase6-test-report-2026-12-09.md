# Rapport de tests CIEL Phase 6

Branche testée : `release/ciel-phase6-isolated-review`  
Base fonctionnelle : Phase 5 `e1f4177b22e9ac98bcfedfb2fed4d05326ece3b2`  
Environnement : Python 3.12, sandbox Linux

Commande principale :

```bash
/tmp/ciel-phase6-venv/bin/pytest -q -ra
```

Résultat :

```text
138 passed, 2 skipped
```

Les 140 tests collectés couvrent les phases antérieures et Phase 6. Les deux skips sont `tests/test_phase2_postgres.py` et `tests/test_phase2_sigkill_gate.py`. Ils exigent `NEXUS_DATABASE_URL`, absent de l’environnement.

Compilation :

```bash
/tmp/ciel-phase6-venv/bin/python -m compileall -q nexus scripts tests
```

Résultat : succès.

Migration : la chaîne Alembic observée est `20260726_2300 -> 20261208_1400`. La migration mémoire crée les tables records, épisodes et leçons, avec index et downgrade.

Preuves de processus : `reports/phase6-recovery-demo-2026-12-08.json` montre un enfant terminé par `SIGKILL`, puis la restauration d’un record et d’un épisode. Aucun replay dangereux n’a été effectué.

Preuve externe : `reports/phase6-external-probe-2026-12-08.json` montre une réponse HTTPS GitHub reçue en une tentative. Le champ `result_verified` reste `false`.

Benchmark : `reports/phase6-benchmark-2026-12-08.json` compare trois cas held-out avec et sans mémoire. Les métriques sont identiques. Aucun gain d’apprentissage n’est déclaré.

Le rapport ne contient pas de preuve PostgreSQL live, de mission multi-heures ou de reprise automatique d’action externe.
