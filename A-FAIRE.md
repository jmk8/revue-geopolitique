# À faire

## Politique par pays (suite)

La vue Politique existe, avec des sources dédiées pour la France seulement.

- Ajouter des sources de politique intérieure pour d'autres pays. Flux déjà testés et fonctionnels le 24/12/2026 :
  BBC UK politics, The Guardian politics (Royaume-Uni), Politico, The Hill (États-Unis), DW Germany (Allemagne, peu d'articles),
  RTS info Suisse (généraliste). Le Soir (Belgique) est en échec (403).
- Vérifier à l'usage l'accès payant indiqué pour Libération, Mediapart, franceinfo et Public Sénat (`SOURCES`).

## Autres pistes

- Export de la revue du jour (Markdown ou page imprimable), avec les sujets « À la une » par région.
- Adresse directe vers un filtre (`#region=Afrique&theme=Défense`), comme `#carte` aujourd'hui.
- État des boutons-filtres annoncé aux lecteurs d'écran (`aria-pressed`).
- Rotation du journal `logs/revue.log`.
- Fonctionnement sous macOS et Linux (installeur et raccourci).
- Compléter les mots-clés des thèmes à partir de `tools/untagged_words.py`.
