# CADナレッジ検索 LINE Bot 試作版

この試作版は、LINE公式アカウントに送られたCAD関連の質問を受け取り、登録済みのNotionページや動画教材リンクを返すための最小構成です。現段階ではNotion APIやOpenAI APIには接続せず、`knowledge.json` に登録した教材データをキーワード検索します。これにより、LINE側のWebhook接続と「質問に対してリンクを返す」体験を最短で確認できます。

> LINE Messaging APIでは、ユーザーがLINE公式アカウントにメッセージを送ると、LINE Platformが登録済みWebhook URLへHTTP POSTリクエストを送信します。また、Webhookを処理するサーバーでは署名検証が推奨されています。[1]

## 1. 試作版の構成

| 要素 | 内容 |
| --- | --- |
| 入口 | LINE公式アカウント Messaging API |
| サーバー | Python / FastAPI |
| Webhook | `/callback` |
| 検索データ | `knowledge.json` |
| 返信内容 | 関連Notionリンク、動画リンク、概要 |
| 本番前提の拡張 | Notion API連携、OpenAIによる質問分類、RAG検索 |

このMVPは、まず **「PDF印刷」「レイヤ変更」「尺度変更」「文字化け」などの質問に対して、関連教材リンクを返すこと** を目的にしています。AI回答を生成するより先に、社内教材への導線を整えることで、精度と運用性を高く保てます。

## 2. ファイル構成

| ファイル | 役割 |
| --- | --- |
| `main.py` | FastAPIアプリ本体。LINE Webhook受信、署名検証、検索、返信を担当します。 |
| `knowledge.json` | 教材データ。タイトル、カテゴリ、URL、動画URL、キーワード、概要を管理します。 |
| `test_bot.py` | LINE接続前に検索ロジックを確認するためのローカルテストです。 |
| `requirements.txt` | Python依存関係です。 |
| `.env.example` | LINEのChannel SecretとChannel Access Tokenの設定例です。 |

## 3. ローカル実行方法

まず依存関係をインストールします。

```bash
cd cad-line-bot-prototype
sudo pip3 install -r requirements.txt
```

次にローカルサーバーを起動します。

```bash
uvicorn main:app --host 0.0.0.0 --port 8000
```

ブラウザまたはcurlでヘルスチェックできます。

```bash
curl http://localhost:8000/health
```

LINE接続前に、Botの返信文だけを確認する場合は次のように実行します。

```bash
curl -X POST http://localhost:8000/simulate \
  -H 'Content-Type: application/json' \
  -d '{"text":"PDF印刷のやり方を教えて"}'
```

## 4. 教材データの編集方法

`knowledge.json` の各レコードを自社教材に置き換えてください。最初は10件程度から始め、実際に来る質問に合わせてキーワードを増やすのが効率的です。

| 項目 | 説明 | 例 |
| --- | --- | --- |
| `title` | 教材名 | `PDF印刷の方法` |
| `category` | 分類 | `印刷` |
| `url` | NotionページURL | `https://www.notion.so/...` |
| `video_url` | 動画教材URL | `https://youtu.be/...` |
| `keywords` | 検索に使う語句 | `PDF`, `印刷`, `出力`, `プリント` |
| `summary` | LINE返信に表示する短い説明 | `CAD図面をPDFとして出力する基本手順です。` |

## 5. LINE公式アカウントとの接続手順

LINE DevelopersでMessaging APIチャネルを作成し、Webhook URLを登録します。Webhook URLはHTTPSで外部公開されている必要があります。LINEの公式リファレンスでは、Webhook URLはチャネルごとにLINE Developers Consoleで設定するものとされています。[2]

| 手順 | 作業内容 |
| --- | --- |
| 1 | [LINE Developers](https://developers.line.biz/) にログインします。 |
| 2 | Providerを作成または選択します。 |
| 3 | Messaging APIチャネルを作成します。 |
| 4 | Channel secretを控え、`LINE_CHANNEL_SECRET` に設定します。 |
| 5 | Messaging APIタブでChannel access tokenを発行し、`LINE_CHANNEL_ACCESS_TOKEN` に設定します。 |
| 6 | Webhook URLに `https://公開ドメイン/callback` を登録します。 |
| 7 | `Use webhook` を有効化します。 |
| 8 | LINE公式アカウントを友だち追加し、`PDF印刷` などのテスト文を送ります。 |

## 6. 外部公開の方法

試作段階では、Render、Railway、Cloud Run、ngrokなどでFastAPIサーバーをHTTPS公開できます。本番に近い検証を行うならRenderやCloud Run、手元で一時的に試すだけならngrokが手軽です。

Renderを使う場合の起動コマンド例は次のとおりです。

```bash
uvicorn main:app --host 0.0.0.0 --port $PORT
```

環境変数には以下を設定します。

| 環境変数 | 内容 |
| --- | --- |
| `LINE_CHANNEL_SECRET` | LINE DevelopersのBasic settingsにあるChannel secret |
| `LINE_CHANNEL_ACCESS_TOKEN` | Messaging APIタブで発行するChannel access token |

## 7. 次に追加すべき機能

この試作版でLINEからリンク返却が確認できたら、次はNotionデータベースとの接続に進むのが自然です。Notion DBに教材一覧を集約すれば、`knowledge.json` を直接編集せずに教材の追加・更新ができます。その後、OpenAI APIを使ってユーザー質問から検索キーワードを抽出する処理を追加すると、「PDFで保存したい」「図面をプリントしたい」のような表記ゆれにも強くできます。

| 優先度 | 追加機能 | 目的 |
| --- | --- | --- |
| 高 | Notion DB連携 | 教材URLをNotion側で一元管理するため |
| 高 | 類義語辞書 | 表記ゆれに対応するため |
| 中 | OpenAIによる質問分類 | あいまいな質問でも該当教材を出しやすくするため |
| 中 | 検索ログ保存 | よくある質問と未ヒット語句を改善に使うため |
| 低 | 画像・スクショ解析 | CAD画面のトラブル相談に対応するため |

## 8. 参考資料

[1]: https://developers.line.biz/en/docs/messaging-api/receiving-messages/ "Receive messages (webhook) - LINE Developers"
[2]: https://developers.line.biz/en/reference/messaging-api/ "Messaging API reference - LINE Developers"

---

# Renderにデプロイする場合

Renderへデプロイする場合は、同梱の `RENDER_DEPLOY.md` を参照してください。今回のBotでは、Renderで発行された公開URLの末尾に `/callback` を付けたものを、LINE DevelopersのWebhook URLとして登録します。

```text
https://あなたのサービス名.onrender.com/callback
```

Render向けに、以下のファイルを追加済みです。

| ファイル | 目的 |
| --- | --- |
| `render.yaml` | RenderのBlueprint設定です。ビルド、起動、ヘルスチェック、環境変数キーを定義しています。 |
| `runtime.txt` | Pythonバージョンを指定します。 |
| `Procfile` | 手動設定時にも起動コマンドが分かるようにする補助ファイルです。 |
| `RENDER_DEPLOY.md` | RenderデプロイからLINE Webhook登録までの手順書です。 |

Renderで設定する環境変数は次の2つです。

| Key | Value |
| --- | --- |
| `LINE_CHANNEL_SECRET` | LINE DevelopersのChannel secret |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE DevelopersのChannel access token |
