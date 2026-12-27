# Hiroaki Tajima のアプリ（トップページ）

https://tajimaru1209.github.io/

毎日 6:17（日本時間）に GitHub Actions が App Store の公開情報を取り込み、ページを作り直して公開する。名前・価格・アイコン・スクショの変更、新作の追加、配信終了の反映は自動。

## 手で直すところ（tools/）
- `apps.txt` … カテゴリと紹介文。新作は App Store のジャンルと説明文で仮に載るので、ここに1行足すと正式な分類と紹介文になる。カテゴリは書いた順に並び、先頭のカテゴリは冒頭のすぐ下に出る
- `picks.txt` … 前面に出す順番。上にあるほど優先。「ピックアップ」欄と各カテゴリの大きな枠が決まる。`@work 番号 番号 番号` の行で、カテゴリの大きな枠を固定できる
- `movies.txt` … 動画コーナー（Movies）に出すアプリと順番。動画と表紙は `movies/` に置く
- `links.txt` … SNSなどのリンク
- `template.html` … デザインと冒頭のコピー

直したら `python3 tools/fetch.py && python3 tools/build.py` を実行して push する。先に `git pull` すること（自動更新のコミットがあるため）。

`?lang=ja|en` で言語、`?for=jp|en` で日本向け・海外向けを指定して開ける。

## 検索・AI向け
`build.py` が `sitemap.xml`（新作のサイトを自動で追加）と `llms.txt` も作る。`tools/descs.json` は長めの説明文で、無いアプリは紹介文を使う。

## 消してはいけないファイル
`app-ads.txt`（AdMob）、`BingSiteAuth.xml`・`google4e5b7699231fc5c5.html`（所有確認）、`0e72c22c94fe04fa4835822ca7b450a2.txt`（IndexNow）、`robots.txt`、`sauna-quiz-privacy/`、`tama-quiz-privacy/`。公開直前に `tools/check.py` が確かめ、欠けていれば公開を止める。

## 元の一覧ページに戻すには
2026-12-20 に差し替えた。前の版はコミット `ca5766b`（`git show ca5766b:index.html`）。
