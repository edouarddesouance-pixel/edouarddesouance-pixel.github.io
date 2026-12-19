/* Généré par outils/construire.py : ne pas modifier à la main. Les fichiers du site sont servis depuis le cache
   (ouverture immédiate, hors ligne). Une modification du site change V : la nouvelle version est téléchargée en entier,
   puis remplace l'ancienne. Les gros fichiers (tracés de Hanzi, moteur Python) ne sont mis en cache qu'à leur première utilisation. */
const V='club-af899b3c3d',LOURD='club-lourd-61711b3f86',PRE=["/", "/club.js", "/index.html", "/manifest.json", "/parents.html", "/apps/anglais-textes.js", "/apps/anglais.html", "/apps/brevet.html", "/apps/calcul.html", "/apps/copie.html", "/apps/gwg.html", "/apps/hanzi-textes.js", "/apps/hanzi.html", "/apps/maths.html", "/apps/nsi.html", "/apps/premiere.html", "/apps/virgule.html", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/maskable-512.png"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(PRE.map(u=>new Request(u,{cache:'reload'})))).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('club-')&&k!==V&&k!==LOURD&&k!=='club-fonts').map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(u.origin===location.origin){
  if(u.pathname==='/sw.js')return;
  const lourd=/^\/(pyodide\/|apps\/strokes\.js$)/.test(u.pathname);
  e.respondWith(caches.open(lourd?LOURD:V).then(c=>c.match(u.pathname,{ignoreSearch:true}).then(m=>m||fetch(r).then(res=>{if(res.ok&&res.status===200)c.put(u.pathname,res.clone());return res}).catch(()=>r.mode==='navigate'?c.match('/'):Response.error()))));
 }else if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){
  e.respondWith(caches.open('club-fonts').then(c=>c.match(r).then(m=>m||fetch(r).then(res=>{c.put(r,res.clone());return res}))));
 }});
