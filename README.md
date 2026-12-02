# Cluster

Voici comment exécuter les **tests simplifiés** pour les étapes **3, 4 et 5** depuis le dossier `Sprint-04` :

---

### Étape 3 — Reproduire la perte de session (`memory` + Round Robin)

1. Démarrer le cluster en mode `memory` (par défaut) :
   ```bash
   docker compose up -d --build
   ```
2. Se connecter et sauvegarder le cookie :
   ```bash
   curl -i -c /tmp/cookies.txt -X POST http://127.0.0.1:8080/login -H "Content-Type: application/json" -d '{"username":"alice"}'
   ```
3. Appeler `/profil` deux fois de suite :
   ```bash
   curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil
   curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil
   ```
   **Résultat attendu :** une requête répond `200 OK` (sur le serveur qui a créé la session) et l'autre `401 Unauthorized` (sur l'autre serveur).

---

### Étape 4 — Solution 1 : Sticky Session (`ip_hash`)

1. Décommenter `ip_hash;` dans [nginx.conf](file:///home/liantsoa/Documents/Cluster/Sprint-04/nginx.conf#L2-L3) et recharger Nginx :
   ```bash
   docker compose restart nginx
   ```
2. Se reconnecter et tester `/profil` plusieurs fois :
   ```bash
   curl -i -c /tmp/cookies.txt -X POST http://127.0.0.1:8080/login -H "Content-Type: application/json" -d '{"username":"alice"}'
   curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil
   curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil
   ```
   **Résultat attendu :** toutes les requêtes passent en `200 OK` et affichent le **même** header `X-Server`.

*(Optionnel pour tester la limite : `docker compose stop app1` puis refaire `curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil` → `401 Unauthorized`.)*

---

### Étape 5 — Solution 2 : Persistance commune avec Redis

1. Remettre `# ip_hash;` en commentaire dans [nginx.conf](file:///home/liantsoa/Documents/Cluster/Sprint-04/nginx.conf#L3) (pour revenir en Round Robin).
2. Redémarrer avec `SESSION_STORE=redis` :
   ```bash
   SESSION_STORE=redis docker compose up -d
   ```
3. Se connecter et tester `/profil` plusieurs fois :
   ```bash
   curl -i -c /tmp/cookies.txt -X POST http://127.0.0.1:8080/login -H "Content-Type: application/json" -d '{"username":"alice"}'
   curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil
   curl -i -b /tmp/cookies.txt http://127.0.0.1:8080/profil
   ```
   **Résultat attendu :** toutes les requêtes répondent `200 OK`, même si `X-Server` alterne entre `app1` et `app2`.

---

Tu veux que je lance l'étape 3 maintenant pour vérifier ?