/* Le Club des curieux : script commun à toutes les pages du site.
   1. Une sauvegarde par enfant dans chaque appli (clés localStorage préfixées kid:<enfant>:).
   2. Journal d'activité (temps actif, séances terminées) et validation automatique de la journée.
   3. Bouton « Retour » commun, boutons flottants, corrections de lisibilité.
   4. Claude en direct si un parent saisit une clé API ; sinon la correction s'ouvre dans Claude.
   5. Réglages parents : sauvegarde globale des progressions, lien vers le suivi.
   6. Voix de synthèse plus fiable sur Android. */
(function () {
  'use strict';
  var P = Storage.prototype, G = P.getItem, S = P.setItem, R = P.removeItem, L = null;
  try { L = window.localStorage } catch (e) {}
  var raw = {
    get: function (k) { try { return G.call(L, k) } catch (e) { return null } },
    set: function (k, v) { try { S.call(L, k, v); return true } catch (e) { return false } },
    del: function (k) { try { R.call(L, k) } catch (e) {} }
  };

  /* ---------- 1. une sauvegarde par enfant ---------- */
  var KIDS = {
    paul: ['Paul', 'Sixième', '#0055a4', 15], thais: ['Thaïs', 'Quatrième', '#e3542c', 15],
    brune: ['Brune', 'Troisième', '#c23b6e', 15], gaspard: ['Gaspard', 'Première', '#0f8a74', 20]
  };
  var kid = null;
  try {
    var q = new URLSearchParams(location.search).get('k');
    if (q && KIDS[q]) sessionStorage.setItem('club-kid', q); else q = sessionStorage.getItem('club-kid');
    if (q && KIDS[q]) kid = q;
  } catch (e) {}
  var inApp = location.pathname.indexOf('/apps/') === 0;
  if (kid && inApp && L) {
    var pre = 'kid:' + kid + ':';
    /* l'enfant qui utilisait déjà seul une appli y retrouve son ancienne sauvegarde */
    var own = { '/apps/brevet.html': 'brune', '/apps/hanzi.html': 'brune', '/apps/premiere.html': 'gaspard' }[location.pathname] === kid;
    var mine = function (st, k) { return st === L && String(k).indexOf('club-') !== 0 };
    P.getItem = function (k) { if (!mine(this, k)) return G.call(this, k); var v = G.call(this, pre + k); return v === null && own ? G.call(this, k) : v };
    P.setItem = function (k, v) { return S.call(this, mine(this, k) ? pre + k : k, v) };
    P.removeItem = function (k) { return R.call(this, mine(this, k) ? pre + k : k) };
    addEventListener('DOMContentLoaded', function () {
      var b = document.getElementById('clubHome');
      if (b && b.lastChild && b.lastChild.nodeType === 3) b.lastChild.textContent = 'Club · ' + KIDS[kid][0];
    });
  }
  window.clubKid = kid ? { id: kid, n: KIDS[kid][0], cl: KIDS[kid][1], c: KIDS[kid][2], min: KIDS[kid][3] } : null;

  /* ---------- journal d'activité, validation automatique de la journée ----------
     club-log : temps actif et séances terminées, par jour, par enfant et par appli (lu par la page parents).
     La journée est validée quand une séance est terminée ET que le temps prévu sur la carte est atteint. */
  var LOGK = 'club-log', AUTOK = 'club-auto';
  var day = function () { var d = new Date(); return d.getFullYear() + '-' + ('0' + (d.getMonth() + 1)).slice(-2) + '-' + ('0' + d.getDate()).slice(-2) };
  var json = function (k, dflt) { try { var x = JSON.parse(raw.get(k) || 'null'); return x == null ? dflt : x } catch (e) { return dflt } };
  var readLog = function () { var x = json(LOGK, null); return x && x.v === 1 && x.d ? x : { v: 1, d: {} } };
  var appId = inApp ? location.pathname.slice(6).replace(/\.html$/, '') : null;
  function toast(msg) {
    var d = document.createElement('div'); d.setAttribute('role', 'status'); d.textContent = msg;
    d.style.cssText = 'position:fixed;top:calc(14px + env(safe-area-inset-top));left:50%;transform:translateX(-50%);z-index:2147483001;max-width:90vw;padding:12px 18px;border-radius:999px;background:#1d2340;color:#fff;font:600 16px/1.3 system-ui,sans-serif;box-shadow:0 4px 14px rgba(0,0,0,.3);text-align:center';
    (document.body || document.documentElement).appendChild(d); setTimeout(function () { d.remove() }, 5000);
  }
  if (inApp && kid && L) {
    var active = 0, mark = 0, lastTouch = Date.now();
    var bump = function (sec, ses) {
      var x = readLog(), t = day(), a = (x.d[t] = x.d[t] || {}), u = (a[kid] = a[kid] || {}), e = (u[appId] = u[appId] || { s: 0, n: 0 });
      e.s += sec; e.n += ses;
      var ks = Object.keys(x.d).sort(); while (ks.length > 120) delete x.d[ks.shift()];
      raw.set(LOGK, JSON.stringify(x));
      var tot = 0, n = 0; Object.keys(u).forEach(function (k) { tot += u[k].s; n += u[k].n });
      if (n < 1 || tot < KIDS[kid][3] * 60) return;
      var F = json('fam1', null); if (F && F.days && F.days[kid] && F.days[kid][t]) return;
      var p = json(AUTOK, []); if (!Array.isArray(p)) p = [];
      if (p.some(function (o) { return o && o.k === kid && o.d === t })) return;
      p.push({ k: kid, d: t }); raw.set(AUTOK, JSON.stringify(p));
      toast('★ Séance du jour validée, ' + KIDS[kid][0] + ' !');
    };
    ['pointerdown', 'keydown', 'scroll', 'input'].forEach(function (ev) { addEventListener(ev, function () { lastTouch = Date.now() }, { passive: true, capture: true }) });
    var tick = function (sec) { active += sec; bump(sec, 0) };
    setInterval(function () { if (document.visibilityState === 'visible' && Date.now() - lastTouch < 60000) tick(15) }, 15000);
    /* une séance compte si l'écran de fin apparaît après au moins 90 secondes de travail */
    var done = function () { if (active - mark < 90) return false; mark = active; bump(0, 1); return true };
    window.clubLog = { done: done, add: tick };
    var END = { maths: '.hero.end', premiere: '.hero.end', virgule: '.card.center .stats3', calcul: '[data-act="replay"]', gwg: '[data-act="again"]', hanzi: '.stack .btn[data-go="home"]', brevet: '[data-act="again"]', anglais: '.fin [data-act="liste"]' };
    addEventListener('DOMContentLoaded', function () {
      var sel = END[appId]; if (!sel) return; var shown = false, tm = 0;
      new MutationObserver(function () { clearTimeout(tm); tm = setTimeout(function () { var on = !!document.querySelector(sel); if (on && !shown) done(); shown = on }, 300) })
        .observe(document.body, { childList: true, subtree: true });
    });
  }
  var onHome = !inApp && /^\/(index\.html)?$/.test(location.pathname);
  if (onHome && L) {
    /* journées validées dans les applis : reportées dans le tableau de famille avant que la page ne le lise */
    var pend = json(AUTOK, []);
    if (Array.isArray(pend) && pend.length) {
      var F = json('fam1', null); if (!F || F.v !== 1) F = { v: 1, ts: 0, days: {} }; F.days = F.days || {};
      var cel = null, chg = false, t0 = day();
      pend.forEach(function (o) {
        if (!o || !KIDS[o.k] || !/^\d{4}-\d\d-\d\d$/.test(o.d)) return;
        var D = (F.days[o.k] = F.days[o.k] || {}); if (D[o.d]) return;
        if (o.d === t0 && o.k === kid && !cel) { cel = o.k; return }   // l'enfant qui revient voit sa fête
        D[o.d] = 1; chg = true;
      });
      if (chg) { F.ts = Date.now(); raw.set('fam1', JSON.stringify(F)) }
      raw.del(AUTOK);
      if (cel) addEventListener('DOMContentLoaded', function () {
        var c = document.querySelector('[data-k="' + cel + '"]'); if (!c) return; c.click();
        var b = document.querySelector('[data-done="' + cel + '"]:not([disabled])'); if (b) b.click();
      });
    }
    /* nouvelle version installée : la page d'accueil se recharge une fois */
    if ('serviceWorker' in navigator && navigator.serviceWorker.controller) {
      var rl = false; navigator.serviceWorker.addEventListener('controllerchange', function () { if (!rl) { rl = true; location.reload() } });
    }
    /* tracés de Hanzi (1,2 Mo) : mis en cache quand le menu de l'enfant contient l'appli */
    document.addEventListener('click', function (e) {
      if (!(e.target.closest && e.target.closest('[data-k]'))) return;
      setTimeout(function () { if (document.querySelector('a.app[href^="/apps/hanzi.html"]') && navigator.onLine) fetch('/apps/strokes.js').catch(function () {}) }, 400);
    });
  }

  /* ---------- bouton « Retour » commun à toutes les applis ----------
     Remonte d'un cran : ferme la fenêtre ouverte, sinon actionne le bouton retour de l'écran,
     sinon revient à la racine de l'onglet, puis à l'accueil de l'appli, puis au Club. */
  if (inApp) addEventListener('DOMContentLoaded', function () {
    var vis = function (e) { var r = e.getBoundingClientRect(); return r.width > 4 && r.height > 4 && getComputedStyle(e).visibility !== 'hidden' && !e.disabled };
    var all = function (sel) { return Array.prototype.filter.call(document.querySelectorAll(sel), function (e) { return vis(e) && !e.closest('#clubBack,#clubHome') }) };
    var NAV = 'nav,#tabs,[role=tablist]';
    var RE = /^[\s←‹<]*(retour|quitter|back to start|fermer|annuler|changer de mati[èe]re)/i;
    var txt = function (e) { return (e.textContent || '').trim().slice(0, 40) };
    var sig = function () {
      return location.hash + '|' + document.querySelectorAll('button,a,input,h1,h2,h3').length + '|' + all('h1,h2,h3').slice(0, 3).map(txt).join('/')
        + '|' + all('nav .on,[aria-current="page"],[aria-selected="true"]').map(txt).join('/') + '|' + all('.sheet,.modal,#modal,#repd,dialog[open]').length;
    };
    var current = function (e) { return e.classList.contains('on') || e.getAttribute('aria-current') === 'page' || e.getAttribute('aria-selected') === 'true' };
    var steps = [
      function () { return all('.sheet [data-close],#modal [data-a="close"],[data-act="repx"]')[0] },
      function () {
        return all('button,a,[role=button]').filter(function (e) {
          if (e.closest(NAV)) return false;
          return e.matches('.back,[data-act="tutback"],[data-act="quit"],[data-a="quit"]') || RE.test(e.getAttribute('aria-label') || e.textContent);
        })[0];
      },
      function () { var t = location.hash.slice(1); return /^[a-z]+$/.test(t) ? document.querySelector('#tabs button[data-t="' + t + '"]:not([aria-current="page"])') : null },
      function () {
        return all('#tabs button[data-t="accueil"],[data-act="nav"][data-v="home"],[data-go="home"],[data-act="tab"][data-k="train"],[data-view="annales"],[data-a="go"][data-s="home"]')
          .filter(function (e) { return !current(e) })[0];
      }
    ];
    var busy = false;
    function back() {
      if (busy) return; busy = true; var i = 0;
      (function next() {
        var e = null;
        for (; i < steps.length && !e; i++) { try { e = steps[i]() } catch (x) { e = null } }
        if (!e) { location.href = '/'; return }
        var before = sig(); e.click();
        setTimeout(function () { if (sig() !== before) busy = false; else next() }, 350);
      })();
    }
    /* lisibilité : corrections propres à chaque appli (contrastes, zoom, cases à cocher) */
    var FIX = {
      virgule: '.btn{background:#c8440c;box-shadow:0 4px 0 #9a3412}',
      hanzi: ':root:not([data-theme=dark]){--mute:#655c52}',
      gwg: '.t-base .tl{color:#fff}',
      brevet: '.check{display:inline-flex;align-items:center;gap:8px;min-height:44px}.check input{width:26px;height:26px}.links .btn{min-height:44px;display:inline-flex;align-items:center}'
    };
    var st = document.createElement('style');
    st.textContent = (FIX[appId] || '') + '#clubBack,#clubHome{min-height:44px;box-sizing:border-box;transition:bottom .15s}#clubBack:focus-visible,#clubHome:focus-visible{outline:3px solid #f2b100;outline-offset:2px}@media (prefers-reduced-motion:reduce){#clubBack,#clubHome{transition:none}}';
    document.head.appendChild(st);
    var mv = document.querySelector('meta[name=viewport]');
    if (mv && /user-scalable\s*=\s*no|maximum-scale/.test(mv.content)) mv.content = 'width=device-width,initial-scale=1,viewport-fit=cover';
    var hm = document.getElementById('clubHome');
    if (hm) { hm.removeAttribute('aria-label'); hm.title = 'Retour au Club des curieux'; if (hm.firstElementChild) hm.firstElementChild.setAttribute('aria-hidden', 'true') }
    var b = document.createElement('button'); b.id = 'clubBack'; b.type = 'button'; b.setAttribute('aria-label', 'Retour à l\'écran précédent');
    b.style.cssText = 'position:fixed;bottom:calc(84px + env(safe-area-inset-bottom));left:12px;z-index:2147483000;display:flex;align-items:center;gap:6px;padding:10px 15px 10px 12px;border:0;border-radius:999px;background:#1d2340;color:#fff;font:600 16px/1 system-ui,sans-serif;box-shadow:0 2px 8px rgba(0,0,0,.25);opacity:.92;cursor:pointer';
    b.innerHTML = '<span aria-hidden="true" style="color:#f2b100;font-size:20px;line-height:.7">‹</span>Retour';
    b.addEventListener('click', function (ev) { ev.stopPropagation(); back() });
    document.body.appendChild(b);
    /* les deux boutons flottants se placent là où ils recouvrent le moins de contrôles de l'appli ;
       une marge en bas de page permet toujours de dégager, en défilant, ce qu'ils couvrent */
    var sp = document.createElement('div'); sp.setAttribute('aria-hidden', 'true'); sp.style.cssText = 'height:76px;flex:none'; document.body.appendChild(sp);
    var OFF = [84, 140, 196, 252, 308, 364, 22];
    var place = function () {
      var ctl = all('button,a[href],input,select,textarea,summary,label,[role=button],[role=tab]').map(function (e) { return e.getBoundingClientRect() });
      [b, hm].forEach(function (f) {
        if (!f) return; var r = f.getBoundingClientRect(), h = r.height || 44, pick = OFF[0], best = Infinity;
        OFF.some(function (o) {
          var bot = innerHeight - o, top = bot - h, area = 0;
          if (top < innerHeight * 0.35) return false;
          ctl.forEach(function (q) { var w = Math.min(q.right, r.right) - Math.max(q.left, r.left), v = Math.min(q.bottom, bot) - Math.max(q.top, top); if (w > 2 && v > 2) area += w * v });
          if (area < best) { best = area; pick = o }
          return area === 0;
        });
        f.style.bottom = 'calc(' + pick + 'px + env(safe-area-inset-bottom))';
      });
    };
    var pt = 0, later = function () { clearTimeout(pt); pt = setTimeout(place, 250) };
    new MutationObserver(later).observe(document.body, { childList: true, subtree: true });
    addEventListener('resize', later); addEventListener('scroll', later, { passive: true, capture: true }); later();
  });

  /* ---------- 2. Claude en direct ---------- */
  var KEY = 'club-ai-key', API = 'https://api.anthropic.com/v1/messages', MAXIMG = 5;
  var MODELS = { quick: 'claude-haiku-5-5', 'default': 'claude-sonnet-5-5', complex: 'claude-opus-5-5' };
  /* versions des applis dans Claude : la correction y passe par l'abonnement (utilisées tant qu'aucune clé n'est saisie) */
  var CLAUDE = { maths: 'https://claude.ai/artifact/CvAKoJH8emXERL1MNDuDDY', premiere: 'https://claude.ai/artifact/ES6LKk6GYJyR1rHYU2jy72', copie: 'https://claude.ai/artifact/UfwC8WQUqkgW98YfLE87as' };
  var key = function () { return (raw.get(KEY) || '').trim() };
  var err = function (code, message, text) { var e = { code: code, message: String(message || code) }; if (text) e.text = text; return e };

  function viaImg(b) {
    return new Promise(function (res, rej) {
      var u = URL.createObjectURL(b), i = new Image();
      i.onload = function () { res(i) }; i.onerror = function () { URL.revokeObjectURL(u); rej(new Error('image')) }; i.src = u;
    });
  }
  /* photo -> JPEG de 2000 px au plus, orientation appliquée */
  function prep(b) {
    if (!(b instanceof Blob) || (b.type && !/^image\//.test(b.type)) || b.size > 20971520) return Promise.reject(new Error('image'));
    var load = window.createImageBitmap ? createImageBitmap(b, { imageOrientation: 'from-image' }).catch(function () { return viaImg(b) }) : viaImg(b);
    return load.then(function (src) {
      var w = src.naturalWidth || src.width, h = src.naturalHeight || src.height;
      if (!w || !h) throw new Error('image');
      var m = Math.min(1, 2000 / Math.max(w, h)), c = document.createElement('canvas');
      c.width = Math.max(1, Math.round(w * m)); c.height = Math.max(1, Math.round(h * m));
      var x = c.getContext('2d'); x.fillStyle = '#fff'; x.fillRect(0, 0, c.width, c.height); x.drawImage(src, 0, 0, c.width, c.height);
      if (src.close) src.close(); else if (src.src) URL.revokeObjectURL(src.src);
      var d = c.toDataURL('image/jpeg', 0.85).split(',')[1];
      if (!d) throw new Error('image');
      return { type: 'image', source: { type: 'base64', media_type: 'image/jpeg', data: d } };
    });
  }

  function parseJSON(t) {
    t = String(t).trim();
    try { return { v: JSON.parse(t) } } catch (e) {}
    var f = t.match(/```(?:json)?\s*([\s\S]*?)```/);
    if (f) try { return { v: JSON.parse(f[1].trim()) } } catch (e) {}
    var a = t.search(/[{[]/), z = Math.max(t.lastIndexOf('}'), t.lastIndexOf(']'));
    if (a >= 0 && z > a) try { return { v: JSON.parse(t.slice(a, z + 1)) } } catch (e) {}
    return null;
  }

  async function run(input, o, json) {
    if (o == null) o = {};
    if (typeof o !== 'object' || Array.isArray(o) || o instanceof Blob) throw err('invalid_request', 'options doit être un objet');
    var k = key();
    if (!k) throw err('not_granted', 'Aucune clé API sur cet appareil');
    var aborted = function () { return !!(o.signal && o.signal.aborted) };
    if (aborted()) throw err('cancelled', 'annulé');
    var msgs = [];
    if (typeof input === 'string') { if (!input.trim()) throw err('invalid_request', 'input vide'); msgs.push({ role: 'user', content: input }) }
    else if (Array.isArray(input) && input.length) {
      input.forEach(function (t) {
        if (!t || (t.role !== 'user' && t.role !== 'assistant') || typeof t.content !== 'string' || !t.content) throw err('invalid_request', 'tour invalide');
        var l = msgs[msgs.length - 1];
        if (l && l.role === t.role) l.content += '\n\n' + t.content; else msgs.push({ role: t.role, content: t.content });
      });
      if (msgs[0].role !== 'user' || msgs[msgs.length - 1].role !== 'user') throw err('invalid_request', 'la conversation doit commencer et finir par un tour user');
    } else throw err('invalid_request', 'input invalide');

    var imgs = o.images ? (o.images instanceof Blob ? [o.images] : Array.prototype.slice.call(o.images)) : [];
    if (imgs.length > MAXIMG) throw err('image_rejected', 'trop de photos');
    if (imgs.length) {
      var blocks = [];
      for (var i = 0; i < imgs.length; i++) { try { blocks.push(await prep(imgs[i])) } catch (e) { throw err('image_rejected', 'photo illisible') } }
      if (aborted()) throw err('cancelled', 'annulé');
      var last = msgs[msgs.length - 1];
      last.content = blocks.concat([{ type: 'text', text: last.content }]);
    }

    var tier = MODELS[o.modelTier] ? o.modelTier : 'default';
    var tiers = tier === 'complex' ? ['complex', 'default'] : [tier];
    var sys = 'Tu réponds dans une appli de révision scolaire française, utilisée par un élève. Les consignes et les données utiles sont dans le message.'
      + (json ? ' Ta réponse est lue par un programme : réponds uniquement avec la valeur JSON demandée, sans texte avant ni après et sans bloc de code.' : '');
    var res = null, used = tier;
    for (var n = 0; n < tiers.length; n++) {
      used = tiers[n];
      try {
        res = await fetch(API, {
          method: 'POST', signal: o.signal,
          headers: { 'content-type': 'application/json', 'x-api-key': k, 'anthropic-version': '2023-06-01', 'anthropic-dangerous-direct-browser-access': 'true' },
          body: JSON.stringify({ model: MODELS[used], max_tokens: used === 'quick' ? 4096 : 16000, stream: true, system: sys, messages: msgs })
        });
      } catch (e) { throw err(aborted() ? 'cancelled' : 'upstream_error', e && e.message) }
      if (res.ok) break;
      var j = null; try { j = await res.json() } catch (e) {}
      var msg = (j && j.error && j.error.message) || ('HTTP ' + res.status), st = res.status;
      if (st === 404 && n < tiers.length - 1) continue;
      throw err(st === 401 || st === 403 ? 'not_granted' : st === 429 ? 'rate_limited' : st === 413 ? 'prompt_too_large'
        : st === 400 && /credit|billing/i.test(msg) ? 'sampling_disabled' : st === 400 && /image/i.test(msg) ? 'image_rejected'
        : st === 400 ? 'invalid_request' : 'upstream_error', msg);
    }

    var text = '', sent = '', stop = null;
    try {
      var rd = res.body.getReader(), dec = new TextDecoder(), buf = '';
      for (;;) {
        var x = await rd.read(); if (x.done) break;
        buf += dec.decode(x.value, { stream: true });
        var p;
        while ((p = buf.indexOf('\n')) >= 0) {
          var line = buf.slice(0, p).replace(/\r$/, ''); buf = buf.slice(p + 1);
          if (line.indexOf('data:') !== 0) continue;
          var ev; try { ev = JSON.parse(line.slice(5)) } catch (e) { continue }
          if (ev.type === 'content_block_delta' && ev.delta && ev.delta.type === 'text_delta' && ev.delta.text) {
            text += ev.delta.text;
            if (typeof o.onText === 'function' && text.trim() && !aborted()) {
              var d = text.slice(sent.length); sent = text;
              try { o.onText({ text: text, delta: d }) } catch (e) { console.error(e) }
            }
          } else if (ev.type === 'message_delta' && ev.delta && ev.delta.stop_reason) stop = ev.delta.stop_reason;
          else if (ev.type === 'error') throw err(ev.error && ev.error.type === 'rate_limit_error' ? 'rate_limited' : 'upstream_error', ev.error && ev.error.message, text);
        }
      }
    } catch (e) {
      if (e && e.code) throw e;
      throw err(aborted() ? 'cancelled' : 'upstream_error', e && e.message, text);
    }
    if (stop === 'refusal') throw err('refused', 'demande refusée');
    if (!text.trim()) throw err('empty_completion', 'réponse vide');
    var truncated = stop === 'max_tokens';
    if (!json) return { text: text, truncated: truncated, modelTierApplied: used };
    if (truncated) throw err('invalid_json', 'réponse coupée avant la fin', text);
    var r = parseJSON(text);
    if (!r) throw err('invalid_json', 'pas de JSON lisible dans la réponse', text);
    return r.v;
  }

  var sample = function (input, o) { return run(input, o, false) };
  sample.json = function (input, o) { return run(input, o, true) };
  sample.limits = function () {
    return Promise.resolve({
      maxPromptBytes: 262144, modelTiers: ['default', 'complex', 'quick'],
      images: { maxCount: MAXIMG, maxInputBytes: 20971520, mediaTypes: ['image/jpeg', 'image/png', 'image/webp', 'image/gif'] }
    });
  };
  Object.freeze(sample);

  /* même interface que dans Claude : les applis fonctionnent sans modification */
  if (!window.claude) {
    window.claude = { use: function (name) { return new Promise(function (res) { setTimeout(function () { res(name === 'sample' && key() ? sample : null) }, 0) }) } };
  }

  /* ---------- réglages parents (page d'accueil) ---------- */
  var FIELD = 'font:inherit;font-size:16px;border:2px solid var(--line);border-radius:12px;padding:10px 12px;width:100%;min-height:48px';
  /* sauvegarde globale : toutes les progressions de l'appareil dans un fichier (la clé API n'y figure pas) */
  var BKTS = 'club-backup-ts', SEP = 'display:flex;flex-direction:column;gap:10px;margin-top:6px;padding-top:14px;border-top:2px solid var(--line)';
  function exportData() {
    var o = {}; for (var i = 0; i < L.length; i++) { var k = L.key(i); if (k !== KEY && k !== AUTOK) o[k] = raw.get(k) }
    return JSON.stringify({ club: 1, date: new Date().toISOString(), keys: o });
  }
  function checkData(txt) { var x = JSON.parse(txt); if (!x || x.club !== 1 || !x.keys || typeof x.keys !== 'object') throw new Error('format'); return x }
  function importData(txt) {
    var x = checkData(txt), ks = [], n = 0; for (var i = 0; i < L.length; i++) ks.push(L.key(i));
    ks.forEach(function (k) { if (k !== KEY) raw.del(k) });
    Object.keys(x.keys).forEach(function (k) { if (k !== KEY && typeof x.keys[k] === 'string') { raw.set(k, x.keys[k]); n++ } });
    return n;
  }
  var frDate = function (iso) { try { return new Date(iso).toLocaleDateString('fr-FR', { day: 'numeric', month: 'long', year: 'numeric' }) } catch (e) { return '' } };
  function saveHTML() {
    var ts = raw.get(BKTS);
    return '<div id="clubSave" style="' + SEP + '"><span class="lb" style="font-weight:700;font-size:15px">Sauvegarde des progressions</span>'
      + '<p class="mut" id="clubSaveSt" role="status">' + (ts ? 'Dernière sauvegarde : ' + frDate(ts) + '.' : 'Aucune sauvegarde faite depuis cette tablette.') + '</p>'
      + '<button class="btn ghost" type="button" data-club-save="out">Télécharger la sauvegarde</button>'
      + (canSend() ? '<button class="btn ghost" type="button" data-club-save="share">Envoyer la sauvegarde (mail, Drive…)</button>' : '')
      + '<label class="btn ghost" style="position:relative;display:flex;align-items:center;justify-content:center;cursor:pointer">Restaurer une sauvegarde<input type="file" id="clubSaveIn" accept="application/json,.json" aria-label="Choisir un fichier de sauvegarde" style="position:absolute;inset:0;width:100%;height:100%;opacity:0;cursor:pointer"></label>'
      + '<p class="mut">Le fichier contient les progressions des quatre enfants et le tableau de famille. Range-le hors de la tablette : mail, Drive ou clé USB.</p></div>';
  }
  /* envoi par la feuille de partage : proposé sur tablette et téléphone seulement (sur ordinateur, le téléchargement suffit) */
  var saveFile = function (txt, name) { try { return new File([txt], name, { type: 'application/json' }) } catch (x) { return null } };
  function canSend() { try { var f = saveFile('{}', 'x.json'); return !!(f && navigator.maxTouchPoints > 0 && navigator.canShare && navigator.canShare({ files: [f] })) } catch (x) { return false } }
  var pendingRestore = null;
  document.addEventListener('click', async function (e) {
    var b = e.target.closest && e.target.closest('[data-club-save]'); if (!b) return;
    var say = function (t) { var s = document.getElementById('clubSaveSt'); if (s) s.textContent = t };
    var a = b.dataset.clubSave;
    if (a === 'out' || a === 'share') {
      var name = 'club-sauvegarde-' + day() + '.json', txt = exportData();
      var mark = function (how) { var now = new Date().toISOString(); raw.set(BKTS, now); say('Sauvegarde ' + how + ' le ' + frDate(now) + ' : fichier ' + name + '.') };
      if (a === 'share') {
        try { await navigator.share({ files: [saveFile(txt, name)], title: 'Sauvegarde du Club des curieux' }); mark('envoyée') }
        catch (x) { if (!x || x.name !== 'AbortError') say('L\'envoi a échoué : utilise « Télécharger la sauvegarde ».') }
        return;
      }
      var u = URL.createObjectURL(new Blob([txt], { type: 'application/json' })), l = document.createElement('a');
      l.href = u; l.download = name; document.body.appendChild(l); l.click(); l.remove(); setTimeout(function () { URL.revokeObjectURL(u) }, 4000);
      mark('téléchargée (dossier Téléchargements)');
    } else if (a === 'yes' && pendingRestore) {
      try { importData(pendingRestore); pendingRestore = null; say('Progressions restaurées. La page se recharge…'); setTimeout(function () { location.reload() }, 900) }
      catch (x) { say('La restauration a échoué : le fichier est illisible.') }
    } else if (a === 'no') { pendingRestore = null; var box = document.getElementById('clubSave'); if (box) box.outerHTML = saveHTML() }
  });
  document.addEventListener('change', function (e) {
    if (!e.target || e.target.id !== 'clubSaveIn' || !e.target.files[0]) return;
    var s = document.getElementById('clubSaveSt'), rd = new FileReader();
    rd.onload = function () {
      try {
        var x = checkData(String(rd.result)); pendingRestore = String(rd.result); s.textContent = '';
        s.appendChild(document.createTextNode('Remplacer toutes les progressions de cette tablette par celles du ' + frDate(x.date) + ' ? '));
        [['yes', 'Oui, restaurer'], ['no', 'Annuler']].forEach(function (p) { var bt = document.createElement('button'); bt.type = 'button'; bt.className = 'btn ghost'; bt.dataset.clubSave = p[0]; bt.textContent = p[1]; bt.style.marginTop = '8px'; s.appendChild(bt) });
      } catch (x) { s.textContent = 'Ce fichier n\'est pas une sauvegarde du Club.' }
    };
    rd.readAsText(e.target.files[0]); e.target.value = '';
  });

  function settingsHTML() {
    var on = !!key();
    return '<div style="' + SEP + '"><a class="btn ghost" href="/parents.html" style="display:flex;align-items:center;justify-content:center;text-decoration:none">Voir le suivi des enfants</a></div>'
      + saveHTML() + '<div id="clubAI" style="display:flex;flex-direction:column;gap:10px;margin-top:6px;padding-top:14px;border-top:2px solid var(--line)">'
      + '<label class="lb" for="clubKey">Correction par Claude dans l\'appli (facultatif)</label>'
      + '<p class="mut" id="clubAIst" role="status">' + (on ? '✓ Clé enregistrée : la correction se fait dans l\'appli.' : 'Sans clé : la correction des copies s\'ouvre dans Claude, avec l\'abonnement.') + '</p>'
      + '<input id="clubKey" type="password" autocomplete="off" autocapitalize="off" spellcheck="false" placeholder="' + (on ? 'Coller une nouvelle clé pour la remplacer' : 'Coller ici la clé API Anthropic (sk-ant-…)') + '" style="' + FIELD + '">'
      + '<button class="btn ghost" type="button" data-club-ai="save">' + (on ? 'Tester la clé' : 'Enregistrer et tester') + '</button>'
      + (on ? '<button class="btn ghost" type="button" data-club-ai="del">Supprimer la clé de cet appareil</button>' : '')
      + '<p class="mut">Avec une clé API Anthropic (console.anthropic.com, compte séparé de l\'abonnement, payé à l\'usage), les copies en photo, les exercices inédits et le tuteur fonctionnent sans quitter l\'appli. La clé reste sur cet appareil.</p></div>';
  }
  var FR = {
    not_granted: 'Clé refusée par Anthropic : vérifie qu\'elle est complète et toujours active.',
    sampling_disabled: 'Clé valide, mais le crédit du compte Anthropic est épuisé.',
    rate_limited: 'Clé valide, mais la limite d\'usage est atteinte pour le moment. Réessaie plus tard.',
    upstream_error: 'Impossible de joindre Claude. Vérifie la connexion internet, puis réessaie.'
  };
  async function test() {
    try { await run('Réponds seulement : OK', { modelTier: 'quick', cache: false }) }
    catch (e) { return { ok: false, msg: FR[e.code] || ('Le test a échoué (' + e.message + ').') } }
    try { await run('Réponds seulement : OK', { modelTier: 'complex', cache: false }) }
    catch (e) { return { ok: false, msg: FR[e.code] || ('La clé fonctionne, mais pas le modèle de correction (' + e.message + ').') } }
    return { ok: true, msg: '✓ Clé valide : la correction se fait maintenant dans l\'appli.' };
  }
  document.addEventListener('click', async function (e) {
    var b = e.target.closest && e.target.closest('[data-club-ai]'); if (!b) return;
    var box = document.getElementById('clubAI'), inp = document.getElementById('clubKey');
    var say = function (t) { var s = document.getElementById('clubAIst'); if (s) s.textContent = t };
    if (b.dataset.clubAi === 'del') { raw.del(KEY); box.outerHTML = settingsHTML(); say('Clé supprimée : la correction des copies s\'ouvre de nouveau dans Claude.'); return }
    var v = (inp.value || '').replace(/\s+/g, '');
    if (v) {
      if (v.indexOf('sk-ant-') !== 0) return say('Cela ne ressemble pas à une clé Anthropic : elle commence par « sk-ant- ».');
      if (!raw.set(KEY, v)) return say('Impossible d\'enregistrer la clé sur cet appareil.');
    } else if (!key()) return say('Colle d\'abord la clé dans le champ.');
    b.disabled = true; say('Test en cours…');
    var r = await test();
    box.outerHTML = settingsHTML(); say(r.msg);
  });

  window.clubAI = {
    on: function () { return !!key() }, settingsHTML: settingsHTML, claude: CLAUDE, exportData: exportData, importData: importData,
    /* lien d'une appli dans le menu d'un enfant : « Ma copie en photo » s'ouvre dans Claude tant qu'il n'y a pas de clé */
    link: function (a, k) {
      if (a[2] === '/apps/copie.html' && !key()) return 'href="' + CLAUDE.copie + '" target="_blank" rel="noopener"';
      return 'href="' + a[2] + '?k=' + k.id + '"';
    }
  };

  /* ---------- 6. voix de synthèse plus fiable sur Android ----------
     Sur Chrome Android (tablette Lenovo notamment), une phrase lancée juste après speechSynthesis.cancel()
     est souvent ignorée, la synthèse peut rester bloquée en pause, et une voix doit parfois être choisie
     explicitement. On corrige ces trois points pour toutes les applis, et on prévient si aucun son ne part. */
  try {
    var SS = window.speechSynthesis, SP = SS && Object.getPrototypeOf(SS);
    if (SP && SP.speak && !SP.__club) {
      var speak0 = SP.speak, cancel0 = SP.cancel, lastCancel = 0, ttsOk = false, warned = false;
      SP.__club = 1;
      SP.cancel = function () { lastCancel = Date.now(); try { return cancel0.call(this) } catch (e) {} };
      SP.speak = function (u) {
        var self = this, t0 = Date.now(), started = false;
        try { self.resume() } catch (e) {}
        try {
          if (u && !u.voice) {
            var want = String(u.lang || document.documentElement.lang || 'fr').toLowerCase().replace('_', '-');
            var vs = (self.getVoices() || []).filter(function (v) { return v && v.lang });
            var norm = function (v) { return v.lang.toLowerCase().replace('_', '-') };
            var v = vs.filter(function (x) { return norm(x) === want && x.localService })[0] || vs.filter(function (x) { return norm(x) === want })[0] ||
              vs.filter(function (x) { return norm(x).slice(0, 2) === want.slice(0, 2) })[0];
            if (v) { try { u.voice = v; u.lang = v.lang } catch (e) {} }
          }
          u.addEventListener('start', function () { started = true; ttsOk = true });
        } catch (e) {}
        var go = function () {
          try { speak0.call(self, u) } catch (e) {}
          setTimeout(function () {
            if (started || ttsOk || warned || lastCancel > t0) return;
            warned = true;
            toast('Pas de son ? Monte le volume « Multimédia » de la tablette, puis vérifie Paramètres › Accessibilité › Synthèse vocale : moteur Google, avec les voix français et anglais installées.');
          }, 3500);
        };
        if (Date.now() - lastCancel < 150) setTimeout(go, 150); else go();
      };
    }
  } catch (e) {}
})();
