#!/usr/bin/env python3
"""Réapplique les ajouts propres au site après une mise à jour depuis l'artefact Claude.

    python3 outils/appliquer-ajouts.py .

À lancer à la racine du dépôt, une fois index.html (= index-pwa.html de l'artefact), sw.js et apps/
remplacés par ceux de l'artefact. Vivent seulement dans ce dépôt : club.js, parents.html,
apps/copie.html, pyodide/, outils/. Sans effet si c'est déjà fait ; s'arrête si un repère a disparu.

 1. charge /club.js dans chaque page (sauvegarde par enfant, journal d'activité, bouton Retour, Claude) ;
 2. page d'accueil : lien par enfant, « Ma copie en photo », réglages parents ;
 3. Prépa Maths et Prépa Première : classe présélectionnée, bouton vers Claude pour la photo, Python hébergé ici ;
 4. Virgule : profil créé au prénom, pas de test, niveau de départ selon la classe ;
 5. Brevet : sortie d'un QCM en cours ; Go Went Gone : français par défaut au collège ;
 6. service worker réécrit : cache d'abord, mise à jour par version, gros fichiers à la demande.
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
def resub(t, pat, repl, marker, name):
    if marker in t: return t
    t2, n = re.subn(pat, repl, t, count=1)
    assert n == 1, name + ' : repère introuvable'
    return t2

for f in ('club.js', 'parents.html', 'apps/copie.html', 'pyodide/pyodide.js'):
    assert os.path.exists(os.path.join(OUT, f)), f + ' manquant'

MAN = '<link rel="manifest" href="/manifest.json">'
TAG = '<script src="/club.js"></script>'
CLAUDE = {'apps/maths.html': 'https://claude.ai/artifact/CvAKoJH8emXERL1MNDuDDY', 'apps/premiere.html': 'https://claude.ai/artifact/ES6LKk6GYJyR1rHYU2jy72'}
pages = ['index.html', 'parents.html'] + ['apps/' + f for f in sorted(os.listdir(os.path.join(OUT, 'apps'))) if f.endswith('.html')]
for p in pages:
    t = rd(p)
    if TAG not in t: t = sub(t, MAN, TAG + MAN, p)

    if p in CLAUDE:
        t = sub(t, "ne sont pas disponibles sur cet écran : l'app doit être ouverte dans Claude, avec un compte connecté. ${noClaude}</p>`",
                "se font dans la version Claude de l'appli, avec le compte connecté sur cette tablette. ${noClaude}</p><a class=\"file club-photo\" href=\"" + CLAUDE[p] + "\" target=\"_blank\" rel=\"noopener\" style=\"text-decoration:none;padding:6px 12px;text-align:center\">Prendre ma copie en photo : ouvrir dans Claude</a>`", p + ' photo')
        # moteur Python servi par le site (mis en cache à la première utilisation) au lieu d'un serveur externe
        t = sub(t, "const PYV='https://cdn.jsdelivr.net/pyodide/v0.26.4/full/';", "const PYV=location.origin+'/pyodide/';", p + ' python')
        # la classe de l'enfant est présélectionnée quand une matière porte son nom (Prépa Maths)
        t = resub(t, r"(S=Object\.assign\(fresh\(\),x\)\}catch\(e\)\{\}\s*migrate\(\);)",
                  lambda m: m.group(1) + "if(!S.subj&&window.clubKid){const c0=Object.values(SUBJ).find(x=>x.n===window.clubKid.cl);if(c0){S.subj=c0.k;setSubj(c0.k)}}/*club-classe*/",
                  '/*club-classe*/', p + ' classe')

    if p == 'apps/brevet.html':
        t = sub(t, """var h='<div class="card" style="--c:var(--'+sub.c+')"><div class="qmeta">""",
                """var h='<div class="actions"><button class="ghost" data-act="home">← Changer de matière</button></div><div class="card" style="--c:var(--'+sub.c+')"><div class="qmeta">""", 'brevet retour QCM')

    if p == 'apps/gwg.html':
        t = sub(t, "lang:'en', qcm:false", "lang:(window.clubKid&&/^(Sixième|Cinquième|Quatrième|Troisième)$/.test(window.clubKid.cl))?'fr':'en', qcm:false", 'gwg langue')

    if p == 'apps/virgule.html':
        # profil créé au prénom de l'enfant entré par sa carte
        t = resub(t, r"(catch \(e\) \{ storageOK = false; \}\s*)(P = DB\.profiles\.find\(p => p\.id === DB\.cur\) \|\| null;)",
                  lambda m: m.group(1) + "if (window.clubKid) { /*club-profil*/ if (!DB.profiles.length) { const p0 = E.newProfile(window.clubKid.n, '🦊'); DB.profiles.push(p0); DB.cur = p0.id; try { localStorage.setItem(KEY, JSON.stringify(DB)); } catch (e) { /* rien */ } } else if (!DB.cur && DB.profiles.length === 1) DB.cur = DB.profiles[0].id; }\n    " + m.group(2),
                  '/*club-profil*/', 'virgule profil')
        # pas de test de départ : les niveaux sous la classe de l'enfant sont tenus pour connus (à vérifier), le reste s'apprend
        t = sub(t, 'screens.home = function () {',
                "screens.home = function () { if (P && P.stats.q === 0 && P.xp === 0) { const known = { 'Sixième': [], 'Cinquième': [6], 'Quatrième': [6, 5], 'Troisième': [6, 5, 4], 'Seconde': [6, 5, 4], 'Première': [6, 5, 4], 'Terminale': [6, 5, 4] }[(window.clubKid || {}).cl] || [6, 5], tag = 'auto:' + known.join(''); if (P.auto !== tag) { P.sk = {}; const r0 = {}; ['O', 'C', 'G'].forEach(k => known.forEach(l => { r0[k + l] = { pass: true, wrong: [] }; })); E.applyPlacement(P, r0, E.today()); P.auto = tag; save(); } }",
                'virgule niveau')

    if p == 'index.html':
        t = sub(t, '<a class="app" href="${a[2]}">', """<a class="app" ${window.clubAI?clubAI.link(a,k):'href="'+a[2]+'"'}>""", 'lien enfant')
        t = sub(t, 'const BADGES=', "const COPIE=['Ma copie en photo','Toutes les matières, corrigée par Claude','/apps/copie.html','✎'];KIDS.forEach(k=>k.apps.push(COPIE));const BADGES=", 'menu copie')
        t = sub(t, '<p class="mut">Tableau gardé sur cette tablette.</p>', '<p class="mut">Tableau gardé sur cette tablette.</p>${window.clubAI?clubAI.settingsHTML():\'\'}', 'réglages')
        t = sub(t, '${k.apps.filter(a=>a[4]).map(', '${(window.clubAI&&clubAI.on()?[]:k.apps.filter(a=>a[4])).map(', 'lien Claude')
    wr(p, t)

# ---------- service worker : cache d'abord, mise à jour atomique par version ----------
def digest(paths):
    h = hashlib.sha1()
    for q in sorted(paths): h.update(q.encode()); h.update(open(os.path.join(OUT, q), 'rb').read())
    return h.hexdigest()[:10]
LOURD = ['apps/strokes.js'] + ['pyodide/' + f for f in sorted(os.listdir(os.path.join(OUT, 'pyodide')))]
files = []
for root, dirs, fs in os.walk(OUT):
    dirs[:] = sorted(d for d in dirs if d not in ('.git', '.github', 'outils', 'pyodide'))
    for f in sorted(fs):
        q = os.path.relpath(os.path.join(root, f), OUT).replace(os.sep, '/')
        if q not in ('sw.js', '.nojekyll') and q not in LOURD: files.append(q)
pre = ['/'] + ['/' + q for q in files]
sw = '''/* Généré par outils/appliquer-ajouts.py. Les fichiers du site sont servis depuis le cache (ouverture immédiate,
   hors ligne). Une modification du site change V : la nouvelle version est téléchargée en entier, puis remplace l'ancienne.
   Les gros fichiers (tracés de Hanzi, moteur Python) ne sont mis en cache qu'à leur première utilisation. */
const V='club-%s',LOURD='club-lourd-%s',PRE=%s;
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(PRE.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('club-')&&k!==V&&k!==LOURD&&k!=='club-fonts').map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(u.origin===location.origin){
  if(u.pathname==='/sw.js')return;
  const lourd=/^\\/(pyodide\\/|apps\\/strokes\\.js$)/.test(u.pathname);
  e.respondWith(caches.open(lourd?LOURD:V).then(c=>c.match(u.pathname,{ignoreSearch:true}).then(m=>m||fetch(r).then(res=>{if(res.ok&&res.status===200)c.put(u.pathname,res.clone());return res}).catch(()=>r.mode==='navigate'?c.match('/'):Response.error()))));
 }else if(/fonts\\.(googleapis|gstatic)\\.com$/.test(u.hostname)){
  e.respondWith(caches.open('club-fonts').then(c=>c.match(r).then(m=>m||fetch(r).then(res=>{c.put(r,res.clone());return res}))));
 }});
''' % (digest(files), digest(LOURD), json.dumps(pre))
wr('sw.js', sw)
print('OK', digest(files), len(pages), 'pages,', len(pre), 'fichiers hors ligne,', len(LOURD), 'gros fichiers à la demande')
