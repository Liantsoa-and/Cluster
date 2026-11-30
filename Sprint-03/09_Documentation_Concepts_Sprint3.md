# Sprint 3 — Concepts : réplication PostgreSQL locale

## 1. Architecture

Le Sprint 3 fait tourner plusieurs instances PostgreSQL isolées sur le même PC. Chaque conteneur écoute sur le port interne `5432`; Compose publie des ports distincts sur le PC :

| Instance | Fonction | Adresse locale |
|---|---|---|
| Primary | Accepte lectures et écritures | `127.0.0.1:5432` |
| Replica 1 | Copie en lecture seule | `127.0.0.1:5433` |
| Replica 2 (optionnelle) | Deuxième copie en lecture seule | `127.0.0.1:5434` |

Dans le réseau Compose, chaque replica trouve le Primary avec le nom de service `primary` et le port interne `5432`. Les ports sont liés à `127.0.0.1`, donc ils servent aux tests sur ce PC et ne sont pas publiés sur les autres machines du réseau. Les conteneurs des sprints web restent séparés.

```text
Clients locaux ── écritures/lectures ──> Primary :5432
Clients locaux ── lectures ────────────> Replica 1 :5433
Clients locaux ── lectures ────────────> Replica 2 :5434 (optionnelle)

                           WAL streaming
                 Primary ───────────────> Replicas
```

## 2. Primary et Replica

- Le **Primary** accepte les modifications SQL et émet les enregistrements WAL.
- Une **Replica** récupère et rejoue ces WAL. En mode Hot Standby, elle accepte les lectures, mais reste en lecture seule.
- Les rôles décrivent le sens de la réplication : les modifications vont du Primary vers les Replicas. Il n’y a pas de réplication multi-maître.

Les applications de démonstration doivent envoyer leurs écritures au Primary. Elles peuvent lire sur une Replica, en tenant compte d’un éventuel retard.

## 3. WAL et streaming replication

PostgreSQL écrit les modifications dans le **WAL** (Write-Ahead Log) avant de les appliquer aux fichiers de données. Le Primary transmet les WAL aux Replicas via une connexion de réplication. La Replica les rejoue pour suivre l’état de la base.

La réplication est asynchrone par défaut : le Primary peut confirmer une transaction avant que chaque Replica l’ait rejouée. Une lecture immédiate sur une Replica peut donc présenter un léger retard.

Pour commencer, chaque Replica a besoin d’une **copie de base** cohérente. `pg_basebackup` copie le cluster du Primary; `-R` crée le signal et les paramètres de connexion nécessaires au démarrage en mode standby. La procédure officielle est décrite dans [la documentation PostgreSQL sur les serveurs standby](https://www.postgresql.org/docs/16/warm-standby.html) et la page [`pg_basebackup`](https://www.postgresql.org/docs/16/app-pgbasebackup.html).

## 4. Slots de réplication

Un slot physique nommé (`replica1`, `replica2`) indique au Primary quels WAL une Replica peut encore demander. Il évite de supprimer trop tôt des WAL nécessaires si la Replica prend du retard ou se déconnecte.

Un slot inactif peut retenir beaucoup de WAL et remplir le disque. Pour ce labo, vérifier les slots et arrêter/supprimer proprement les ressources après les essais. Le paramètre `max_replication_slots` doit permettre un slot par Replica. Chaque `pg_basebackup -C -S ...` crée son slot; ne pas réutiliser le même nom pour deux replicas.

## 5. Pourquoi des volumes séparés ?

Chaque conteneur doit posséder son propre répertoire de données. Le volume `primary_data` contient l’état Primary; `replica1_data` et `replica2_data` reçoivent chacun leur basebackup. Ne jamais partager un volume de données PostgreSQL entre deux instances actives.

Les volumes nommés survivent à `docker compose down`. `docker compose down -v` les supprime : il efface donc les données du labo.

## 6. `pg_hba.conf` et utilisateur de réplication

Le fichier `pg_hba.conf` contrôle les connexions entrantes. Une règle autorise l’utilisateur `replicator` à se connecter à la base logique spéciale `replication`, avec authentification par mot de passe. Le rôle dédié doit posséder l’attribut `REPLICATION`; l’utilisateur applicatif ne devrait pas être utilisé pour le streaming.

Le modèle du guide limite les ports publiés à `127.0.0.1`. Les mots de passe indiqués sont des valeurs de laboratoire : choisis des valeurs locales et ne réutilise aucun secret réel.

## 7. Limites

- Les replicas sont des copies de lecture; ils ne prennent pas automatiquement le rôle Primary.
- Si le Primary s’arrête, les replicas ne sont plus alimentées et il faut effectuer une promotion manuelle ou un autre mécanisme de bascule, hors scope de ce sprint.
- L’asynchronisme peut entraîner une différence temporaire entre Primary et Replica et une perte des derniers changements si le Primary est perdu brutalement.
- Répliquer la base n’ajoute pas automatiquement une connexion entre l’application web et PostgreSQL; ce test porte sur la couche base de données.

## 8. Résultats attendus

| Action | Primary | Replica |
|---|---|---|
| `INSERT` | Réussi | Refusé en lecture seule |
| `SELECT` | Réussi | Réussi |
| Lire une ligne fraîchement insérée | La ligne est présente | Elle apparaît après réception/rejeu des WAL |
| `pg_is_in_recovery()` | `false` | `true` |
| `pg_stat_replication.state` | `streaming` pour chaque Replica connectée | Sans objet |

Bonne préparation : le [guide de configuration et de tests](10_Guide_Tests_Sprint3.md) fournit les commandes à exécuter toi-même.
