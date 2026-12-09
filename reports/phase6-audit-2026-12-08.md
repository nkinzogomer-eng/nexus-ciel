# Audit global Phase 6 — Persistent Memory, Measurable Learning & Operational Validation

Date : 2026-12-08  
Dépôt : `nkinzogomer-eng/nexus-ciel`  
Clone de travail vérifié : `/home/ubuntu/nexus-ciel-phase6`  
Branche créée : `release/ciel-phase6-memory-learning-validation`

## Protection et état Git vérifié

Le sandbox précédent a été réinitialisé. Le dossier restauré `/home/ubuntu/nexus-ciel` contient des fichiers Phase 5, mais aucun répertoire `.git`; il ne pouvait donc pas servir de base Git vérifiable. Il a été conservé comme copie restaurée non utilisée pour les modifications.

Un clone séparé a été créé depuis `https://github.com/nkinzogomer-eng/nexus-ciel.git`. Le commit Phase 5 demandé existe réellement :

- Phase 5 : `e1f4177b22e9ac98bcfedfb2fed4d05326ece3b2`
- Parent Phase 4.1 : `51e297250d5af1648023bf05c90410af1b165390`
- Vérification : `51e2972…` est ancêtre de `e1f4177…`
- Branche Phase 6 : créée exactement depuis `e1f4177…`
- Worktree initial de la branche Phase 6 : propre

Les PR distantes vérifiées sans modification :

- [PR #15](https://github.com/nkinzogomer-eng/nexus-ciel/pull/15), draft, ouverte, base `release/ciel-phase3-closure-phase4-mvp-2026-11-24`, head `51e2972…`, `statusCheckRollup: []`.
- [PR #16](https://github.com/nkinzogomer-eng/nexus-ciel/pull/16), draft, ouverte, base `hardening/ciel-phase4-1-reliability-recovery`, head `e1f4177…`, `statusCheckRollup: []`.

Aucune PR n’est considérée fusionnée. `main` n’a pas été modifiée.

## État technique initial

La branche Phase 5 contient les moteurs de compréhension naturelle bornée, compilation, stratégie, planification, action, approbation persistante, journal et snapshot runtime. Elle ne contient aucun répertoire `nexus/memory`.

La suite de tests n’a pas encore été exécutée dans le clone Phase 6 : l’environnement réinitialisé ne contient pas le module Python `pytest` (`Python 3.12.3`, `No module named pytest`). Ce résultat est un état d’environnement, pas un échec du projet. Les tests historiques Phase 5 documentent `130 passed, 2 skipped`, mais cette preuve doit être rejouée sur le clone Phase 6 avant la livraison.

## Références mémoire historiques

La branche distante `work/ciel-memory-core-2026-11-05` (`d2aa828`) contient :

- `nexus/memory/models.py` : `MemoryProvenance`, `MemoryRecord`, `SkillCard`, `SkillStep` ;
- `nexus/memory/repository.py` : protocole et `InMemoryMemoryRepository` ;
- `tests/test_memory_core.py` ;
- `docs/memory-core-skillcards-contract.md`.

Cette branche est un prototype contractuel isolé. Elle est utile comme référence, mais son repository est explicitement in-memory et la branche retire les composants cognitifs/runtime de Phase 5 lorsqu’on la compare directement. Elle ne doit donc pas être fusionnée telle quelle.

## Matrice de capacité

| Capacité Phase 6 | État au départ | Preuve | Risque/lacune | Priorité |
|---|---|---|---|---|
| Compréhension et mission | Présente et testée dans le périmètre borné | `nexus/cognitive`, tests Phase 5 | Interpréteur non général | Préserver |
| Planification/stratégie/recovery | Présente et testée dans le périmètre déterministe | `PlanEngine`, `CognitiveEngine`, tests Phase 2–5 | Pas d’autonomie longue ni reprise automatique | Préserver |
| Approbation persistante | Présente et testée | `ApprovalLedger`, snapshots, tests Phase 5 | Pas d’UI ni identité fédérée | Préserver |
| Mémoire épisodique | Absente du runtime Phase 5 | Aucun `nexus/memory` sur la branche ; rapports et journal restent canoniques | Aucun enregistrement dérivé gouverné | P0 |
| Mémoire factuelle | Absente du runtime Phase 5 | Aucun store de faits | Provenance, expiration, contradictions manquantes | P0 |
| Mémoire procédurale/stratégique | Contrats historiques partiels hors branche | `SkillCard` historique seulement | Pas d’extraction ni d’utilisation runtime | P1 |
| Recherche déterministe | Prototype historique in-memory | `retrieval_candidates` sur branche mémoire historique | Pas de persistance, contexte riche ou provenance active | P0 |
| Persistance mémoire | Absente | `PersistentRuntime` ne sérialise aucune mémoire | PostgreSQL dédié et migration manquants | P0 |
| Apprentissage mesurable | Absent | Aucun cycle lesson/evaluation/confirmation | Stocker une erreur ne suffit pas | P0 |
| Benchmark mémoire vs sans mémoire | Absent | Aucun benchmark Phase 6 | Impossible de revendiquer un gain | P0 |
| Contradictions/invalidation | Partiellement contractuel hors branche | `invalidate_record` historique, aucun runtime | Pas d’événements ni contrôle d’usage | P1 |
| Outil externe réel | Absent dans Phase 5 | allowlist locale uniquement ; aucun adapter réseau | Timeout, allowlist destination et provenance à construire | P1, après audit sécurité |
| Mission multi-étapes longue | Partielle | plans multi-étapes existants, démonstrations courtes | Durée réelle et persistance mémoire non prouvées | P1 |
| CORE_ONLY | Présente et testée | mode par défaut et tests Phase 5 | La mémoire/apprentissage doit rester déterministe et optionnelle | P0 |
| PostgreSQL multi-writer | Non prouvé et documenté single-writer | `PostgresSnapshotStore` | Aucun CAS multi-writer | Hors périmètre, conserver la limite |

## Architecture Phase 6 priorisée

1. Réutiliser les contrats de provenance historiques, en les adaptant seulement si nécessaire pour distinguer les quatre catégories exigées : fait observé, fait vérifié, hypothèse/déduction, information utilisateur/externe et décision interne.
2. Ajouter un repository mémoire déterministe avec append-only logique, idempotence, invalidation, expiration, contradiction explicite et récupération bornée.
3. Ajouter un backend PostgreSQL dédié et une migration séparée ; ne pas cacher la mémoire dans le snapshot runtime monolithique. Le backend fichier pourra servir aux tests locaux de restart, mais il ne sera pas présenté comme preuve PostgreSQL.
4. Ajouter un extracteur de leçons contrôlé qui produit d’abord des candidats et ne modifie ni permissions, ni budgets, ni politique, ni recovery.
5. Intégrer la récupération comme entrée consultative et traçable du StrategyEngine, avec option mémoire désactivée donnant le même noyau déterministe.
6. Construire un benchmark held-out mémoire activée/désactivée avec métriques pré-définies et résultats négatifs publiés.
7. Ajouter un seul adaptateur externe en lecture seule uniquement si son contrat, allowlist, timeout, taille, provenance et test réel sont démontrables dans l’environnement.
8. Construire une mission multi-étapes avec dépendances réelles, interruption et restauration ; ne pas appeler quelques fonctions instantanées une preuve d’autonomie prolongée.

## Non-objectifs maintenus

Pas d’embeddings obligatoires, pas de pgvector, pas de mémoire brute de conversations, pas d’auto-modification, pas de modification autonome des politiques de sécurité, pas de promotion automatique d’une compétence après un seul succès, pas de navigation libre, pas de shell arbitraire, pas de reprise automatique dangereuse et pas de CAS PostgreSQL multi-writer.

## Gate honnête de sortie

Le statut Phase 6 ne pourra être `COMPLETE` que si la mémoire persistante, la provenance, la récupération, l’apprentissage comparatif, l’outil externe réel et la mission longue sont tous prouvés séparément. Sinon le rapport final devra rester `PARTIALLY VALIDATED` ou `NOT READY`.
