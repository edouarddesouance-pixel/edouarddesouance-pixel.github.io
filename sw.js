const V='club-e5ea3653e5',PRE=["/", "/index.html", "/manifest.json", "/apps/brevet.html", "/apps/calcul.html", "/apps/gwg.html", "/apps/hanzi.html", "/apps/maths.html", "/apps/nsi.html", "/apps/premiere.html", "/apps/strokes.js", "/apps/virgule.html", "/icons/icon-192.png", "/icons/icon-512.png", "/icons/maskable-512.png", "/club.js", "/apps/copie.html"];
self.addEventListener('install',e=>{e.waitUntil(caches.open(V).then(c=>c.addAll(PRE)).then(()=>self.skipWaiting()))});
self.addEventListener('activate',e=>{e.waitUntil(caches.keys().then(ks=>Promise.all(ks.filter(k=>k.startsWith('club-')&&k!==V).map(k=>caches.delete(k)))).then(()=>self.clients.claim()))});
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url);
 if(u.origin===location.origin){
  // réseau d'abord (version à jour), cache si pas de connexion
  e.respondWith(fetch(r).then(res=>{if(res.ok){const cp=res.clone();caches.open(V).then(c=>c.put(r,cp))}return res}).catch(()=>caches.match(r,{ignoreSearch:true}).then(m=>m||caches.match('/'))));
 }else if(/fonts\.(googleapis|gstatic)\.com$/.test(u.hostname)){
  e.respondWith(caches.open('club-fonts').then(c=>c.match(r).then(m=>m||fetch(r).then(res=>{c.put(r,res.clone());return res}))));
 }});
