#!/usr/bin/env python3
"""公開する直前の検査。1つでもおかしければ止める（公開中のページは前のまま残る）。"""
import json, pathlib, re, sys
S = pathlib.Path(sys.argv[1]); bad = []
MUST = {   # ファイル: 必ず含まれる文字
    'app-ads.txt': 'google.com, pub-8249221743667552, DIRECT',
    'sauna-quiz-privacy/app-ads.txt': '', 'tama-quiz-privacy/app-ads.txt': 'pub-8249221743667552',
    'BingSiteAuth.xml': '<user>', 'google4e5b7699231fc5c5.html': 'google-site-verification',
    '0e72c22c94fe04fa4835822ca7b450a2.txt': '0e72c22c94fe04fa4835822ca7b450a2',
    'robots.txt': 'Sitemap:', 'sitemap.xml': '</urlset>', 'llms.txt': '## 日本語のアプリ', 'index.html': '</html>'}
for f, w in MUST.items():
    p = S/f
    if not p.is_file(): bad.append(f'{f} がない')
    elif w not in p.read_text(): bad.append(f'{f} の中身がおかしい')
if not bad:
    n = len(json.loads((pathlib.Path(__file__).parent/'apps.json').read_text())); o = (S/'index.html').read_text()
    if n < 150 or o.count('data-q=') != n: bad.append(f'アプリの本数がおかしい（データ{n} / ページ{o.count("data-q=")}）')
    if '{{' in o: bad.append('ページに埋め残しがある')
    bad += [f'画像がない: {i}' for i in sorted(set(re.findall(r'src="(img/[^"]+)"', o))) if not (S/i).is_file()][:5]
    bad += [f'動画か表紙がない: {i}' for i in sorted(set(re.findall(r'(?:src|poster)="(movies/[^"]+)"', o))) if not (S/i).is_file()][:5]
    if (S/'sitemap.xml').read_text().count('<loc>') < 189: bad.append('サイトマップの件数が減っている')
if bad: sys.exit('公開を中止: ' + ' / '.join(bad))
print('検査OK')
