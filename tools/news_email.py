#!/usr/bin/env python3
"""Render one week of 一周新闻 (news/w/<id>.json) as an e-mail (inline-styled HTML, readable offline in Mail).

  python3 tools/news_email.py 2026-W51 > /home/claude/news_mail.html     # prints size to stderr; keep < 64 KB (one Gmail tool call; Gmail clips at ~102 KB)
  python3 tools/news_email.py --day        # today's single article from the newest week (daily morning mail)
"""
import html, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'https://7z8yknwhy6-cmd.github.io/hcs-audio/news/'
BG = {4: '#0F6B5C', 5: '#B7791F', 6: '#C0392B', 7: '#6B3FA0'}   # text colours (Gmail strips background colours)
LV = {'HSK4': '#0F6B5C'}
VK = {'大陆': ('#B3261E', '大陆说法 · Kina selv'), '台湾': ('#1F7A4D', '台湾说法 · Taiwan'), '海外': ('#2B5C9E', '海外报道 · Omverdenen')}
MON = ['jan.', 'feb.', 'mar.', 'apr.', 'maj', 'jun.', 'jul.', 'aug.', 'sep.', 'okt.', 'nov.', 'dec.']
e = html.escape


def lvcolor(l):
    d = [int(c) for c in l if c.isdigit()]
    x = d[-1] if d else 5
    return {4: '#0F6B5C', 5: '#B7791F', 6: '#B3261E'}.get(x, '#6B3FA0')


def dk_date(s):
    y, m, d = s.split('-')
    return '%d. %s' % (int(d), MON[int(m) - 1])


def words(a, D):
    seen, out = set(), []
    for v in a['views']:
        for p in v['paras']:
            for w in p:
                x = D.get(w)
                if x and w not in seen and (x[2] >= 4 or (x[2] == 0 and x[3] == 'g' and len(w) > 1)):
                    seen.add(w); out.append(w)
    return out


def para(tokens, D):
    o = []
    for w in tokens:
        x = D.get(w)
        lv = x[2] if x else 0
        if x and lv >= 4:
            o.append('<span style="color:%s">%s</span>' % (BG[min(lv, 7)], e(w)))
        else:
            o.append(e(w))
    return ''.join(o)


def day_main():
    """--day: today's single article (Sun = 1st/easiest … Sat = 7th and any later ones) from the newest week. Writes news_mail_1.html."""
    import datetime, hashlib
    iss = json.load(open(os.path.join(ROOT, 'news', 'issues.json'), encoding='utf-8'))
    wid = iss[-1]['id']
    W = json.load(open(os.path.join(ROOT, 'news', 'w', wid + '.json'), encoding='utf-8'))
    n = len(W['articles'])
    day = (datetime.date.today().weekday() + 1) % 7      # Sun 0 … Sat 6
    idx = list(range(day, n)) if day == 6 else ([day] if day < n else [])
    if not idx:
        print(json.dumps({'skip': 'no article for today'})); return
    out, subj = render(wid, 1, idx, 1, 1)
    a = W['articles'][idx[0]]
    names = ['周日', '周一', '周二', '周三', '周四', '周五', '周六']
    subj = '一周新闻 · %s · %s · %s' % (names[day], a['level'], a['title_s'])
    fn = os.path.abspath('news_mail_1.html')
    open(fn, 'w', encoding='utf-8').write(out)
    print(json.dumps({'file': fn, 'subject': subj, 'link': PAGE + '#%s/%d' % (wid, a['n']), 'bytes': len(out.encode('utf-8')),
                      'sha256': hashlib.sha256(out.encode('utf-8')).hexdigest()}, ensure_ascii=False))


def main():
    """Writes news_mail_1.html (, news_mail_2.html …) in the current folder; each part < 62 KB. Prints subjects + sha256."""
    import hashlib
    wid = sys.argv[1]
    n = len(json.load(open(os.path.join(ROOT, 'news', 'w', wid + '.json'), encoding='utf-8'))['articles'])
    for parts in range(1, n + 1):
        size = -(-n // parts)
        groups = [list(range(i, min(i + size, n))) for i in range(0, n, size)]
        outs = [render(wid, 1, g, k + 1, len(groups)) for k, g in enumerate(groups)]
        if all(len(o[0].encode('utf-8')) <= 62000 for o in outs):
            break
    for f in [x for x in os.listdir('.') if x.startswith('news_mail_') and x.endswith('.html')]:
        os.remove(f)
    for k, (out, subj) in enumerate(outs, 1):
        fn = os.path.abspath('news_mail_%d.html' % k)
        open(fn, 'w', encoding='utf-8').write(out)
        print(json.dumps({'file': fn, 'subject': subj, 'bytes': len(out.encode('utf-8')),
                          'sha256': hashlib.sha256(out.encode('utf-8')).hexdigest()}, ensure_ascii=False))


def render(wid, mode, idx=None, part=1, parts=1):
    W = json.load(open(os.path.join(ROOT, 'news', 'w', wid + '.json'), encoding='utf-8'))
    wk = int(wid.split('W')[1])
    subj = '一周新闻 · uge %d (%s–%s)' % (wk, dk_date(W['from']), dk_date(W['to'])) + (' · del %d/%d' % (part, parts) if parts > 1 else '')
    arts = [a for i, a in enumerate(W['articles']) if idx is None or i in idx]
    D = W['dict']
    F = 'font-family:Songti SC,STSong,PingFang SC,serif'
    css = ('.h4{background:%s}.h5{background:%s}.h6{background:%s}.h7{background:%s}'
           '.z{font-family:Songti SC,STSong,PingFang SC,serif;font-size:19px;line-height:1.8;margin:0 0 10px}'
           '.t td{padding:2px 8px 2px 0;vertical-align:top}.t .w{font-family:Songti SC,STSong,PingFang SC,serif;font-size:16px;white-space:nowrap}'
           '.t .p{color:#0F6B5C;white-space:nowrap}.t .g{color:#444}' % (BG[4], BG[5], BG[6], BG[7]))
    h = ['<html><head><meta charset="utf-8"></head><body>',
         '<div style="max-width:640px;margin:0 auto;font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;color:#1d1d1f">']
    listed = set()
    h.append('<h1 style="%s;font-size:26px;margin:0">一周新闻 · 第%d周</h1>' % (F, wk))
    h.append('<p style="color:#6e6e73;margin:4px 0 10px">%s</p>' % e(W.get('intro_dk', '')))
    h.append('<p style="font-size:14px;margin:0 0 6px"><a href="%s#%s" style="color:#0F6B5C">Åbn på siden</a> (tryk på ord, ➕ til 认字卡) · '
             'farver: <b style="color:%s">HSK4</b> <b style="color:%s">HSK5</b> <b style="color:%s">HSK6</b> '
             '<b style="color:%s">HSK7–9</b></p>' % (PAGE, wid, BG[4], BG[5], BG[6], BG[7]))
    h.append('<ol style="padding-left:20px;margin:8px 0 20px">')
    for a in W['articles']:
        here = a in arts
        h.append('<li style="margin:3px 0%s">' % ('' if here else ';opacity:.5') + '<span style="color:#1d1d1f" title="%d"><b style="color:%s;font-size:12px">%s</b> '
                 '<span style="%s">%s</span></span><br><span style="color:#6e6e73;font-size:13px">%s</span></li>'
                 % (a['n'], lvcolor(a['level']), e(a['level']), F, e(a['title_s']), e(a['dk_title'])))
    h.append('</ol>')
    for a in arts:
        h.append('<hr style="border:0;border-top:1px solid #e4e0d8;margin:26px 0 14px">')
        h.append('<div title="%d" style="font-size:12px;font-weight:700;color:#fff;background:%s;display:inline-block;padding:3px 9px;border-radius:8px">%s</div>'
                 % (a['n'], lvcolor(a['level']), e(a['level'])))
        h.append('<h2 style="%s;font-size:23px;margin:8px 0 2px">%s</h2><div style="color:#6e6e73;font-size:14px">%s · %s</div>'
                 % (F, para(a['title'], D), e(a['dk_title']), e(a.get('topic', ''))))
        for v in a['views']:
            k = VK.get(v['k'])
            if k:
                h.append('<div style="border-left:3px solid %s;padding-left:12px;margin:16px 0 0"><div style="color:%s;font-size:13px;font-weight:700;margin-bottom:4px">%s</div>' % (k[0], k[0], k[1]))
            else:
                h.append('<div style="margin:16px 0 0">')
            for p in v['paras']:
                h.append('<p style="%s;font-size:19px;line-height:1.8;margin:0 0 10px">%s</p>' % (F, para(p, D)))
            h.append('</div>')
        ws = [w for w in words(a, D) if w not in listed and (D[w][3] == 'g' or (mode == 0 and D[w][2] >= 6))]   # Claude-glossed words + HSK6+; each word only once per mail
        listed.update(ws)
        if ws:
            h.append('<div style="font-size:13px;font-weight:700;color:#6e6e73;margin:14px 0 4px">ORD</div><table style="border-collapse:collapse;font-size:14px;width:100%">')
            for w in ws:
                x = D[w]
                lim = 60 if mode < 2 else 28
                g = x[1] if len(x[1]) <= lim else x[1][:lim - 3] + '…'
                h.append('<tr><td style="%s;font-size:16px;padding-right:8px">%s<td style="color:#0F6B5C;padding-right:8px">%s<td>%s' % (F, e(w), e(x[0]), e(g)))
            h.append('</table>')
        if a.get('dk'):
            h.append('<p style="font-size:14px;color:#444;margin:12px 0 4px"><b>Dansk resumé:</b> %s</p>' % e(a['dk']))
        if a.get('sources'):
            h.append('<p style="font-size:13px;margin:6px 0">Kilder: %s</p>' % ' · '.join(
                '<a href="%s" style="color:#B3261E">%s%s</a>' % (e(s['url']), e('[' + s['side'] + '] ' if s.get('side') else ''), e(s['name'])) for s in a['sources']))
    h.append('<p style="color:#6e6e73;font-size:13px;margin-top:26px">%d nøgleord fra ugen ligger i 认字卡 (bunken «%s»). Teksterne er Claudes egne resuméer af kilderne.</p></div>'
             % (len(W.get('key', [])), e(W.get('deck', ''))))
    h.append('</body></html>')
    return ''.join(h), subj


if __name__ == '__main__':
    day_main() if '--day' in sys.argv else main()
