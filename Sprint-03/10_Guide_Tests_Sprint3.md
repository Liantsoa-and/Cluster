# Sprint 3 — Guide de configuration et de tests local

Cette procédure met en place une instance Primary et deux replicas PostgreSQL en conteneurs séparés. Elle ne démarre ni ne modifie les services des Sprints 1 et 2.

## 1. Prérequis et ports

- Docker Engine et Docker Compose disponibles.
- Environ 1 Go de mémoire libre pour le Primary et deux replicas de démonstration.
- Ports du PC : `5432` Primary, `5433` Replica 1, `5434` Replica 2.
- Si le port `5432` est déjà occupé, utilise des ports PC libres (par exemple `15432`, `15433`, `15434`) en ne changeant que la partie gauche de chaque déclaration `ports`.

Tous les ports sont liés à `127.0.0.1`. Les services web restent sur `8080–8084`; PostgreSQL utilise son propre réseau Compose.

## 2. Créer les fichiers

Depuis le terminal, se placer dans le dossier du Sprint 3 :

```bash
cd /chemin/vers/Cluster/Sprint-03
```

### 2.1 Secrets de démonstration : `.env`

Créer `.env` (ne pas l’ajouter au dépôt) :

```dotenv
POSTGRES_PASSWORD=primary_demo_please_change
REPLICATION_PASSWORD=replica_demo_please_change
```

Ce sont des valeurs d’exemple pour un labo local isolé. Tu peux les remplacer, mais utilise uniquement des lettres, chiffres et `_` pour simplifier le fichier `.pgpass` plus loin. Ajoute `Sprint-03/.env` à `.gitignore`.

### 2.2 Règles d’accès : `pg_hba.conf`

Créer `Sprint-03/pg_hba.conf` avec ces lignes :

```conf
# Connexions locales dans le conteneur de démonstration
local   all          all                           trust
# Réplication depuis le réseau privé Docker; mot de passe SCRAM requis
host    replication  replicator   0.0.0.0/0         scram-sha-256
# Connexions TCP aux bases du labo
host    all          all          0.0.0.0/0         scram-sha-256
```

Le réseau Docker de ce Compose est réservé aux services du labo. Les ports hôte ci-dessous ne sont publiés que sur `127.0.0.1`; ne change pas cette adresse de publication pour un réseau partagé.

### 2.3 Définition des services : `compose.yaml`

Créer `Sprint-03/compose.yaml` avec le modèle suivant :

```yaml
services:
  primary:
    image: postgres:16
    environment:
      POSTGRES_USER: cluster_admin
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Définir POSTGRES_PASSWORD dans .env}
      POSTGRES_DB: cluster_db
      REPLICATION_PASSWORD: ${REPLICATION_PASSWORD:?Définir REPLICATION_PASSWORD dans .env}
    command:
      - postgres
      - -c
      - listen_addresses=*
      - -c
      - hba_file=/etc/postgresql/pg_hba.conf
      - -c
      - wal_level=replica
      - -c
      - max_wal_senders=10
      - -c
      - max_replication_slots=10
      - -c
      - hot_standby=on
    ports:
      - "127.0.0.1:5432:5432"
    volumes:
      - primary_data:/var/lib/postgresql/data
      - ./pg_hba.conf:/etc/postgresql/pg_hba.conf:ro
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U cluster_admin -d cluster_db"]
      interval: 5s
      timeout: 3s
      retries: 20
    restart: unless-stopped

  replica1:
    image: postgres:16
    environment:
      POSTGRES_USER: cluster_admin
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Définir POSTGRES_PASSWORD dans .env}
      POSTGRES_DB: cluster_db
      REPLICATION_PASSWORD: ${REPLICATION_PASSWORD:?Définir REPLICATION_PASSWORD dans .env}
      REPLICATION_SLOT: replica1
      PGPASSFILE: /var/lib/postgresql/data/.pgpass
    command: ["postgres", "-c", "hot_standby=on"]
    ports:
      - "127.0.0.1:5433:5432"
    volumes:
      - replica1_data:/var/lib/postgresql/data
    depends_on:
      primary:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U cluster_admin -d cluster_db"]
      interval: 5s
      timeout: 3s
      retries: 20
    restart: unless-stopped

  replica2:
    image: postgres:16
    environment:
      POSTGRES_USER: cluster_admin
      POSTGRES_PASSWORD: ${POSTGRES_PASSWORD:?Définir POSTGRES_PASSWORD dans .env}
      POSTGRES_DB: cluster_db
      REPLICATION_PASSWORD: ${REPLICATION_PASSWORD:?Définir REPLICATION_PASSWORD dans .env}
      REPLICATION_SLOT: replica2
      PGPASSFILE: /var/lib/postgresql/data/.pgpass
    command: ["postgres", "-c", "hot_standby=on"]
    ports:
      - "127.0.0.1:5434:5432"
    volumes:
      - replica2_data:/var/lib/postgresql/data
    depends_on:
      primary:
        condition: service_healthy
    healthcheck:
      test: ["CMD-SHELL", "pg_isready -U cluster_admin -d cluster_db"]
      interval: 5s
      timeout: 3s
      retries: 20
    restart: unless-stopped

volumes:
  primary_data:
  replica1_data:
  replica2_data:
```

Si tu n’utilises pas Replica 2, tu peux tout de même laisser son service défini et simplement ne pas le démarrer.

Vérifier la syntaxe sans afficher les valeurs du fichier `.env` :

```bash
docker compose config --quiet
```

## 3. Démarrer et préparer le Primary

Démarrer uniquement le Primary :

```bash
docker compose up -d primary
docker compose ps
docker compose exec primary pg_isready -U cluster_admin -d cluster_db
```

Attendre le message `accepting connections`. Ouvrir ensuite la console SQL :

```bash
docker compose exec primary psql -U cluster_admin -d postgres
```

Dans `psql`, créer le rôle dédié à la réplication et lui définir son mot de passe :

```sql
CREATE ROLE replicator WITH REPLICATION LOGIN;
\password replicator
```

À l’invite de mot de passe, saisir la valeur `REPLICATION_PASSWORD` du fichier `.env`, puis quitter avec `\q`.

Vérifier les paramètres WAL :

```bash
docker compose exec -T primary psql -U cluster_admin -d postgres -c "SHOW wal_level;"
docker compose exec -T primary psql -U cluster_admin -d postgres -c "SHOW max_wal_senders;"
docker compose exec -T primary psql -U cluster_admin -d postgres -c "SHOW max_replication_slots;"
```

Valeurs attendues : `replica`, `10`, `10`.

## 4. Créer les copies initiales

Ne démarre pas encore les services `replica1` et `replica2`. Exécuter d’abord `pg_basebackup` dans chacun de leurs volumes vides.

### Replica 1

```bash
docker compose run --rm --no-deps --user postgres --entrypoint bash replica1 -ec '
  export PGPASSWORD="$REPLICATION_PASSWORD"
  pg_basebackup -h primary -p 5432 -U replicator \
    -D "$PGDATA" -P -R -X stream -C -S "$REPLICATION_SLOT"
  printf "primary:5432:replication:replicator:%s\n" "$REPLICATION_PASSWORD" > "$PGDATA/.pgpass"
  chmod 600 "$PGDATA/.pgpass"
'
```

### Replica 2 (facultative)

```bash
docker compose run --rm --no-deps --user postgres --entrypoint bash replica2 -ec '
  export PGPASSWORD="$REPLICATION_PASSWORD"
  pg_basebackup -h primary -p 5432 -U replicator \
    -D "$PGDATA" -P -R -X stream -C -S "$REPLICATION_SLOT"
  printf "primary:5432:replication:replicator:%s\n" "$REPLICATION_PASSWORD" > "$PGDATA/.pgpass"
  chmod 600 "$PGDATA/.pgpass"
'
```

`-R` crée `standby.signal` et enregistre les paramètres de connexion; `-X stream` récupère aussi les WAL pendant la copie; `-C -S` crée un slot unique par Replica. Le mot de passe est placé dans le fichier `.pgpass` privé au volume de chaque Replica pour les connexions streaming ultérieures. Voir [la documentation officielle de `pg_basebackup`](https://www.postgresql.org/docs/16/app-pgbasebackup.html).

Chaque commande de basebackup requiert un volume cible vide. Si elle échoue, lis le message avant toute remise à zéro; ne supprime pas un volume à l’aveugle.

## 5. Démarrer les replicas et vérifier l’état

Démarrer Replica 1. Ajouter `replica2` à la commande uniquement si son basebackup a été créé :

```bash
docker compose up -d replica1
# Optionnel, seulement si tu as initialisé replica2 :
docker compose up -d replica2
docker compose ps
```

Depuis le Primary, vérifier les connexions de réplication :

```bash
docker compose exec -T primary psql -U cluster_admin -d postgres -c \
  "SELECT client_addr, state, sync_state FROM pg_stat_replication;"
```

Résultat attendu : une ligne par Replica démarrée, avec `state = streaming` et `sync_state = async`.

Sur chaque Replica, vérifier qu’elle est en récupération :

```bash
docker compose exec -T replica1 psql -U cluster_admin -d postgres -c \
  "SELECT pg_is_in_recovery();"
docker compose exec -T replica2 psql -U cluster_admin -d postgres -c \
  "SELECT pg_is_in_recovery();"
```

Résultat attendu : `t` (`true`). Ne lance pas la deuxième commande si Replica 2 n’a pas été démarrée.

## 6. Vérifier la réplication d’une donnée

Créer une table et insérer une ligne sur le Primary :

```bash
docker compose exec -T primary psql -U cluster_admin -d cluster_db -c \
  "CREATE TABLE IF NOT EXISTS sprint3_check (id integer PRIMARY KEY, message text);"
docker compose exec -T primary psql -U cluster_admin -d cluster_db -c \
  "INSERT INTO sprint3_check VALUES (1, 'WAL reçu') ON CONFLICT (id) DO UPDATE SET message = EXCLUDED.message;"
```

Lire la ligne sur Replica 1, puis Replica 2 si activée :

```bash
docker compose exec -T replica1 psql -U cluster_admin -d cluster_db -c \
  "SELECT * FROM sprint3_check;"
docker compose exec -T replica2 psql -U cluster_admin -d cluster_db -c \
  "SELECT * FROM sprint3_check;"
```

La ligne doit apparaître après son arrivée et son rejeu par la Replica. Un petit délai est normal en réplication asynchrone.

Tester le caractère lecture seule sur Replica 1 :

```bash
docker compose exec -T replica1 psql -U cluster_admin -d cluster_db -c \
  "INSERT INTO sprint3_check VALUES (2, 'écriture interdite');"
```

Cette commande doit échouer avec un message indiquant qu’une transaction en lecture seule ne peut pas exécuter `INSERT`.

## 7. Diagnostic

État des services et journaux :

```bash
docker compose ps
docker compose logs --tail=100 primary replica1 replica2
```

Vérifier le receiver côté Replica :

```bash
docker compose exec -T replica1 psql -U cluster_admin -d postgres -c \
  "SELECT status, sender_host, sender_port, written_lsn, flushed_lsn, latest_end_lsn FROM pg_stat_wal_receiver;"
```

Mesurer approximativement le retard WAL depuis le Primary :

```bash
docker compose exec -T primary psql -U cluster_admin -d postgres -c \
  "SELECT application_name, state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS retard_octets FROM pg_stat_replication;"
```

Pannes courantes :

| Symptôme | Vérifications |
|---|---|
| `pg_basebackup` refuse l’accès | Rôle `replicator`, mot de passe, règle `pg_hba.conf`, et Primary prêt |
| Replica ne démarre pas | Logs, volume initialisé par `pg_basebackup`, `standby.signal` présent |
| Pas de ligne dans `pg_stat_replication` | Replica démarrée, `primary_conninfo`, `.pgpass` en mode `600`, règles `pg_hba.conf` |
| Port déjà utilisé | Modifier le nombre PC à gauche de `:` dans Compose |
| `slot already exists` | Un backup précédent a créé le slot; ne pas recréer aveuglément la base ni supprimer de données |

## 8. Arrêt et remise à zéro

Arrêter les conteneurs sans supprimer les données :

```bash
docker compose down
```

Les volumes nommés restent présents; le prochain `docker compose up -d` reprend les données.

**Remise à zéro destructive, uniquement si tu veux effacer les bases de démonstration :**

```bash
docker compose down -v
```

Cette commande efface irréversiblement les trois volumes PostgreSQL de ce projet. Elle ne fait pas partie du test normal.

## 9. Checklist de validation

| Test | Résultat attendu | Réussi ? |
|---|---|---|
| Primary prêt et `wal_level` | `accepting connections`, `replica` | ☐ |
| Copie initiale Replica 1 | `pg_basebackup` terminé sans erreur | ☐ |
| Copie initiale Replica 2 (optionnelle) | `pg_basebackup` terminé sans erreur | ☐ |
| Connexions Primary | `pg_stat_replication.state = streaming` | ☐ |
| Rôle des replicas | `pg_is_in_recovery() = true` | ☐ |
| Lecture après insertion Primary | La même ligne apparaît sur les replicas | ☐ |
| Écriture sur Replica | Refusée en lecture seule | ☐ |
| Sprint web toujours accessible | HAProxy répond sur `http://localhost:8080` | ☐ |

## Documentation officielle

- [PostgreSQL 16 — Warm Standby Servers](https://www.postgresql.org/docs/16/warm-standby.html)
- [PostgreSQL 16 — `pg_basebackup`](https://www.postgresql.org/docs/16/app-pgbasebackup.html)
- [PostgreSQL 16 — Streaming Replication](https://www.postgresql.org/docs/16/warm-standby.html#STREAMING-REPLICATION)
