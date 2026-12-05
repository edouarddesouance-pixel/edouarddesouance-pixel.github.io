#!/usr/bin/env python3
"""Réapplique les ajouts propres au site après une mise à jour depuis l'artefact Claude.

    python3 outils/appliquer-ajouts.py .

À lancer à la racine du dépôt, une fois index.html (= index-pwa.html de l'artefact), sw.js et apps/
remplacés par ceux de l'artefact. club.js et apps/copie.html vivent dans ce dépôt, pas dans l'artefact.
Ce que fait le script (sans effet si c'est déjà fait) :
 1. charge /club.js dans chaque page : une sauvegarde par enfant + Claude en direct (clé API d'un parent) ;
 2. page d'accueil : lien ?k=<enfant> vers les applis, entrée « Ma copie en photo », réglage de la clé ;
 3. Prépa Maths et Prépa Première : sans clé, bouton vers la version Claude pour la photo de copie ;
 4. Virgule : plus de test de départ, un nouveau profil part d'un niveau moyen ;
 5. Brevet : bouton « Changer de matière » pendant un QCM (le bouton « Retour » commun est dans club.js) ;
 6. service worker : club.js et copie.html dans le cache hors ligne, nouvelle version.
"""
import sys, os, re, json, hashlib
OUT = sys.argv[1]
rd = lambda p: open(os.path.join(OUT, p), encoding='utf-8').read()
def wr(p, t):
    with open(os.path.join(OUT, p), 'w', encoding='utf-8') as f: f.write(t)
def sub(t, old, new, name):
    if new in t: return t
    assert t.count(old) == 1, name + ' : repère introuvable'
    return t.replace(old, new)

for f in ('club.js', 'apps/copie.html'):
    assert os.path.exists(os.path.join(OUT, f)), f + ' manquant'

MAN = '<link rel="manifest" href="/manifest.json">'
TAG = '<script src="/club.js"></script>'
pages = ['index.html'] + ['apps/' + f for f in sorted(os.listdir(os.path.join(OUT, 'apps'))) if f.endswith('.html')]
for p in pages:
    t = rd(p)
    if TAG not in t: t = sub(t, MAN, TAG + MAN, p)
    if p in ('apps/maths.html', 'apps/premiere.html'):
        url = {'apps/maths.html': 'https://claude.ai/artifact/CvAKoJH8emXERL1MNDuDDY', 'apps/premiere.html': 'https://claude.ai/artifact/ES6LKk6GYJyR1rHYU2jy72'}[p]
        t = sub(t, "ne sont pas disponibles sur cet écran : l'app doit être ouverte dans Claude, avec un compte connecté. ${noClaude}</p>`",
                "se font dans la version Claude de l'appli, avec le compte connecté sur cette tablette. ${noClaude}</p><a class=\"file club-photo\" href=\"" + url + "\" target=\"_blank\" rel=\"noopener\" style=\"text-decoration:none;padding:6px 12px;text-align:center\">Prendre ma copie en photo : ouvrir dans Claude</a>`", p)
    if p == 'apps/brevet.html':
        # QCM en cours : un bouton pour revenir au choix de la matière
        t = sub(t, """var h='<div class="card" style="--c:var(--'+sub.c+')"><div class="qmeta">""",
                """var h='<div class="actions"><button class="ghost" data-act="home">← Changer de matière</button></div><div class="card" style="--c:var(--'+sub.c+')"><div class="qmeta">""", 'brevet retour QCM')
    if p == 'apps/virgule.html':
        # pas de test de départ : un nouveau profil part d'un niveau moyen (6e et 5e tenues pour connues, à vérifier ; on apprend à partir de la 4e)
        t = sub(t, 'screens.home = function () {', "screens.home = function () { if (P && !P.placed && P.stats.sessions === 0) { const r0 = {}; ['O', 'C', 'G'].forEach(k => [6, 5].forEach(l => { r0[k + l] = { pass: true, wrong: [] }; })); E.applyPlacement(P, r0, E.today()); save(); }", 'virgule niveau moyen')
    if p == 'index.html':
        t = sub(t, '<a class="app" href="${a[2]}">', """<a class="app" ${window.clubAI?clubAI.link(a,k):'href="'+a[2]+'"'}>""", 'lien enfant')
        t = sub(t, 'const BADGES=', "const COPIE=['Ma copie en photo','Toutes les matières, corrigée par Claude','/apps/copie.html','✎'];KIDS.forEach(k=>k.apps.push(COPIE));const BADGES=", 'menu copie')
        t = sub(t, '<p class="mut">Tableau gardé sur cette tablette.</p>', '<p class="mut">Tableau gardé sur cette tablette.</p>${window.clubAI?clubAI.settingsHTML():\'\'}', 'réglages')
        t = sub(t, '${k.apps.filter(a=>a[4]).map(', '${(window.clubAI&&clubAI.on()?[]:k.apps.filter(a=>a[4])).map(', 'lien Claude')
    wr(p, t)

sw = rd('sw.js')
m = re.search(r"PRE=(\[.*?\]);", sw); assert m, 'sw.js : liste PRE introuvable'
pre = json.loads(m.group(1))
for f in ('/club.js', '/apps/copie.html'):
    if f not in pre: pre.append(f)
for f in pre:
    assert f == '/' or os.path.exists(os.path.join(OUT, f.lstrip('/'))), f + ' listé dans sw.js mais absent'
sw = sw.replace(m.group(1), json.dumps(pre))
h = hashlib.sha1()
for root, dirs, fs in os.walk(OUT):
    dirs[:] = sorted(d for d in dirs if d not in ('.git', 'outils'))
    for f in sorted(fs):
        if f != 'sw.js': h.update(open(os.path.join(root, f), 'rb').read())
sw, n = re.subn(r"const V='club-[0-9a-f]+'", "const V='club-%s'" % h.hexdigest()[:10], sw, count=1); assert n == 1
wr('sw.js', sw)
print('OK', h.hexdigest()[:10], len(pages), 'pages,', len(pre), 'fichiers hors ligne')
