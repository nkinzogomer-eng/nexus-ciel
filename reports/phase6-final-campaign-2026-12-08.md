# Campagne finale Phase 6 — Nexus CIEL

## Statut

**PARTIALLY VALIDATED — NOT READY pour une revendication d’autonomie générale.**

La tranche livrée prouve une mémoire structurée gouvernée, une récupération déterministe, un cycle d’apprentissage candidat/évaluation, une intégration consultative au cycle cognitif, un adaptateur HTTPS réel strictement allowlisté, un benchmark borné et une restauration mémoire après SIGKILL. Elle ne prouve pas une autonomie prolongée, un gain d’apprentissage sur un benchmark riche, une validation PostgreSQL live dans cette exécution, ni une reprise automatique sûre d’actions externes.

## Références Git

- Dépôt : `https://github.com/nkinzogomer-eng/nexus-ciel`
- Branche : `release/ciel-phase6-memory-learning-validation`
- Base vérifiée : `e1f4177b22e9ac98bcfedfb2fed4d05326ece3b2`
- Parent Phase 4.1 vérifié : `51e297250d5af1648023bf05c90410af1b165390`
- PR #15 et PR #16 : ouvertes, draft, non fusionnées, sans checks publiés au moment de l’audit
- SHA final : à renseigner après le commit de livraison ; aucune modification de `main`

## Preuves produites

| Domaine | Résultat | Preuve |
|---|---|---|
| Audit initial | Réalisé avant développement | `reports/phase6-audit-2026-12-08.md` |
| Tests unitaires/intégration | 138 passed, 2 skipped sur 140 collectés | sortie pytest finale ; skips PostgreSQL sans `NEXUS_DATABASE_URL` |
| Compilation | Réussie | `python -m compileall -q nexus scripts tests` |
| Provenance | Validée par modèles/tests | `MemoryProvenance`, digest SHA-256, plage de journal et chaîne valide obligatoires |
| Épisodique/factuelle/procédurale/stratégique | Contrats et repository présents ; épisodes et lessons testés | `nexus/memory/models.py`, repository, tests Phase 6 |
| Idempotence/invalidation/expiration/contradiction | Validées dans le périmètre local | tests mémoire ; contradiction met les deux en quarantaine sans écrasement silencieux |
| Persistence/restart/corruption | Validée fichier atomique + checksum | test restart/checksum et `phase6-recovery-demo-2026-12-08.json` |
| PostgreSQL/migration | Migration et backend structurés ; live non exécuté | `alembic history`, migration `20261208_1400`; deux gates PostgreSQL skips |
| Retrieval | Déterministe, lexical et borné | `MemoryAdvisor`; disclaimer advisory-only ; aucune proximité présentée comme preuve |
| Apprentissage | Candidat puis confirmation après deux missions attribuables | `nexus/learning/engine.py`, test multi-missions ; causes tool/environment/user exclues |
| Benchmark comparatif | Résultat identique mémoire activée/désactivée | `phase6-benchmark-2026-12-08.json` et `.md` ; 3 cas bornés, aucun gain démontré |
| Outil externe | Appel HTTPS GitHub réel reçu en 1 tentative | `phase6-external-probe-2026-12-08.json`; `result_verified=false` |
| Sécurité outil | HTTP, URL arbitraire et redirection rejetés par contrat/tests | `nexus/actions/external.py`, `test_phase6_integration.py` |
| CORE_ONLY | Tests cognitifs et intégration passent sans fournisseur LLM | `CognitiveEngine` conserve `deterministic_core` comme autorité |
| Interruption réelle | SIGKILL enfant puis reload checksum réussi ; aucun replay dangereux | `phase6-recovery-demo-2026-12-08.json` |

## Limites et gates restants

1. Les tests PostgreSQL live et le crash gate PostgreSQL sont conditionnels à `NEXUS_DATABASE_URL` et n’ont pas été exécutés dans ce sandbox.
2. Le benchmark mesure un cycle borné de trois cas et montre zéro gain ; il ne justifie aucune généralisation sur l’apprentissage.
3. La mission multi-étapes exécutée par le benchmark utilise des outils déterministes locaux et ne constitue pas une mission longue autonome.
4. L’appel externe prouve une réponse HTTP 200 et du JSON valide ; il ne vérifie pas la vérité métier du contenu.
5. L’apprentissage reste advisory et réversible ; il ne modifie ni permissions, ni budgets, ni approbations, ni politiques, ni code.
6. Les contradictions sont explicitement conservées et mises en quarantaine ; leur résolution métier reste humaine/contrôlée.
7. Le système ne revendique pas de CAS PostgreSQL multi-writer, de reprise automatique d’actions incertaines, d’embeddings ou de mémoire générale.

## Décision de sortie

La sortie doit rester **PARTIALLY VALIDATED** jusqu’à l’exécution PostgreSQL live, à une campagne de mission/recovery plus complète et à un benchmark held-out démontrant éventuellement un effet mesuré. Publier la branche et une PR draft est autorisé ; fusionner ou présenter la capacité comme autonome démontrée ne l’est pas.
