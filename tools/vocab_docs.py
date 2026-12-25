#!/usr/bin/env python3
"""Build the voice-mode word lists for the Claude project from kort/src.json (all of Peter's 认字卡 vocabulary).

Usage (from the repo root):  python3 tools/vocab_docs.py OUT_DIR
Writes three Markdown files to OUT_DIR, one per project doc (the file name = the doc name in the project):
  认字卡 ordliste – 口语.md            all 口语 lessons (k-…), by lesson
  认字卡 ordliste – 汉语课.md          all 汉语课 decks (h-…): lessons, date decks, thematic decks
  认字卡 ordliste – 日常, 新闻, 歇后语.md   everything else (d-…, n-…, x-…)
Then upload each one with the Projects tool: project_write path "claude/<file name>", local_path <file>.
(Same paths every time, so the docs are replaced, never duplicated.)
"""
import json, os, sys, datetime

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
src = json.load(open(os.path.join(ROOT, 'kort', 'src.json'), encoding='utf-8'))
out = sys.argv[1] if len(sys.argv) > 1 else '.'
os.makedirs(out, exist_ok=True)
today = datetime.date.today().isoformat()

HOWTO = """## Sådan øver Claude med Peter (især i voice mode på mobilen)
- Peter (dansk, HSK4 → HSK5) siger fx "Øv 口语 第10课", "Øv 汉语课 第七课", "Øv de nyeste ord" eller "Bland alle lektioner". Brug kun ord fra denne liste.
- Én ting ad gangen, kort: sig ordet på kinesisk (tydeligt, gerne to gange), vent på svaret, giv kort feedback på dansk. Ingen lange forklaringer i voice mode.
- Skift mellem: (1) kinesisk → Peter siger betydningen, (2) dansk/tysk/engelsk → Peter siger ordet på kinesisk, (3) Peter laver en kort sætning med ordet, (4) et lille rollespil om lektionens emne.
- Ord, Peter ikke kan, kommer igen senere i samme øvning. Slut med en kort liste over de svære ord.
- Betydninger står som på kortene: tysk for 口语, engelsk for 汉语课, dansk for 新闻/歇后语. "ZEW" = måleord. Dato = hvornår ordet kom i 认字卡.
"""

def lesson_sort(item):
    k, d = item
    return (d.get('order', 0), k)

groups = [
    ('认字卡 ordliste – 口语', lambda k, d: d['source'] == '口语'),
    ('认字卡 ordliste – 汉语课', lambda k, d: d['source'] == '汉语课'),
    ('认字卡 ordliste – 日常, 新闻, 歇后语', lambda k, d: d['source'] not in ('口语', '汉语课')),
]
summary = []
for title, pick in groups:
    decks = sorted([(k, d) for k, d in src.items() if pick(k, d)], key=lesson_sort)
    n = sum(len(d['cards']) for _, d in decks)
    lines = [f'# {title}', '',
             f'Kopi af Peters 认字卡 (kort/src.json i GitHub-repoet 7z8yknwhy6-cmd/hcs-audio), genereret {today} med tools/vocab_docs.py. '
             f'{n} ord i {len(decks)} bunker. Opdateres hver gang der kommer nye ord i 认字卡.', '', HOWTO,
             '## Bunker', '', ', '.join(f"{d['name']} ({len(d['cards'])})" for _, d in decks), '']
    for k, d in decks:
        name = d['name'] if d['name'].startswith(d['source']) else f"{d['source']} {d['name']}"
        lines += [f'## {name}', '', '| 汉字 | pinyin | betydning | dato |', '|---|---|---|---|']
        for c in d['cards']:
            h = c['h'].replace('瑞雪北丰年', '瑞雪兆丰年')
            cell = lambda s: (s or '').replace('|', '/').replace('\n', ' ').strip()
            lines.append(f"| {cell(h)} | {cell(c.get('p'))} | {cell(c.get('g'))} | {c.get('t', '')} |")
        lines.append('')
    path = os.path.join(out, title + '.md')
    open(path, 'w', encoding='utf-8').write('\n'.join(lines))
    summary.append({'doc': 'claude/' + title + '.md', 'file': path, 'decks': len(decks), 'words': n, 'kb': round(os.path.getsize(path) / 1024)})
print(json.dumps(summary, ensure_ascii=False, indent=1))
