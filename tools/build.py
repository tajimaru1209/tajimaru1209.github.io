#!/usr/bin/env python3
"""apps.txt（分類・紹介文）と apps.json（ストア情報）から ../index.html を作る。"""
import datetime, json, re, pathlib, unicodedata
import common
from common import VIEWS
from html import escape as h
H = pathlib.Path(__file__).parent
ROOT = 'https://tajimaru1209.github.io/'
A = json.loads((H/'apps.json').read_text())
cats, todo = common.load(A)
for i in todo: print('分類が未設定（仮で掲載）:', i, A[i]['ja'])
ids = [a[0] for c in cats for a in c['apps']]
assert len(ids) == len(A)
N = len(ids)
t = lambda ja, en: h(ja) if ja == en else f'<span lang="ja">{h(ja)}</span><span lang="en">{h(en)}</span>'
short = lambda n: re.split(r'\s*[:：｜]\s*|\s+[-–]\s+|(?<=。)-\s', n)[0]
name = lambda r: t(short(r['ja']), short(r['en']))
def price(r):
    ja = '無料' if r['pja'] in ('Free', '無料') else r['pja']; en = 'Free' if r['pen'] in ('Free', '無料') else r['pen']
    if 'jp' not in r['stores']: ja += '・海外ストアのみ'
    if r['stores'] == ['jp']: en += ' · Japan store only'
    return t(ja, en)
def link(i, r):   # 日本と海外の両方にあれば国の指定なし（見る人の国のストアが開く）
    st = r['stores']; c = '' if 'jp' in st and len(st) > 1 else ('us' if 'us' in st else st[0]) + '/'
    return f'https://apps.apple.com/{c}app/id{i}'
def norm(x):   # 全角半角・大文字小文字・ひらがなカタカナの違いを無くす（template.html の norm と同じ）
    return re.sub('[ァ-ヶ]', lambda m: chr(ord(m[0])-96), unicodedata.normalize('NFKC', x).lower())
# 言い換えでも探せるようにする。どれか1語を含むアプリは、同じ行の他の語でも見つかる
SYN = [l.split() for l in '''猫 ねこ cat cats
犬 いぬ dog dogs
写真 しゃしん カメラ camera photo photos
動画 どうが video videos
漢字 かんじ kanji
英語 えいご 英単語 english
韓国語 かんこくご korean
中国語 ちゅうごくご chinese
野球 やきゅう baseball
地図 ちず map maps
音楽 おんがく music
掃除 そうじ cleaning
歩数計 散歩 さんぽ ウォーキング walk walking
赤ちゃん ベビー baby
免許 資格 しかく 国家試験 licence license
節約 貯金 お金 おかね money
ホラー 怖い こわい 怪談 horror ghost'''.splitlines()]
def more(q):
    has = lambda w: re.search(rf'(?<![a-z0-9]){w}(?![a-z0-9])', q) if w.isascii() else norm(w) in q
    return ' '.join([q] + [norm(w) for g in SYN if any(map(has, g)) for w in g])
where = {a[0]: ' '.join([c['ja'], c['en'], *s[0]]) for c in cats for s in c['subs'] for a in s[1]}
DESC = json.loads((H/'descs.json').read_text())   # 検索・AI向けの長めの説明（無いアプリは紹介文を使う）
def site(i): return DESC.get(i, {}).get('site') or A[i]['site']
def more_link(i): return f'<a class="d" href="{h(site(i))}" aria-label="{h(short(A[i]["ja"]))} 詳細 / Details">{t("詳細", "Details")}</a>' if site(i) else ''
def row(a, v=None):
    i, ja, en = a; r = A[i]
    q = '' if v else f' data-q="{h(more(norm(" ".join([r["ja"], r["en"], ja, en, where[i]]))))}"'
    return f'<li data-v="{" ".join(v or common.views(r))}"{q}><a href="{link(i,r)}"><img src="img/{i}.jpg" alt="" width="64" height="64" loading="lazy"><span><b>{name(r)}</b><i>{t(ja,en)}</i><small>{price(r)}</small></span></a>{more_link(i)}</li>'
def count(al, ja='{}', en='{}'):
    """表示対象ごとの本数。(0本でない対象, HTML)"""
    n = {v: sum(v in common.views(A[a[0]]) for a in al) for v in VIEWS}
    return ' '.join(v for v in VIEWS if n[v]), ''.join(f'<span data-v="{v}">{t(ja.format(n[v]), en.format(n[v]))}</span>' for v in VIEWS if n[v])
def feat(a, v):
    i, ja, en = a; r = A[i]
    im = lambda f, l='': f'<img {l} src="img/{i}-{f}.jpg" alt="{h(short(r["ja"] if f=="s" else r["en"]))}" width="600" height="1300" loading="lazy">'
    shots = im('s', 'lang="ja"') + im('e', 'lang="en"') if f'{i}-e.jpg' in r['img'] else im('s') if f'{i}-s.jpg' in r['img'] else ''
    return f'<li data-v="{" ".join(v)}"><a href="{link(i,r)}"><div class="txt"><img src="img/{i}.jpg" alt="" width="64" height="64" loading="lazy"><b>{name(r)}</b><i>{t(ja,en)}</i></div><div class="phone">{shots}</div></a></li>'
nav = secs = first = ''   # カテゴリの見出しとメニューは、日本語画面でも英語で出す（日本語名は検索にだけ使う）
for c in cats:
    v, n = count(c['apps'])
    nav += f'<a href="#{c["id"]}" data-v="{v}">{h(c["en"])} <small>{n}</small></a>'
    subs = ''
    for (sj, se), ap in c['subs']:
        sv, sn = count(ap, '{}本', '{} apps')
        pv = ''.join(f'<img data-v="{" ".join(x)}" src="img/{a[0]}.jpg" alt="" width="40" height="40" loading="lazy">' for a, x in common.pick(ap, A, 6))
        subs += f'<details data-v="{sv}"><summary><h3>{t(sj,se)}</h3><em>{pv}</em><small>{sn}</small></summary><ul class="rows">{"".join(map(row,ap))}</ul></details>'
    sec = f'''<section id="{c["id"]}" data-v="{v}" style="--c:{c["color"]}"><div class="stage"><header><h2>{h(c["en"])}</h2><p>{t(c["dja"],c["den"])}</p></header><ul class="feat">{"".join(feat(a,x) for a, x in common.pick(c["apps"], A, 3, pin=c["pins"]))}</ul></div><div class="subs">{subs}</div></section>\n'''
    if first: secs += sec
    else: first = sec   # 先頭のカテゴリは冒頭のすぐ下に置く
every = [a for c in cats for a in c['apps']]
hot = ''.join(row(a, v) for a, v in common.pick(every, A, 6))
new = {}
for v in VIEWS:
    for a in sorted((a for a in every if v in common.views(A[a[0]])), key=lambda a: (A[a[0]]['date'], a[0]), reverse=True)[:6]: new.setdefault(a[0], (a, []))[1].append(v)
new = ''.join(row(a, v) for a, v in sorted(new.values(), key=lambda x: (A[x[0][0]]['date'], x[0][0]), reverse=True))
# 動画コーナー：movies.txt の順。動画は押されるまで読み込まない
MV = H.parent/'movies'; mov = ''; mviews = set()
def clip(i, l, tag):
    n = short(A[i]['ja' if l == 'ja' else 'en']); f = f'movies/{i}-{l}'
    w, ht = common.jpg_size(MV/f'{i}-{l}.jpg')
    return f'<div class="clip"{tag} style="aspect-ratio:{w}/{ht}"><video src="{f}.mp4" poster="{f}.jpg" width="{w}" height="{ht}" preload="none" playsinline tabindex="-1" aria-label="{h(n)}"></video><button class="play" type="button" aria-label="{h(n)} {"を再生" if l == "ja" else "– play video"}"></button></div>'
for l in (H/'movies.txt').read_text().splitlines():
    if not l.strip() or l[0] == '#': continue
    i, ja, en, *src = l.split('|')
    if i not in A: continue   # 配信終了
    ls = [x for x in ('ja', 'en') if (MV/f'{i}-{x}.mp4').exists()]; r = A[i]
    v = ['all'] * ('ja' in ls) + [m for m, x in (('jp', 'ja'), ('en', 'en')) if m in r['m'] and x in ls]; mviews |= set(v)
    clips = ''.join(clip(i, x, f' lang="{x}"' if len(ls) > 1 else '') for x in ls)
    rw, rh = common.jpg_size(MV/f'{i}-{ls[0]}.jpg')
    mov += f'<li data-v="{" ".join(v)}" style="--r:{rw/rh:.4f}">{clips}<a href="{link(i,r)}"><img src="img/{i}.jpg" alt="" width="48" height="48" loading="lazy"><span><b>{name(r)}</b><i>{t(ja,en)}</i></span></a>{f"<small>{h(src[0])}</small>" if src else ""}</li>'
if mov: mov = f'<div class="stage movies" data-v="{" ".join(v for v in VIEWS if v in mviews)}"><header><h2>Movies</h2><p>{t("30秒足らずで、どんなアプリか分かります。押すと音が出ます。", "See what each app is like in under 30 seconds. Plays with sound.")}</p></header><ul>{mov}</ul></div>'
# 冒頭のアイコンの壁：各カテゴリから順番に取る
pool = [[a[0] for a in common.top(c['apps'], A, 'all', 99)] for c in cats]
wall = [p[k] for k in range(12) for p in pool if k < len(p)][:70]
wall = ''.join(f'<img src="img/{i}.jpg" alt="" width="96" height="96">' for i in wall)
LK = [l.split() for l in (H/'links.txt').read_text().splitlines() if l.strip() and l[0] != '#']
def links(foot):   # メールは、上では「メール」、下ではアドレスそのものを見せる
    def lab(n, u): return (h(u[7:]) if foot else t('メール', 'Email')) if u.startswith('mailto:') else h(n.replace('_', ' '))
    return ''.join(f'<a href="{h(u)}">{lab(n, u)}</a>' for n, u in LK)
def desc(a): return DESC.get(a[0], {}).get('desc') or (a[2] if 'en' in A[a[0]]['m'] else a[1])
full = lambda i: A[i]['en' if 'en' in A[i]['m'] else 'ja']
def item(a):
    i = a[0]; r = dict(zip(['@type','name','operatingSystem','applicationCategory','installUrl','description'], ['MobileApplication', full(i), 'iOS', A[i]['genre'], link(i, A[i]), desc(a)]))
    return r | ({'url': site(i)} if site(i) else {})
ld = json.dumps([{"@context":"https://schema.org","@type":"Person","name":"Hiroaki Tajima","url":ROOT,"jobTitle":"Independent iOS developer","sameAs":[u for _, u in LK if u.startswith('http')]},
    {"@context":"https://schema.org","@type":"ItemList","name":"iPhone apps by Hiroaki Tajima","numberOfItems":N,"itemListElement":[{"@type":"ListItem","position":k+1,"item":item(a)} for k, a in enumerate(every)]}], ensure_ascii=False).replace('<','\\u003c')
o = (H/'template.html').read_text()
for k, v in dict(NAV=nav, SECS=secs, FIRST=first, WALL=wall, LD=ld, NEW=new, LINKS=links(False), FOOT=links(True), HOT=hot, MOVIES=mov, N=str(N)).items(): o = o.replace('{{'+k+'}}', v)
I = H.parent/'index.html'; changed = not I.exists() or I.read_text() != o; I.write_text(o)
# sitemap.xml：今ある行は残し、新作のサイトだけ足す。トップの日付はページが変わった日
today = (datetime.datetime.now(datetime.timezone.utc) + datetime.timedelta(hours=9)).date().isoformat()
M = H.parent/'sitemap.xml'; x = M.read_text(); have = set(re.findall('<loc>(.*?)</loc>', x))
add = sorted({site(i).rstrip('/') + '/' for i in ids if site(i)} - have)
x = x.replace('</urlset>', ''.join(f'  <url><loc>{u}</loc><lastmod>{today}</lastmod></url>\n' for u in add) + '</urlset>')
if changed: x = re.sub(rf'(<loc>{ROOT}</loc><lastmod>)[^<]*', rf'\g<1>{today}', x)
M.write_text(x)
# llms.txt：AI向けの一覧
def line(a):
    i = a[0]; r = A[i]; return f"- [{full(i)}]({site(i) or link(i, r)}): {desc(a)} ({r['genre']}, {r['pen'] if 'en' in r['m'] else r['pja']}, App Store: {link(i, r)})"
srt = lambda v: '\n'.join(map(line, sorted(v, key=lambda a: full(a[0]).lower())))
(H.parent/'llms.txt').write_text(f"""# Hiroaki Tajima — iPhone apps

> Independent iOS developer in Japan. Small, single-purpose iPhone apps. Each link below is the app's own page (how it works, FAQ, privacy policy); the App Store link is where to download it.

## English apps

{srt(a for a in every if 'en' in A[a[0]]['m'])}

## 日本語のアプリ

{srt(a for a in every if 'en' not in A[a[0]]['m'])}
""")
print(N, 'apps,', len(cats), 'categories,', len(o)//1024, 'KB, sitemap +', len(add))
