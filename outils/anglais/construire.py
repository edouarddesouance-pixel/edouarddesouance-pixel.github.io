#!/usr/bin/env python3
"""Construit apps/anglais-textes.js à partir de grammaire.txt et des textes 6e.txt … tle.txt.
Format d'un texte : « ## Titre français | English title », puis, pour chaque phrase,
une ligne en anglais où les points de grammaire sont balisés {mots|code}, et sa traduction.
Les 15 questions de chaque texte sont dans questions/<classe>.txt (voir outils/LISEZMOI.md).
Usage : python3 outils/anglais/construire.py [apps/anglais-textes.js]"""
import json, os, re, sys
ICI = os.path.dirname(os.path.abspath(__file__))
NIV = ['6e', '5e', '4e', '3e', '2de', '1re', 'tle']
LV = {'6e': 0, '5e': 1, '4e': 2, '3e': 3, '2de': 4, '1re': 5, 'Tle': 6, 'tle': 6}
FAM = ['temps', 'possession', 'modal', 'comparer', 'pronom', 'structure', 'outil']

def grammaire():
    G = {}
    for l in open(os.path.join(ICI, 'grammaire.txt'), encoding='utf-8'):
        if not l.strip() or l.startswith('#'): continue
        code, fam, cl, titre, expl = [x.strip() for x in l.split('|', 4)]
        assert fam in FAM, (code, fam); assert code not in G, code
        G[code] = [FAM.index(fam), LV[cl], titre, expl]
    return G

def phrase(en, G, ou):
    segs, pos = [], 0
    for m in re.finditer(r'\{([^{}|]+)\|(=[^{}|]+|[a-z0-9]+)\}', en):
        if m.start() > pos: segs.append(en[pos:m.start()])
        assert m.group(2) in G or m.group(2).startswith('='), f'{ou} : code inconnu « {m.group(2)} »'
        segs.append([m.group(1), m.group(2)]); pos = m.end()
    if pos < len(en): segs.append(en[pos:])
    plain = ''.join(s if isinstance(s, str) else s[0] for s in segs)
    assert '{' not in plain and '}' not in plain and '|' not in plain, f'{ou} : balise mal fermée'
    return segs, plain

def textes(G):
    T, err = [], []
    for niv in NIV:
        lv = NIV.index(niv); f = os.path.join(ICI, niv + '.txt')
        if not os.path.exists(f): continue
        lignes = [l.rstrip('\n') for l in open(f, encoding='utf-8') if l.strip() and not l.startswith('#!')]
        cur = None; i = 0
        while i < len(lignes):
            l = lignes[i]
            if l.startswith('## '):
                parts = [x.strip() for x in l[3:].split('|')]
                cur = {'id': f'{lv}-{sum(1 for t in T if t["lv"] == lv) + 1}', 'lv': lv, 't': parts[0], 'e': parts[1], 's': []}
                if len(parts) > 2: cur['c'] = parts[2]
                T.append(cur); i += 1; para = False; continue
            if l.strip() == '¶':
                para = True; i += 1; continue
            ou = f'{niv}, « {cur["t"]} », phrase {len(cur["s"]) + 1}'
            en, tr = l, lignes[i + 1] if i + 1 < len(lignes) else ''
            assert not tr.startswith('## ') and '{' not in tr, f'{ou} : traduction manquante'
            segs, plain = phrase(en, G, ou)
            for s in segs:
                if isinstance(s, list) and not s[1].startswith('=') and G[s[1]][1] > lv: err.append(f'{ou} : « {s[1]} » est un point de {NIV[G[s[1]][1]]}')
            cur['s'].append([segs, tr.strip()] + ([1] if para and cur['s'] else [])); para = False; i += 2
    return T, err

PLAN = {'c': 4, 't': 2, 'e': 2, 'g': 4, 'v': 3}   # compréhension, temps (QCM), temps (verbe à écrire), voix et grammaire, vocabulaire

def questions(T):
    err = []
    for lv, niv in enumerate(NIV):
        tt = {t['e']: t for t in T if t['lv'] == lv}; cur = None
        for l in open(os.path.join(ICI, 'questions', niv + '.txt'), encoding='utf-8'):
            l = l.strip()
            if not l: continue
            if l.startswith('## '):
                assert l[3:] in tt, f'questions {niv} : texte inconnu « {l[3:]} »'
                cur = tt[l[3:]]; cur['q'] = []; continue
            ou = f'questions {niv}, « {cur["e"]} » : {l}'
            k, p = l[0], [x.strip() for x in l[2:].split('|')]
            assert k in PLAN and l[1] == ' ' and all(p), ou
            if k == 'e':
                assert len(p) == 3 and p[0].count('____') == 1, ou
                cur['q'].append([k, p[0], [x.strip() for x in p[1].split(' / ')], p[2]])
            else:
                assert len(p) == 6 and len(set(p[1:5])) == 4, ou
                cur['q'].append([k, p[0], p[1:5], p[5]])
        for t in tt.values():
            n = {k: sum(q[0] == k for q in t.get('q', [])) for k in PLAN}
            if n != PLAN: err.append(f'{niv}, « {t["t"]} » : questions {n} au lieu de {PLAN}')
            if len({q[1] for q in t.get('q', [])}) != len(t.get('q', [])): err.append(f'{niv}, « {t["t"]} » : question en double')
    return err

if __name__ == '__main__':
    G = grammaire(); T, err = textes(G)
    err += questions(T)
    for e in err: print('ATTENTION', e)
    out = sys.argv[1] if len(sys.argv) > 1 else os.path.join(ICI, '..', '..', 'apps', 'anglais-textes.js')
    used = {}
    for t in T:
        for ph in t['s']:
            for s in ph[0]:
                if isinstance(s, list) and not s[1].startswith('='): used[s[1]] = used.get(s[1], 0) + 1
    absents = [c for c in G if c not in used]
    with open(out, 'w', encoding='utf-8') as fh:
        fh.write('/* Textes d\'Anglais en couleurs : généré par outils/anglais/construire.py, ne pas modifier à la main. */\n')
        fh.write('const ANG=' + json.dumps({'g': G, 't': T}, ensure_ascii=False, separators=(',', ':')) + ';\n')
    for lv, niv in enumerate(NIV):
        tt = [t for t in T if t['lv'] == lv]
        if not tt: continue
        tot = [sum(len(re.findall(r"[A-Za-z’']+", ''.join(s if isinstance(s, str) else s[0] for s in p[0]))) for p in t['s']) for t in tt]
        ns = sum(len(t['s']) for t in tt)
        print(f'{niv:4} {len(tt):3} textes, {ns/len(tt):5.1f} phrases/texte, {sum(tot)/ns:5.1f} mots/phrase, {sum(tot)/len(tt):5.0f} mots/texte (min {min(tot)}, max {max(tot)})')
    print('points jamais utilisés :', ', '.join(absents) or 'aucun')
    print('écrit :', os.path.relpath(out))
