# Resale Profit Finder

Amazon/eBayなどの想定販売価格と、Yahoo!オークションの仕入れ候補を比較し、利益率が高い転売候補をランキング表示するFastAPI製MVPです。完全自動落札や自動入札は実装せず、ユーザーが最終確認画面からYahoo!オークションの商品ページを開くところまでに限定しています。

## iPad Safariだけで使う前提

このアプリは、ローカルPCで起動しなくてもRenderまたはRailwayにデプロイして、iPadのSafariから公開URLを開いて使えます。PWA対応を追加しているため、公開URLをSafariで開いたあとに「共有」→「ホーム画面に追加」を選ぶと、ホーム画面からアプリ風に起動できます。

## 安全設計

- 自動入札・自動落札・自動購入は行いません。
- 「入札候補に追加」後も、最終確認カードで商品URL、現在価格、上限入札額を確認してから外部ページを開きます。
- ジャンク、動作未確認、返品不可、ブランド偽物リスク語句、送料不明、低い出品者評価を警告します。
- 送料不明の商品は注意表示し、利益計算では仕入送料0円の仮計算として明示します。
- APIキーや認証情報は `.env` またはデプロイ先の環境変数で管理し、リポジトリには `.env.example` のみを置きます。

## 全体設計

```text
app/
  main.py                      FastAPIルーティング、画面表示、フォーム処理、ヘルスチェック
  database.py                  SQLite接続、初期テーブル作成
  models.py                    MVP用データクラス
  services/
    profit_calculator.py       利益額・利益率・上限入札額の計算
    risk_checker.py            危険語句、送料、出品者評価のリスク判定
    yahoo_search.py            Yahoo!検索URL生成・同一商品らしさスコア
    ebay_search.py             eBay Browse API連携の拡張ポイント
  templates/index.html         iPad向けシンプル管理画面、PWAメタタグ
  static/style.css             レスポンシブCSS
  static/manifest.json         PWAマニフェスト
  static/sw.js                 Service Worker
  static/icon.svg              ホーム画面用アイコン
Procfile                       Render/Railwayなどの起動コマンド
render.yaml                    Render Blueprint設定
railway.json                   Railwayデプロイ設定
```

## SQLiteテーブル設計

- `products`: 販売価格の基準商品。商品名、カテゴリ、JAN、型番、取得元、想定販売価格、販売送料、販売手数料率を保存します。
- `yahoo_candidates`: Yahoo!オークションの仕入れ候補。現在価格、即決価格、送料、終了時間、出品者評価、URL、一致スコア、ステータスを保存します。
- `watch_keywords`: 定期検索予定のキーワード、カテゴリ、価格上限、終了時間条件を保存します。
- `exclude_keywords`: 除外キーワードの拡張用テーブルです。
- `bid_candidates`: 入札候補。上限入札額と確認メモを保存し、承認後は商品ページを開く導線に限定します。

## 利益計算

```text
想定利益 = 想定販売価格 - 仕入価格 - 仕入送料 - 販売手数料 - 梱包費 - 想定発送費 - 返品リスク費 - その他コスト
利益率 = 想定利益 ÷ 仕入総額
```

初期条件は最低利益率20%以上、最低利益額3,000円以上です。デプロイ先の環境変数で `MIN_PROFIT_RATE` と `MIN_PROFIT_AMOUNT_JPY` を変更できます。

## iPadだけでGitHubから公開URLまで進める手順

### 1. GitHubにリポジトリを用意する

1. iPadのSafariで <https://github.com> を開き、ログインします。
2. 右上の `+` から `New repository` を選びます。
3. リポジトリ名を入力し、`Public` または `Private` を選びます。
4. このコード一式をGitHubに置きます。すでにGitHub上にこのリポジトリがある場合は、この手順は不要です。

### 2. Renderで公開する場合

1. iPadのSafariで <https://render.com> を開き、GitHubアカウントでログインします。
2. `New +` → `Web Service` を選びます。
3. GitHubリポジトリを選択します。
4. Runtimeは `Python` を選びます。
5. Build Commandに以下を入力します。

   ```bash
   pip install -r requirements.txt
   ```

6. Start Commandに以下を入力します。

   ```bash
   uvicorn app.main:app --host 0.0.0.0 --port $PORT
   ```

7. Environment Variablesに `.env.example` と同等の値を登録します。最低限、`APP_ENV=production` と `DATABASE_URL=sqlite:///./data/app.db` を設定します。
8. `Create Web Service` を押します。
9. デプロイ完了後、Renderが表示する `https://xxxxx.onrender.com` のURLをiPadのSafariで開きます。

このリポジトリには `render.yaml` も含めているため、Render Blueprintから作成する場合はBuild CommandやStart Commandを手入力せずに進められます。

### 3. Railwayで公開する場合

1. iPadのSafariで <https://railway.app> を開き、GitHubアカウントでログインします。
2. `New Project` → `Deploy from GitHub repo` を選びます。
3. このリポジトリを選択します。
4. Railwayが自動でPython/Nixpacksとして検出します。
5. Variablesに `.env.example` と同等の値を登録します。最低限、`APP_ENV=production` と `DATABASE_URL=sqlite:///./data/app.db` を設定します。
6. デプロイ後、`Settings` または `Networking` から公開ドメインを発行します。
7. 発行された `https://xxxxx.up.railway.app` のURLをiPadのSafariで開きます。

このリポジトリには `railway.json` も含めているため、Railwayは `uvicorn app.main:app --host 0.0.0.0 --port $PORT` で起動できます。

### 4. iPadのホーム画面に追加する

1. iPadのSafariで公開URLを開きます。
2. 画面上部または右上の共有ボタンを押します。
3. `ホーム画面に追加` を選びます。
4. 名前を確認して `追加` を押します。
5. ホーム画面の `ProfitFinder` アイコンから起動します。

PWAは `manifest.json` と `sw.js` で設定しています。オフライン時も直近にキャッシュされた画面を表示できるようにしていますが、データ登録や更新にはネットワーク接続が必要です。

## 通常のローカル起動方法（任意）

PCで確認したい場合のみ、以下を実行します。iPadだけで使う場合はRender/Railwayの手順を使ってください。

```bash
python -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
cp .env.example .env
uvicorn app.main:app --reload
```

ブラウザで <http://127.0.0.1:8000> を開きます。

## MVPの使い方

1. 「販売価格を登録」でAmazon/eBay相当の販売価格を手入力、またはCSVインポートします。
2. 「Yahoo!候補を手入力」で現在価格、送料、終了時間、出品者評価、商品URLを登録します。
3. ランキングで利益額、利益率、リスク警告、おすすめ順を確認します。
4. 条件に合う商品を「入札候補に追加」します。
5. 入札候補の最終確認カードで上限入札額を確認し、承認してYahoo!オークションの商品ページを開きます。

## Yahoo!オークション連携方針

MVPでは規約違反やアカウント停止につながるスクレイピングを避けるため、手入力とYahoo!オークション検索URL生成を提供します。自動入札・完全自動落札は実装しません。将来、公式APIや許諾済みデータソースが利用可能な場合のみ、`app/services/yahoo_search.py` に検索処理を追加してください。

## eBay/Amazon連携方針

- eBayは `EBAY_ACCESS_TOKEN` がある場合にBrowse APIを呼び出せるサービス層を用意しています。
- Amazon Product Advertising APIは審査・認証要件があるため、MVPではCSV/手入力を標準代替手段にします。
- CSVは `name,sale_price_jpy,sales_fee_rate,category,jan,model_number,source,sale_shipping_jpy` などの列に対応します。

## デプロイ時の注意

- Render/Railwayの無料枠では、再起動時にSQLiteファイルが消える場合があります。継続利用する場合は永続ディスクや外部DBを設定してください。
- APIキーや認証情報はGitHubにコミットせず、Render/RailwayのEnvironment Variablesに登録してください。
- PWAとしてホーム画面に追加するにはHTTPSの公開URLでアクセスしてください。Render/Railwayの公開URLはHTTPSです。
