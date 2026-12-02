# Guide de Tests — Sprint 4 : Sticky Session & Redis

Ce guide décrit les vérifications à effectuer pour valider le comportement des sessions en cluster dans les 3 scénarios : **sans solution**, **Sticky Session**, et **Redis**.

---

## 1. Test 1 — Reproduire le problème (Round Robin sans Sticky Session ni Redis)

1. **Se connecter et sauvegarder les cookies** :
   ```bash
   curl -i -c cookies.txt -X POST http://localhost/login \
     -H "Content-Type: application/json" \
     -d '{"username": "alice", "password": "secret"}'
   ```
   > Observer dans la réponse quel serveur a traité la requête (ex. `X-Server: app1`).

2. **Appeler une route protégée avec le cookie** :
   ```bash
   curl -i -b cookies.txt http://localhost/profil
   ```
   **Résultat attendu** :
   - Si le Load Balancer envoie la requête vers `app2`, la réponse est **`401 Unauthorized`** (session inconnue sur `app2`).

---

## 2. Test 2 — Valider la Sticky Session

1. **Activer la Sticky Session** sur le Load Balancer (cookie d'affinité ou `ip_hash`) et recharger sa configuration.

2. **Se reconnecter** :
   ```bash
   curl -i -c cookies.txt -X POST http://localhost/login \
     -H "Content-Type: application/json" \
     -d '{"username": "alice", "password": "secret"}'
   ```
   > Vérifier la présence du cookie d'affinité (ex. `SERVERID=app1`) dans `cookies.txt`.

3. **Répéter plusieurs appels vers `/profil`** :
   ```bash
   for i in 1 2 3 4; do
     curl -s -b cookies.txt -D - http://localhost/profil -o /dev/null | grep -E "HTTP/|X-Server"
   done
   ```
   **Résultat attendu** : toutes les requêtes répondent `200 OK` et sont servies par le **même serveur** (`app1`).

4. **Tester la limite (panne du serveur)** :
   ```bash
   docker stop app1
   curl -i -b cookies.txt http://localhost/profil
   ```
   **Résultat attendu** : **`401 Unauthorized`** — la session en RAM sur `app1` a été perdue.

   Pensez à redémarrer `app1` ensuite :
   ```bash
   docker start app1
   ```

---

## 3. Test 3 — Valider la persistance externe avec Redis

1. **Désactiver la Sticky Session** (retour en Round Robin) et activer le stockage des sessions dans **Redis** sur `app1` et `app2`.

2. **Se connecter** :
   ```bash
   curl -i -c cookies.txt -X POST http://localhost/login \
     -H "Content-Type: application/json" \
     -d '{"username": "alice", "password": "secret"}'
   ```

3. **Vérifier la session dans Redis** :
   ```bash
   docker exec -it redis redis-cli KEYS "sess:*"
   ```
   **Résultat attendu** : au moins une clé de session est présente dans Redis.

   Pour voir son contenu et son TTL (durée de vie restante en secondes) :
   ```bash
   docker exec -it redis redis-cli TTL "sess:<id>"
   docker exec -it redis redis-cli GET "sess:<id>"
   ```

4. **Appeler `/profil` en Round Robin** :
   ```bash
   for i in 1 2 3 4; do
     curl -s -b cookies.txt -D - http://localhost/profil -o /dev/null | grep -E "HTTP/|X-Server"
   done
   ```
   **Résultat attendu** : les requêtes alternent entre `app1` et `app2`, et **toutes répondent `200 OK`**.

---

## 4. Test 4 — Tolérance aux pannes avec Redis

1. **Arrêter `app1`** alors que le client est connecté :
   ```bash
   docker stop app1
   ```

2. **Envoyer une requête authentifiée** :
   ```bash
   curl -i -b cookies.txt http://localhost/profil
   ```
   **Résultat attendu** : **`200 OK`** servi par `app2`, sans avoir besoin de se reconnecter.

3. **Redémarrer `app1`** :
   ```bash
   docker start app1
   ```
