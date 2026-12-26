#!/usr/bin/env python3
"""Tests du site « Le Club des curieux ». À lancer depuis la racine du dépôt, avant chaque publication :

    python3 outils/tests/test_site.py            # tout
    python3 outils/tests/test_site.py retour sw  # seulement les groupes nommés

Besoin : Python 3, `pip install playwright`, et Chrome (ou `playwright install chromium`).
Le script sert le dépôt sur un port local, pilote un vrai navigateur et s'arrête avec un code d'erreur si un contrôle échoue.
Claude n'est jamais appelé : ses réponses sont simulées.
"""
import sys, os, json, re, io, base64, time, tempfile, threading, functools, datetime, http.server, socketserver, traceback
from playwright.sync_api import sync_playwright

ROOT = os.path.abspath(os.path.join(os.path.dirname(__file__), '..', '..'))
ONLY = [a for a in sys.argv[1:] if not a.startswith('-')]
CHROME = os.environ.get('CLUB_CHROME') or next((p for p in ('/usr/bin/google-chrome', '/usr/bin/chromium', '/usr/bin/chromium-browser') if os.path.exists(p)), None)
APPS = ['maths', 'premiere', 'calcul', 'virgule', 'gwg', 'hanzi', 'brevet', 'nsi', 'copie']
RES = []

class Quiet(http.server.SimpleHTTPRequestHandler):
    def log_message(self, *a): pass
class Srv(socketserver.ThreadingMixIn, http.server.HTTPServer):
    daemon_threads = True; allow_reuse_address = True
srv = Srv(('127.0.0.1', 0), functools.partial(Quiet, directory=ROOT))
threading.Thread(target=srv.serve_forever, daemon=True).start()
B = 'http://localhost:%d' % srv.server_address[1]

def check(name, ok, detail=''):
    RES.append((bool(ok), name, str(detail)[:300]))
    print(('  ok   ' if ok else '  ÉCHEC ') + name + ('' if ok else '  →  ' + str(detail)[:300]))
def group(name):
    def deco(fn):
        fn.group = name; GROUPS.append(fn); return fn
    return deco
GROUPS = []
TODAY = datetime.date.today().isoformat()

# ---------- aides ----------
def new(br, vp=(820, 1180), sw=False, mock=None):
    ctx = br.new_context(viewport={'width': vp[0], 'height': vp[1]}, service_workers='allow' if sw else 'block', accept_downloads=True)
    if mock: ctx.route('https://api.anthropic.com/**', mock)
    pg = ctx.new_page(); pg.set_default_timeout(5000); pg.errs = []
    pg.on('pageerror', lambda e: pg.errs.append(str(e)[:200]))
    return ctx, pg
def app(pg, name, kid='paul', hash_=''):
    pg.goto('%s/apps/%s.html%s%s' % (B, name, '?k=' + kid if kid else '', hash_)); pg.wait_for_timeout(700)
    if name in ('maths', 'premiere') and pg.locator('[data-act="setsubj"]').count() and not pg.locator('#tabs button[aria-current="page"]').count():
        pg.locator('[data-act="setsubj"]').first.click(); pg.wait_for_timeout(300)
        if hash_: pg.locator('#tabs button[data-t="%s"]' % hash_[1:]).click(); pg.wait_for_timeout(300)
def click(pg, sel, i=0, wait=400): pg.locator(sel).nth(i).click(); pg.wait_for_timeout(wait)
def rawls(pg, k): return pg.evaluate("k=>Storage.prototype.getItem.call ? (function(){try{return window.__g?window.__g(k):localStorage.getItem(k)}catch(e){return null}})() : null", k)
def keys(pg): return pg.evaluate("Object.keys(localStorage).sort()")
def where(pg):
    return pg.evaluate("""()=>{const v=e=>e.getBoundingClientRect().width>4;const h=[...document.querySelectorAll('h1,h2,h3')].filter(v).map(e=>e.textContent.trim().replace(/\\s+/g,' ').slice(0,26))[0]||'';return location.pathname.replace('/apps/','').replace('.html','')+location.hash+' ['+h+']'}""")
def back(pg, n=1):
    out = []
    for _ in range(n):
        pg.click('#clubBack'); pg.wait_for_timeout(1300); out.append(where(pg))
    return out
CONTRAST = """(sel)=>{const e=document.querySelector(sel);if(!e)return null;const lum=c=>{const m=c.match(/[\\d.]+/g).map(Number);const f=x=>{x/=255;return x<=.03928?x/12.92:Math.pow((x+.055)/1.055,2.4)};return .2126*f(m[0])+.7152*f(m[1])+.0722*f(m[2])};
 let b=e,bg=null;while(b){const c=getComputedStyle(b).backgroundColor;if(c&&!/rgba\\(0, 0, 0, 0\\)|transparent/.test(c)){bg=c;break}b=b.parentElement}
 const a=lum(getComputedStyle(e).color),z=lum(bg||'rgb(255,255,255)');return Math.round((Math.max(a,z)+.05)/(Math.min(a,z)+.05)*100)/100}"""

def sse(text, stop='end_turn'):
    ev = [{'type': 'message_start', 'message': {}}]
    ev += [{'type': 'content_block_delta', 'index': 0, 'delta': {'type': 'text_delta', 'text': text[i:i + 40]}} for i in range(0, len(text), 40)]
    ev += [{'type': 'message_delta', 'delta': {'stop_reason': stop}}, {'type': 'message_stop'}]
    return ''.join('event: %s\ndata: %s\n\n' % (e['type'], json.dumps(e, ensure_ascii=False)) for e in ev)
REQS = []
def mock(route):
    r = route.request
    if r.method == 'OPTIONS': return route.fulfill(status=204, headers={'access-control-allow-origin': '*', 'access-control-allow-headers': '*'})
    body = json.loads(r.post_data); REQS.append((dict(r.headers), body))
    last = body['messages'][-1]['content']; txt = last if isinstance(last, str) else last[-1]['text']
    if 'Réponds seulement : OK' in txt: out = 'OK'
    elif '"lisible"' in txt: out = json.dumps({'lisible': True, 'note': '14/20', 'resume': 'Bon travail <b>dans</b> l\'ensemble.', 'points_forts': ['Méthode claire'], 'erreurs': [{'ou': 'Exercice 1', 'extrait': 'x=2', 'probleme': 'Pas de vérification', 'correction': 'Vérifie'}], 'priorites': ['Vérifie'], 'a_refaire': 'Résous 3x-1=8.'}, ensure_ascii=False)
    else: out = 'Où bloques-tu ?'
    route.fulfill(status=200, headers={'access-control-allow-origin': '*', 'content-type': 'text/event-stream'}, body=sse(out))
def photo():
    # petite image PNG valide (1×1), suffisante pour le parcours
    p = os.path.join(tempfile.gettempdir(), 'club-test-copie.png')
    open(p, 'wb').write(base64.b64decode('iVBORw0KGgoAAAANSUhEUgAAAAEAAAABCAYAAAAfFcSJAAAADUlEQVR42mP8z8BQDwAEhQGAhKmMIQAAAABJRU5ErkJggg=='))
    return p

# ---------- groupes ----------
@group('fichiers')
def t_fichiers(br):
    sw = open(os.path.join(ROOT, 'sw.js'), encoding='utf-8').read()
    import subprocess
    r = subprocess.run([sys.executable, os.path.join(ROOT, 'outils', 'construire.py'), ROOT, '--verifier'], capture_output=True, text=True)
    check('sw.js est à jour avec les fichiers du site (sinon la tablette ne verrait pas la mise à jour)', r.returncode == 0, (r.stdout + r.stderr).strip()[-200:])
    pre = json.loads(re.search(r'PRE=(\[.*?\]);', sw).group(1))
    miss = [f for f in pre if f != '/' and not os.path.exists(os.path.join(ROOT, f.lstrip('/')))]
    check('tous les fichiers du cache existent (%d)' % len(pre), not miss, miss)
    check('les tracés de Hanzi et Python ne sont pas dans le cache d\'installation', not [f for f in pre if 'strokes' in f or 'pyodide' in f])
    idx = open(os.path.join(ROOT, 'index.html'), encoding='utf-8').read()
    check('index.html commence par <!DOCTYPE html>, une seule balise <html>', idx.startswith('<!DOCTYPE html>') and len(re.findall(r'<html', idx, re.I)) == 1)
    man = json.load(open(os.path.join(ROOT, 'manifest.json'), encoding='utf-8'))
    check('manifest : nom, affichage, 3 icônes présentes', man.get('name') and man.get('display') == 'standalone' and len(man['icons']) == 3 and all(os.path.exists(os.path.join(ROOT, i['src'].lstrip('/'))) for i in man['icons']))
    pages = ['index.html', 'parents.html'] + ['apps/%s.html' % a for a in APPS]
    check('club.js chargé dans les %d pages' % len(pages), all('<script src="/club.js"></script>' in open(os.path.join(ROOT, p), encoding='utf-8').read() for p in pages))

@group('enfants')
def t_enfants(br):
    ctx, pg = new(br)
    pg.goto(B + '/'); pg.click('[data-k="paul"]')
    hrefs = pg.eval_on_selector_all('a.app', 'a=>a.map(x=>x.getAttribute("href"))')
    check('menu de Paul : chaque appli du site porte ?k=paul', all(h.endswith('?k=paul') for h in hrefs if h.startswith('/apps/')) and len(hrefs) == 6, hrefs)
    bad = []
    for a in APPS:
        app(pg, a, 'paul')
        if 'Paul' not in pg.inner_text('#clubHome') or pg.errs: bad.append((a, pg.inner_text('#clubHome'), pg.errs[:2])); pg.errs.clear()
    check('les 9 applis s\'ouvrent pour Paul sans erreur, bouton « Club · Paul »', not bad, bad)
    app(pg, 'calcul', 'paul'); pg.evaluate("localStorage.setItem('t-test','paul')")
    app(pg, 'calcul', 'thais'); v1 = pg.evaluate("localStorage.getItem('t-test')"); pg.evaluate("localStorage.setItem('t-test','thais')")
    app(pg, 'calcul', 'paul'); v2 = pg.evaluate("localStorage.getItem('t-test')")
    check('Thaïs ne lit pas la sauvegarde de Paul, Paul retrouve la sienne', v1 is None and v2 == 'paul', (v1, v2))
    pg.goto(B + '/'); pg.evaluate("localStorage.setItem('zz-legacy','ancien')")
    app(pg, 'brevet', 'brune'); a1 = pg.evaluate("localStorage.getItem('zz-legacy')")
    app(pg, 'calcul', 'brune'); a2 = pg.evaluate("localStorage.getItem('zz-legacy')")
    check('ancienne sauvegarde : reprise par Brune dans Brevet seulement', a1 == 'ancien' and a2 is None, (a1, a2))
    pg.goto(B + '/'); check('page d\'accueil : pas de bouton Retour, tableau de famille lisible, aucune erreur', pg.locator('#clubBack').count() == 0 and pg.locator('[data-k]').count() == 4 and not pg.errs, pg.errs)
    ctx.close()

@group('entree')
def t_entree(br):
    ctx, pg = new(br)
    exp = {'paul': 0, 'thais': 2, 'brune': 3, 'gaspard': 3}; got = {}
    for k in exp:
        app(pg, 'virgule', k)
        st = pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('virgule.v1')||'{}'),p=(d.profiles||[])[0]||{};return {n:(d.profiles||[]).length,name:p.name,placed:p.placed,auto:p.auto,form:!!document.querySelector('#newp'),txt:document.body.innerText}})()")
        lv = pg.eval_on_selector_all('.dom .seg', 'a=>a.slice(0,4).map(x=>x.querySelector("i").style.width!=="0%")')
        got[k] = (st['n'], st['name'], st['placed'], st['form'], 'Test de départ' in st['txt'], 'Séance du jour' in st['txt'], sum(lv))
    names = {'paul': 'Paul', 'thais': 'Thaïs', 'brune': 'Brune', 'gaspard': 'Gaspard'}
    check('Virgule : profil créé au prénom, sans formulaire ni test, séance proposée', all(g[0] == 1 and g[1] == names[k] and g[2] and not g[3] and not g[4] and g[5] for k, g in got.items()), got)
    check('Virgule : niveaux tenus pour connus selon la classe (6e:0, 4e:2, 3e:3, 1re:3)', all(got[k][6] == exp[k] for k in exp), {k: got[k][6] for k in got})
    # profil placé « niveau moyen » avant ce réglage, sans aucune réponse : recalé sur la classe
    app(pg, 'virgule', 'paul'); pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('virgule.v1'));const p=d.profiles[0];delete p.auto;p.placed=true;p.sk={x:{b:2,st:0,due:1,n:0,ok:0,seen:[]}};localStorage.setItem('virgule.v1',JSON.stringify(d))})()")
    app(pg, 'virgule', 'paul'); r1 = pg.evaluate("(()=>{const p=JSON.parse(localStorage.getItem('virgule.v1')).profiles[0];return [p.auto,Object.keys(p.sk).length]})()")
    pg.evaluate("(()=>{const d=JSON.parse(localStorage.getItem('virgule.v1'));const p=d.profiles[0];delete p.auto;p.xp=50;p.sk={x:{b:2,st:0,due:1,n:0,ok:0,seen:[]}};localStorage.setItem('virgule.v1',JSON.stringify(d))})()")
    app(pg, 'virgule', 'paul'); r2 = pg.evaluate("(()=>{const p=JSON.parse(localStorage.getItem('virgule.v1')).profiles[0];return [p.auto||null,Object.keys(p.sk).length]})()")
    check('Virgule : un profil sans réponse est recalé, un profil qui a travaillé ne l\'est pas', r1 == ['auto:', 0] and r2 == [None, 1], (r1, r2))
    click(pg, '[data-a="session"]'); check('Virgule : la séance démarre', 'Quitter' in pg.content() and not pg.errs, pg.errs)
    pg.goto('%s/apps/maths.html?k=paul' % B); pg.wait_for_timeout(700)
    check('Prépa Maths : classe de Paul présélectionnée (Sixième), pas d\'écran de choix', pg.locator('#tabs button[aria-current="page"]').count() == 1 and 'Sixième' in pg.inner_text('[data-act="subj"]'), pg.inner_text('body')[:80])
    pg.goto('%s/apps/maths.html?k=thais' % B); pg.wait_for_timeout(700); check('Prépa Maths : Quatrième pour Thaïs', 'Quatrième' in pg.inner_text('[data-act="subj"]'))
    pg.goto('%s/apps/premiere.html?k=gaspard' % B); pg.wait_for_timeout(700); check('Prépa Première : le choix de la matière reste proposé', pg.locator('[data-act="setsubj"]').count() >= 2)
    app(pg, 'gwg', 'paul'); l1 = pg.inner_text('[data-act="lang"]'); app(pg, 'gwg', 'gaspard'); l2 = pg.inner_text('[data-act="lang"]')
    check('Go Went Gone : français par défaut au collège (Paul), anglais au lycée (Gaspard)', l1.strip() == 'EN' and l2.strip() == 'FR', (l1, l2))
    ctx.close()

@group('retour')
def t_retour(br):
    ctx, pg = new(br)
    app(pg, 'maths'); click(pg, '#tabs button[data-t="cours"]'); click(pg, '[data-act="chap"]'); r = back(pg, 3)
    check('Prépa Maths : chapitre → Cours → Aujourd\'hui → Club', r[0].startswith('maths#cours [Cours') and r[1].startswith('maths#accueil') and r[2].startswith('/ ['), r)
    app(pg, 'maths'); click(pg, '[data-act="subj"]'); r = back(pg, 1); check('Prépa Maths : sortie de « Quelle classe ? »', r[0].startswith('maths#accueil [Séance'), r)
    app(pg, 'calcul'); click(pg, '[data-act="nav"][data-v="lessons"]'); click(pg, '[data-act="lesson"]'); r = back(pg, 3)
    check('Calcul Éclair : astuce → Astuces → Accueil → Club', 'Astuces de calcul' in r[0] and 'Calcul Éclair' in r[1] and r[2].startswith('/ ['), r)
    app(pg, 'virgule'); click(pg, '[data-a="go"][data-s="map"]'); click(pg, '[data-a="skill"]'); r = back(pg, 3)
    check('Virgule : notion → Notions → accueil → Club', 'Les notions' in r[0] and 'Séance du jour' in r[1] and r[2].startswith('/ ['), r)
    app(pg, 'gwg'); click(pg, '[data-act="tab"][data-k="verbs"]'); r = back(pg, 2); check('Go Went Gone : Verbes → accueil → Club', r[0].startswith('gwg#train') and r[1].startswith('/ ['), r)
    app(pg, 'hanzi', 'brune'); click(pg, '[data-go="list"]'); click(pg, '[data-card]'); r = back(pg, 3); check('Hanzi : carte → Cartes → Réviser → Club', r[2].startswith('/ ['), r)
    app(pg, 'brevet', 'brune'); click(pg, '[data-view="qcm"]'); click(pg, '.subj')
    ok = pg.locator('[data-act="home"]').count() == 1; r = back(pg, 3)
    check('Brevet : sortie d\'un QCM en cours, puis Annales, puis Club', ok and pg.url.rstrip('/') == B and r[1].startswith('brevet#annales'), r)
    for a in ('nsi', 'copie'):
        app(pg, a); r = back(pg, 1); check('%s : Retour ramène au Club' % a, r[0].startswith('/ ['), r)
    check('aucune erreur pendant les retours', not pg.errs, pg.errs)
    # boutons flottants : taille et recouvrement
    small, cover, partial = [], [], []
    OVER = """()=>{const v=e=>{const r=e.getBoundingClientRect();return r.width>4&&r.height>4&&getComputedStyle(e).visibility!=='hidden'};const els=[...document.querySelectorAll('button,a[href],input,select,textarea,summary')].filter(v);
      return ['clubBack','clubHome'].map(id=>{const b=document.getElementById(id),r=b.getBoundingClientRect();return {h:Math.round(r.height),room:document.documentElement.scrollHeight-innerHeight,hit:els.filter(e=>e!==b&&!b.contains(e)&&!e.closest('#clubBack,#clubHome')).filter(e=>{const q=e.getBoundingClientRect();return q.left<r.right-2&&q.right>r.left+2&&q.top<r.bottom-2&&q.bottom>r.top+2}).map(e=>(e.textContent||'').trim().slice(0,14))}})}"""
    for vp in ((820, 1180), (1180, 820), (390, 780)):
        c2, p2 = new(br, vp)
        for a in APPS:
            app(p2, a, 'brune'); p2.wait_for_timeout(700)
            for f in p2.evaluate(OVER):
                if f['h'] < 44: small.append((a, vp, f['h']))
                if len(f['hit']) > (2 if vp[0] < 500 else 1) or (f['hit'] and f['room'] < 60): cover.append((a, vp, f['hit'], f['room']))
                if f['hit']: partial.append((a, vp))
        c2.close()
    check('boutons Retour et Club : au moins 44 px de haut partout', not small, small[:4])
    check('boutons Retour et Club : au plus un contrôle recouvert sur tablette, toujours dégageable en défilant (%d cas sur %d)' % (len(partial), 3 * len(APPS) * 2), not cover, cover[:6])
    ctx.close()

@group('lisibilite')
def t_lisibilite(br):
    ctx, pg = new(br)
    app(pg, 'virgule'); c = pg.evaluate(CONTRAST, '[data-a="session"]'); check('Virgule : contraste du bouton « Commencer » ≥ 4,5', c and c >= 4.5, c)
    app(pg, 'hanzi', 'brune'); c = pg.evaluate(CONTRAST, '.mute'); check('Hanzi : contraste du texte secondaire ≥ 4,5', c and c >= 4.5, c)
    check('Hanzi : zoom au doigt autorisé', 'user-scalable' not in pg.get_attribute('meta[name=viewport]', 'content'))
    app(pg, 'gwg', 'gaspard'); c = pg.evaluate(CONTRAST, '.t-base .tl'); check('Go Went Gone : contraste des libellés bleus ≥ 4,5', c and c >= 4.5, c)
    app(pg, 'brevet', 'brune'); s = pg.evaluate("(()=>{const r=document.querySelector('.check input').getBoundingClientRect(),l=document.querySelector('.check').getBoundingClientRect(),b=document.querySelector('.links .btn').getBoundingClientRect();return [r.width,l.height,b.height]})()")
    check('Brevet : cases à cocher ≥ 24 px, zones de toucher ≥ 44 px', s[0] >= 24 and s[1] >= 44 and s[2] >= 44, s)
    check('bouton Club : nom lisible sans étiquette contradictoire', pg.get_attribute('#clubHome', 'aria-label') is None and 'Club' in pg.inner_text('#clubHome'))
    ctx.close()

@group('hanzi')
def t_hanzi(br):
    ctx, pg = new(br)
    ctx.add_init_script("window.__dit=[];SpeechSynthesis.prototype.speak=function(u){window.__dit.push([u.text,u.lang])};SpeechSynthesis.prototype.cancel=function(){}")
    app(pg, 'hanzi', 'brune'); click(pg, '[data-qcm]')
    ok = True; seen = []
    for _ in range(10):
        before = pg.evaluate("window.__dit.length")
        click(pg, '.opt', wait=200)
        dit = pg.evaluate("window.__dit.slice(-1)[0]||null"); n = pg.evaluate("window.__dit.length")
        if n != before + 1 or not dit or dit[1] != 'zh-CN' or not re.search(r'[\u4e00-\u9fff]', dit[0]): ok = False
        seen.append(dit and dit[0]); click(pg, '[data-qnext]', wait=200)
    check('Hanzi : à chaque réponse cochée dans le QCM, le mot est lu en chinois (10 questions)', ok and not pg.errs, (seen, pg.errs))
    ctx.close()

@group('textes')
def t_textes(br):
    ctx, pg = new(br)
    ctx.add_init_script("window.__dit=[];SpeechSynthesis.prototype.speak=function(u){window.__dit.push(u.text);u.onend&&setTimeout(u.onend,20)};SpeechSynthesis.prototype.cancel=function(){}")
    app(pg, 'hanzi', 'brune'); click(pg, '[data-go="texts"]')
    n = pg.evaluate("[1,2,3,4,5,6].map(l=>TEXTS.filter(t=>t.lv===l).length)")
    check('Hanzi : 20 textes pour chacune des 6 classes', n == [20] * 6, n)
    check('Hanzi : la liste des textes s\'ouvre sur la classe de Brune (3e)', pg.locator('.chip.on[data-tlv="3"]').count() == 1)
    click(pg, '[data-topen="3-1"]')
    check('Hanzi : texte en caractères seuls par défaut (pinyin et traduction masqués)', pg.locator('rt').count() == 0 and pg.locator('.tr').count() == 0)
    click(pg, '.hz[data-g="3"]')
    info = pg.locator('#modal .py').inner_text() if pg.locator('#modal .py').count() else ''
    g3 = pg.evaluate("[TX.g[3].c,TX.g[3].p]")
    check('Hanzi : un caractère touché est lu et affiche pinyin et sens', info == g3[1] and pg.evaluate("window.__dit.slice(-1)[0]") == g3[0] and pg.locator('#modal .fr').inner_text().strip() != '', (info, g3))
    click(pg, '[data-close]')
    a = pg.locator('.hz[data-g="0"]').bounding_box(); b = pg.locator('.hz[data-g="1"]').bounding_box()
    pg.mouse.move(a['x'] + a['width'] / 2, a['y'] + a['height'] / 2); pg.mouse.down()
    pg.mouse.move(b['x'] + b['width'] / 2, b['y'] + b['height'] / 2, steps=4); pg.mouse.up(); pg.wait_for_timeout(300)
    w = pg.evaluate("[TX.g[0].p+' '+TX.g[1].p]")[0]
    check('Hanzi : deux caractères glissés donnent le mot, sa lecture et son sens', pg.locator('#modal .py').inner_text() == w and pg.locator('#modal .fr').count() == 1 and pg.locator('#modal .fr').inner_text().strip() != '', pg.locator('#modal').inner_text()[:120])
    click(pg, '[data-close]'); click(pg, '[data-tread]')
    lu = pg.evaluate("JSON.parse(localStorage.getItem('hanzi-eclair-v1')).lus")
    check('Hanzi : « J\'ai lu ce texte » enregistre la lecture et propose le texte suivant', '3-1' in (lu or {}) and pg.locator('[data-topen="3-2"]').count() == 1 and not pg.errs, (lu, pg.errs))
    ctx.close()

@group('expressions')
def t_expressions(br):
    ctx, pg = new(br)
    ctx.add_init_script("window.__dit=[];SpeechSynthesis.prototype.speak=function(u){window.__dit.push(u.text)};SpeechSynthesis.prototype.cancel=function(){}")
    app(pg, 'hanzi', 'brune'); click(pg, '[data-go="texts"]'); click(pg, '[data-tmode="e"]')
    n = pg.evaluate("[1,2,3,4,5,6].map(l=>EXPR.filter(e=>e.lv===l).length)")
    check('Hanzi : 20 expressions pour chacune des 6 classes', n == [20] * 6 and pg.locator('.ecard').count() == 20, n)
    click(pg, '.hz[data-g="0"]')
    check('Hanzi : un caractère d\'expression touché est lu et expliqué', pg.locator('#modal .py').count() == 1 and len(pg.evaluate("window.__dit")) == 1)
    click(pg, '[data-close]'); click(pg, '[data-eknow]')
    lu = pg.evaluate("JSON.parse(localStorage.getItem('hanzi-eclair-v1')).lus")
    check('Hanzi : « Je la connais » est enregistré', 'e3-1' in (lu or {}) and not pg.errs, (lu, pg.errs))
    ctx.close()

@group('dictee')
def t_dictee(br):
    ctx, pg = new(br, vp=(390, 844))
    ctx.add_init_script("window.__dit=[];SpeechSynthesis.prototype.getVoices=function(){return [{name:'Voix fr',lang:'fr-FR'}]};"
        "SpeechSynthesis.prototype.speak=function(u){window.__dit.push(u.text);setTimeout(function(){u.onend&&u.onend()},15)};SpeechSynthesis.prototype.cancel=function(){}")
    app(pg, 'brevet', 'brune', '#dictees')
    n = pg.locator('.dcard').count(); click(pg, '.dcard[data-dict="zola2026"]')
    tableau = pg.inner_text('.board')
    pg.select_option('[data-set="write"]', '0.7'); click(pg, '[data-dact="start"]', wait=9000)
    dit = pg.evaluate("window.__dit"); groupe = pg.inner_text('#dbig')
    check('Brevet, dictées : 8 dictées, mots au tableau, lecture préalable puis dictée par groupes avec la ponctuation',
          n == 8 and 'tocsin' in tableau and dit[0].startswith('Première lecture') and any(t.startswith('Dictée.') for t in dit)
          and any(', virgule' in t for t in dit) and groupe.startswith('Groupe'), (n, tableau, dit[:4], groupe))
    check('Brevet, dictées : le texte reste caché pendant la dictée', 'Hyène' not in pg.inner_text('#dict-play'), pg.inner_text('#dict-play')[:200])
    click(pg, '[data-dact="pause"]'); paused = pg.inner_text('#dbig'); r = back(pg, 1)
    check('Brevet, dictées : pause, puis Retour ramène à la liste', paused == 'En pause' and pg.locator('.dcard').count() == 8, (paused, r))
    click(pg, '.dcard[data-dict="sand2023"]'); click(pg, '[data-dact="skip"]', wait=4000)
    check('Brevet, dictées : « Passer à la dictée » saute la première lecture', pg.evaluate("window.__dit.some(function(t){return t.indexOf('Je me souviens')===0&&t.indexOf('virgule')>0})"), pg.evaluate("window.__dit.slice(-3)"))
    check('aucune erreur dans les dictées', not pg.errs, pg.errs)
    ctx.close()

@group('anglais')
def t_anglais(br):
    ctx, pg = new(br, vp=(390, 844))
    ctx.add_init_script("window.__dit=[];SpeechSynthesis.prototype.getVoices=function(){return [{name:'Voix en',lang:'en-GB'}]};"
        "SpeechSynthesis.prototype.speak=function(u){window.__dit.push(u.text);setTimeout(function(){u.onend&&u.onend()},15)};SpeechSynthesis.prototype.cancel=function(){}")
    app(pg, 'anglais', 'thais')
    lv = pg.inner_text('.lv [aria-pressed=true]'); n = pg.locator('.tcard').count()
    check('Anglais : Thaïs arrive en 4e, 10 textes par classe', lv == '4e' and n == 10, (lv, n))
    click(pg, '.tcard'); click(pg, '.g')
    fiche = pg.inner_text('#sheet h3'); dit = pg.evaluate('window.__dit')
    check('Anglais : un point de grammaire touché est lu et expliqué', bool(fiche) and len(dit) == 1, (fiche, dit))
    click(pg, '[data-act=close]'); click(pg, '[data-act=tr]')
    check('Anglais : la traduction s\'affiche sous chaque phrase', pg.locator('.fr:not([hidden])').count() == pg.locator('.s').count(), pg.locator('.fr:not([hidden])').count())
    click(pg, '[data-act=all]', wait=8000)
    check('Anglais : « Écouter le texte » lit toutes les phrases', len(pg.evaluate('window.__dit')) >= 1 + pg.locator('.s').count(), pg.evaluate('window.__dit'))
    click(pg, '[data-act=lu]')
    nq = 0
    ecrites, justes = 0, 0
    for _ in range(15):
        if not pg.locator('.opt').count(): break
        if pg.locator('#rep').count():
            q = pg.inner_text('.qq p'); ecrites += 1
            rep = pg.evaluate("q=>{for(const t of ANG.t)for(const x of t.q)if(x[1]===q)return x[2][0]}", q)
            pg.fill('#rep', '  ' + rep.upper() + ' '); pg.press('#rep', 'Enter'); pg.wait_for_timeout(200)
            justes += pg.locator('.verdict.ok').count()
        else: click(pg, '.opt', wait=150)
        if pg.locator('.expl').count(): nq += 1
        click(pg, '[data-act=qnext]', wait=150)
    check('Anglais : test de 15 questions expliquées, puis score par catégorie', nq == 15 and '/ 15' in pg.inner_text('.fin h2') and pg.locator('.cats li').count() == 4, (nq, pg.inner_text('#app')[:120]))
    check('Anglais : les 2 verbes à écrire sont corrigés (majuscules et espaces ignorés)', ecrites == 2 and justes == 2, (ecrites, justes))
    check('Anglais : écran de fin et texte compté comme lu', pg.locator('.fin [data-act=liste]').count() == 1, pg.inner_text('#app')[:120])
    r = back(pg, 1)
    check('Anglais : Retour ramène à la liste des textes', pg.locator('.tcard.lu').count() == 1, r)
    check('aucune erreur dans Anglais en couleurs', not pg.errs, pg.errs)
    ctx.close()

@group('pieges')
def t_pieges(br):
    ctx, pg = new(br); app(pg, 'maths', 'brune')
    def ouvre(js):
        pg.evaluate("()=>{TRAPS=[%s]}" % js)
        if pg.locator('.qbar [data-act="quit"]').count(): click(pg, '[data-act="quit"]')
        click(pg, '#tabs button[data-t="rigueur"]'); click(pg, '[data-act="trap"]')
    carre = "SUBJ.m3.TRAPS.find(t=>t.id==='p3a')"
    ouvre(carre); click(pg, '.line', 1); t = pg.inner_text('.fb')
    check('Trouve l\'erreur : x² + 25 touché, la ligne est dite fausse et l\'exercice continue', 'ligne 2 est fausse' in t and pg.locator('.line:not([disabled])').count() == 2, t)
    click(pg, '.line', 0); t = pg.inner_text('.fb')
    check('Trouve l\'erreur : la correction dit que les deux lignes sont fausses', 'Bien vu' in t and 'Toutes les lignes sont fausses' in t and pg.locator('.line.err').count() == 2, t)
    ouvre(carre); click(pg, '[data-act="tl"][data-i="-2"]')
    check('Trouve l\'erreur : « Tout est faux » accepté quand toutes les lignes sont fausses', 'Bien vu' in pg.inner_text('.fb'), pg.inner_text('.fb'))
    ouvre("SUBJ.m3.TRAPS.find(t=>t.id==='p3b')"); click(pg, '[data-act="tl"][data-i="-2"]')
    check('Trouve l\'erreur : « Tout est faux » refusé quand une seule ligne est fausse', 'Non' in pg.inner_text('.fb') and 'ligne 3' in pg.inner_text('.fb'), pg.inner_text('.fb'))
    bad = pg.evaluate("Object.values(SUBJ).flatMap(s=>s.TRAPS).filter(t=>t.k>=t.L.length||(t.f||[]).some(i=>i<=t.k||i>=t.L.length)).map(t=>t.id)")
    check('Trouve l\'erreur : lignes fausses bien numérotées dans toutes les copies', not bad, bad)
    # une mauvaise réponse proposée ne doit jamais être la bonne, écrite autrement
    dup = pg.evaluate("""()=>{const o=[],n=h=>{const m=h.match(/^S = \\{(.*)\\}$/);return m?m[1].split(' ; ').sort().join(';'):h};
      for(const g in GALL)for(let s=1;s<=300;s++){const c=build(g,s*7919,1+s%3).choices,k=c.find(x=>x.ok);if(c.length<4||c.some(x=>!x.ok&&n(x.h)===n(k.h))||c.some(x=>/NaN|undefined/.test(x.h))){o.push(g);break}}return o}""")
    check('Maths : 4 réponses distinctes et une seule bonne, dans toutes les questions', not dup, dup)
    check('aucune erreur dans Trouve l\'erreur', not pg.errs, pg.errs)
    app(pg, 'premiere', 'gaspard')
    # une réponse sans unité à côté de trois réponses avec unité trahirait la solution
    bad = pg.evaluate("""()=>{const o=[],u=h=>/[a-zA-ZΩ%]/.test(h.replace(/<[^>]+>/g,''));
      for(const g in G_PC)if(!G_PC[g].bank)for(let s=1;s<=300;s++){const c=build(g,s*7919,1+s%3).choices;if(c.length<4||new Set(c.map(x=>u(x.h))).size>1){o.push(g);break}}return o}""")
    check('Physique : les 4 réponses proposées portent toutes une unité', not bad, bad)
    ctx.close()

@group('claude')
def t_claude(br):
    ctx, pg = new(br, mock=mock)
    pg.goto(B + '/'); pg.click('[data-k="gaspard"]')
    h = pg.eval_on_selector_all('a.app', 'a=>a.map(x=>[x.getAttribute("href"),x.target])')
    check('sans clé : « Ma copie en photo » ouvre la version Claude dans un nouvel onglet', h[-1][0].startswith('https://claude.ai/artifact/') and h[-1][1] == '_blank', h[-1])
    app(pg, 'premiere', 'gaspard', '#redac'); click(pg, '[data-act="an"]')
    check('sans clé : Prépa Première propose la photo dans Claude', pg.locator('a.club-photo').count() == 1 and pg.get_attribute('a.club-photo', 'href').startswith('https://claude.ai/artifact/') and pg.locator('#anf').count() == 0)
    app(pg, 'copie', 'gaspard'); check('sans clé : la page copie renvoie vers Claude', pg.locator('#off').is_visible() and pg.locator('#offa').is_visible() and not pg.locator('#form').is_visible())
    pg.goto(B + '/'); pg.click('summary'); pg.fill('#clubKey', 'pas-une-cle'); pg.click('[data-club-ai="save"]'); m1 = pg.inner_text('#clubAIst')
    pg.fill('#clubKey', 'sk-ant-test-0000'); pg.click('[data-club-ai="save"]'); pg.wait_for_timeout(900); m2 = pg.inner_text('#clubAIst')
    check('réglages : clé mal formée refusée, clé valide testée', 'sk-ant-' in m1 and m2.startswith('✓'), (m1, m2))
    hd, body = REQS[-1]; check('appel direct : modèle, flux, en-têtes attendus', body['model'].startswith('claude-') and body['stream'] is True and hd.get('anthropic-dangerous-direct-browser-access') == 'true' and hd.get('x-api-key', '').startswith('sk-ant-'), body.get('model'))
    app(pg, 'copie', 'paul'); pg.set_input_files('#lib', [photo(), photo()]); pg.select_option('#mat', 'Français'); pg.click('#go'); pg.wait_for_timeout(2000)
    body = REQS[-1][1]; imgs = [x for x in body['messages'][-1]['content'] if x['type'] == 'image']
    check('avec clé : copie corrigée dans l\'appli (2 photos envoyées en JPEG, résultat affiché)', len(imgs) == 2 and imgs[0]['source']['media_type'] == 'image/jpeg' and '14/20' in pg.inner_text('#res') and pg.locator('#res b').count() >= 1 and pg.locator('#res p b').count() == 0, pg.inner_text('#res')[:120])
    app(pg, 'copie', 'thais'); check('avec clé : l\'historique des copies est propre à chaque enfant', pg.locator('#hist button').count() == 0 and pg.input_value('#cl') == 'Quatrième')
    app(pg, 'premiere', 'gaspard', '#redac'); click(pg, '[data-act="an"]'); check('avec clé : Prépa Première propose le bouton photo', pg.locator('#anf').count() == 1)
    check('aucune erreur de script', not pg.errs, pg.errs)
    ctx.close()

@group('suivi')
def t_suivi(br):
    ctx, pg = new(br)
    app(pg, 'gwg', 'paul'); click(pg, '[data-act="start"]'); click(pg, '[data-act="idk"]'); click(pg, '[data-act="quit"]', wait=900)
    n = pg.evaluate("(()=>{const x=JSON.parse(localStorage.getItem('club-log')||'null');return x?JSON.stringify(x):null})()")
    check('séance quittée au bout de quelques secondes : non comptée', n is None or '"n":1' not in n, n)
    app(pg, 'brevet', 'brune'); pg.evaluate("clubLog.add(840)")
    click(pg, '[data-view="qcm"]'); click(pg, '.subj')
    for _ in range(10):
        click(pg, '.opt', wait=150); click(pg, '[data-act="next"]', wait=150)
    pg.wait_for_timeout(700)
    log = pg.evaluate("JSON.parse(localStorage.getItem('club-log'))"); e = log['d'][TODAY]['brune']['brevet']
    check('QCM terminé : 1 séance et le temps actif notés au journal', e['n'] == 1 and e['s'] == 840, e)
    check('temps prévu pas encore atteint (14 min sur 15) : journée non validée', pg.evaluate("localStorage.getItem('club-auto')") is None)
    pg.evaluate("clubLog.add(60)"); pg.wait_for_timeout(300)
    auto = pg.evaluate("JSON.parse(localStorage.getItem('club-auto')||'[]')")
    check('séance terminée et 15 min atteintes : journée validée, message affiché', auto == [{'k': 'brune', 'd': TODAY}] and pg.locator('[role=status]', has_text='Séance du jour validée').count() == 1, auto)
    y = (datetime.date.today() - datetime.timedelta(days=1)).isoformat()
    pg.evaluate("y=>{const p=JSON.parse(localStorage.getItem('club-auto'));p.push({k:'paul',d:y});localStorage.setItem('club-auto',JSON.stringify(p))}", y)
    pg.click('#clubHome'); pg.wait_for_timeout(900)
    fam = pg.evaluate("JSON.parse(localStorage.getItem('fam1'))")
    check('retour au Club : la journée de Brune est validée avec sa fête, celle de Paul (hier) est reportée', fam['days']['brune'].get(TODAY) == 1 and fam['days']['paul'].get(y) == 1 and pg.evaluate("localStorage.getItem('club-auto')") is None and 'Séance validée' in pg.inner_text('body'), pg.inner_text('body')[:160])
    # page parents
    pg.goto(B + '/'); pg.click('summary'); check('réglages parents : lien vers le suivi', pg.locator('a[href="/parents.html"]').count() == 1)
    pg.click('a[href="/parents.html"]'); pg.wait_for_timeout(600)
    cards = pg.locator('section.card'); txt = pg.inner_text('main')
    check('page parents : 4 cartes, Brune à 15 min et validée, graphique de 14 jours, tableau par appli', cards.count() == 4 and '15 min' in cards.nth(2).inner_text() and 'validé aujourd' in cards.nth(2).inner_text() and cards.nth(2).locator('svg .hit').count() == 14 and 'Annales du brevet' in cards.nth(2).inner_text(), cards.nth(2).inner_text()[:200])
    check('page parents : état vide pour un enfant sans mesure, aucune erreur', 'Pas encore de mesure' in cards.nth(1).inner_text() and not pg.errs, pg.errs)
    cards.nth(2).locator('svg .hit').nth(13).hover(); pg.wait_for_timeout(200); check('page parents : infobulle au survol d\'une barre', pg.locator('.tip:visible').count() == 1 and '15 min' in pg.locator('.tip:visible').inner_text())
    ctx.close()

@group('sauvegarde')
def t_sauvegarde(br):
    ctx, pg = new(br)
    # même situation que Chrome sous Windows : le partage de fichiers est disponible, sans écran tactile
    ctx.add_init_script("navigator.canShare=()=>true;navigator.share=()=>new Promise(()=>{})")
    app(pg, 'calcul', 'paul'); pg.evaluate("localStorage.setItem('t-save','un')")
    pg.goto(B + '/'); pg.evaluate("localStorage.setItem('club-ai-key','sk-ant-secret')")
    data = json.loads(pg.evaluate("clubAI.exportData()"))
    check('export : progressions par enfant incluses, clé API exclue', data['club'] == 1 and data['keys'].get('kid:paul:t-save') == 'un' and 'club-ai-key' not in data['keys'], list(data['keys'])[:6])
    pg.click('summary')
    with pg.expect_download() as dl: pg.click('[data-club-save="out"]')
    f = dl.value; path = os.path.join(tempfile.gettempdir(), f.suggested_filename); f.save_as(path)
    check('bouton « Télécharger la sauvegarde » : fichier daté téléchargé, même quand le partage est disponible', re.match(r'club-sauvegarde-\d{4}-\d\d-\d\d\.json$', f.suggested_filename) and json.load(open(path))['club'] == 1 and 'Sauvegarde téléchargée' in pg.inner_text('#clubSaveSt'), (f.suggested_filename, pg.inner_text('#clubSaveSt')))
    check('ordinateur (pas d\'écran tactile) : pas de bouton d\'envoi, seulement le téléchargement', pg.locator('[data-club-save="share"]').count() == 0)
    pg.evaluate("localStorage.setItem('kid:paul:t-save','abîmé');localStorage.setItem('kid:thais:t-neuf','x')")
    pg.set_input_files('#clubSaveIn', path); pg.wait_for_timeout(400)
    asked = 'Remplacer toutes les progressions' in pg.inner_text('#clubSaveSt')
    pg.click('[data-club-save="yes"]'); pg.wait_for_timeout(1800)
    v = pg.evaluate("[localStorage.getItem('kid:paul:t-save'),localStorage.getItem('kid:thais:t-neuf'),localStorage.getItem('club-ai-key')]")
    check('restauration : confirmation demandée, progressions remises, clé de l\'appareil conservée', asked and v == ['un', None, 'sk-ant-secret'], v)
    bad = os.path.join(tempfile.gettempdir(), 'club-pas-une-sauvegarde.json'); open(bad, 'w').write('{"x":1}')
    pg.click('summary'); pg.set_input_files('#clubSaveIn', bad); pg.wait_for_timeout(300); check('restauration : fichier étranger refusé', 'pas une sauvegarde' in pg.inner_text('#clubSaveSt'))
    ctx.close()

@group('sw')
def t_sw(br):
    ctx, pg = new(br, sw=True)
    pg.goto(B + '/'); pg.wait_for_function("navigator.serviceWorker.controller", timeout=15000); pg.wait_for_timeout(1500)
    c = pg.evaluate("caches.keys().then(async ks=>{const o={};for(const k of ks){o[k]=(await (await caches.open(k)).keys()).map(r=>new URL(r.url).pathname)}return o})")
    v = [k for k in c if k.startswith('club-') and not k.startswith('club-lourd') and k != 'club-fonts']
    check('installation : un cache de version, sans les tracés ni Python', len(v) == 1 and len(c[v[0]]) >= 17 and not any('strokes' in p or 'pyodide' in p for k in c for p in c[k]), {k: len(c[k]) for k in c})
    seen = []; pg.on('request', lambda r: seen.append(r.url))
    ctx.set_offline(True); bad = []
    for a in ['index', 'parents'] + [x for x in APPS if x != 'hanzi']:
        try:
            pg.goto(B + ('/' if a == 'index' else '/parents.html' if a == 'parents' else '/apps/%s.html?k=paul' % a), timeout=8000); pg.wait_for_timeout(500)
            if len(pg.inner_text('body').strip()) < 100: bad.append((a, 'vide'))
        except Exception as e: bad.append((a, str(e)[:60]))
    check('hors ligne : accueil, page parents et 8 applis s\'ouvrent depuis le cache', not bad, bad)
    ctx.set_offline(False)
    pg.goto(B + '/'); pg.click('[data-k="brune"]'); pg.wait_for_timeout(2500)
    c = pg.evaluate("caches.keys().then(async ks=>{const o={};for(const k of ks){o[k]=(await (await caches.open(k)).keys()).map(r=>new URL(r.url).pathname)}return o})")
    lourd = [k for k in c if k.startswith('club-lourd')]
    check('menu de Brune ouvert : tracés de Hanzi mis en cache à la demande', lourd and '/apps/strokes.js' in c[lourd[0]], c.get(lourd[0] if lourd else '', []))
    ctx.set_offline(True)
    pg.goto(B + '/apps/hanzi.html?k=brune'); pg.wait_for_timeout(900)
    check('hors ligne : Hanzi s\'ouvre avec ses tracés', pg.evaluate("typeof STROKES==='object' && !!STROKES['字']") and not pg.errs, pg.errs)
    ctx.set_offline(False); ctx.close()
    # installabilité vue par Chrome
    pc = br.browser_type.launch_persistent_context(tempfile.mkdtemp(), executable_path=CHROME, args=['--no-sandbox'], headless=True) if CHROME else br.browser_type.launch_persistent_context(tempfile.mkdtemp(), headless=True)
    p2 = pc.new_page(); p2.goto(B + '/'); p2.wait_for_timeout(3500); cdp = pc.new_cdp_session(p2)
    man = cdp.send('Page.getAppManifest'); inst = cdp.send('Page.getInstallabilityErrors').get('installabilityErrors')
    check('Chrome : manifest sans erreur, appli installable', not man.get('errors') and not inst, (man.get('errors'), inst))
    pc.close()

@group('python')
def t_python(br):
    ctx, pg = new(br, sw=True)
    ext = []; pg.on('request', lambda r: ('jsdelivr' in r.url) and ext.append(r.url))
    pg.goto(B + '/'); pg.wait_for_function("navigator.serviceWorker.controller", timeout=15000)
    def run():
        app(pg, 'premiere', 'gaspard', '#auto'); click(pg, '[data-act="pyl"]'); click(pg, '[data-act="py"]')
        click(pg, '[data-act="pyrun"]', wait=500)   # le modèle non complété suffit : on vérifie que Python a tourné
        try: pg.wait_for_function("/Résultat des tests[\\s\\S]*obtenu/.test(document.body.innerText)", timeout=90000); return True
        except Exception: return False
    ok1 = run()
    check('Python : un exercice s\'exécute avec le moteur servi par le site, sans serveur externe', ok1 and not ext, (pg.inner_text('body')[-200:], ext[:2]))
    c = pg.evaluate("caches.keys().then(async ks=>{let n=[];for(const k of ks.filter(k=>k.startsWith('club-lourd'))){n=n.concat((await (await caches.open(k)).keys()).map(r=>new URL(r.url).pathname))}return n})")
    check('Python : moteur mis en cache après la première utilisation', '/pyodide/pyodide.asm.wasm' in c and '/pyodide/python_stdlib.zip' in c, c)
    ctx.set_offline(True); ok2 = run(); ctx.set_offline(False)
    check('Python : l\'exercice s\'exécute hors ligne ensuite', ok2, pg.inner_text('body')[-200:])
    ctx.close()

# ---------- exécution ----------
with sync_playwright() as p:
    br = p.chromium.launch(executable_path=CHROME, args=['--no-sandbox']) if CHROME else p.chromium.launch()
    for fn in GROUPS:
        if ONLY and fn.group not in ONLY: continue
        print('\n[%s]' % fn.group); t0 = time.time()
        try: fn(br)
        except Exception as e: check('groupe %s exécuté jusqu\'au bout' % fn.group, False, traceback.format_exc().strip().splitlines()[-1] + ' | ' + ' / '.join(traceback.format_exc().strip().splitlines()[-4:-2]))
        print('  (%.0f s)' % (time.time() - t0))
    br.close()
ko = [r for r in RES if not r[0]]
print('\n%d contrôles, %d échec%s' % (len(RES), len(ko), 's' if len(ko) > 1 else ''))
for r in ko: print('  ÉCHEC', r[1], '→', r[2])
sys.exit(1 if ko else 0)
