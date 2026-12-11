# ジョッター

iPhoneのホーム画面に置いて使う、自分専用のメモ（ジョッター）。

1. iPhoneのSafariで https://moto8s55.github.io/jotter/ を開く
2. 共有ボタン →「ホーム画面に追加」
3. ホーム画面のアイコンから開く（初回だけ送り先のメールアドレスを入力）

- 打ち込む → 左へさっとスワイプで保存して新しい紙
- 四隅の金具を長押しして指を離す → 自分宛てのメールが開く
- メモはこのiPhoneの中（Safariのサイトデータ）にだけ保存されます。ときどき「過去のメモ」→「全件をメールで送る」でバックアップを。

開発: `npm test`（ロジック）、`python3 test/ui_check.py`（画面、Playwright）。
枠の画像は `python3 gen/render_frame.py assets/frame.png` で作り直せます（作り直したら `sw.js` の VERSION を上げる）。
