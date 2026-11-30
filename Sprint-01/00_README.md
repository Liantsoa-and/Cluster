# Sprint 1 — Cluster web local sur un seul PC

## Conception retenue

On conserve les trois serveurs web, le répartiteur HAProxy, le round-robin et les contrôles de santé. Les trois serveurs et HAProxy tournent comme des conteneurs séparés sur le même ordinateur avec Docker Compose.

```text
Client → HAProxy :8080 → web1 :80
                       → web2 :80
                       → web3 :80

Accès direct depuis le PC : web1 :8081 | web2 :8082 | web3 :8083
Statistiques HAProxy : http://localhost:8404/stats
```

Le port `8080` du PC est le point d’entrée unique du cluster : les clients envoient leurs requêtes à HAProxy, qui les distribue entre web1, web2 et web3. Les ports `8081`, `8082` et `8083` donnent un accès direct à chaque Nginx pour vérifier son identité. Dans la notation Docker `8080:80`, le nombre à gauche (`8080`) est le port publié sur le PC; celui à droite (`80`) est le port d’écoute à l’intérieur du conteneur. HAProxy joint les trois Nginx par leurs noms sur le réseau privé Compose, chacun sur son port interne `80`.

Cette approche fournit des environnements isolés et reproductibles sans modifier les services Nginx ou HAProxy déjà installés sur l’ordinateur. Elle nécessite Docker Engine avec Docker Compose.

## Exécution

Depuis ce dossier :

```bash
docker compose up -d
docker compose ps
```

Guide complet : [04_Guide_Execution_Locale.md](04_Guide_Execution_Locale.md). Les notions et critères pédagogiques restent dans [02_Documentation_Concepts.md](02_Documentation_Concepts.md) et [03_Guide_Tests.md](03_Guide_Tests.md).
