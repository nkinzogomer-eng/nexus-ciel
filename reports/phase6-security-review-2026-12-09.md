# Revue sécurité et cohérence CIEL — 2026-12-09

## Conclusion

La mémoire est un conseil borné et non une autorité. Les contrôles examinés ne montrent pas de chemin par lequel elle modifierait les permissions, le budget, les approbations, les politiques, le code ou la gouvernance. Cette revue porte sur le périmètre implémenté et ne constitue pas un audit de sécurité externe complet.

## Contrôles et preuves

- `MemoryAdvisor` expose explicitement le disclaimer `advisory only; not proof and not an authorization` (`nexus/memory/advisor.py`). Le benchmark étendu vérifie que ce disclaimer est conservé.
- `MemoryRepository.retrieve()` exclut les enregistrements `invalidated` et `quarantined`, ainsi que les enregistrements expirés (`nexus/memory/repository.py:88-109`). Les cas expirés et contradictoires sont exécutés dans `scripts/phase6_memory_extended_benchmark.py`.
- `add_contradiction()` conserve les deux enregistrements et les met en quarantaine ; il ne choisit pas silencieusement une version (`nexus/memory/repository.py:127-145`). Deux contradictions sont observées dans le JSON du benchmark.
- Les budgets sont contrôlés par `PlanEngine.record_observation()` et ne peuvent pas être dépassés par une observation (`nexus/planning/engine.py:262-294`). La mission longue vérifie le budget dépensé et restant après redémarrage.
- `PersistentRuntime._reconcile_interrupted_missions()` applique `controlled_abandon`, conserve l’état durable et ne reprend pas automatiquement une action incertaine (`nexus/persistence/runtime.py:213-264`). Le scénario SIGKILL le vérifie réellement.
- La mémoire fichier utilise un snapshot atomique et un checksum SHA-256 (`nexus/memory/repository.py:218-263`). Les tests de corruption et de checksum faisaient partie de la campagne précédente.
- Les tests `tests/test_phase2_persistence.py`, `tests/test_phase2_sigkill_gate.py`, `tests/test_memory_repository.py` et `tests/test_memory_advisor.py` couvrent les invariants de persistance, récupération, contradiction et conseil borné.

## CORE_ONLY et fournisseur externe

Le mode CORE_ONLY et les tests sans fournisseur LLM restent dans le périmètre de la suite existante. La présente campagne n’ajoute aucun fournisseur externe et n’exécute aucun accès réseau général, shell général, navigateur libre ou code téléchargé.

## Limites

Cette revue ne remplace pas une analyse de permissions au niveau Aetherion, un audit de dépendances, un test de pénétration ou une validation PostgreSQL réelle. Aetherion doit rester l’autorité des permissions et traiter les sorties mémoire comme des avis non autorisants.
