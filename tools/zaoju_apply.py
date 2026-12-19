#!/usr/bin/env python3
"""造句 (zaoju/) – Peter's sentence practice. Sentences arrive in branch `zaoju-inbox` (folder inbox/, one JSON list per batch,
written by zaoju/index.html via the GitHub API). Corrections are published in zaoju/rettelser.json on main.

  python3 tools/zaoju_apply.py --list INBOX_DIR                 # print all waiting sentences (JSON)
  python3 tools/zaoju_apply.py --apply CORR.json INBOX_DIR      # merge corrections into zaoju/rettelser.json,
                                                                # print the inbox files that are fully done (delete them on the branch)
CORR.json: [{"id": "...", "ok": false, "fix": "minimal correction", "native": "natural version", "dk": "Danish explanation"}]
ok = true when the sentence is already correct (fix may then be empty; native may still offer a more natural variant).
"""
import argparse, datetime, glob, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
OUT = os.path.join(ROOT, 'zaoju', 'rettelser.json')
try:
    from pypinyin import pinyin as _py, Style
    try:
        import warnings; warnings.filterwarnings('ignore'); import jieba; jieba.setLogLevel(60)
        cut = lambda s: list(jieba.cut(s))
    except Exception:
        cut = lambda s: list(s)
    def py(s):  # pinyin grouped by word: liǎng guó lǐngdǎorén huìwù …
        out = ''
        for w in cut(s):
            if any('\u3400' <= c <= '\u9fff' for c in w):
                out += ('' if not out or out.endswith(' ') else ' ') + ''.join(x[0] for x in _py(w, style=Style.TONE)) + ' '
            else:
                out = out.rstrip() + w + ('' if w.strip() == '' else ' ')
        return out.strip()
except Exception:  # pip install --break-system-packages pypinyin
    def py(s):
        return ''


def inbox(d):
    out = {}
    for f in sorted(glob.glob(os.path.join(d, 'inbox', '*.json'))):
        try:
            for x in json.load(open(f, encoding='utf-8')):
                out[x['id']] = dict(x, _file=os.path.relpath(f, d))
        except Exception as e:
            print('bad file', f, e, file=sys.stderr)
    return out


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--list'); ap.add_argument('--apply', nargs=2, metavar=('CORR', 'INBOX_DIR'))
    a = ap.parse_args()
    have = json.load(open(OUT, encoding='utf-8')) if os.path.exists(OUT) else []
    done_ids = {x['id'] for x in have}
    if a.list:
        items = [v for k, v in inbox(a.list).items() if k not in done_ids]
        print(json.dumps(items, ensure_ascii=False, indent=1)); return
    if not a.apply:
        ap.error('use --list or --apply')
    corr = {c['id']: c for c in json.load(open(a.apply[0], encoding='utf-8'))}
    box = inbox(a.apply[1])
    today = datetime.date.today().isoformat()
    added = 0
    for i, c in corr.items():
        x = box.get(i)
        if not x or i in done_ids:
            continue
        nat = (c.get('native') or '').strip()
        have.append({'id': i, 'w': x['w'], 'wp': x.get('p', ''), 'g': x.get('g', ''), 's': x['s'], 'mode': x.get('mode', ''),
                     'ok': bool(c.get('ok')), 'fix': (c.get('fix') or '').strip(), 'native': nat, 'np': py(nat) if nat else '',
                     'dk': (c.get('dk') or '').strip(), 't': x.get('t', ''), 'r': today})
        done_ids.add(i); added += 1
    have.sort(key=lambda r: r.get('t', ''))
    os.makedirs(os.path.dirname(OUT), exist_ok=True)
    with open(OUT, 'w', encoding='utf-8') as fh:
        json.dump(have, fh, ensure_ascii=False, indent=1)
    files = {}
    for i, x in box.items():
        files.setdefault(x['_file'], []).append(i in done_ids)
    print(json.dumps({'added': added, 'total': len(have), 'missing': [i for i in box if i not in done_ids],
                      'inbox_files_done': [f for f, v in files.items() if all(v)]}, ensure_ascii=False, indent=1))


if __name__ == '__main__':
    main()
