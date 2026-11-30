# Guide de tests — Sprint 1 (un seul PC)

Suivre [04_Guide_Execution_Locale.md](04_Guide_Execution_Locale.md) pour démarrer le cluster. Les rôles sont isolés en quatre conteneurs : HAProxy et trois Nginx.

## Ports

| Composant | Port hôte | Utilité |
|---|---:|---|
| HAProxy | 8080 | Entrée du cluster, distribue les requêtes |
| Web1 | 8081 | Accès direct vers le conteneur web1 (port interne 80) |
| Web2 | 8082 | Accès direct vers le conteneur web2 (port interne 80) |
| Web3 | 8083 | Accès direct vers le conteneur web3 (port interne 80) |
| Stats HAProxy | 8404 | État et compteurs des backends |

## Checklist

| Test | Vérification attendue | Réussi ? |
|---|---|---|
| Accès direct à `localhost:8081/a.html` | Identifiant serveur 1 | [x] |
| Accès direct à `localhost:8082/a.html` | Identifiant serveur 2 | [x] |
| Accès direct à `localhost:8083/a.html` | Identifiant serveur 3 | [x] |
| Accès via `localhost:8080/a.html` | Une des trois réponses | [x] |
| Répéter les requêtes via `:8080` | Les trois identifiants apparaissent | [x] |
| Consulter `localhost:8404/stats` | Les trois serveurs sont `UP` | [x] |
| `docker compose stop web2`, attendre le health check | Web2 est `DOWN`, seules les réponses 1 et 3 restent | [x] |
| `docker compose start web2`, attendre le health check | Web2 revient `UP` et dans la rotation | [x] |

## Charge légère (facultatif)

Si Apache Bench est installé :

```bash
ab -n 200 -c 20 http://localhost:8080/a.html
```

Test exécuté : 200 requêtes terminées.

Examiner ensuite les compteurs par backend à <http://localhost:8404/stats>.
