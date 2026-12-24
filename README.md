# Revue géopolitique

Revue de presse locale : relations internationales, diplomatie, défense, conflits.
Les articles des 7 derniers jours (affichage 24 h, 48 h ou 7 jours), classés par région et pays, puis par thème,
et regroupés quand plusieurs sources traitent du même événement.
Une vue à part, **Politique**, rassemble l'actualité politique par pays.

## Installation (Windows)

1. Installer [Python](https://www.python.org/downloads/) 3.9 ou plus récent, en cochant « Add python.exe to PATH ».
2. Télécharger le projet : sur GitHub, **Code > Download ZIP**, puis décompresser le dossier où l'on veut le garder.
3. Double-cliquer sur **`Installer.bat`**. Si Windows affiche « Windows a protégé votre ordinateur », cliquer sur
   « Informations complémentaires » puis « Exécuter quand même » (le script vient d'un zip téléchargé).

Le script crée l'environnement Python (`.venv`) dans le dossier, y installe les dépendances de `requirements.txt`
(connexion Internet nécessaire), puis crée le raccourci **« Revue géopolitique »** sur le Bureau.
On peut le relancer sans risque, et il faut le relancer si l'on déplace le dossier.
Pour désinstaller, supprimer le dossier et le raccourci.

## Utilisation

Un double-clic sur le raccourci **« Revue géopolitique »** :
- démarre un petit serveur local (`http://127.0.0.1:8765/`) ;
- récupère les flux RSS (environ 1 min au premier lancement, le temps de chercher les images manquantes) ;
- ouvre la page dans le navigateur par défaut.

Le bouton **Actualiser** de la page relance la récupération. Une page restée ouverte la relance aussi d'elle-même
quand les données ont plus d'une heure. Si le serveur ne répond plus, la page le signale : relancer le raccourci.

Le serveur s'arrête tout seul après 2 h sans activité. Un nouveau clic sur le raccourci le relance, ou rafraîchit les données s'il tourne encore.

Dans la page :
- **Liste / Carte** : sur la carte, chaque pays est coloré et porte le nombre de sujets (groupes d'articles) dont il est un pays principal. Cliquer sur un pays ou sur son nombre filtre la liste en dessous.
  Un trait relie deux pays cités dans un même sujet, en pays principal ou en passant ; plus il y a de sujets, plus il est épais. Cliquer sur un trait affiche ces sujets.
  On zoome à la molette ou avec les boutons + / −, on se déplace en glissant, et le bouton ⤢ revient à la vue d'ensemble. `#carte` à la fin de l'adresse ouvre directement la carte.
- **Politique** : la politique par pays, séparée de la revue géopolitique. On y trouve les articles des flux de politique
  intérieure (France pour l'instant : Le Monde, Libération, Le Figaro, franceinfo, Mediapart, Public Sénat), rattachés au pays
  de leur flux, et les articles de la revue classés « Politique », rattachés à leur pays principal. Une rangée **Pays** remplace
  les régions. Les flux généralistes (Mediapart, Public Sénat) y versent tous leurs articles. `#politique` à la fin de l'adresse
  ouvre directement cette vue. Les articles de politique intérieure n'apparaissent pas dans Liste et Carte.
- **24 h / 48 h / 7 jours** : période affichée.
- **Récents / À la une** : « À la une » classe les sujets par nombre de sources qui les couvrent.
- **Type de source** : actualité, analyse (revues, think tanks), officiel (ONU), défense (presse spécialisée). « € » signale une source en partie payante.
- **☆ / ★ Favoris** : l'étoile en haut d'un article (au survol) le met de côté. Le bouton **Favoris** n'affiche que ceux-là, y compris au-delà des 7 jours ; régions, thèmes et recherche s'y appliquent encore. Les favoris sont gardés dans le navigateur jusqu'à ce qu'on les retire.
- **Non lus seulement**, **Tout marquer comme lu** : un sujet devient lu dès qu'on ouvre l'un de ses articles. L'état est gardé dans le navigateur (8 jours).
- **Hors sujet** : sport, culture, people…, repérés par mots-clés et masqués par défaut.
- Le bandeau signale les flux **en échec** et les flux **muets** (qui répondent mais n'ont rien publié depuis 7 jours) ; le détail s'affiche au survol.

## Fichiers

| Fichier | Rôle |
|---|---|
| `sources.py` | Liste des flux RSS (`FEEDS` pour la revue, `POLITICS_FEEDS` pour la politique intérieure, avec leur pays), et type / accès payant de chaque source : ajouter ou retirer une source ici |
| `classify.py` | Mots-clés pays → région, mots-clés des thèmes et du hors-sujet, leurres |
| `cluster.py` | Regroupement des articles traitant du même événement |
| `fetch.py` | Récupération, déduplication, images manquantes (og:image), classement → `data/news.json` |
| `server.py` | Serveur local + lanceur |
| `Installer.bat`, `install.ps1` | Installation : environnement Python + raccourci sur le Bureau |
| `web/` | La page (HTML/CSS/JS) ; `world.json` = contours des pays pour la carte |
| `tools/build_map.py` | Régénère `web/world.json` (inutile sauf changement de la liste des pays) |
| `tools/test_feeds.py` | Teste une adresse de flux avant de l'ajouter (sans argument : tous les flux de `sources.py`) |
| `tools/untagged_words.py` | Mots les plus fréquents des titres sans thème : aide à compléter `classify.py` |
| `tests/` | Tests du classement, du regroupement, de la récupération et de la cohérence de `sources.py` |
| `A-FAIRE.md` | Évolutions prévues |
| `logs/revue.log` | Journal (flux en échec ou muets, etc.) |

Tester la récupération seule : `.venv\Scripts\python.exe fetch.py`

Lancer les tests (après une modification de `classify.py`, `cluster.py` ou `sources.py`) : `.venv\Scripts\python.exe -m unittest`

Ajouter une source : tester l'adresse avec `.venv\Scripts\python.exe tools\test_feeds.py <adresse>`, l'ajouter à `FEEDS`
(ou à `POLITICS_FEEDS` avec son pays), décrire la source dans `SOURCES`, puis lancer les tests.

La seule dépendance est `feedparser`. Un article qui a quitté son flux mais date de moins de 7 jours
est repris du passage précédent (`data/news.json`) ; rien d'autre n'est archivé.

## Classement

- Un **pays principal** est cité dans le titre, ou au moins deux fois dans le chapô, ou est le plus cité. Les autres pays apparaissent en étiquette pointillée, sans faire entrer l'article dans leur pays ou leur région.
- **Thèmes** : Diplomatie, Défense, Conflits, Nucléaire, Économie, Énergie, Politique, Migrations, Humanitaire, Cyber & tech. Un mot du titre compte 1,5 fois ; les mots ambigus (« ~frappe », « ~attack ») ne suffisent pas seuls.
- **Leurres** : expressions qui neutralisent un mot-clé (« trade war » n'est pas une guerre, « France 24 » n'est pas la France, « Jordan Bardella » n'est pas la Jordanie). Syntaxe en tête de `classify.py`.

## Limites connues

- Le classement par mots-clés se trompe parfois : on corrige en ajustant les listes et les leurres dans `classify.py`.
- Le regroupement se fait sur les mots des titres : il rapproche bien les titres d'une même langue, moins bien un titre français et un titre anglais.
- « Congo » seul est rattaché à la RD Congo.
- Flux non inclus faute d'adresse fonctionnelle (testé le 23/12/2026) : France 24 Amériques (boucle de redirection), Quai d'Orsay, SEAE, OTAN, Politico Europe, Chatham House, CSIS, Times of Israel, L'Orient-Le Jour, Middle East Eye. Nikkei Asia est exclu : son flux n'a pas de dates.
- Vue Politique : un article d'un flux de politique intérieure est rattaché au pays du flux même s'il parle d'un autre pays
  (Mediapart publie aussi sur l'étranger). Le Soir (Belgique) refuse les lecteurs automatiques (403, testé le 24/12/2026).
- Carte : Vatican, Bahreïn et Singapour sont trop petits pour la carte au 1:110 m ; ils restent dans la liste sous la carte.

## Licence

MIT, voir [`LICENSE`](LICENSE). Les contours de la carte (`web/world.json`) restent sous leur propre licence ISC, reproduite dans le même fichier.

## Crédits

Contours de la carte : [world-atlas](https://github.com/topojson/world-atlas) (licence ISC, Michael Bostock), d'après Natural Earth (domaine public).
