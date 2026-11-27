HIBALLAH MOUISSET

# API de supervision d'une machine (Sujet 1)

API REST locale qui permet à un outil externe de consulter l'état réel d'une machine
(système, processeurs, disque) et de gérer des processus de test qu'elle a elle-même démarrés.


## Contenu du projet

| Fichier | Rôle |
|---|---|
| `server.py` | Serveur HTTP : lit la requête, vérifie le corps JSON, renvoie la réponse |
| `routes.py` | Les routes de l'API : quelle adresse et quelle méthode font quoi |
| `services.py` | Accès au système : infos machine, disque, démarrage et arrêt des workers |
| `demo_worker.py` | Programme de test inoffensif, le seul que l'API peut lancer |
| `tests.py` | Tests HTTP automatiques (succès et échecs) |
| `parcours_client.py` | Démonstration complète enchaînée de bout en bout |
| `openapi.yaml` | Contrat des routes au format OpenAPI 3 |

 ## Démonstration :

-> J'ouvre mes 2 terminaux et je me place dans mon dossier :

 cd C:\Users\mouis\Downloads\Cours\Projet_API_Supervision

->Terminal 1 : je branche l'API 

python server.py

->Terminal 2 : je joue le client

1. Lire les infos du PC :

curl.exe -i http://127.0.0.1:8080/api/system

2. Lancer un worker :

$w = Invoke-RestMethod -Uri http://127.0.0.1:8080/api/workers -Method Post -Headers @{ "X-Admin-Key" = "demo-local" } -ContentType "application/json" -Body '{"name":"demo"}'

$w

3. Prouver que Windows le voit :

Get-Process -Id $w.pid

4. L'arrêter :

curl.exe -i -X DELETE -H "X-Admin-Key: demo-local" http://127.0.0.1:8080/api/workers/$($w.id)

5. Montrer un refus :

curl.exe -i -X DELETE http://127.0.0.1:8080/api/workers/abc



## Tests et preuve de fonctionnement

`tests.py` démarre un vrai serveur sur un port libre et vérifie :

| Test | Ce qui est vérifié |
|---|---|
| `test_01_health` | 200 et `{"status":"ok"}` |
| `test_02_system` | 200, nombre de processeurs entier, disque > 0 |
| `test_03_unauthorized_and_invalid` | 401 sans clé, 400 avec un nom `..`, 404 avec un id inconnu |
| `test_04_bad_request_handling` | 400 si le JSON est invalide, 415 sans JSON, 413 si le corps est trop gros |
| `test_05_lifecycle_and_limit` | 2 créations (201 + en-tête `Location`), 3e refusée (409), lecture 200, arrêt 204, puis 404 |

Résultat obtenu : `Ran 5 tests ... OK`. `parcours_client.py` affiche aussi le PID réel
du processus créé, qu'on peut vérifier avec `Get-Process -Id <pid>` (Windows) ou `ps -p <pid>` (macOS).

