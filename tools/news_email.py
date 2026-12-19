#!/usr/bin/env python3
"""Render one week of 一周新闻 (news/w/<id>.json) as an e-mail (inline-styled HTML, readable offline in Mail).

  python3 tools/news_email.py 2026-W51 > /home/claude/news_mail.html     # prints size to stderr; keep < 64 KB (one Gmail tool call; Gmail clips at ~102 KB)
  python3 tools/news_email.py 2026-W51 --subject                           # prints the subject line
"""
import html, json, os, sys

ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
PAGE = 'https://7z8yknwhy6-cmd.github.io/hcs-audio/news/'
BG = {4: '#E7F2EE', 5: '#FBEFD9', 6: '#F9E1DA', 7: '#EADFF3'}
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
            o.append('<span class=h%d>%s</span>' % (min(lv, 7), e(w)))
        else:
            o.append(e(w))
    return ''.join(o)


def main():
    wid = sys.argv[1]
    for mode in (0, 1, 2):
        out, subj = render(wid, mode)
        if '--subject' in sys.argv:
            print(subj); return
        if len(out.encode('utf-8')) <= 62000:
            break
    sys.stdout.write(out)
    sys.stderr.write('%d bytes (mode %d)\n' % (len(out.encode('utf-8')), mode))


def render(wid, mode):
    W = json.load(open(os.path.join(ROOT, 'news', 'w', wid + '.json'), encoding='utf-8'))
    wk = int(wid.split('W')[1])
    subj = '一周新闻 · uge %d (%s–%s)' % (wk, dk_date(W['from']), dk_date(W['to']))
    D = W['dict']
    F = 'font-family:Songti SC,STSong,PingFang SC,serif'
    css = ('.h4{background:%s}.h5{background:%s}.h6{background:%s}.h7{background:%s}'
           '.z{font-family:Songti SC,STSong,PingFang SC,serif;font-size:19px;line-height:1.8;margin:0 0 10px}'
           '.t td{padding:2px 8px 2px 0;vertical-align:top}.t .w{font-family:Songti SC,STSong,PingFang SC,serif;font-size:16px;white-space:nowrap}'
           '.t .p{color:#0F6B5C;white-space:nowrap}.t .g{color:#444}' % (BG[4], BG[5], BG[6], BG[7]))
    h = ['<html><head><meta charset="utf-8"><style>%s</style></head><body>' % css,
         '<div style="max-width:640px;margin:0 auto;font:16px/1.5 -apple-system,Helvetica,Arial,sans-serif;color:#1d1d1f">']
    listed = set()
    h.append('<h1 style="%s;font-size:26px;margin:0">一周新闻 · 第%d周</h1>' % (F, wk))
    h.append('<p style="color:#6e6e73;margin:4px 0 10px">%s</p>' % e(W.get('intro_dk', '')))
    h.append('<p style="font-size:14px;margin:0 0 6px"><a href="%s#%s" style="color:#0F6B5C">Åbn på siden</a> (tryk på ord, ➕ til 认字卡) · '
             'farver: <span style="background:%s">HSK4</span> <span style="background:%s">HSK5</span> <span style="background:%s">HSK6</span> '
             '<span style="background:%s">HSK7–9</span></p>' % (PAGE, wid, BG[4], BG[5], BG[6], BG[7]))
    h.append('<ol style="padding-left:20px;margin:8px 0 20px">')
    for a in W['articles']:
        h.append('<li style="margin:3px 0"><a href="#a%d" style="color:#1d1d1f;text-decoration:none"><b style="color:%s;font-size:12px">%s</b> '
                 '<span style="%s">%s</span></a><br><span style="color:#6e6e73;font-size:13px">%s</span></li>'
                 % (a['n'], lvcolor(a['level']), e(a['level']), F, e(a['title_s']), e(a['dk_title'])))
    h.append('</ol>')
    for a in W['articles']:
        h.append('<hr style="border:0;border-top:1px solid #e4e0d8;margin:26px 0 14px">')
        h.append('<a name="a%d"></a><div style="font-size:12px;font-weight:700;color:#fff;background:%s;display:inline-block;padding:3px 9px;border-radius:8px">%s</div>'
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
                h.append('<p class=z>%s</p>' % para(p, D))
            h.append('</div>')
        ws = [w for w in words(a, D) if w not in listed and (D[w][3] == 'g' or (mode == 0 and D[w][2] >= 6))]   # Claude-glossed words + HSK6+; each word only once per mail
        listed.update(ws)
        if ws:
            h.append('<div style="font-size:13px;font-weight:700;color:#6e6e73;margin:14px 0 4px">ORD</div><table class=t style="border-collapse:collapse;font-size:14px;width:100%">')
            for w in ws:
                x = D[w]
                lim = 60 if mode < 2 else 28
                g = x[1] if len(x[1]) <= lim else x[1][:lim - 3] + '…'
                h.append('<tr><td class=w>%s<td class=p>%s<td class=g>%s' % (e(w), e(x[0]), e(g)))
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
    main()
