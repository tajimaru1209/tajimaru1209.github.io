"""分類・売れ筋・表示対象の決め方。fetch.py と build.py の両方が使う。"""
import pathlib, re
H = pathlib.Path(__file__).parent
VIEWS = ['all', 'jp', 'en']   # すべて / 日本向け / 海外向け
# 分類がまだ無い新作を、App Storeのジャンル番号から仮のカテゴリへ入れる
G = {6017:'learn', 6000:'work', 6007:'work', 6026:'work', 6014:'play', 6008:'photo', 6027:'photo', 6013:'body', 6004:'body', 6020:'body',
     6003:'explore', 6010:'explore', 6011:'fun', 6016:'fun', 6006:'learn', 6018:'learn'}
def load(A):
    """カテゴリの一覧を返す。アプリは (id, 日本語の紹介, 英語の紹介)。配信終了分は載せない。"""
    cats = []; seen = set()
    for l in (H/'apps.txt').read_text().splitlines():
        if l.startswith('## '): cats[-1]['subs'].append((l[3:].split('|'), []))
        elif l.startswith('# '): cats.append(dict(zip(['id','ja','en','color','dja','den'], l[2:].split('|')), subs=[]))
        elif l.strip():
            i, ja, en = l.split('|'); assert i not in seen, f'{i} が2回書かれています'; seen.add(i)
            if i in A: cats[-1]['subs'][-1][1].append((i, ja, en))
    todo = sorted(set(A) - seen, key=lambda i: A[i]['date'], reverse=True)
    for i in todo:
        r = A[i]; k = 'exam' if re.search('一問一答|過去問', r['ja']) else G.get(r['gid'], 'life')
        c = next(c for c in cats if c['id'] == k)
        if c['subs'][-1][0][1] != 'Recently added': c['subs'].append((['新しく追加', 'Recently added'], []))
        c['subs'][-1][1].append((i, r['dja'], r['den']))
    for c in cats: c['subs'] = [s for s in c['subs'] if s[1]]; c['apps'] = [a for s in c['subs'] for a in s[1]]; c['pins'] = pins(c['id'])
    return [c for c in cats if c['subs']], todo
def views(r): return ['all'] + r['m']
def ranked(): return re.findall(r'^(\d{9,})', (H/'picks.txt').read_text(), re.M)
def pins(c):
    m = re.search(rf'^@{c} (.+)$', (H/'picks.txt').read_text(), re.M); return m[1].split() if m else []
def shot(i):   # 大きな枠に使うスクショが何枚目か（指定がなければ1枚目）
    m = re.search(rf'^@shot {i} (\d+)', (H/'picks.txt').read_text(), re.M); return int(m[1]) if m else 1
def top(apps, A, v, n, fill=True, pin=()):
    """表示対象 v の中で、売れ筋順に n 本"""
    by = {a[0]: a for a in apps if v in views(A[a[0]])}
    ids = [i for i in dict.fromkeys([*pin, *ranked()]) if i in by]
    if fill: ids += [i for i in by if i not in ids]
    return [by[i] for i in ids[:n]]
def pick(apps, A, n, fill=True, pin=()):
    """3つの表示対象それぞれの上位をまとめ、(アプリ, 出す対象) を返す"""
    d = {}
    for v in VIEWS:
        for a in top(apps, A, v, n, fill, pin): d.setdefault(a[0], (a, []))[1].append(v)
    order = [a[0] for a in top(apps, A, 'all', 999, True, pin)]
    return [d[i] for i in order if i in d]
def jpg_size(p):   # 画像の幅と高さ（表紙の縦横比に使う）
    b = p.read_bytes(); k = 2
    while not (0xC0 <= b[k+1] <= 0xCF and b[k+1] not in (0xC4, 0xC8, 0xCC)): k += 2 + int.from_bytes(b[k+2:k+4], 'big')
    return int.from_bytes(b[k+7:k+9], 'big'), int.from_bytes(b[k+5:k+7], 'big')
