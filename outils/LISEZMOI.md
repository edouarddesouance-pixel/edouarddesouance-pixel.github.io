# Le Club des curieux : entretien du site

Le site est servi par GitHub Pages depuis la branche `main`, à la racine. Il a deux sources.

| Vient de l'artefact Claude | Vit seulement dans ce dépôt |
| --- | --- |
| `index.html` (fichier `index-pwa.html` de l'artefact), `manifest.json`, `icons/`, `apps/*.html` sauf `copie.html`, `apps/strokes.js` | `club.js`, `parents.html`, `apps/copie.html`, `pyodide/`, `outils/`, `sw.js` (régénéré) |

## Mettre le site à jour depuis l'artefact

1. Copier depuis l'artefact : `index-pwa.html` (renommé `index.html`), `manifest.json`, `icons/`, et tout `apps/`. Ne pas copier `build.py.txt` ni `sw.js`.
2. Réappliquer les ajouts : `python3 outils/appliquer-ajouts.py .`
   Le script s'arrête avec « repère introuvable » si l'artefact a changé à un endroit retouché : la retouche est alors à réécrire dans le script.
3. Tester : `python3 outils/tests/test_site.py` (60 contrôles environ, 5 minutes). Ne publier que si tout passe.
4. Pousser sur `main`. La tablette reçoit la nouvelle version à l'ouverture suivante.

## Modifier un ajout du site

Modifier `club.js`, `parents.html`, `apps/copie.html` ou `outils/appliquer-ajouts.py`, puis reprendre aux étapes 2 à 4.
Une retouche déjà appliquée n'est pas rejouée : pour la changer, repartir des fichiers de l'artefact (étape 1).

## Ce que fait `club.js`

- une sauvegarde par enfant dans chaque appli (clés `kid:<enfant>:…`), l'enfant étant donné par `?k=` dans le lien de sa carte ;
- le journal d'activité `club-log` (temps actif, séances terminées) et la validation automatique de la journée ;
- le bouton « Retour » commun, les boutons flottants, les corrections de lisibilité par appli ;
- la correction par Claude : dans Claude tant qu'aucune clé API n'est saisie, dans l'appli sinon ;
- dans « Réglages parents » : sauvegarde globale, lien vers le suivi, clé API.

« Ma copie en photo » existe aussi comme page Claude (lien dans `club.js`) : c'est `apps/copie.html` sans ses balises d'en-tête propres au site.
