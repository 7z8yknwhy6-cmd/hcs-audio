#!/usr/bin/env python3
"""Add words to Peter's 认字卡 (kort/src.json) — the single source of all his Chinese vocabulary.

Usage (run from the repo root):
  python3 tools/add_words.py --key KEY --name NAME --source SOURCE --order N WORDS_FILE
  python3 tools/add_words.py --daily WORDS_FILE          # everyday hanzi -> deck "日常 YYYY-MM"

WORDS_FILE: UTF-8 text, one word per line:  hanzi<TAB>pinyin<TAB>meaning
  - pinyin and meaning may be empty; they are filled from kort/hsk.json when the word is there
  - number pinyin (ni3 hao3) is converted to tone marks
  - lines starting with # are ignored
Keys:  口语 lesson N -> k-lNN (source 口语, order N) · 汉语课 lesson N -> h-dbN (source 汉语课, order N)
       歇后语 -> x-xNN · everyday words -> d-YYYY-MM (source 日常, order YYYYMM)
       news words -> n-YYYY-WNN (source 新闻, added by tools/news_build.py --cards)
Existing decks are extended (words already in the deck are skipped); every new card gets t = today's date.
Prints a JSON summary. Exit code 1 if nothing valid was given.
"""
import argparse, datetime, json, os, re, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SRC = os.path.join(ROOT, 'kort', 'src.json')
HSK = os.path.join(ROOT, 'kort', 'hsk.json')
SOURCES = ('口语', '汉语课', '歇后语', '日常', '新闻')
HAN = re.compile(r'[㐀-鿿豈-﫿]')
TONES = {'a': 'āáǎà', 'e': 'ēéěè', 'i': 'īíǐì', 'o': 'ōóǒò', 'u': 'ūúǔù', 'ü': 'ǖǘǚǜ'}


def syl_marks(s):
    m = re.fullmatch(r'([a-zü:v]+)([1-5])', s, re.I)
    if not m:
        return s
    syl, t = m.group(1).replace('u:', 'ü').replace('v', 'ü'), int(m.group(2))
    if t == 5:
        return syl
    low = syl.lower()
    idx = next((low.find(c) for c in 'ae' if c in low), -1)
    if idx < 0 and 'ou' in low:
        idx = low.find('o')
    if idx < 0:
        idx = max(i for i, c in enumerate(low) if c in 'aeiouü')
    ch = low[idx]
    mark = TONES[ch][t - 1]
    if syl[idx].isupper():
        mark = mark.upper()
    return syl[:idx] + mark + syl[idx + 1:]


def num_to_marks(p):
    if not re.search(r'\d', p):
        return p
    return re.sub(r"[A-Za-züÜv:]+[1-5]", lambda m: syl_marks(m.group(0)), p)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--key'); ap.add_argument('--name'); ap.add_argument('--source')
    ap.add_argument('--order', type=int); ap.add_argument('--daily', action='store_true')
    ap.add_argument('words')
    a = ap.parse_args()
    today = datetime.date.today()
    if a.daily:
        a.key, a.name, a.source, a.order = 'd-%s' % today.strftime('%Y-%m'), '日常 %s' % today.strftime('%Y-%m'), '日常', int(today.strftime('%Y%m'))
    if not (a.key and a.source):
        sys.exit('--key and --source are required (or use --daily)')
    if a.source not in SOURCES:
        sys.exit('source must be one of ' + ', '.join(SOURCES))
    src = json.load(open(SRC, encoding='utf-8'))
    hsk = json.load(open(HSK, encoding='utf-8'))
    deck = src.get(a.key) or {'name': a.name or a.key, 'source': a.source, 'order': a.order or 0, 'cards': []}
    if a.name:
        deck['name'] = a.name
    if a.order is not None:
        deck['order'] = a.order
    deck['source'] = a.source
    have = {c['h'] for c in deck['cards']}
    added, skipped, filled = [], [], 0
    for raw in open(a.words, encoding='utf-8'):
        line = raw.rstrip('\n').strip('﻿')
        if not line.strip() or line.lstrip().startswith('#'):
            continue
        f = [x.strip() for x in line.split('\t')]
        if len(f) == 1:
            parts = f[0].split(None, 1)
            f = [parts[0], '', parts[1] if len(parts) > 1 else '']
        h, p, g = (f + ['', ''])[:3]
        if len(f) > 3:
            g = ' '.join(f[2:])
        if not HAN.search(h):
            continue
        if h in have:
            skipped.append(h); continue
        r = hsk.get(h)
        if not p and r:
            p = r[1]; filled += 1
        if not g and r:
            g = r[2]; filled += 1
        deck['cards'].append({'h': h, 'p': num_to_marks(p), 'g': g, 't': today.isoformat()})
        have.add(h); added.append(h)
    if not added and not skipped:
        print(json.dumps({'ok': False, 'reason': 'no Chinese words found'}, ensure_ascii=False)); sys.exit(1)
    deck['upd'] = today.isoformat()
    src[a.key] = deck
    tmp = SRC + '.tmp'
    with open(tmp, 'w', encoding='utf-8') as fh:
        json.dump(src, fh, ensure_ascii=False, separators=(',', ':'))
    json.load(open(tmp, encoding='utf-8'))
    os.replace(tmp, SRC)
    missing = [c['h'] for c in deck['cards'] if c['h'] in added and (not c['p'] or not c['g'])]
    print(json.dumps({'ok': True, 'deck': a.key, 'name': deck['name'], 'source': a.source, 'added': len(added),
                      'already_there': len(skipped), 'deck_size': len(deck['cards']), 'filled_from_hsk': filled,
                      'still_missing_pinyin_or_meaning': missing,
                      'NEXT_STEP_REQUIRED': ('Peter must be able to practise all 认字卡 words in voice mode in the Claude project: after the push, '
                                             'run python3 tools/vocab_docs.py /tmp/vocab and upload each listed file with the Projects tool '
                                             '(project_write path=<doc>, local_path=<file>). If there is no Projects tool, say so in the final message.') if added else ''},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
