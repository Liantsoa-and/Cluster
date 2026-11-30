# Sprint 2 — TODO : gestion dynamique du cluster local

## Objectif

Ajouter, retirer, désactiver et réactiver des serveurs du backend HAProxy **à chaud**, sans redémarrer HAProxy. On conserve le cluster Docker Compose du Sprint 1 et on pilote le Runtime API depuis `manager.py`.

## Ports et accès

| Port PC | Rôle |
|---:|---|
| 8080 | HAProxy, entrée du cluster |
| 8081–8083 | Accès directs web1–web3 |
| 8084 | Accès direct à web4, nœud optionnel |
| 8404 | Statistiques HAProxy |
| 127.0.0.1:9999 | Runtime API, accès local seulement |

## Mise en place

- [x] Garder les trois serveurs de base du Sprint 1 dans HAProxy.
- [x] Activer le Runtime API dans `Sprint-01/haproxy.cfg` sur `127.0.0.1:9999` via le port publié par Compose.
- [x] Ajouter le service optionnel web4 au profil Compose `dynamic`.
- [x] Fournir `manager.py` avec les commandes `list`, `add`, `remove`, `disable` et `enable`.
- [x] Vérifier que `socat` est installé sur le PC hôte : `socat -V`.
- [x] Appliquer la configuration mise à jour :
  ```bash
  cd Sprint-01
  docker compose up -d
  cd ..
  ```
- [x] Lister les serveurs : `python3 manager.py list` (web1, web2, web3 sont `UP`).

## Scénario d’essai dynamique

- [x] Démarrer web4 sans l’ajouter encore à HAProxy :
  ```bash
  cd Sprint-01 && docker compose --profile dynamic up -d web4
  ```
- [x] Ajouter web4 à chaud : `python3 manager.py add web4 web4 80`.
- [x] Confirmer que web4 passe `UP` dans `manager.py list` et répond sur le frontal `localhost:8080`.
- [x] Retirer web4 : `python3 manager.py remove web4`; vérifier qu’il ne reçoit plus de trafic.
- [x] Ajouter web4 à nouveau, puis le retirer après le test pour revenir à l’état initial.
- [x] Bonus : désactiver web2 avec `disable`, vérifier les réponses via web1/web3, puis le réactiver avec `enable`.

Détails des commandes et résultats attendus : [06_Guide_Tests_Sprint2.md](06_Guide_Tests_Sprint2.md).
