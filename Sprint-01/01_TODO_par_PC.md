# Sprint 1 — TODO pour un seul PC

## Conception

- [x] Garder HAProxy, trois serveurs web, le round-robin et les health checks.
- [x] Isoler les quatre rôles avec Docker Compose pour pouvoir arrêter chaque serveur web séparément.
- [x] Attribuer un port hôte distinct à chacun : HAProxy `8080`, web1 `8081`, web2 `8082`, web3 `8083`, stats `8404`.

## Préparation et lancement

- [x] Installer/démarrer Docker Engine et Docker Compose.
- [x] Vérifier que les ports `8080–8083` et `8404` sont libres.
- [x] Depuis `Sprint-01/`, valider la configuration : `docker compose config`.
- [x] Démarrer le cluster : `docker compose up -d`.
- [x] Vérifier l’état : `docker compose ps`.

## Validation

- [x] Tester séparément `http://localhost:8081/a.html`, `:8082/a.html` et `:8083/a.html`.
- [x] Tester le point d’entrée `http://localhost:8080/a.html`.
- [x] Faire 12 requêtes vers le frontal et constater les trois identifiants.
- [x] Vérifier que la page de stats répond sur `http://localhost:8404/stats` et que les trois backends sont `UP`.
- [x] Arrêter `web2` (`docker compose stop web2`) et vérifier son état `DOWN` dans les stats ainsi que l’absence de ses réponses via HAProxy.
- [x] Redémarrer `web2`, attendre son état `UP`, puis confirmer son retour dans la rotation.
- [x] Lancer le test de charge Apache Bench : `ab -n 200 -c 20 http://localhost:8080/a.html` (200 requêtes terminées).
- [ ] Arrêter le cluster à la fin : `docker compose down`.

Les commandes et les résultats attendus sont détaillés dans [04_Guide_Execution_Locale.md](04_Guide_Execution_Locale.md) et [03_Guide_Tests.md](03_Guide_Tests.md).
