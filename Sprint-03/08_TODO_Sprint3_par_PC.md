# Sprint 3 — TODO PostgreSQL sur un seul PC

## Objectif

Créer une instance PostgreSQL **Primary** et deux instances **Replica** séparées sur le même ordinateur, puis observer la réplication streaming. Replica 2 est facultative si les ressources du PC sont limitées.

| Service Compose | Rôle | Port PC → conteneur |
|---|---|---|
| `primary` | Écritures + émission WAL | `127.0.0.1:5432 → 5432` |
| `replica1` | Lecture seule | `127.0.0.1:5433 → 5432` |
| `replica2` | Lecture seule, facultative | `127.0.0.1:5434 → 5432` |

Toutes les instances utilisent l’image `postgres:16` pour conserver la même version majeure. Les anciennes données des autres sprints ne sont pas utilisées ni modifiées.

## A. Préparer les fichiers (depuis `Sprint-03/`)

- [ ] Vérifier que Docker Compose est disponible.
- [ ] Créer le fichier local `.env` avec les deux mots de passe de démonstration indiqués dans le guide. Ne pas réutiliser de vrai mot de passe.
- [ ] Ajouter `Sprint-03/.env` à `.gitignore` afin de ne pas publier les secrets locaux.
- [ ] Créer `pg_hba.conf` avec les règles du guide.
- [ ] Créer `compose.yaml` avec le modèle du guide : Primary, replicas, ports locaux, commandes WAL et volumes nommés.
- [ ] Si un processus utilise le port `5432`, choisir des ports PC libres (par exemple `15432–15434`) et modifier seulement les nombres à gauche de `:`.
- [ ] Vérifier le modèle : `docker compose config`.

## B. Démarrer le Primary

- [ ] Démarrer uniquement le Primary : `docker compose up -d primary`.
- [ ] Attendre qu’il soit prêt : `docker compose exec primary pg_isready -U cluster_admin -d cluster_db`.
- [ ] Vérifier `SHOW wal_level;` (attendu : `replica`).
- [ ] Créer le rôle `replicator` avec l’attribut `LOGIN` et `REPLICATION`, selon les commandes du guide.
- [ ] Vérifier que le rôle et les paramètres `max_wal_senders` et `max_replication_slots` sont corrects.

## C. Initialiser et démarrer les replicas

- [ ] Créer la copie initiale de `replica1` avec `pg_basebackup -R -X stream -C -S replica1` dans son volume vide.
- [ ] Répéter pour `replica2` avec son propre slot `replica2`, si utilisé.
- [ ] Démarrer les replicas avec `docker compose up -d replica1 replica2` (ou uniquement `replica1`).
- [ ] Vérifier que `pg_is_in_recovery()` retourne `t` sur chaque replica.
- [ ] Vérifier depuis le Primary que chaque replica est `streaming` dans `pg_stat_replication`.

## D. Tester la réplication

- [ ] Créer une table et insérer une ligne sur le Primary.
- [ ] Lire la ligne sur chaque Replica après quelques secondes.
- [ ] Essayer une insertion sur une Replica et vérifier qu’elle est refusée en lecture seule.
- [ ] Vérifier l’état des conteneurs et la page web des sprints précédents (port `8080`) sans modifier leur configuration.
- [ ] Arrêter les conteneurs de base à la fin avec `docker compose down` si souhaité (les volumes sont conservés).

**Attention aux données :** `docker compose down -v` supprime définitivement les volumes nommés de ce labo, donc les bases Primary et Replica. Ne lancer cette commande que si tu veux réellement réinitialiser le Sprint 3.

Voir [09_Documentation_Concepts_Sprint3.md](09_Documentation_Concepts_Sprint3.md) et [10_Guide_Tests_Sprint3.md](10_Guide_Tests_Sprint3.md) pour les explications et commandes complètes.
