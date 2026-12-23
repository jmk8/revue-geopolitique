# Revue géopolitique

Revue de presse locale : relations internationales, diplomatie, défense, conflits.
Les articles des 48 dernières heures, classés par région et pays, puis par thème.

## Utilisation

Double-clic sur **« Revue géopolitique »** sur le bureau :
- démarre un petit serveur local (`http://127.0.0.1:8765/`) ;
- récupère les flux RSS, soit 15 à 25 s au premier lancement ;
- ouvre la page dans Firefox. Le bouton **Actualiser** relance la récupération.

Le serveur s'arrête tout seul après 2 h sans activité. Un nouveau clic sur le raccourci le relance, ou rafraîchit les données s'il tourne encore.

## Fichiers

| Fichier | Rôle |
|---|---|
| `sources.py` | Liste des flux RSS : ajouter ou retirer une source ici |
| `classify.py` | Mots-clés pays → région, et mots-clés des thèmes |
| `fetch.py` | Récupération, déduplication, images manquantes (og:image), classement → `data/news.json` |
| `server.py` | Serveur local + lanceur |
| `web/` | La page (HTML/CSS/JS) |
| `logs/revue.log` | Journal (flux en échec, etc.) |

Tester la récupération seule : `.venv\Scripts\python.exe fetch.py`

## Limites connues

- Le classement par mots-clés fait des erreurs, par exemple « polar bears killed » est classé dans Conflits. Pour les corriger, il faut ajuster les listes dans `classify.py`.
- Un article qui cite plusieurs pays apparaît dans chacun d'eux.
- « Congo » seul est rattaché à la RD Congo.
- Le flux France 24 Amériques n'est pas inclus : son adresse renvoie une boucle de redirection.
