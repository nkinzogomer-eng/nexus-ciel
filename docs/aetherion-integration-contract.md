# Contrat d’intégration Aetherion — CIEL Phase 6

## Statut et principe de découplage

CIEL Phase 6 est un moteur cognitif borné et traçable. Ce contrat décrit l’interface qu’un adaptateur Aetherion peut utiliser sans créer d’import direct Aetherion↔CIEL, de dépendance circulaire ou de transfert automatique de permissions.

L’évaluation de cette branche reste **PARTIALLY VALIDATED / NOT READY** pour une autonomie générale : les gates PostgreSQL live ne sont pas exécutés dans l’environnement courant et la reprise complète d’une mission longue avec action externe reste à démontrer séparément.

Aetherion demeure l’orchestrateur de haut niveau, l’autorité d’identité et de permissions. CIEL ne peut pas élargir les permissions, budgets, approbations, politiques de sécurité, idempotence ou recovery.

## Entrée mission

Le contrat Python principal est `nexus.schemas.Mission` :

```json
{
  "mission_id": "uuid-optionnel",
  "objective": "texte non vide",
  "constraints": {"budget_usd": 5.0, "deadline": null, "forbidden": []},
  "context": {"inputs": [], "references": []},
  "priority": "low|normal|high|urgent",
  "created_by": "human|nexus"
}
```

L’adaptateur doit fournir une mission valide et traiter l’identifiant comme stable pour toute la durée de la mission. Les contraintes de budget sont validées par `MissionGuard`; un budget invalide retourne un échec contrôlé et ne doit pas être corrigé silencieusement par l’appelant.

## Cycle runtime

Le point d’entrée de mission est :

```python
mission_id = await runtime.accept(mission)
report = runtime.report(mission_id)
```

`NexusRuntime.accept` :

1. crée l’état de mission ;
2. ajoute les événements au journal chaîné ;
3. route vers un fournisseur si un routeur est configuré ;
4. vérifie la sortie avec `DeterministicOutputVerifier` ;
5. produit un `Report` et un état `validated`, `partial` ou `abandoned`.

Un résultat fournisseur n’est jamais une preuve suffisante par lui-même. Le rapport doit être inspecté, et `Report.verdict` doit être `PASS` pour un résultat validé. L’absence de fournisseur produit explicitement `PARTIAL`.

## Sortie report

`Report` expose notamment :

- `mission_id`, `objective` ;
- `verdict`: `PASS`, `FAIL` ou `PARTIAL` ;
- `summary`, `output` ;
- `iterations`, `cost_usd`, `duration_s` ;
- `actions` et trace de routage ;
- `validation`, critères et preuves ;
- `guard_events` ;
- `learned`, qui reste une zone de données contrôlées et non une autorisation.

Aetherion ne doit pas convertir `PARTIAL`, `FAIL` ou une confiance fournisseur en succès. Les critères de vérification et les événements doivent être conservés dans la trace d’intégration.

## Compréhension, planification et actions

Les interfaces déterministes disponibles sont :

- `NaturalGoalInterpreter` pour une compréhension naturelle bornée ;
- `MissionCompiler` pour décomposer les résultats attendus et dépendances ;
- `StrategyEngine` et `CognitiveDecisionEngine` pour comparer des stratégies bornées ;
- `PlanEngine` pour les étapes, dépendances, budgets et postconditions ;
- `ToolRegistry` et `ActionExecutor` pour les outils allowlistés ;
- `ApprovalLedger` pour les approbations liées à une empreinte d’action ;
- `MissionJournal` pour la trace chaînée et sa vérification.

Une ambiguïté bloquante doit produire une demande de clarification ou une suspension. Aetherion doit fournir l’approbation explicite lorsque l’outil l’exige. CIEL n’offre pas de shell arbitraire, de navigateur libre, d’exécution de code téléchargé ou d’action irréversible générale.

## Mémoire et apprentissage

Le repository mémoire peut être configuré séparément :

- fichier contrôlé : `NEXUS_MEMORY_PATH` ;
- PostgreSQL dédié : `NEXUS_DATABASE_URL`, après application de la migration `20261208_1400_create_memory_tables`.

Les contrats mémoire sont `MemoryRecord`, `MemoryEpisode`, `MemoryProvenance`, `LessonCandidate` et `MemoryContradiction`. Chaque connaissance exige une provenance de mission, un digest de rapport, une plage de journal valide, un type de source et un état de confiance. Les contradictions ne sont pas écrasées : les records concernés passent en quarantaine.

`MemoryAdvisor` fournit une récupération déterministe et explicitement advisory-only. Une récupération ne vaut ni preuve, ni permission, ni décision finale. L’apprentissage produit d’abord un candidat ; la confirmation exige des résultats attribuables à la stratégie sur au moins deux missions distinctes. Les causes outil, environnement, entrée utilisateur et inconnue ne sont pas transformées en règle stratégique.

## Persistance et récupération

Pour un runtime persistant :

- `NEXUS_RUNTIME_SNAPSHOT` utilise `FileSnapshotStore` ;
- `NEXUS_DATABASE_URL` utilise `PostgresSnapshotStore` ;
- la mémoire fichier ou PostgreSQL est indépendante du snapshot runtime.

Après interruption, CIEL restaure les états durables mais sa politique par défaut est `controlled_abandon` : une mission interrompue devient `abandoned` et les actions dont l’état est incertain ne sont pas rejouées automatiquement. Aetherion doit demander une nouvelle vérification ou une approbation explicite avant toute action compensatoire.

Le backend PostgreSQL existant reste single-writer pour le snapshot runtime ; aucun contrat multi-writer CAS n’est exposé.

## Modes dégradés

- Sans routeur : mission acceptée mais rapport `PARTIAL`, sans prétendre à une exécution.
- `CORE_ONLY` / `AI_ENABLED=false` : cognition déterministe sans fournisseur LLM.
- Sans mémoire : le noyau continue avec récupération désactivée ; aucun secret ou historique brut n’est requis.
- Mémoire indisponible ou corrompue : arrêter la récupération active, journaliser l’erreur et conserver les politiques de sécurité ; ne pas reconstruire silencieusement la mémoire.
- PostgreSQL indisponible : utiliser explicitement le backend fichier si la politique Aetherion l’autorise, sinon retourner un état de persistance indisponible.

## Erreurs et frontières

L’adaptateur doit gérer explicitement :

- validation de mission ou budget rejetée ;
- clarification requise ;
- outil non allowlisté ou permission absente ;
- approbation absente ou expirée ;
- postcondition non vérifiée ;
- résultat `uncertain`, suspension ou abandon après crash ;
- corruption ou contradiction mémoire ;
- timeout et indisponibilité de fournisseur ;
- exception de persistance.

Aucune erreur ne doit être convertie en `PASS`. CIEL n’appelle pas directement les permissions Aetherion et ne peut pas les modifier.

## Limites de version

Ce contrat ne promet pas une autonomie multi-heures, une mémoire générale, une pertinence sémantique par embeddings, un gain d’apprentissage, une reprise automatique d’actions externes, un CAS multi-writer, une vérification de vérité du monde ou une intégration PRISM directe.

Aetherion peut donc continuer à fonctionner si CIEL est indisponible, en remplaçant l’adaptateur par une réponse `ciel_unavailable` et en conservant sa propre politique d’autorisation.
