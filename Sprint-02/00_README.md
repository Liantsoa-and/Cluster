# Sprint 2 — Gestion dynamique sur un seul PC

Le Sprint 2 reprend le cluster local du [Sprint 1](../Sprint-01/00_README.md) et ajoute la gestion à chaud du backend HAProxy avec le script `manager.py`.

## Architecture et ports

- `8080` : entrée du cluster HAProxy
- `8081–8083` : accès directs aux web1–web3
- `8084` : accès direct au web4 optionnel
- `8404` : statistiques HAProxy
- `127.0.0.1:9999` : socket Runtime API, limité à la machine locale

Le port `9999` sert uniquement aux commandes d’administration du Sprint 2; ne le publiez pas sur le réseau. Le script `manager.py` est lancé sur le PC hôte et communique avec ce port via `socat`.

## Démarrage

Depuis `Sprint-01/` :

```bash
docker compose up -d
```

Depuis la racine du dépôt, lister les serveurs :

```bash
python3 manager.py list
```

Voir le [TODO Sprint 2](04_TODO_Sprint2_par_PC.md), la [documentation des concepts](05_Documentation_Concepts_Sprint2.md) et le [guide de tests](06_Guide_Tests_Sprint2.md) pour la démonstration complète.

Le serveur web4 est optionnel. Pour le démarrer avant son ajout dynamique dans HAProxy :

```bash
cd Sprint-01
docker compose --profile dynamic up -d web4
cd ..
python3 manager.py add web4 web4 80
```

Les changements Runtime API sont immédiats, mais ne sont pas conservés après le redémarrage de HAProxy. Après redémarrage, les trois serveurs statiques web1–web3 sont présents; web4 peut être ajouté à nouveau.
