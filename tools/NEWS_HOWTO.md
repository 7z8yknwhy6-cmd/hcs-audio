# 一周新闻 – weekly news page (https://7z8yknwhy6-cmd.github.io/hcs-audio/news/)

Reader: Peter, Danish sinology student (Uni Würzburg), focus on Buddhism. Chinese level: HSK4, starting HSK5.
Built every Saturday morning by a scheduled task, in the cloud (no Mac needed). Text only, no audio.

## Steps
1. Week = the 7 days ending on the run day (Sun–Sat). Id = ISO week of the Saturday, e.g. `2026-W52`.
2. Research the week's news with WebSearch/WebFetch (the shell cannot reach news sites). Use the source list below.
   Pick 6–8 stories: ~3 China/Taiwan politics & society, ~2 Buddhism (China, Tibet, Taiwan, rest of Asia, academia),
   ~1 Tibet/Xinjiang/religion policy or sinology/academia, + 本周简讯 (3–5 one-paragraph briefs) as the last article.
3. **Perspectives (required for every China/Taiwan/Tibet story):** separate views
   `大陆` (PRC media/officials: 新华社, 人民日报, 外交部, 国台办 …), `台湾` (中央社, 联合报, 陆委会, 外交部 …),
   `海外` (Reuters, RFA, VOA, DW, BBC, MERICS, Buddhistdoor …). Report what each side says, attributed, without own verdict.
   If one side is silent, say so plainly ("编写本文时，未能找到…官方说明") – never invent a position.
4. Write the draft JSON (format at the top of `tools/news_build.py`). All text is Claude's own Chinese summary –
   never copy article text; short quotes (< 15 words) only for key official wording. Every article has a Danish `dk` summary
   and Danish `dk_title`. Every source has a real URL that was actually read.
5. Gloss (`gloss`): Danish meaning + tone-marked pinyin for **every name/place/organisation** and every term not in HSK,
   plus contextual Danish meanings for important HSK5+ words. `key`: max 25 most useful news words → auto-cards.
6. `pip install --break-system-packages pypinyin jieba`. Run `python3 tools/news_build.py --check DRAFT.json` until `problems` is empty, every important word in `nomeaning_gloss_these` (names, places, terms) has a gloss and `p5` rises from first to last article.
   Then `python3 tools/news_build.py --cards DRAFT.json`, copy the draft to `news/drafts/`, commit and push to main.
   **Voice-mode word lists (always, after the push):** run `python3 tools/vocab_docs.py /tmp/vocab` and upload each file it lists with the Projects tool (`project_write`, path = its "doc", local_path = its "file"), so Peter can practise all 认字卡 words in voice mode in the Claude project. If the session has no Projects tool, say so in the final message.

7. **E-mail** (after the push): in the repo root run `python3 tools/news_email.py <id>` – it writes news_mail_1.html (… _2) and prints
   subject + sha256 for each part (each < 62 KB; Gmail strips background colours and <style>, so the script uses inline text colours).
   Send each part with the Gmail connector `send_message` to **nguyenpeter653@gmail.com**: `subject` as printed,
   `htmlBody` = `sha256:<sha256>:<file>`, `body` = one line with the page link. New message per part (no replyThreadId – a reply cannot take its text from a file).

## Difficulty ladder (articles ordered easiest → hardest)
Week 2026-W51 used: HSK4 · HSK4–5 · HSK5 · HSK5 · HSK5–6 · HSK6 · HSK6+ (简讯 in near-authentic 新闻体).
Target `p5` (% words HSK5+): ~8–12 → ~30–35 across the week.
Every 4 weeks, move the ladder one step up (drop the easiest slot, add a harder one at the top: HSK6+ → 新闻体原文风格).
Easy levels = short sentences, 口语-near, explain context; hard levels = 书面语, 据…报道, 其/该/此, 四字格, long attributive phrases.
Ladder step in effect: count weeks since 2026-W51 (k); step = floor(k/4).

## Storage
Each week ≈ 75 KB (+ draft ≈ 30 KB). Keep everything. Only if the repo's working tree exceeds 900 MB
(`du -sh --exclude=.git .`), delete the oldest `news/w/*.json` + `news/drafts/*` (and their entries in `news/issues.json`)
until under 850 MB, and mention it in the commit message. (The podcast audio, not the news, is what fills the repo.)

## 认字卡 integration
- `--cards` adds the `key` words to kort/src.json, deck `n-YYYY-WNN` "新闻 第NN周", source 新闻 (words already in any deck are skipped).
- Words Peter taps (➕) are stored in his browser (localStorage `rzk1.mine`, deck "新闻 · mine valg"), shared with 认字卡 because both pages are on the same site.

## Sources and access (tested 2026-12-19 with WebFetch)
Readable: 新华网 xinhuanet.com · 人民网 people.com.cn · 中国新闻网 chinanews.com.cn · Global Times · 中国外交部 mfa.gov.cn ·
中央社 cna.com.tw / Focus Taiwan · 联合新闻网 udn.com · Taipei Times · VOA 中文 · RFA 中文/English · China Media Project ·
China Digital Times · Sixth Tone · MERICS · What's on Weibo (some premium) · 端传媒 (most articles members-only) ·
Buddhistdoor Global · 凤凰网佛教 fo.ifeng.com · 人间福报 merit-times.com · Phayul · Tricycle (magazine paywalled) · AsiaNews.
Not readable: BBC 中文, DW 中文, 纽约时报中文网, 联合早报, Tagesschau (blocked) · 澎湃新闻, SCMP, 中国西藏网 (only old cached copies) ·
中国佛教协会 chinabuddhism.com.cn (empty) · Lion's Roar (error). Use WebSearch for their stories via other outlets.
