"""Vérifie les textes : chaque mot doit être dans l'appli ou dans glossaire.txt.
    python3 outils/textes/verif.py outils/textes/n*.txt"""
import json, re, sys, glob, os
ICI = os.path.dirname(os.path.abspath(__file__))
_h = open(os.path.join(ICI, '..', '..', 'apps', 'hanzi.html'), encoding='utf8').read()
_i = _h.find('const DATA='); _j = _h.find('</script>', _i)
D = json.loads(_h[_i + 11:_j].strip().rstrip(';'))
CH = {c[0]: c for c in D['chars']}
W = {w[0]: w for w in D['words']}
for c in D['chars']:
    for w in c[5]:
        W.setdefault(w[0], [w[0], w[1], w[2], c[3]])
G = {}
gp = os.path.join(ICI, 'glossaire.txt')
if os.path.exists(gp):
    for l in open(gp, encoding='utf8'):
        l = l.strip()
        if l and not l.startswith('#'):
            a = [x.strip() for x in l.split('|')]
            G[a[0]] = a
isH = lambda x: '一' <= x <= '鿿' or x == '〇'
PUNCT = set('‘’，。！？、：；“”……（）《》—')

def parse(path):
    T = []; cur = None; L = open(path, encoding='utf8').read().split('\n')
    i = 0
    while i < len(L):
        l = L[i].strip()
        if l.startswith('## '):
            fr, zh = [x.strip() for x in l[3:].split('|')]
            cur = {'t': fr, 'z': zh, 's': []}; T.append(cur)
        elif l:
            cur['s'].append([l, L[i + 1].strip()]); i += 1
        i += 1
    return T

def check(lv, T):
    miss = {}; out = {}
    for t in T:
        hs = [x for x in t['z'] if isH(x)]
        for zh, fr in t['s']:
            for tok in zh.split():
                if all(c in PUNCT or c in '…' for c in tok):
                    continue
                if not all(isH(c) for c in tok):
                    miss[tok] = 'nonhan'; continue
                if len(tok) > 1 and all(c in '一二三四五六七八九十百千零两〇' for c in tok): continue
                if len(tok) > 1 and tok not in W and tok not in G:
                    miss[tok] = miss.get(tok, 0) if isinstance(miss.get(tok, 0), int) else 0
                    miss[tok] += 1
                for c in tok:
                    if c not in CH and tok not in G and tok not in W and c not in G:
                        miss['¤' + c + '(' + tok + ')'] = 1
                    elif c in CH and CH[c][3] > lv:
                        out[c] = out.get(c, 0) + 1
    return miss, out

if __name__ == '__main__':
    for f in sys.argv[1:]:
        lv = int(re.search(r'n(\d)', f).group(1))
        T = parse(f)
        miss, out = check(lv, T)
        n = sum(len([c for zh, _ in t['s'] for c in zh if isH(c)]) for t in T)
        print(f, len(T), 'textes', n, 'car.', 'moy', n // max(1, len(T)))
        print(' manquants:', ' '.join(sorted(miss)))
        print(' hors niveau:', ' '.join(f'{c}{CH[c][3]}' for c in sorted(out, key=lambda c: CH[c][3])))

def parse_expr(path):
    """expressions.txt -> {classe: [[tokens_expr, sens, exemple, traduction], ...]}"""
    E = {}; lv = None; buf = []
    for l in open(path, encoding='utf8'):
        l = l.rstrip('\n')
        if not l.strip() or l.startswith('#') and not l.startswith('## '): continue
        if l.startswith('## '): lv = int(l[3:]); E[lv] = []; continue
        a, b = [x.strip() for x in l.split(' | ', 1)]
        buf.append((a, b))
        if len(buf) == 2:
            (x, s), (ex, tr) = buf; E[lv].append([x, s, ex, tr]); buf = []
    return E

def expr_gloss(E):
    """Les morceaux d'expression inconnus prennent le sens de l'expression."""
    for lv, L in E.items():
        for x, s, ex, tr in L:
            for tok in x.split():
                if any(isH(c) for c in tok) and tok not in W and tok not in G:
                    G[tok] = [tok, s]

def check_expr(path):
    E = parse_expr(path); expr_gloss(E)
    for lv, L in sorted(E.items()):
        T = [{'z': '', 's': [[ex, tr] for x, s, ex, tr in L]}]
        miss, out = check(lv, T)
        print('expressions', lv, len(L), 'manquants:', ' '.join(sorted(miss)))
