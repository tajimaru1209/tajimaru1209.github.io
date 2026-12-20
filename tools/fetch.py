#!/usr/bin/env python3
"""公開中アプリの情報とアイコン・スクショをApp Storeから取得し、apps.json と img/ を更新する。
- 1回の取得は200本が上限なので「新着順200本」＋「既知のIDを指定」で全件を集める
- どの国でも公開されていないアプリは一覧から外れる
- 取得に失敗した国がある、または本数が急に減ったときは、何も書き換えずに止まる"""
import json, pathlib, re, sys, time, urllib.request
import common
from concurrent.futures import ThreadPoolExecutor
DEV, STORES = '6788194651', ['us', 'jp', 'gb', 'au', 'ca', 'nz', 'de', 'nl', 'fr']
H = pathlib.Path(__file__).parent; IMG = H.parent/'img'; IMG.mkdir(exist_ok=True); F = H/'apps.json'
old = json.loads(F.read_text()) if F.exists() else {}
txt = (H/'apps.txt').read_text()
known = sorted(set(old) | set(re.findall(r'^(\d{9,})\|', txt, re.M)))

def get(u):
    for n in range(5):
        try: return urllib.request.urlopen(urllib.request.Request(u, headers={'User-Agent': 'Mozilla/5.0'}), timeout=60).read()
        except Exception as e:
            if n == 4: sys.exit(f'取得に失敗したため中止（変更なし）: {u[:120]} {e}')
            time.sleep(5 * 2**n)
def look(q, c):
    time.sleep(1)
    # 末尾の数字は、App Store側に残った古い結果を避けるため（同じURLだと数時間前の一覧が返ることがある）
    r = json.loads(get(f'https://itunes.apple.com/lookup?{q}&country={c}&lang={"ja_jp" if c == "jp" else "en_us"}&t={time.time_ns()}'))['results']
    return {str(x['trackId']): x for x in r if x.get('wrapperType') == 'software' and str(x.get('artistId')) == DEV}

D = {}
for c in STORES:
    got = look(f'id={DEV}&entity=software&limit=200&sort=recent', c)
    if len(got) >= 190:   # 上限に近い国は、取りこぼしをIDで補う
        rest = [i for i in known if i not in got]
        for k in range(0, len(rest), 100): got |= look('id=' + ','.join(rest[k:k+100]), c)
    if not got: sys.exit(f'{c} の結果が0本のため中止（変更なし）')
    for i, x in got.items(): D.setdefault(i, {})[c] = x
miss = [i for i in known if i not in D]   # 開発者の一覧に出るのが遅れているアプリは、IDで直接調べる
for c in STORES if miss else []:
    for i, x in look('id=' + ','.join(miss[:150]), c).items(): D.setdefault(i, {})[c] = x
if len(D) < len(old) * .9: sys.exit(f'{len(old)}本から{len(D)}本に急減したため中止（変更なし）')

size = lambda u, s: re.sub(r'/[^/]+$', f'/{s}bb.jpg', u)
def first(d):   # 紹介文が未設定のアプリ用に、説明文の最初の一文を使う
    l = next((x.strip() for x in d.splitlines() if x.strip()), '')
    l = re.match(r'.+?(?:[。！？]|[.!?](?=\s|$)|$)', l)[0].rstrip('。')
    return l if len(l) <= 70 else l[:68] + '…'
def japanese(d): return len(re.findall('[ぁ-んァ-ヶ]', d)) > len(d) * .1   # 説明文が日本語か
out = {}; pair = {}; jobs = []
for i, s in sorted(D.items()):
    j = s.get('jp'); st = [c for c in STORES if c in s]; e = next((s[c] for c in st if c != 'jp'), None); a, b = j or e, e or j
    m = [v for v, ok in (('jp', j and japanese(j['description'])), ('en', e and not japanese(e['description']))) if ok]   # 日本向け / 海外向け（両方もある）
    out[i] = dict(ja=a['trackName'], en=b['trackName'], pja=a['formattedPrice'], pen=b['formattedPrice'], stores=st, m=m or (['en'] if e else ['jp']),
             date=min(x['releaseDate'] for x in s.values())[:10], gid=a['primaryGenreId'], genre=b['primaryGenreName'],
             site=next((u.split('#')[0] for u in (x.get('sellerUrl', '') for x in s.values()) if re.match(r'https://tajimaru1209\.github\.io/[^/#]+', u)), ''),
             dja=first(a['description']), den=first(b['description']), img={f'{i}.jpg': size(a['artworkUrl512'], '192x192')})
    pair[i] = a, b
for c in common.load(out)[0]:   # 大きく見せるアプリだけスクショも取る
    for (i, *_), _ in common.pick(c['apps'], out, 3, pin=c['pins']):
        if (H/'shots'/f'{i}.jpg').exists():   # 手元で用意した画像があれば、App Storeの画像より優先する
            out[i]['img'][f'{i}-s.jpg'] = f'shots/{i}.jpg'; continue
        n = common.shot(i)   # 指定の枚数まで無ければ1枚目に戻す
        sj, se = [(u[n-1:n] or u[:1] or [None])[0] for u in (x['screenshotUrls'] or x['ipadScreenshotUrls'] for x in pair[i])]
        if sj: out[i]['img'][f'{i}-s.jpg'] = size(sj, '600x1300')
        if sj and se and sj != se: out[i]['img'][f'{i}-e.jpg'] = size(se, '600x1300')
for i, r in out.items():
    o = old.get(i, {}).get('img', {})
    jobs += [(IMG/f, u) for f, u in r['img'].items() if u.startswith('http') and (o.get(f) != u or not (IMG/f).exists())]
with ThreadPoolExecutor(6) as p: data = list(p.map(lambda t: get(t[1]), jobs))
for (f, _), b in zip(jobs, data): f.write_bytes(b)
for r in out.values():
    for f, u in r['img'].items():
        if not u.startswith('http'): (IMG/f).write_bytes((H/u).read_bytes())
keep = {f for r in out.values() for f in r['img']}
for f in IMG.glob('*.jpg'):
    if f.name not in keep: f.unlink()
F.write_text(json.dumps(out, ensure_ascii=False, indent=1) + '\n')
print(f'{len(out)}本 / 新規 {sorted(set(out)-set(old))} / 終了 {sorted(set(old)-set(out))} / 画像更新 {len(jobs)}')
