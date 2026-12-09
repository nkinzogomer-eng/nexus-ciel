# Limitations et risques connus de CIEL

CIEL est validé dans un périmètre déterministe et borné. Il ne fournit pas une autonomie générale ni une compréhension ouverte du monde.

La mémoire PostgreSQL possède une migration et un backend dédiés. Le test live n’a pas été exécuté faute de base disponible. Le snapshot runtime PostgreSQL reste single-writer et ne fournit pas de CAS multi-writer.

Le retrieval est lexical et déterministe. Il n’utilise pas de proximité sémantique comme preuve de pertinence. Les records invalidés, expirés ou mis en quarantaine ne sont pas proposés.

Le benchmark mémoire activée/désactivée n’a montré aucune différence sur les trois cas testés. L’apprentissage reste donc une capacité de traçabilité et d’évaluation contrôlée, sans bénéfice mesuré dans cette campagne.

La démonstration SIGKILL vérifie la restauration du fichier mémoire. Elle ne valide pas une reprise automatique d’une mission longue. La politique reste `controlled_abandon` et empêche le rejeu automatique des actions incertaines.

L’adaptateur externe est limité à un endpoint HTTPS configuré à l’avance. Il prouve la réception d’une réponse HTTP JSON. Il ne certifie pas la vérité métier de son contenu.

CIEL ne fournit ni navigateur libre, ni shell arbitraire, ni exécution de code téléchargé, ni accès réseau général. Les permissions, budgets, approbations et politiques restent hors de portée de l’apprentissage.

Le statut de sortie est `PARTIALLY VALIDATED`. Une intégration Aetherion est possible sous ces conditions documentées. Une déclaration de système autonome général ne l’est pas.
