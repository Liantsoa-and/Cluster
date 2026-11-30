# Sprint 1 — Guide d’exécution sur un seul PC

## Prérequis

- Docker Engine démarré
- Docker Compose (`docker compose`)
- Ports hôte `8080`, `8081`, `8082`, `8083` et `8404` libres

Vérifier l’installation :

```bash
docker --version
docker compose version
```

## Démarrer le cluster

Depuis le dossier `Sprint-01/` :

```bash
docker compose config
docker compose up -d
docker compose ps
```

Docker télécharge les images Nginx et HAProxy lors du premier démarrage si elles ne sont pas déjà présentes.

## Vérifier chaque rôle

Tester chaque Nginx directement, sur le port qui lui est attribué :

```bash
curl http://localhost:8081/a.html
curl http://localhost:8082/a.html
curl http://localhost:8083/a.html
```

Tester l’entrée du cluster :

```bash
curl http://localhost:8080/a.html
```

Répéter pour constater la distribution round-robin :

```bash
for i in $(seq 1 12); do curl -s http://localhost:8080/a.html; done
```

Les trois identifiants doivent apparaître. La page de stats HAProxy est disponible sur <http://localhost:8404/stats>.

## Simuler la panne d’un serveur

Arrêter uniquement `web2` :

```bash
docker compose stop web2
```

Après quelques secondes, les réponses via le port `8080` ne doivent plus contenir le serveur 2; dans les statistiques son état passe à `DOWN`.

Redémarrer le serveur :

```bash
docker compose start web2
```

Attendre que le health check le marque `UP`, puis refaire les requêtes. Pour suivre les journaux :

```bash
docker compose logs -f haproxy web2
```

## Arrêter et nettoyer

Arrêter les conteneurs en conservant les images :

```bash
docker compose down
```

## Dépannage rapide

- Port déjà utilisé : modifier le nombre à gauche de `:` dans `compose.yaml`, puis relancer `docker compose up -d`.
- Tous les backends `DOWN` : consulter `docker compose ps` et `docker compose logs haproxy web1 web2 web3`.
- Configuration HAProxy invalide : exécuter `docker compose run --rm --no-deps haproxy haproxy -c -f /usr/local/etc/haproxy/haproxy.cfg`.
