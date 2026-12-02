Bien sûr ! Place-toi d'abord dans le dossier du Sprint 3 dans ton terminal :

```bash
cd /home/liantsoa/Documents/Cluster/Sprint-03
```

Voici les 3 tests à lancer toi-même dans l'ordre :

---

### 1. Écrire une donnée sur le **Primary**
Ces commandes créent une table `sprint3_check` et y insèrent une ligne :

```bash
docker compose exec -T primary psql -U cluster_admin -d cluster_db -c \
  "CREATE TABLE IF NOT EXISTS sprint3_check (id integer PRIMARY KEY, message text);"

docker compose exec -T primary psql -U cluster_admin -d cluster_db -c \
  "INSERT INTO sprint3_check VALUES (1, 'WAL reçu') ON CONFLICT (id) DO UPDATE SET message = EXCLUDED.message;"
```
- **Résultat attendu :** `CREATE TABLE` puis `INSERT 0 1`.

---

### 2. Vérifier que la donnée est répliquée sur **Replica 1** et **Replica 2**
Lis la table depuis les deux replicas :

```bash
docker compose exec -T replica1 psql -U cluster_admin -d cluster_db -c \
  "SELECT * FROM sprint3_check;"

docker compose exec -T replica2 psql -U cluster_admin -d cluster_db -c \
  "SELECT * FROM sprint3_check;"
```
- **Résultat attendu :** la ligne `(1, 'WAL reçu')` doit apparaître sur les deux replicas.

---

### 3. Vérifier que les Replicas sont bien en **lecture seule**
Essaie d'insérer une ligne directement sur `replica1` :

```bash
docker compose exec -T replica1 psql -U cluster_admin -d cluster_db -c \
  "INSERT INTO sprint3_check VALUES (2, 'écriture interdite');"
```
- **Résultat attendu :** une erreur du type `ERROR: cannot execute INSERT in a read-only transaction`.

---

### Bonus : vérifier le retard de réplication (en octets)
```bash
docker compose exec -T primary psql -U cluster_admin -d postgres -c \
  "SELECT application_name, state, pg_wal_lsn_diff(pg_current_wal_lsn(), replay_lsn) AS retard_octets FROM pg_stat_replication;"
```
- **Résultat attendu :** `retard_octets` à `0` (ou très proche de `0`).
