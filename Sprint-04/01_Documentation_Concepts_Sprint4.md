# Documentation des Concepts — Sprint 4 : Gestion des Sessions en Cluster

---

## 1. Le problème : la session en mémoire locale

Dans une architecture mono-serveur, la session d'un utilisateur (après authentification) est souvent stockée **en mémoire RAM du serveur**.

Dans un **cluster** (plusieurs serveurs applicatifs derrière un Load Balancer), cela pose un problème :

```text
1. Client ──(POST /login)──▶ Load Balancer ──▶ Serveur 1 (Session créée en RAM)
2. Client ──(GET /profil)──▶ Load Balancer ──▶ Serveur 2 (Session inconnue ❌ -> Refusé / 401)
```

- Le **Serveur 1** possède le contexte de session du client.
- Le **Serveur 2** n'a pas accès à la mémoire du Serveur 1 : pour lui, le client n'est pas authentifié.

---

## 2. Solution 1 : Sticky Session (Affinité de session)

### Principe
Le Load Balancer s'assure qu'un client donné soit **toujours redirigé vers le même serveur** pendant toute la durée de sa session.

```text
1. Client ──(POST /login)──▶ Load Balancer ──▶ Serveur 1 (Session en RAM)
2. Client ──(GET /profil)──▶ Load Balancer ──▶ Serveur 1 (Même serveur ✅)
```

### Mécanismes courants
- **Cookie d'affinité** : le Load Balancer injecte un cookie (ex. `SERVERID=srv1`) lors de la première réponse, puis lit ce cookie sur les requêtes suivantes pour router vers `srv1`.
- **IP Hash** : le Load Balancer calcule un hash de l'adresse IP du client pour choisir toujours le même serveur.

### Avantages
- **Simple à mettre en place** : aucune modification du code applicatif (les sessions restent en mémoire locale).
- **Rapide** : accès direct à la RAM du serveur sans appel réseau supplémentaire.

### Limites
- **Tolérance aux pannes faible** : si le Serveur 1 tombe ou redémarre, toutes ses sessions sont perdues et les clients doivent se reconnecter.
- **Déséquilibre de charge** : certains serveurs peuvent recevoir plus de clients actifs que d'autres (moins bonne répartition qu'un Round Robin pur).
- **Scaling difficile** : ajouter ou retirer des serveurs perturbe la répartition des sessions existantes.

---

## 3. Solution 2 : Persistance commune externe avec Redis

### Principe
Au lieu de garder les sessions dans la mémoire locale de chaque serveur, on les stocke **à l'extérieur**, dans une base de données en mémoire partagée : **Redis**.

```text
1. Client ──▶ Load Balancer ──▶ Serveur 1 ──(écrit session)──▶ [ Redis ]
2. Client ──▶ Load Balancer ──▶ Serveur 2 ──(lit session)───▶ [ Redis ] ✅
```

Tous les serveurs du cluster lisent et écrivent au même endroit. Le Load Balancer peut donc envoyer le client vers n'importe quel serveur (Round Robin, Least Connections, etc.).

### Pourquoi Redis ?
- **Très rapide** : stockage en mémoire (latence de l'ordre de la milliseconde).
- **Expiration automatique (TTL)** : Redis gère nativement la durée de vie des sessions (`EXPIRE` / `SETEX`).
- **Partagé et découplé** : les serveurs applicatifs deviennent **stateless** (sans état).

### Avantages
- **Haute disponibilité** : si le Serveur 1 tombe, le Serveur 2 prend le relais sans perte de session.
- **Équilibrage de charge optimal** : chaque requête peut aller sur le serveur le moins chargé.
- **Scalabilité horizontale** : on peut ajouter ou supprimer des serveurs applicatifs à la volée.

### Limites
- **Dépendance réseau** : chaque vérification de session nécessite un appel vers Redis (légère latence réseau).
- **Point de défaillance unique (SPOF)** si Redis est seul : en production, il faut prévoir de la réplication / haute disponibilité sur Redis (Redis Sentinel ou Redis Cluster).
- **Sérialisation** : les données de session doivent être sérialisables (ex. JSON) pour être stockées dans Redis.

---

## 4. Tableau comparatif

| Critère | Sticky Session | Redis (Persistance externe) |
| :--- | :--- | :--- |
| **Stockage de la session** | RAM locale de chaque serveur | Base externe partagée (Redis) |
| **Modification du code** | Aucune (config Load Balancer) | Oui (connecteur Redis pour les sessions) |
| **Si un serveur tombe** | Session perdue ❌ | Session conservée ✅ |
| **Équilibrage de charge** | Contraint (affinité) | Libre et optimal |
| **Scalabilité** | Limitée | Très bonne (serveurs *stateless*) |
| **Complexité d'infra** | Faible | Moyenne (ajouter et maintenir Redis) |

---

## 5. Résumé

- **Sticky Session** : solution rapide à configurer au niveau du Load Balancer, adaptée si on ne peut pas modifier l'application, mais fragile en cas de panne d'un serveur.
- **Redis** : solution recommandée pour une architecture distribuée robuste, car elle rend les serveurs applicatifs **stateless** et garantit la continuité de session même si un serveur tombe.
