"""Construit apps/hanzi-textes.js à partir de n1..n6.txt (textes) et glossaire.txt (mots hors appli).
    pip install pypinyin
    python3 outils/textes/construire_textes.py apps/hanzi-textes.js
Format d'un texte : « ## Titre français | 中文标题 », puis une ligne chinoise (mots séparés par des espaces)
suivie de sa traduction, autant de fois que de phrases."""
import json, re, sys, os, unicodedata
import os
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from verif import parse, parse_expr, expr_gloss, D, CH, W, G, isH, PUNCT
ICI = os.path.dirname(os.path.abspath(__file__))
EXP = parse_expr(os.path.join(ICI, 'expressions.txt')); expr_gloss(EXP)
from pypinyin import lazy_pinyin, Style, load_phrases_dict

TM = {'a': 'āáǎà', 'e': 'ēéěè', 'i': 'īíǐì', 'o': 'ōóǒò', 'u': 'ūúǔù', 'ü': 'ǖǘǚǜ'}
def untone(p):
    r = ''
    for ch in p.lower():
        f = ch
        for b, v in TM.items():
            if ch in v: f = b
        r += f
    return r
def tone(p):
    for ch in p:
        for b, v in TM.items():
            if ch in v: return v.index(ch) + 1
    return 5
def retone(p, t):
    b = untone(p)
    if t == 5: return b
    i = -1
    if 'a' in b: i = b.index('a')
    elif 'e' in b: i = b.index('e')
    elif 'ou' in b: i = b.index('o')
    else:
        for k in range(len(b) - 1, -1, -1):
            if b[k] in 'iouü': i = k; break
    return b if i < 0 else b[:i] + TM[b[i]][t - 1] + b[i + 1:]

def split_py(word, py):
    s = re.sub(r"[\s'’\-]", '', py).lower()
    base = lazy_pinyin(word, style=Style.TONE)
    out = []; k = 0
    for b in base:
        n = len(untone(b).replace('v', 'ü'))
        seg = s[k:k + n]
        if untone(seg) != untone(b).replace('v', 'ü'): return None
        out.append(seg); k += n
    return out if k == len(s) else None

# 1. dictionnaire de phrases : mots de l'appli (tons neutres de référence)
ph = {}
for w, a in W.items():
    if len(w) > 1:
        sp = split_py(w, a[1])
        if sp: ph[w] = [[x] for x in sp]
MANUEL = {  # tons neutres et lectures que pypinyin donne mal
    '东西': 'dōng xi', '衣服': 'yī fu', '舒服': 'shū fu', '时候': 'shí hou', '朋友': 'péng you', '喜欢': 'xǐ huan',
    '知道': 'zhī dao', '认识': 'rèn shi', '休息': 'xiū xi', '漂亮': 'piào liang', '名字': 'míng zi', '学生': 'xué sheng',
    '先生': 'xiān sheng', '告诉': 'gào su', '地方': 'dì fang', '意思': 'yì si', '事情': 'shì qing', '关系': 'guān xi',
    '热闹': 'rè nao', '暖和': 'nuǎn huo', '眼睛': 'yǎn jing', '月亮': 'yuè liang', '太阳': 'tài yang', '便宜': 'pián yi',
    '明白': 'míng bai', '孩子': 'hái zi', '桌子': 'zhuō zi', '椅子': 'yǐ zi', '叶子': 'yè zi', '竹子': 'zhú zi', '饺子': 'jiǎo zi',
    '包子': 'bāo zi', '房子': 'fáng zi', '样子': 'yàng zi', '儿子': 'ér zi', '孙子': 'sūn zi', '妹妹': 'mèi mei', '弟弟': 'dì di',
    '爷爷': 'yé ye', '奶奶': 'nǎi nai', '哥哥': 'gē ge', '姐姐': 'jiě jie', '爸爸': 'bà ba', '妈妈': 'mā ma', '外婆': 'wài pó',
    '晚上': 'wǎn shang', '早上': 'zǎo shang', '窗户': 'chuāng hu', '喇叭': 'lǎ ba', '胡同': 'hú tòng', '会计': 'kuài jì',
    '觉得': 'jué de', '记得': 'jì de', '值得': 'zhí de', '变得': 'biàn de', '长大': 'zhǎng dà', '长出': 'zhǎng chū',
    '长寿面': 'cháng shòu miàn', '一下': 'yí xià', '一点儿': 'yì diǎnr', '有点儿': 'yǒu diǎnr', '差点儿': 'chà diǎnr', '画儿': 'huàr',
    '哪儿': 'nǎr', '这儿': 'zhèr', '那儿': 'nàr', '玩儿': 'wánr', '画画儿': 'huà huàr', '说说': 'shuō shuo', '问问': 'wèn wen',
    '洗洗': 'xǐ xi', '想想': 'xiǎng xiang', '看看': 'kàn kan', '走走': 'zǒu zou', '谢谢': 'xiè xie', '看看': 'kàn kan',
    '什么': 'shén me', '怎么': 'zěn me', '那么': 'nà me', '这么': 'zhè me', '为什么': 'wèi shén me', '多少': 'duō shao',
    '我们': 'wǒ men', '你们': 'nǐ men', '他们': 'tā men', '她们': 'tā men', '它们': 'tā men', '咱们': 'zán men', '人们': 'rén men',
    '同学们': 'tóng xué men', '朋友们': 'péng you men', '孩子们': 'hái zi men', '客人': 'kè rén', '大人': 'dà ren',
    '对不起': 'duì bu qǐ', '不客气': 'bú kè qi', '客气': 'kè qi', '清楚': 'qīng chu', '聪明': 'cōng ming', '消息': 'xiāo xi',
    '打扰': 'dǎ rǎo', '数学': 'shù xué', '睡觉': 'shuì jiào', '得到': 'dé dào', '参加': 'cān jiā', '只要': 'zhǐ yào',
    '只是': 'zhǐ shì', '重要': 'zhòng yào', '还是': 'hái shi', '还有': 'hái yǒu', '行人': 'xíng rén', '旅行': 'lǚ xíng',
    '银行': 'yín háng', '音乐': 'yīn yuè', '快乐': 'kuài lè', '长城': 'Cháng chéng', '长江': 'Cháng jiāng', '黄河': 'Huáng hé',
    '中国人': 'Zhōng guó rén', '中国': 'Zhōng guó', '法国': 'Fǎ guó', '法国人': 'Fǎ guó rén', '北京': 'Běi jīng', '上海': 'Shàng hǎi',
    '巴黎': 'Bā lí', '哈尔滨': 'Hā ěr bīn', '西班牙': 'Xī bān yá', '孔子': 'Kǒng zǐ', '欧洲': 'Ōu zhōu', '亚洲': 'Yà zhōu',
    '汉语': 'Hàn yǔ', '法语': 'Fǎ yǔ', '中文': 'Zhōng wén', '汉字': 'Hàn zì', '春节': 'Chūn jié', '中秋节': 'Zhōng qiū jié',
    '小明': 'Xiǎo míng', '小红': 'Xiǎo hóng', '安娜': 'Ān nà', '大中': 'Dà zhōng', '李文': 'Lǐ Wén', '埃菲尔': 'Āi fēi ěr',
    '星期天': 'xīng qī tiān', '星期六': 'xīng qī liù', '好看': 'hǎo kàn', '好吃': 'hǎo chī', '好听': 'hǎo tīng',
    '爱好': 'ài hào', '好好': 'hǎo hǎo', '胖胖': 'pàng pàng', '慢慢': 'màn màn', '常常': 'cháng cháng', '星星': 'xīng xing',
    '一直': 'yì zhí', '一起': 'yì qǐ', '一样': 'yí yàng', '一定': 'yí dìng', '一边': 'yì biān', '一般': 'yì bān',
    '不同': 'bù tóng', '不过': 'bú guò', '不但': 'bú dàn', '不可思议': 'bù kě sī yì', '多此一举': 'duō cǐ yì jǔ',
    '画蛇添足': 'huà shé tiān zú', '跑来跑去': 'pǎo lái pǎo qù', '越来越': 'yuè lái yuè', '留下来': 'liú xià lai',
    '下来': 'xià lai', '下去': 'xià qu', '过来': 'guò lai', '出来': 'chū lai', '起来': 'qǐ lai', '回来': 'huí lai',
    '来说': 'lái shuō', '极了': 'jí le', '中间': 'zhōng jiān', '之间': 'zhī jiān', '时间': 'shí jiān', '房间': 'fáng jiān',
    '应该': 'yīng gāi', '地图': 'dì tú', '还书': 'huán shū', '着急': 'zháo jí', '睡着': 'shuì zháo', '为了': 'wèi le',
    '因为': 'yīn wèi', '认为': 'rèn wéi', '成为': 'chéng wéi', '作为': 'zuò wéi', '被': 'bèi', '了解': 'liǎo jiě',
    '处理': 'chǔ lǐ', '好处': 'hǎo chù', '差别': 'chā bié', '出差': 'chū chāi', '时差': 'shí chā', '差': 'chà',
    '长': 'cháng', '得': 'de', '地': 'de', '着': 'zhe', '了': 'le', '的': 'de', '个': 'ge', '吗': 'ma', '呢': 'ne', '吧': 'ba', '啊': 'a',
    '们': 'men', '还': 'hái', '行': 'xíng', '重': 'zhòng', '种': 'zhǒng', '教': 'jiāo', '为': 'wèi', '乐': 'lè',
    '都': 'dōu', '要': 'yào', '会': 'huì', '觉': 'jué', '相': 'xiāng', '便': 'biàn', '少': 'shǎo', '空': 'kōng', '数': 'shù',
    '好': 'hǎo', '看': 'kàn', '和': 'hé', '中': 'zhōng', '分': 'fēn', '干': 'gàn', '当': 'dāng', '号': 'hào', '家': 'jiā',
    '画': 'huà', '饭': 'fàn', '大': 'dà', '发': 'fā', '更': 'gèng', '没': 'méi', '难': 'nán', '倒': 'dào', '传': 'chuán',
    '量': 'liàng', '尽': 'jìn', '处': 'chù', '降': 'jiàng', '假': 'jià', '调': 'diào', '亲': 'qīn', '血': 'xuè', '朝': 'cháo',
    '王': 'Wáng', '李': 'Lǐ', '马马虎虎': 'mǎ ma hū hū', '早上好': 'zǎo shang hǎo', '不好意思': 'bù hǎo yì si', '来不及': 'lái bu jí', '来得及': 'lái de jí', '一日千里': 'yí rì qiān lǐ', '叶公好龙': 'Yè gōng hào lóng', '地上': 'dì shàng', '李白': 'Lǐ Bái', '长安': 'Cháng ān', '唐朝': 'Táng cháo', '明朝': 'Míng cháo', '清朝': 'Qīng cháo', '宋国': 'Sòng guó', '愚公': 'Yú gōng', '博瓦尔': 'Bó wǎ ěr', '故宫': 'Gù gōng', '紫禁城': 'Zǐ jìn chéng', '京剧': 'Jīng jù', '丝绸之路': 'Sī chóu zhī lù', '张': 'zhāng', '谁': 'shéi', '只': 'zhǐ', '这时': 'zhè shí', '那时候': 'nà shí hou', '这样': 'zhè yàng', '那样': 'nà yàng',
    '这里': 'zhè lǐ', '里面': 'lǐ miàn', '家里': 'jiā li', '里': 'lǐ', '上': 'shàng', '下': 'xià', '边': 'biān', '旁边': 'páng biān',
    '后边': 'hòu bian', '前边': 'qián bian', '外边': 'wài bian', '里边': 'lǐ bian', '左边': 'zuǒ bian', '南边': 'nán bian',
    '两边': 'liǎng biān', '身边': 'shēn biān', '海边': 'hǎi biān', '那个': 'nà ge', '这个': 'zhè ge', '几个': 'jǐ ge',
    '一个': 'yí ge', '个子': 'gè zi', '个人': 'gè rén', '学会': 'xué huì', '会说': 'huì shuō', '打工': 'dǎ gōng',
    '打开': 'dǎ kāi', '豆浆': 'dòu jiāng', '红包': 'hóng bāo', '请客': 'qǐng kè', '服务员': 'fú wù yuán', '喂': 'wéi',
    '先': 'xiān', '跟': 'gēn', '给': 'gěi', '冰雪节': 'bīng xuě jié', '春运': 'chūn yùn', '课间操': 'kè jiān cāo',
    '高考': 'gāo kǎo', '高铁': 'gāo tiě', '乌龙茶': 'wū lóng chá', '太极拳': 'tài jí quán', '大熊猫': 'dà xióng māo',
    '电子书': 'diàn zǐ shū', '普通话': 'pǔ tōng huà', '广东话': 'Guǎng dōng huà', '广东人': 'Guǎng dōng rén',
    '上海话': 'Shàng hǎi huà', '上海人': 'Shàng hǎi rén', '北京人': 'Běi jīng rén', '十几': 'shí jǐ', '几千': 'jǐ qiān', '几百': 'jǐ bǎi',
}
for w, p in MANUEL.items():
    ph[w] = [[x] for x in p.split()]
load_phrases_dict({k: v for k, v in ph.items() if len(k) > 1})
SINGLE = {w: p for w, p in MANUEL.items() if len(w) == 1}

def py_tok(tok):
    if tok in MANUEL: return MANUEL[tok].split()
    if len(tok) == 1 and tok in SINGLE: return [SINGLE[tok]]
    r = lazy_pinyin(tok, style=Style.TONE, errors='ignore')
    r = [x.replace('v', 'ü') for x in r]
    return r

NUM = set('零〇一二三四五六七八九十百千万两')
def sandhi(toks):
    """toks: liste de [car, pinyin] à plat ; tons de 一 et 不."""
    for i, (c, p) in enumerate(toks):
        nxt = toks[i + 1] if i + 1 < len(toks) else None
        prv = toks[i - 1] if i > 0 else None
        nt = tone(nxt[1]) if nxt and isH(nxt[0]) else None
        # ton d'origine du suivant (个 neutre = 4e ton à l'origine)
        if nxt and nxt[0] in '个': nt = 4
        if c == '只' and prv and prv[0] in NUM | set('几'):
            toks[i][1] = 'zhī'; continue
        if c == '不' and p in ('bù', 'bú', 'bu'):
            if p == 'bu': continue
            toks[i][1] = 'bú' if nt == 4 else 'bù'
        elif c == '一' and p in ('yī', 'yí', 'yì'):
            if prv and (prv[0] in '第十' or prv[0] in NUM): toks[i][1] = 'yī'; continue
            if nxt is None or not isH(nxt[0]) or (nxt[0] in NUM and nxt[0] not in '百千万') or nxt[0] in '月号日': toks[i][1] = 'yī'; continue
            toks[i][1] = 'yí' if nt in (4, 5) and nxt[0] in '个下样定次遍半位件块共段' or nt == 4 else 'yì'
    return toks

def sentence(zh):
    words = zh.split(); out = []; fixe = []
    flat = []
    for w in words:
        if all(c in PUNCT or c == '…' for c in w):
            out.append(w); flat.append([w, '']); continue
        p = py_tok(w)
        hs = [c for c in w if isH(c)]
        if len(p) == len(hs) - 1 and '儿' in hs:
            q = []; i = 0
            for c in hs:
                if c == '儿' and q and q[-1].endswith('r') and len(q) + (len(p) - i) < len(hs):
                    q[-1] = q[-1][:-1]; q.append('r')
                else:
                    q.append(p[i]); i += 1
            p = q
        if len(p) != len(hs):
            raise SystemExit(f'pinyin {w} {p}')
        cell = [[c, x] for c, x in zip(hs, p)]
        flat.extend(cell); out.append(cell)
        if w in MANUEL and len(w) > 1: fixe.append((cell, [x for _, x in cell]))
    sandhi(flat)
    for cell, xs in fixe:
        for k, x in enumerate(xs): cell[k][1] = x
    res = []
    for o in out:
        if isinstance(o, str): res.append(o)
        else:
            w = ''.join(c for c, _ in o)
            res.append([w, ' '.join(x for _, x in o)])
    return res

def gloss(w):
    if w in G: return G[w][1]
    if w in W: return W[w][2]
    if w in CH: return CH[w][2]
    return ''

texts = []; lex = {}
for lv in range(1, 7):
    for k, t in enumerate(parse(os.path.join(os.path.dirname(os.path.abspath(__file__)), f'n{lv}.txt'))):
        S = []
        for zh, fr in t['s']:
            toks = sentence(zh)
            for x in toks:
                if isinstance(x, list):
                    w = x[0]; g = gloss(w)
                    if len(w) > 1 and not all(c in NUM for c in w):
                        lex[w] = [x[1], g]
                    elif len(w) == 1 and w not in CH and g:
                        lex[w] = [x[1], g]
            S.append([toks, fr])
        texts.append({'id': f'{lv}-{k + 1}', 'lv': lv, 't': t['t'], 'z': t['z'], 's': S})

def addlex(toks):
    for x in toks:
        if isinstance(x, list):
            w = x[0]; g = gloss(w)
            if (len(w) > 1 and not all(c in NUM for c in w)) or (len(w) == 1 and w not in CH and g):
                lex[w] = [x[1], g]
expr = []
for lv in sorted(EXP):
    for k, (x, s, ex, tr) in enumerate(EXP[lv]):
        X = sentence(x); E2 = sentence(ex); addlex(X); addlex(E2)
        expr.append({'id': f'e{lv}-{k + 1}', 'lv': lv, 'x': X, 's': s, 'e': [E2, tr]})

js = '/* Textes de lecture de Hanzi Éclair : généré par outils/textes/construire_textes.py, ne pas modifier à la main. */\n'
js += 'const TEXTS=' + json.dumps(texts, ensure_ascii=False, separators=(',', ':')) + ';\n'
js += 'const EXPR=' + json.dumps(expr, ensure_ascii=False, separators=(',', ':')) + ';\n'
js += 'const LEX=' + json.dumps(lex, ensure_ascii=False, separators=(',', ':')) + ';\n'
open(sys.argv[1], 'w', encoding='utf8').write(js)
print(len(texts), 'textes', len(expr), 'expressions', len(lex), 'mots', len(js) // 1024, 'Ko')
