# Benchmark Phase 6 — mémoire activée vs désactivée

Date : 2026-12-08  
Exécution : `scripts/phase6_benchmark.py`  
Données : held-out fixes (`heldout-report`, `heldout-calculation`, `heldout-checkpoint`)

## Résultat

| Mode | Cas | Réussite | Erreurs | Erp. répétées | Coût | Durée | Actions inutiles | Clarifications | Qualité preuve |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| Sans récupération mémoire | 3 | 100 % | 0 | 0 | 0.60 | 6.0 s | 0 | 0 | 1.00 |
| Avec récupération mémoire | 3 | 100 % | 0 | 0 | 0.60 | 6.0 s | 0 | 0 | 1.00 |

Le fichier source est [`phase6-benchmark-2026-12-08.json`](phase6-benchmark-2026-12-08.json).

## Interprétation honnête

Le benchmark confirme que le cycle déterministe reste fonctionnel avec le conseiller mémoire et que la récupération n’a pas modifié les budgets, les actions ou l’autorité du noyau. Il ne démontre **aucun gain** de réussite, coût, durée ou qualité sur ces trois cas. Cette absence de gain est un résultat réel et doit rester publiée comme telle.

Le benchmark exécute des missions bornées en mémoire locale et ne constitue pas une démonstration d’autonomie prolongée, d’accès au monde réel ou de robustesse multi-heures. Il ne remplace pas une campagne PostgreSQL, un crash de processus réel ou une mission intégrée avec action externe.
