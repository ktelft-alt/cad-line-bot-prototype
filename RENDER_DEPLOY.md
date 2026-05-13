# Renderデプロイ手順書

この手順書は、CADナレッジ検索LINE Bot試作版を **Render** にデプロイし、LINE DevelopersのWebhook URLへ接続するためのものです。Render上に公開されたFastAPIサーバーの `/callback` が、LINE公式アカウントから送られるWebhookイベントの受信口になります。

> LINE Messaging APIでは、ユーザーがLINE公式アカウントにメッセージを送信すると、LINE Platformが登録済みWebhook URLへHTTP POSTリクエストを送信します。LINE公式ドキュメントでは、Webhookを受け取るサーバー側で署名検証を行うことも推奨されています。[1]

## 1. 今回登録するWebhook URL

Renderへのデプロイが完了すると、次のような公開URLが発行されます。

```text
https://cad-line-bot-prototype.onrender.com
```

LINE Developersに登録するWebhook URLは、この公開URLの末尾に `/callback` を付けたものです。

```text
https://cad-line-bot-prototype.onrender.com/callback
```

| 項目 | 入力する値 |
| --- | --- |
| Renderで発行されるURL | `https://あなたのサービス名.onrender.com` |
| LINE Developersに登録するWebhook URL | `https://あなたのサービス名.onrender.com/callback` |
| ヘルスチェックURL | `https://あなたのサービス名.onrender.com/health` |
| 動作確認用URL | `https://あなたのサービス名.onrender.com/search?q=PDF印刷` |

## 2. 事前に用意するもの

Renderへのデプロイ自体はGitHub連携で行うのが最も簡単です。LINE連携には、LINE Developersで取得する2つの値が必要です。これらは秘密情報なので、GitHubに直接書かず、RenderのEnvironment Variablesに登録します。

| 必要なもの | 取得場所 | 用途 |
| --- | --- | --- |
| GitHubアカウント | [GitHub](https://github.com/) | Renderへコードを渡すために使います。 |
| Renderアカウント | [Render](https://render.com/) | Botサーバーを公開するために使います。 |
| `LINE_CHANNEL_SECRET` | LINE Developersのチャネル設定 | LINEから届いたWebhookの署名検証に使います。 |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE DevelopersのMessaging API設定 | BotがLINE上で返信するために使います。 |

## 3. GitHubへアップロードする

まず、このフォルダ `cad-line-bot-prototype` をGitHubの新しいリポジトリにアップロードします。リポジトリ名は、たとえば `cad-line-bot-prototype` で問題ありません。

アップロードする主なファイルは次のとおりです。

| ファイル | Renderでの役割 |
| --- | --- |
| `main.py` | FastAPIアプリ本体です。 |
| `requirements.txt` | Renderが依存パッケージをインストールするために使います。 |
| `render.yaml` | RenderのBlueprint設定です。ビルドコマンド、起動コマンド、ヘルスチェックを定義しています。 |
| `runtime.txt` | Pythonバージョンを明示します。 |
| `knowledge.json` | Botが検索する教材データです。 |

## 4. RenderでWeb Serviceを作成する

Renderにログインしたら、GitHubリポジトリを接続してWeb Serviceを作成します。`render.yaml` を含めているため、Blueprintとして作成する方法が使えます。手動でWeb Serviceを作成する場合は、次の設定にしてください。

| Render設定項目 | 設定値 |
| --- | --- |
| Runtime | Python |
| Build Command | `pip install -r requirements.txt` |
| Start Command | `uvicorn main:app --host 0.0.0.0 --port $PORT` |
| Health Check Path | `/health` |
| Plan | Freeまたは任意のプラン |

RenderではWeb ServiceのStart Commandとしてアプリ起動コマンドを指定します。今回のFastAPIアプリでは、Renderが割り当てる `$PORT` を使って `uvicorn` を起動する構成にしています。[2]

## 5. Renderに環境変数を設定する

Renderのサービス画面で、Environment Variablesに次の2つを追加してください。

| Key | Value |
| --- | --- |
| `LINE_CHANNEL_SECRET` | LINE Developersで取得したChannel secret |
| `LINE_CHANNEL_ACCESS_TOKEN` | LINE Developersで発行したChannel access token |

この2つを設定したあと、Renderで **Manual Deploy** または **Redeploy** を実行してください。設定が反映されると、LINEのWebhook署名検証と返信API呼び出しが有効になります。

## 6. Render側の動作確認

デプロイが成功したら、まず `/health` を開きます。

```text
https://あなたのサービス名.onrender.com/health
```

次のように表示されれば、サーバーは起動しています。

```json
{"status":"ok"}
```

次に検索APIを確認します。

```text
https://あなたのサービス名.onrender.com/search?q=PDF印刷
```

教材データがJSONで返れば、検索ロジックも動作しています。

## 7. LINE DevelopersにWebhook URLを登録する

LINE Developersの対象チャネルを開き、Messaging APIタブでWebhook URLに次を登録します。

```text
https://あなたのサービス名.onrender.com/callback
```

登録後、`Use webhook` を有効にします。LINE公式ドキュメントでは、Webhook URLはチャネルごとにLINE Developers Consoleで設定するものと説明されています。[3]

| LINE側の設定 | 設定内容 |
| --- | --- |
| Webhook URL | `https://あなたのサービス名.onrender.com/callback` |
| Use webhook | 有効化 |
| Webhook redelivery | 試作では任意。本番では有効化を検討します。 |
| Auto-reply messages | Bot返信と重複する場合は無効化を検討します。 |

## 8. LINEでテストする

LINE公式アカウントを友だち追加し、次のようなメッセージを送ってください。

| 送信メッセージ | 期待される返信 |
| --- | --- |
| `PDF印刷` | PDF印刷関連のNotionリンクと動画リンク |
| `レイヤの線色を変えたい` | レイヤ変更関連の教材リンク |
| `文字化けして読めない` | 文字化け対応教材リンク |
| `A3で尺度が合わない` | 尺度変更・印刷スケール教材リンク |

返信が返らない場合は、RenderのLogsでエラーを確認します。特に多い原因は、`LINE_CHANNEL_ACCESS_TOKEN` の未設定、Webhook URLの末尾に `/callback` が付いていない、LINE Developers側で `Use webhook` が無効、の3つです。

## 9. 次にやること

Renderデプロイ後は、`knowledge.json` のURLを実際のNotionページと動画教材に置き換えてください。まずは10件程度の教材から始め、LINEで実際に質問しながら `keywords` を増やすと精度が上がります。

## References

[1]: https://developers.line.biz/en/docs/messaging-api/receiving-messages/ "Receive messages (webhook) - LINE Developers"
[2]: https://render.com/docs/web-services "Web Services – Render Docs"
[3]: https://developers.line.biz/en/reference/messaging-api/ "Messaging API reference - LINE Developers"
