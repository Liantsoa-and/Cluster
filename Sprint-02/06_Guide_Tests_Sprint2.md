# Sprint 2 — Guide de tests local

## 1. Préparer HAProxy

Depuis `Sprint-01/`, appliquer la configuration mise à jour :

```bash
docker compose up -d
docker compose ps
```

Vérifier que l’API d’administration répond et que le script peut la joindre :

```bash
printf 'show info\n' | socat - TCP:127.0.0.1:9999
python3 manager.py list
```

Résultat attendu : web1, web2 et web3 sont listés avec l’état `UP`.

## 2. Démarrer le nœud web4

Depuis `Sprint-01/` :

```bash
docker compose --profile dynamic up -d web4
curl http://localhost:8084/a.html
```

Cette étape démarre Nginx web4; elle ne l’ajoute pas encore au backend HAProxy.

## 3. Ajouter web4 sans redémarrer HAProxy

Depuis la racine du dépôt :

```bash
python3 manager.py add web4 web4 80
sleep 4
python3 manager.py list
```

Tester la répartition :

```bash
for i in $(seq 1 12); do curl -s http://localhost:8080/a.html; done
```

Résultat attendu : web4 apparaît `UP` et ses réponses apparaissent parmi celles des quatre serveurs. Vérifier les compteurs dans <http://localhost:8404/stats>.

## 4. Retirer web4 à chaud

```bash
python3 manager.py remove web4
python3 manager.py list
for i in $(seq 1 9); do curl -s http://localhost:8080/a.html; done
```

Résultat attendu : web4 est absent de la liste et les réponses passent uniquement par web1–web3. HAProxy reste démarré pendant toute l’opération.

## 5. Désactiver et réactiver web2 (bonus)

```bash
python3 manager.py disable web2
python3 manager.py list
for i in $(seq 1 9); do curl -s http://localhost:8080/a.html; done
python3 manager.py enable web2
```

Après réactivation, attendre le health check et constater le retour de web2 dans le round-robin.

## 6. Revenir à l’état Sprint 1

Vérifier que web4 a été retiré du backend, puis arrêter son conteneur optionnel :

```bash
python3 manager.py remove web4   # seulement s’il est encore listé
cd Sprint-01
docker compose stop web4
```

Le cluster web1–web3 reste actif sur `localhost:8080`.

## Checklist de validation

| Test | Attendu | Réussi ? |
|---|---|---|
| `manager.py list` | web1, web2, web3 `UP` | [x] |
| Ajouter web4 | web4 `UP` sans redémarrer HAProxy | [x] |
| Round-robin avec web4 | Les quatre identifiants apparaissent | [x] |
| Retirer web4 | Web4 disparaît du backend et du trafic | [x] |
| Désactiver / activer web2 | Le trafic s’arrête puis reprend | [x] |
| Stats HAProxy | L’état courant correspond aux opérations | [x] |

Tests réalisés sur cette machine. Après les essais, web4 a été retiré du backend et arrêté; le cluster de base web1–web3 est actif.

## Dépannage

- `Connection refused` sur `127.0.0.1:9999` : vérifier `docker compose ps` et la publication locale de `9999` dans `Sprint-01/compose.yaml`.
- `socat` absent : installer avec `sudo apt install socat`.
- Web4 reste `DOWN` : vérifier qu’il tourne (`docker compose --profile dynamic ps`) et répond directement sur `localhost:8084/a.html`; attendre ensuite le health check.
- Nom déjà utilisé : exécuter `manager.py list`; ne pas ajouter une deuxième fois un serveur présent.
- Les changements disparaissent après redémarrage HAProxy : comportement normal du Runtime API; réexécuter la commande `add` pour web4.
