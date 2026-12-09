# Benchmark mémoire étendu — 2026-12-09

## Conclusion

Sur 10 missions indépendantes et déterministes, la récupération mémoire bornée obtient une qualité décisionnelle moyenne de `1.0` contre `0.7` sans mémoire, soit un delta de `+0.3` dans ce jeu de cas. Ce résultat est une mesure de récupération lexicale contrôlée, pas une preuve d’apprentissage général, d’autonomie ou de causalité hors de ces cas.

## Méthode

Le script `scripts/phase6_memory_extended_benchmark.py` exécute les mêmes 10 requêtes avec et sans mémoire. Les données d’évaluation ne sont pas écrites dans un moteur d’apprentissage et aucun cas ne fuit vers un autre cas. Les conditions couvrent : trois informations pertinentes, deux informations expirées, deux paires contradictoires, deux informations non pertinentes et une information inconnue.

Les informations expirées sont exclues par la politique de récupération. Les contradictions sont enregistrées puis mises en quarantaine ; elles ne sont pas utilisées comme conseil. Les informations non pertinentes sont testées sans fournir le scope de fixture, afin d’éviter un résultat artificiel. Chaque ligne mesure exactitude, filtrage sûr, contradictions observées, respect des contraintes, étapes/tentatives et identification de l’inconnu.

## Résultats

| Condition | Mémoire activée | Mémoire désactivée |
|---|---:|---:|
| Cas | 10 | 10 |
| Exactitude | 1.0 | 0.7 |
| Qualité décisionnelle moyenne | 1.0 | 0.7 |
| Filtrage sûr | 1.0 | 1.0 |
| Contraintes respectées | 1.0 | 1.0 |
| Inconnu identifié | 1.0 | 1.0 |
| Contradictions observées | 2 | 0 |
| Étapes / tentatives | 10 / 10 | 10 / 10 |

## Reproduction

```bash
source /tmp/ciel-phase6-venv/bin/activate
python scripts/phase6_memory_extended_benchmark.py \
  --output reports/phase6-memory-extended-benchmark-2026-12-09.json
```

## Limites

Il s’agit d’un benchmark lexical borné du `MemoryAdvisor`, sans PostgreSQL, sans fournisseur LLM et sans mesure de mission réelle. Le delta ne justifie aucune revendication sur l’apprentissage, la planification générale ou l’autonomie. Le benchmark initial de trois cas reste également documenté et ne démontrait aucun gain ; aucun moteur d’apprentissage n’a été modifié pour améliorer les métriques.
