# TODO — Sprint 4 : Gestion des Sessions en Cluster

---

## Phase A — Reproduire le problème (session en mémoire locale)
- [ ] Lancer 2 instances de l'application (`app1`, `app2`) derrière un Load Balancer (en Round Robin).
- [ ] Se connecter (`POST /login`) : la requête arrive sur `app1`, la session est créée en RAM sur `app1`.
- [ ] Envoyer une requête authentifiée (`GET /profil`) : le Load Balancer l'envoie sur `app2`.
- [ ] Constater le refus (`401 Unauthorized`) car `app2` ne connaît pas la session.

---

## Phase B — Solution 1 : Sticky Session (Affinité de session)
- [ ] Activer la **Sticky Session** sur le Load Balancer (ex. cookie d'affinité ou `ip_hash`).
- [ ] Se reconnecter (`POST /login`) et vérifier le cookie / routage vers `app1`.
- [ ] Envoyer plusieurs requêtes (`GET /profil`) et vérifier qu'elles arrivent toutes sur `app1` (`200 OK`).
- [ ] Tester la limite : arrêter `app1` et constater que la session est perdue (`401` sur `app2`).
- [ ] Redémarrer `app1` et désactiver la Sticky Session avant de passer à la Phase C.

---

## Phase C — Solution 2 : Persistance commune avec Redis
- [ ] Démarrer un conteneur **Redis** sur le réseau Docker du cluster.
- [ ] Configurer `app1` et `app2` pour utiliser **Redis** comme store de session externe.
- [ ] Se connecter (`POST /login`) : la requête passe par `app1` et écrit la session dans Redis.
- [ ] Vérifier dans Redis (`redis-cli KEYS *` / `GET ...`) que la session est bien stockée.
- [ ] Envoyer `GET /profil` : même si le Load Balancer route vers `app2`, la requête réussit (`200 OK`).

---

## Phase D — Test de tolérance aux pannes (avec Redis)
- [ ] Arrêter `app1` (`docker stop app1`) alors que le client est déjà connecté.
- [ ] Envoyer `GET /profil` : le Load Balancer route vers `app2`, qui lit la session dans Redis → `200 OK` (aucune coupure de session).
- [ ] Redémarrer `app1`.
