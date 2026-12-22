# セキュリティポリシー

## サポート対象バージョン

サポート対象は **`main` ブランチの最新コミット** です。
過去のコミット・スナップショットは対象外です。

## 脆弱性の報告方法

脆弱性を発見した場合は、**公開のIssueには詳細を書かないでください。**

1. GitHubリポジトリの **Security タブ → Report a vulnerability**
   （プライベート脆弱性報告）から報告するのが推奨です。
2. 機能しない場合は、リポジトリオーナーへ GitHub 経由で直接ご連絡ください。

### 報告に含める情報

- 問題の概要と、再現手順（または概念実証コード）
- 影響を受けるファイル・エンドポイント（`backend/app/routers/*.py` / `/api/v1/...` など）
- 想定される影響度

### 報告に含めない情報

- 本物の秘密情報（`SECRET_KEY`・`PIXIV_TOKEN_ENCRYPTION_KEY`・Instagram / pixiv の
  クライアントシークレット・各種 API キー）は貼らないでください。
  該当する値は報告前に失効・再発行してください。

### 対応の方針

- 受領は **2営業日以内** を目安にご連絡します
- 修正は非公開の環境で準備し、**修正を `main` へ反映した後**に内容を開示します

## 対象範囲

- 対象: 本リポジトリのコード（FastAPI バックエンド / Nuxt フロントエンド / 設定ファイル）
- 対象外: 依存する外部サービス自体の問題
  （pixiv / Instagram / Vision LLM など。各プロバイダの報告窓口をご利用ください）
- 対象外: 運用者側の設定（`backend/.env`・DB・トンネル。運用者側の管理責任です）

## 実装と運用の確認先

| 対象 | 参照先 |
| --- | --- |
| アカウントとログイン | [認証API](backend/app/routers/auth.py) |
| ボードと資料のアクセス制御 | [ボード](backend/app/routers/boards.py) · [ブックマーク](backend/app/routers/bookmarks.py) · [テスト](backend/tests/test_storage_r2.py) |
| pixivの接続情報 | [トークンの暗号化](backend/app/core/pixiv_tokens.py) · [公開時の同期範囲](PIXIV_PUBLIC.md) |
| 画像の保存と外部送信 | [設定例](backend/.env.example) · [解析先の一覧](README.md#analysis) |

運用時は `backend/.env`、DB、アップロード原本、キャッシュ、ログを公開ディレクトリから分離してください。報告用の画像やログからも、認可コードを含むURL、Cookie、個人情報を除いてください。
