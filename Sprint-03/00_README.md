# Sprint 3 — Cluster PostgreSQL local

Ce sprint ajoute une base PostgreSQL Primary et une ou deux replicas au projet exécuté sur un seul PC. Les services sont isolés avec Docker Compose pour garder les trois répertoires de données indépendants.

| Instance | Rôle | Port sur le PC | Port interne Compose |
|---|---|---:|---:|
| `primary` | Accepte les écritures et réplique les WAL | 5432 | 5432 |
| `replica1` | Réplica en lecture seule | 5433 | 5432 |
| `replica2` | Réplica en lecture seule (facultative) | 5434 | 5432 |

Les ports sont publiés uniquement sur `127.0.0.1`. Entre conteneurs, les replicas contactent `primary:5432`. Les ports `8080–8084` des sprints web gardent leur fonction et ne changent pas.

## Documents

- [TODO de mise en place](08_TODO_Sprint3_par_PC.md)
- [Documentation des concepts](09_Documentation_Concepts_Sprint3.md)
- [Guide complet de configuration et de tests](10_Guide_Tests_Sprint3.md)

Le guide contient le modèle de fichier Compose et les commandes à saisir. Ce dossier décrit la procédure; l’utilisateur crée les fichiers et lance chaque commande lui-même.

## Limites de ce sprint

La réplication est asynchrone. Les replicas peuvent servir des lectures avec un léger retard, mais ne prennent pas automatiquement le rôle Primary si celui-ci tombe. La haute disponibilité web et la réplication PostgreSQL sont deux démonstrations séparées; HAProxy n’est pas configuré ici comme proxy PostgreSQL.
