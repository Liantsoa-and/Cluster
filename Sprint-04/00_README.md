# Sprint 4 — Gestion des sessions en cluster (Sticky Session & Redis)

## Objectif

Résoudre le problème de **perte de session** lorsqu'une application est déployée sur plusieurs serveurs derrière un Load Balancer :

- Un client se connecte sur le **Serveur 1** (sa session est créée en mémoire sur le Serveur 1).
- Si la requête suivante du même client est routée vers le **Serveur 2**, celui-ci ne connaît pas la session et refuse la requête.

## Solutions abordées

1. **Sticky Session (Affinité de session)** : garantir que le Load Balancer renvoie toujours le même client vers le même serveur.
2. **Persistance commune externe avec Redis** : sortir les sessions de la mémoire locale des serveurs pour les stocker dans un magasin partagé (**Redis**).

## Fichiers du Sprint

- [01_Documentation_Concepts_Sprint4.md](./01_Documentation_Concepts_Sprint4.md) : Explication détaillée du problème, comparaison des deux solutions (fonctionnement, avantages, limites, cas d'usage).
- [02_TODO_Sprint4.md](./02_TODO_Sprint4.md) : Liste des étapes à réaliser (reproduction du problème, Sticky Session, Redis, tolérance aux pannes).
- [03_Guide_Tests_Sprint4.md](./03_Guide_Tests_Sprint4.md) : Commandes `curl` et `docker` pour tester et valider chaque scénario.
