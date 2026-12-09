# Déploiement et utilisation de CIEL Phase 6

## Installation

CIEL cible Python 3.12 ou plus récent. Depuis le dépôt :

```bash
python3 -m venv .venv
. .venv/bin/activate
python -m pip install -e '.[test]'
```

## Mode CORE_ONLY sans LLM

Le mode par défaut est `CORE_ONLY`. Il utilise les contrats déterministes de mission, de planification, d’action, de vérification et de recovery. Aucun fournisseur LLM n’est requis.

Les tests se lancent avec :

```bash
pytest -q -ra
```

## Persistance fichier

Pour conserver le snapshot runtime et la mémoire séparément :

```bash
export NEXUS_RUNTIME_SNAPSHOT=/var/lib/nexus-ciel/runtime.json
export NEXUS_MEMORY_PATH=/var/lib/nexus-ciel/memory.json
```

Le répertoire doit être contrôlé par le déploiement. Le backend mémoire crée un fichier checksum associé. Une corruption arrête le chargement au lieu de reconstruire silencieusement les données.

## Persistance PostgreSQL

Configurer :

```bash
export NEXUS_DATABASE_URL='postgresql://user:password@host:5432/database'
```

Appliquer ensuite les migrations :

```bash
alembic upgrade head
```

La mémoire et le snapshot runtime utilisent des tables distinctes. La configuration ne fournit pas de CAS multi-writer.

## Utilisation d’une mission

L’API runtime reçoit un objet `Mission` et retourne un identifiant. Le rapport associé est ensuite lu avec `runtime.report(mission_id)`. Le déploiement doit traiter `PASS`, `FAIL` et `PARTIAL` comme des états distincts. Une réponse fournisseur ne vaut pas validation sans critères déterministes satisfaits.

## Recovery

Après interruption, CIEL restaure l’état durable et applique `controlled_abandon`. Une action incertaine n’est pas rejouée automatiquement. Toute reprise doit passer par une vérification et une autorisation contrôlée.

## Adaptateur externe

L’adaptateur HTTPS est optionnel et lit seulement l’endpoint explicitement configuré dans le code appelant. Il refuse les URL arbitraires et les redirections. La réponse doit être vérifiée par une règle métier indépendante avant d’être utilisée comme résultat.

Pour l’intégration Aetherion, utiliser `docs/aetherion-integration-contract.md`. Aetherion doit rester fonctionnel si CIEL est absent ou indisponible.
