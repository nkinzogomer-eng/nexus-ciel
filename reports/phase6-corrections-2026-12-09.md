# Corrections CIEL Phase 6

La Phase 6 ajoute une mémoire structurée séparée du snapshot runtime. Les objets mémoire portent une provenance de mission, un digest de rapport, une plage de journal et un type de source. Les clés d’extraction sont idempotentes. Une réutilisation avec un contenu différent est rejetée.

La persistance fichier utilise une écriture atomique et un checksum SHA-256. Une corruption ou l’absence d’un fichier associé déclenche une erreur explicite. PostgreSQL dispose de tables dédiées et d’une migration Alembic réversible.

Le retrieval est déterministe, borné par scope, expiration et statut. Il reste consultatif. Il ne fournit ni preuve métier ni permission.

Les contradictions sont conservées. Les records concernés sont mis en quarantaine. Aucune connaissance n’est écrasée silencieusement.

L’apprentissage est séparé de l’exécution. Une leçon commence comme candidate. Sa confirmation exige deux missions distinctes dont le résultat est attribuable à la stratégie. Les causes outil, environnement, entrée utilisateur et inconnue sont exclues.

Le runtime persistant reconnecte le repository mémoire au conseiller cognitif. Cette connexion ne change pas les permissions, budgets, approbations, politiques, idempotence, recovery ou code exécutable.

Un seul adaptateur externe a été ajouté. Il lit un endpoint HTTPS préconfiguré. Il refuse HTTP, redirections, URL arbitraires et réponses trop volumineuses. Il limite le timeout et les tentatives. La réponse reçue reste distincte du résultat vérifié.

Aucune architecture parallèle de planification, persistance runtime ou exécution n’a été créée. La Phase 5 existante reste le noyau de mission.
