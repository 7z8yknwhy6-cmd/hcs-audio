#!/usr/bin/env python3
"""Build one week of 一周新闻 (news/) from a draft written by Claude.

Usage (from the repo root):
  python3 tools/news_build.py DRAFT.json            # writes news/w/<id>.json + updates news/issues.json
  python3 tools/news_build.py DRAFT.json --cards    # ... and adds the draft's "key" words to 认字卡 (kort/src.json, deck 新闻 第NN周)
  python3 tools/news_build.py --check DRAFT.json    # only report problems (unknown names, level gradient), write nothing

Draft format (UTF-8 JSON):
{
  "id": "2026-W51", "from": "2026-12-13", "to": "2026-12-19",
  "intro_dk": "One or two Danish sentences about the week.",
  "gloss": {"陈斌华": ["Chén Bīnhuá", "talsperson for Kinas Taiwan-kontor"], ...},   # contextual meanings (Danish), every name
  "key": ["认知战", ...],                     # <= 25 most useful words -> automatic 认字卡 cards
  "articles": [                               # easiest first, hardest last
    {"title": "...", "dk_title": "...", "level": "HSK4", "topic": "两岸", "date": "2026-12-16",
     "views": [{"k": "大陆", "paras": ["...", "..."]}, {"k": "台湾", "paras": [...]}, {"k": "海外", "paras": [...]}],
     "sources": [{"name": "新华网", "url": "https://...", "side": "大陆"}],
     "dk": "Danish summary (2-4 sentences)"}
  ]
}
view "k": 大陆 | 台湾 | 海外 | "" (neutral intro without label). Text: simplified Chinese.

Output per word in "dict": [pinyin, meaning, hsk_level(0 = not in HSK), origin('g' = Claude gloss, 'h' = HSK list, 'c' = only composed from characters -> add a gloss if it matters)].
"""
import warnings
warnings.filterwarnings('ignore')
import argparse, datetime, json, os, re, subprocess, sys, tempfile

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
HSK = json.load(open(os.path.join(ROOT, 'kort', 'hsk.json'), encoding='utf-8'))
SRC = json.load(open(os.path.join(ROOT, 'kort', 'src.json'), encoding='utf-8'))
NEWS = os.path.join(ROOT, 'news')
HAN = re.compile(r'[㐀-鿿豈-﫿]')
MAXLEN = 8
CARDS_SET = set()

try:
    from pypinyin import pinyin as _py, Style
    def py(s):
        return ''.join(x[0] for x in _py(s, style=Style.TONE, heteronym=False))
except Exception:  # pypinyin missing: pip install --break-system-packages pypinyin
    def py(s):
        return ''


def general_vocab(min_freq=50):
    """Common words from jieba's dictionary (segmentation only; meanings come from gloss/HSK)."""
    try:
        import jieba
        path = jieba.get_dict_file().name if hasattr(jieba, 'get_dict_file') else os.path.join(os.path.dirname(jieba.__file__), 'dict.txt')
    except Exception:  # pip install --break-system-packages jieba
        return set()
    out = set()
    with open(path, encoding='utf-8') as fh:
        for line in fh:
            f = line.split()
            if len(f) >= 2 and 2 <= len(f[0]) <= 4 and HAN.search(f[0]) and int(f[1]) >= min_freq:
                out.add(f[0])
    return out


def hsk_py(r):
    return re.sub(r'\s+', '', r[1]) if r else ''


def tokenize(text, vocab, glossed=()):
    """Split text into tokens: runs of non-Han text stay whole; Han runs are segmented with
    dynamic programming (fewest/most likely words; glossed words preferred, unknown single chars penalised)."""
    out, i = [], 0
    while i < len(text):
        if not HAN.match(text[i]):
            j = i
            while j < len(text) and not HAN.match(text[j]):
                j += 1
            out.append(text[i:j]); i = j; continue
        j = i
        while j < len(text) and HAN.match(text[j]):
            j += 1
        out += seg(text[i:j], vocab, glossed); i = j
    return out


def seg(run, vocab, glossed):
    n = len(run)
    best = [0.0] + [1e9] * n
    back = [0] * (n + 1)
    for e in range(1, n + 1):
        for L in range(1, min(MAXLEN, e) + 1):
            w = run[e - L:e]
            if L > 1 and w not in vocab:
                continue
            if w in glossed:
                c = 0.85
            elif L == 1:
                c = 1.3 if w in HSK else 2.5          # discourage splitting into single characters
            else:
                c = 1.0 if (w in HSK or w in CARDS_SET) else 1.25   # general-dictionary words a bit less preferred
            if best[e - L] + c < best[e] - 1e-9:
                best[e] = best[e - L] + c; back[e] = L
    toks, e = [], n
    while e > 0:
        toks.append(run[e - back[e]:e]); e -= back[e]
    return toks[::-1]


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('draft'); ap.add_argument('--cards', action='store_true'); ap.add_argument('--check', action='store_true')
    a = ap.parse_args()
    d = json.load(open(a.draft, encoding='utf-8'))
    gloss = {k: v for k, v in (d.get('gloss') or {}).items() if HAN.search(k)}
    in_cards = {}
    for dk, deck in SRC.items():
        for c in deck.get('cards', []):
            in_cards.setdefault(c['h'], deck.get('name', dk))
    GEN = general_vocab()
    CARDS_SET.update(in_cards)
    vocab = set(HSK) | set(gloss) | set(in_cards) | GEN
    dic, problems, arts = {}, [], []

    def add(w):
        if w in dic or not HAN.search(w):
            return
        r = HSK.get(w)
        lvl = r[0] if r else 0
        if w in gloss:
            p, g = (gloss[w] + ['', ''])[:2]
            dic[w] = [p or hsk_py(r) or py(w), g or (r[2] if r else ''), lvl, 'g']
        elif r:
            dic[w] = [hsk_py(r), r[2], lvl, 'h']
        else:  # word known only from the general dictionary: meaning composed from its characters
            parts = [c + ' ' + HSK[c][2].split(';')[0] for c in w if c in HSK]
            dic[w] = [py(w), ('≈ ' + ' + '.join(parts)) if len(w) > 1 and parts else '', 0, 'c']

    def tok(text):
        t = tokenize(text, vocab, gloss)
        for x in t:
            add(x)
        # flag runs of >=2 single unknown characters: probably an unglossed name or term
        run = []
        for x in t + ['.']:
            if len(x) == 1 and HAN.match(x) and x not in HSK and x not in gloss:
                run.append(x)
            else:
                if len(run) >= 1 and (len(run) >= 2 or not HSK.get(run[0])):
                    problems.append('unglossed: ' + ''.join(run) + '   …' + text[:30])
                run = []
        return t

    for n, art in enumerate(d['articles'], 1):
        title = tok(art['title'])
        views, words = [], []
        for v in art.get('views', []):
            paras = [tok(p) for p in v.get('paras', []) if p.strip()]
            for p in paras:
                words += [x for x in p if HAN.search(x)]
            views.append({'k': v.get('k', ''), 'paras': paras})
        tot = len(words) or 1
        lv = [dic[w][2] for w in words]
        stats = {'words': len(words), 'p5': round(100 * sum(1 for x in lv if x >= 5) / tot), 'p7': round(100 * sum(1 for x in lv if x >= 7) / tot),
                 'p0': round(100 * sum(1 for x in lv if x == 0) / tot), 'chars': sum(len(w) for w in words)}
        arts.append({'n': n, 'title': title, 'title_s': art['title'], 'dk_title': art.get('dk_title', ''), 'level': art.get('level', ''),
                     'topic': art.get('topic', ''), 'date': art.get('date', ''), 'views': views, 'sources': art.get('sources', []),
                     'dk': art.get('dk', ''), 'stats': stats})

    key = [w for w in d.get('key', []) if HAN.search(w)]
    for w in key:
        add(w)
    week = re.search(r'W(\d+)', d['id'])
    deck_name = '新闻 第%s周' % (int(week.group(1)) if week else d['id'])
    out = {'id': d['id'], 'from': d.get('from', ''), 'to': d.get('to', ''), 'intro_dk': d.get('intro_dk', ''),
           'deck': deck_name, 'key': key, 'articles': arts, 'dict': dic,
           'built': datetime.datetime.now().isoformat(timespec='minutes')}

    used = set()
    for x in arts:
        for v in x['views']:
            for p in v['paras']:
                used.update(p)
    nomean = sorted(w for w, e in dic.items() if e[3] == 'c' and w in used)
    report = {'nomeaning_gloss_these': nomean, 'id': d['id'], 'articles': [{'n': x['n'], 'level': x['level'], 'title': x['title_s'], **x['stats']} for x in arts],
              'dict_words': len(dic), 'key_words': len(key), 'problems': sorted(set(problems))}
    p5 = [x['stats']['p5'] for x in arts]
    if any(p5[i] > p5[i + 1] + 4 for i in range(len(p5) - 1)):
        report['warning'] = 'difficulty (p5 = %% words HSK5+) is not rising: %s' % p5
    if a.check:
        print(json.dumps(report, ensure_ascii=False, indent=1)); return

    os.makedirs(os.path.join(NEWS, 'w'), exist_ok=True)
    path = os.path.join(NEWS, 'w', d['id'] + '.json')
    with open(path, 'w', encoding='utf-8') as fh:
        json.dump(out, fh, ensure_ascii=False, separators=(',', ':'))
    ip = os.path.join(NEWS, 'issues.json')
    issues = json.load(open(ip, encoding='utf-8')) if os.path.exists(ip) else []
    issues = [x for x in issues if x['id'] != d['id']]
    issues.append({'id': d['id'], 'from': d.get('from', ''), 'to': d.get('to', ''), 'n': len(arts),
                   'titles': [x['title_s'] for x in arts], 'levels': [x['level'] for x in arts]})
    issues.sort(key=lambda x: x['id'])
    with open(ip, 'w', encoding='utf-8') as fh:
        json.dump(issues, fh, ensure_ascii=False, indent=1)

    if a.cards and key:
        new = [w for w in key if w not in in_cards]
        if new:
            with tempfile.NamedTemporaryFile('w', suffix='.txt', delete=False, encoding='utf-8') as fh:
                for w in new:
                    fh.write('%s\t%s\t%s\n' % (w, dic[w][0], dic[w][1]))
            order = int(d['id'].replace('-W', '')) if week else 0
            r = subprocess.run([sys.executable, os.path.join(ROOT, 'tools', 'add_words.py'), '--key', 'n-' + d['id'], '--name', deck_name,
                                '--source', '新闻', '--order', str(order), fh.name], capture_output=True, text=True)
            report['cards'] = (r.stdout or r.stderr).strip()
            os.unlink(fh.name)
        else:
            report['cards'] = 'all key words already in 认字卡'
    report['written'] = os.path.relpath(path, ROOT)
    print(json.dumps(report, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
