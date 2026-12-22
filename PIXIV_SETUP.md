# pixiv と RefLens.io をつなぐ

[プロジェクト概要](README.md) · [公開環境の確認事項](PIXIV_PUBLIC.md)

[View](https://art.wawa-app.me/RefLens.io/view) では、連携したアカウントのおすすめ、フォロー、ブックマークを閲覧できます。非公式のモバイルApp APIを使用するため、pixiv側の変更で動作しなくなる場合があります。利用前にサービスの利用条件をご確認ください。

## ブラウザで接続する

既存の資料庫を使う場合は、先にそのRefLensアカウントへログインしてください。未ログインで「Pixivでログイン」を使うと、pixiv IDに紐づいたRefLensアカウントでログインまたは新規登録します。

1. View で「Pixivに接続」を開きます。
2. [ログイン画面](frontend/components/ui/PixivLoginFlow.vue)の案内に沿ってブラウザの開発者ツールで Network のログ保持を有効にし、「Pixivでログイン」を選びます。
3. pixivの画面でログインします。RefLensにpixivのパスワードを入力する必要はありません。
4. Network で `callback?` を探し、該当する Request URL を自分のRefLensの接続欄に貼り付けます。貼り付けると接続が始まります。
5. View に自分のアカウント名が表示され、作品一覧を読み込めることを確認します。

**コールバックURLには一度だけ使える認可コードが含まれます。** URL、トークン、画面のスクリーンショットをIssueやチャットに投稿しないでください。期限切れの場合は「最初からやり直す」で再開します。

## 接続できないとき

| 表示・症状 | 確認すること |
| --- | --- |
| サーバー設定が未完了 | 運用者が下記の3項目を設定し、バックエンドを再起動したか |
| 連携済みだが作品が出ない | 接続情報の期限、作品の閲覧権限、フィードの取得結果 |
| Refresh Token の入力欄がない | 公開プレビューではブラウザログインを使用 |
| 保存した資料が見つからない | ログイン中のRefLensアカウントとManagerの保存先フォルダ |

接続を解除するとRefLens側の接続情報が削除されます。pixiv側のトークン失効操作は行いません。取り込んだ資料の扱いは[画像解析と送信先](README.md#analysis)をご覧ください。

## 開発者向け設定

[利用許諾](LICENSE.md)のある開発者向けの手順です。[設定例](backend/.env.example)を参照し、次の項目を `backend/.env` に設定します。既存の設定ファイルは上書きしないでください。

| 設定 | 用途 |
| --- | --- |
| `PIXIV_CLIENT_ID` / `PIXIV_CLIENT_SECRET` | 利用権限のあるApp APIクライアントの認証情報 |
| `PIXIV_TOKEN_ENCRYPTION_KEY` | [トークンの暗号化と復号](backend/app/core/pixiv_tokens.py)に使うFernetキー |

キーを変更すると既存の接続情報を復号できなくなります。設定ファイルとDBはリポジトリの外で保護してください。

| [起動スクリプト](start.sh) | View | APIポート |
| --- | --- | --- |
| `./start.sh start` | <http://localhost:3000/view> | 8080 |
| `./start.sh pixiv-local` | <http://127.0.0.1:3002/view> | 8081 |

専用環境は別のSQLite DBとキャッシュを使います。停止は `./start.sh pixiv-local-stop` です。ローカルではログイン済みのユーザーに限り、[接続ダイアログ](frontend/components/panel/PixivConnectDialog.vue)から自分のRefresh Tokenも使用できます。補助スクリプトの使い方は `python3 pixiv_auth.py --help` で確認できます。
