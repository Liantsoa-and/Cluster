# Guide de tests — Sprint 4 : sessions en cluster

Ce guide correspond à l'implémentation du dossier `Sprint-04` : deux instances Flask (`app1`, `app2`), Nginx en proxy/load balancer et Redis. Il décrit comment relancer chaque scénario sans réutiliser une ancienne session.

Les commandes sont à exécuter depuis `Sprint-04`. L'application est publiée uniquement sur `127.0.0.1:8088`.

## Prérequis et commandes communes

Il faut Docker avec le plugin Compose, `curl` et `jq` installés. Vérifier les services et démarrer le cluster :

```bash
cd Sprint-04
docker compose up -d --build
docker compose ps
```

Utiliser un fichier de cookies neuf pour chaque essai. Les commandes ci-dessous définissent les variables et fonctions nécessaires dans le shell courant :

```bash
BASE_URL=http://127.0.0.1:8088
COOKIE_FILE="$(mktemp)"

login() {
  curl -sS -i -c "$COOKIE_FILE" -X POST "$BASE_URL/login" \
    -H 'Content-Type: application/json' \
    -d '{"username":"alice","password":"secret"}'
}

profil() {
  curl -sS -i -b "$COOKIE_FILE" "$BASE_URL/profil"
}
```

Pour recommencer complètement un scénario, supprimer le fichier de cookies courant et en créer un autre :

```bash
rm -f "$COOKIE_FILE"
COOKIE_FILE="$(mktemp)"
```

Le cookie `session_id` identifie la session applicative. Le fichier doit être créé par `curl -c` lors du login puis passé à `curl -b` pour le profil. Un simple appel de login ne réinitialise pas les sessions déjà créées côté serveur ou dans Redis.

## Scénario 1 — Session en mémoire sans affinité

Le store par défaut est `memory` et `nginx.conf` est en Round Robin (la ligne `ip_hash` est commentée). Reconstruire les services en mode mémoire pour partir d'un état connu :

```bash
docker compose down
SESSION_STORE=memory docker compose up -d --build
```

Faire un login neuf, puis afficher plusieurs réponses de profil. Chaque réponse contient `X-Server` et le champ JSON `server` :

```bash
rm -f "$COOKIE_FILE"
COOKIE_FILE="$(mktemp)"
login
for i in 1 2 3 4; do profil; done
```

Avec deux serveurs disponibles, Nginx répartit les requêtes successives entre `app1` et `app2`. Le login crée la session dans la mémoire de l'instance qui l'a traité ; le profil renvoyé par l'autre instance répond donc `401` (`Session inconnue ou expirée`). La première requête peut tomber sur l'une ou l'autre instance : ce qui compte est l'alternance entre login et profil, pas un nom de serveur précis.

## Scénario 2 — Sticky Session avec `ip_hash`

Dans `nginx.conf`, décommenter `ip_hash;` dans le bloc `upstream backend`, puis recréer Nginx pour charger cette configuration :

```bash
docker compose up -d --force-recreate nginx
```

Créer une nouvelle session et répéter les appels :

```bash
rm -f "$COOKIE_FILE"
COOKIE_FILE="$(mktemp)"
login
for i in 1 2 3 4; do profil; done
```

Comme les requêtes locales arrivent toutes de la même adresse IP, `ip_hash` les dirige vers le même serveur. Les profils doivent répondre `200` tant que ce serveur est disponible. Nginx ne définit pas de cookie `SERVERID` : l'affinité est calculée à partir de l'adresse IP.

Pour observer la limite, arrêter le serveur qui a répondu au login (lire `X-Server` dans la réponse) :

```bash
docker stop app1  # remplacer par app2 si le login a répondu par app2
profil
docker start app1 # redémarrer le même serveur
```

Lorsque le serveur d'affinité est arrêté, Nginx peut router vers l'autre instance, qui n'a pas la session en mémoire : le profil répond `401`. Redémarrer l'instance avant de continuer. Revenir en Round Robin en commentant de nouveau `ip_hash;`, puis recharger Nginx :

```bash
docker compose up -d --force-recreate nginx
```

## Scénario 3 — Redis partagé, sans affinité

Le mode Redis est défini par la variable `SESSION_STORE`. Recréer les services en Round Robin avec le stockage Redis activé. La suppression des volumes n'est pas nécessaire : le service Redis de ce compose ne déclare aucun volume persistant et sera recréé par `down`.

```bash
docker compose down
SESSION_STORE=redis docker compose up -d --build
```

Vérifier que `ip_hash;` est bien commenté dans `nginx.conf`. Créer un cookie neuf, faire le login et inspecter la clé dans Redis :

```bash
rm -f "$COOKIE_FILE"
COOKIE_FILE="$(mktemp)"
login
docker compose exec redis redis-cli --scan --pattern 'sess:*'
```

Chaque session a une clé `sess:<identifiant>`. Pour afficher la valeur et son TTL, copier l'identifiant depuis le cookie ou la clé retournée :

```bash
SESSION_ID=$(awk '$6 == "session_id" {print $7}' "$COOKIE_FILE")
docker compose exec redis redis-cli TTL "sess:$SESSION_ID"
docker compose exec redis redis-cli GET "sess:$SESSION_ID"
```

Le TTL initial est de 3600 secondes. Faire ensuite plusieurs appels de profil :

```bash
for i in 1 2 3 4; do profil; done
```

Les réponses doivent être `200` sur `app1` et `app2`, même si Nginx alterne entre eux : chaque instance lit la session dans le Redis partagé.

## Scénario 4 — Panne d'une instance avec Redis

Après le login réussi du scénario Redis, arrêter `app1` puis appeler le profil :

```bash
docker stop app1
profil
docker start app1
```

Le profil doit répondre `200` depuis `app2` sans nouveau login. Laisser `app1` redémarré à la fin.

## Recommencer / nettoyer

Pour refaire le test Redis depuis zéro, arrêter et recréer les services puis créer un nouveau fichier de cookies et se reconnecter :

```bash
docker compose down
SESSION_STORE=redis docker compose up -d --build
rm -f "$COOKIE_FILE"
COOKIE_FILE="$(mktemp)"
login
```

Pour reprendre le test mémoire, utiliser `SESSION_STORE=memory` à la place. Ne pas mélanger un ancien fichier de cookies avec une session recréée : la session associée peut avoir expiré ou ne plus exister.

Arrêt complet à la fin :

```bash
docker compose down
rm -f "$COOKIE_FILE"
```

## Repères de diagnostic

- `X-Server` indique l'instance ayant traité la requête (`app1` ou `app2`).
- Le JSON indique le store utilisé (`memory` ou `redis`).
- `401` avec `memory` en Round Robin est le comportement attendu quand le login et le profil arrivent sur des instances différentes.
- Si une instance vient juste d'être arrêtée et Nginx renvoie temporairement une erreur `502`, attendre quelques secondes et réessayer : le résultat utile du test est le profil traité par l'instance encore active.
- En cas de changement de `nginx.conf`, recréer Nginx avec `docker compose up -d --force-recreate nginx`.
