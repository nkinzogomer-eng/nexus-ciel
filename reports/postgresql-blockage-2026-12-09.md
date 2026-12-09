# Blocage PostgreSQL réel — 2026-12-09

## Statut

Les gates PostgreSQL réels ne peuvent pas être exécutés dans le sandbox actuel. Aucun PostgreSQL temporaire isolé n’est disponible.

## Vérifications effectuées

Les vérifications d’environnement ont constaté l’absence de :

- Docker ;
- Podman ;
- binaires PostgreSQL (`postgres`, `initdb`, `pg_ctl`) ;
- processus ou service PostgreSQL local.

Aucun secret, aucune base de production et aucune simulation n’ont été utilisés. Les tests `tests/test_phase2_postgres.py` et `tests/test_phase2_sigkill_gate.py` restent donc bloqués par l’absence de `NEXUS_DATABASE_URL` et d’un serveur accessible.

## Conséquence

La persistance fichier, les checksums, la récupération SIGKILL et le scénario de mission longue ont été validés indépendamment. La compatibilité effective du backend PostgreSQL Phase 2/Phase 6, migrations, persistance après redémarrage et downgrade reste non démontrée dans cette campagne.

## Reproduction dès qu’un serveur de test est disponible

```bash
export NEXUS_DATABASE_URL='postgresql+psycopg://<test-user>:<test-password>@<test-host>/<test-db>'
source /tmp/ciel-phase6-venv/bin/activate
pytest -q tests/test_phase2_postgres.py tests/test_phase2_sigkill_gate.py -ra
```

Cette commande doit être exécutée uniquement contre une base de test temporaire, sans consigner le secret dans les logs ou le dépôt.
