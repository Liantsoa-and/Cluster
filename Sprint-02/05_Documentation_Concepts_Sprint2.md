# Sprint 2 — Concepts : gestion dynamique

## Pourquoi ce Sprint ?

Au Sprint 1, HAProxy démarre avec une liste fixe de trois serveurs. Pour le Sprint 2, on pilote le backend en direct pendant que HAProxy tourne : ajout et retrait de web4, ou mise en maintenance temporaire de web2.

## Runtime API HAProxy

Le Runtime API est l’interface de commandes d’administration de HAProxy. Ici, HAProxy l’expose sur `127.0.0.1:9999` du PC. Le script `manager.py` appelle cette interface avec `socat`. Le port est publié seulement sur l’adresse locale afin que les commandes admin ne soient pas accessibles aux autres machines du réseau.

Exemples équivalents en ligne de commande :

```bash
printf 'show stat\n' | socat - TCP:127.0.0.1:9999
printf 'add server web_servers/web4 172.21.0.5:80 check\n' | socat - TCP:127.0.0.1:9999
printf 'enable health web_servers/web4\n' | socat - TCP:127.0.0.1:9999
printf 'del server web_servers/web4\n' | socat - TCP:127.0.0.1:9999
```

## Commandes de l’outil

| Commande | Effet |
|---|---|
| `python3 manager.py list` | Affiche les serveurs et leur état |
| `python3 manager.py add web4 web4 80` | Ajoute web4 au backend en cours d’exécution |
| `python3 manager.py remove web4` | Retire web4 du backend |
| `python3 manager.py disable web2` | Garde web2 déclaré, mais ne lui envoie plus de trafic |
| `python3 manager.py enable web2` | Réintègre web2 au trafic |

`disable` est utile pour une maintenance planifiée. `remove` met d’abord le serveur en maintenance, comme l’exige HAProxy, puis le supprime de la configuration active; il faudra l’ajouter à nouveau pour le réintégrer.

## Ajout de web4 dans ce scénario local

Le service Nginx web4 est déclaré dans Compose sous le profil `dynamic` : il n’est pas lancé avec le Sprint 1 de base. On le démarre avec `docker compose --profile dynamic up -d web4`, puis on l’ajoute séparément à HAProxy avec `manager.py`. Le script résout le nom Compose `web4` en adresse IP de son conteneur, car HAProxy Runtime API attend une IP lors de l’ajout dynamique. Il active ensuite le health check et le serveur. Cela illustre deux actions distinctes : lancer un processus web, puis l’enregistrer dans le répartiteur.

Web4 a le port hôte `8084` pour l’accès direct. HAProxy, lui, le joint par le nom DNS Docker `web4` et le port interne `80`.

## Limite de persistance

Les modifications du Runtime API sont en mémoire. Elles disparaissent si HAProxy redémarre. Dans ce sprint, web1–web3 sont déclarés de façon persistante dans le fichier `haproxy.cfg`; web4 est un ajout de démonstration et doit être ajouté à nouveau après un redémarrage.

## Architecture

```text
Client → localhost:8080 → HAProxy
                           ├─ web1:80 (port hôte 8081)
                           ├─ web2:80 (port hôte 8082)
                           ├─ web3:80 (port hôte 8083)
                           └─ web4:80 (optionnel, port hôte 8084)

manager.py → socat → Runtime API 127.0.0.1:9999
Stats : http://localhost:8404/stats
```

À la fin du sprint, savoir démontrer `list`, `add`, `remove`, `disable` et `enable`, et expliquer la différence entre l’accès direct aux ports web et l’entrée du cluster sur `8080`.
