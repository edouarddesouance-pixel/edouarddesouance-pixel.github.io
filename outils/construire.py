#!/usr/bin/env python3
"""Prépare le site avant publication : régénère sw.js (version du cache, liste des fichiers hors ligne).

    python3 outils/construire.py .              # à lancer après toute modification d'un fichier du site
    python3 outils/construire.py . --verifier   # ne modifie rien : échoue si sw.js n'est pas à jour

Ce dépôt est la seule source du site : les applis se modifient directement dans apps/.
Sans sw.js régénéré, la tablette ne voit pas qu'une nouvelle version existe.
"""
import sys, os, json, hashlib
OUT = sys.argv[1] if len(sys.argv) > 1 and not sys.argv[1].startswith('-') else '.'
CHECK = '--verifier' in sys.argv
rd = lambda p: open(os.path.join(OUT, p), encoding='utf-8').read()

def digest(paths):
    h = hashlib.sha1()
    for q in sorted(paths): h.update(q.encode()); h.update(open(os.path.join(OUT, q), 'rb').read())
    return h.hexdigest()[:10]

# gros fichiers : mis en cache à leur première utilisation seulement
LOURD = ['apps/strokes.js'] + ['pyodide/' + f for f in sorted(os.listdir(os.path.join(OUT, 'pyodide')))]
files = []
for root, dirs, fs in os.walk(OUT):
    dirs[:] = sorted(d for d in dirs if d not in ('.git', '.github', 'outils', 'pyodide'))
    for f in sorted(fs):
        q = os.path.relpath(os.path.join(root, f), OUT).replace(os.sep, '/')
        if q not in ('sw.js', '.nojekyll') and q not in LOURD: files.append(q)

# chaque page charge le script commun (sauvegarde par enfant, bouton Retour, journal d'activité)
pages = [q for q in files if q.endswith('.html')]
sans = [p for p in pages if '<script src="/club.js"></script>' not in rd(p)]
assert not sans, 'club.js absent de : ' + ', '.join(sans)
assert rd('index.html').startswith('<!DOCTYPE html>'), 'index.html doit commencer par <!DOCTYPE html>'

pre = ['/'] + ['/' + q for q in files]
sw = '''/* Généré par outils/construire.py : ne pas modifier à la main. Les fichiers du site sont servis depuis le cache
   (ouverture immédiate, hors ligne). Une modification du site change V : la nouvelle version est téléchargée en entier,
   puis remplace l'ancienne. Les gros fichiers (tracés de Hanzi, moteur Python) ne sont mis en cache qu'à leur première utilisation. */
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
if CHECK:
    if rd('sw.js') != sw: sys.exit('sw.js n\'est pas à jour : lancer « python3 outils/construire.py . » avant de publier')
    print('sw.js à jour :', digest(files))
else:
    with open(os.path.join(OUT, 'sw.js'), 'w', encoding='utf-8') as f: f.write(sw)
    print('OK', digest(files), len(pages), 'pages,', len(pre), 'fichiers hors ligne,', len(LOURD), 'gros fichiers à la demande')
