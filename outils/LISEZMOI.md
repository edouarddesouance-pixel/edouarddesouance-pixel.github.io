# Le Club des curieux : entretien du site

Ce dépôt est la seule source du site. GitHub Pages le sert depuis la branche `main`, à la racine.
L'artefact Claude qui a servi à le créer n'est plus utilisé : ne plus y copier de fichiers.

## Modifier le site

1. Modifier directement les fichiers : `index.html` (page d'accueil du Club), `apps/*.html` (les applis), `club.js` (script commun), `parents.html` (suivi).
2. Régénérer le cache hors ligne : `python3 outils/construire.py .`
   Sans cette étape, la tablette ne voit pas qu'une nouvelle version existe.
3. Tester : `python3 outils/tests/test_site.py` (100 contrôles, 3 minutes environ). Ne publier que si tout passe.
4. Pousser sur `main`. GitHub relance les tests ; la tablette reçoit la nouvelle version à l'ouverture suivante.

## Ajouter une appli

1. Déposer le fichier dans `apps/`, avec en tête de `<head>` : `<script src="/club.js"></script><link rel="manifest" href="/manifest.json">`.
2. L'ajouter au menu des enfants concernés dans `index.html` (tableau `KIDS`).
3. Si elle a un écran de fin de séance, déclarer son repère dans `club.js` (tableau `END`) pour la validation automatique de la journée.
4. Reprendre « Modifier le site » à l'étape 2.

## Ce que fait `club.js`

- une sauvegarde par enfant dans chaque appli (clés `kid:<enfant>:…`), l'enfant étant donné par `?k=` dans le lien de sa carte ;
- le journal d'activité `club-log` (temps actif, séances terminées) et la validation automatique de la journée ;
- le bouton « Retour » commun, les boutons flottants, les corrections de lisibilité par appli ;
- la correction par Claude : dans Claude tant qu'aucune clé API n'est saisie, dans l'appli sinon ;
- dans « Réglages parents » : sauvegarde globale, lien vers le suivi, clé API.

## Pages qui vivent aussi dans Claude

La correction de copies en photo passe par trois pages Claude, sur l'abonnement du parent ; leurs adresses sont dans `club.js` (objet `CLAUDE`) :
« Ma copie en photo » (c'est `apps/copie.html` sans ses balises d'en-tête propres au site), Prépa Maths et Prépa Première.
Elles ne suivent pas les modifications du site : les mettre à jour à part si l'appli correspondante change beaucoup.

## Gros fichiers

`apps/strokes.js` (tracés de Hanzi) et `pyodide/` (moteur Python) ne sont pas téléchargés à l'installation : ils sont mis en cache à leur première utilisation.

## Copies de « Trouve l'erreur » (maths et première)

Dans `apps/maths.html` et `apps/premiere.html`, chaque copie donne ses lignes `L`, la ligne `k` où l'erreur est commise (numérotée à partir de 0, −1 si tout est juste)
et, dans `f`, les lignes suivantes qui sont fausses parce qu'elles reprennent l'erreur. « Tout est faux » est accepté quand `k` et `f` couvrent toutes les lignes.

## Textes de lecture de Hanzi Éclair

Les 120 textes (20 par classe, de la 5e à la terminale) sont rédigés dans `outils/textes/n1.txt` … `n6.txt`, un fichier par classe :
une ligne `## Titre français | 中文标题`, puis pour chaque phrase une ligne en chinois, mots séparés par des espaces, et sa traduction.
Les mots absents du dictionnaire de l'appli vont dans `outils/textes/glossaire.txt` (`mot|traduction`).

1. Vérifier : `python3 outils/textes/verif.py outils/textes/n*.txt` (la ligne « manquants » doit être vide).
2. Construire : `pip install pypinyin`, puis `python3 outils/textes/construire_textes.py apps/hanzi-textes.js` (le pinyin est calculé, tons de 一 et 不 compris).
3. Reprendre « Modifier le site » à l'étape 2.

Les expressions (20 par classe) sont dans `outils/textes/expressions.txt` : sous `## classe`, une ligne `expression | sens`, puis une ligne `exemple (mots séparés par des espaces) | traduction`. Vérifier avec `python3 -c "import sys; sys.path.insert(0,'outils/textes'); import verif; verif.check_expr('outils/textes/expressions.txt')"`, puis reconstruire comme les textes.

## Textes d'Anglais en couleurs

Les 70 textes (10 par classe, de la 6e à la terminale) sont dans `outils/anglais/6e.txt` … `tle.txt` :
une ligne `## Titre français | English title`, puis pour chaque phrase une ligne en anglais et sa traduction.
Dans la phrase anglaise, un point de grammaire se balise `{mots|code}`, par exemple `{Tom's|pos} dog`.
Les codes, leur famille de couleur, leur classe et leur explication sont dans `outils/anglais/grammaire.txt`.
En terminale, le titre peut porter un chapeau : `## Titre français | English title | Standfirst`.
Une ligne `¶` ouvre un nouveau paragraphe ; `{mot|=traduction}` souligne un mot de vocabulaire en pointillés, avec sa traduction.

Les tests sont dans `outils/anglais/questions/6e.txt` … `tle.txt` : une ligne `## English title`, puis 15 questions, une par ligne, qui commencent par leur catégorie :
4 `c` (compréhension), 2 `t` (temps), 2 `e` (verbe à écrire), 4 `g` (voix et grammaire), 3 `v` (vocabulaire).
- `c`, `t`, `g`, `v` : `c Question | bonne réponse | fausse | fausse | fausse | explication en français` (les réponses sont mélangées dans l'appli) ;
- `e` : `e Phrase avec ____ (verbe) | réponse / autre réponse acceptée | explication`. Majuscules, ponctuation et contractions en n't, 've, 'll, 're sont ignorées ; écrire les autres variantes ('s, 'm, 'd).

1. Construire : `python3 outils/anglais/construire.py` (écrit `apps/anglais-textes.js` ; signale un code inconnu, une traduction manquante, un point utilisé avant sa classe ou un texte sans ses 15 questions, et affiche la longueur moyenne des textes par classe).
2. Reprendre « Modifier le site » à l'étape 2.
