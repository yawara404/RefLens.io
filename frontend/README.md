# RefLens.io フロントエンド

[プロジェクト概要](../README.md) · [画面内のヘルプ](pages/help.vue) · [CI](../.github/workflows/ci.yml)

Nuxt 3、Vue 3、TypeScript で画面を構築し、Pinia でボードと認証状態を共有します。スタイルは [Tailwind CSS の設定](tailwind.config.js)と[共通CSS](assets/css/main.css)に分かれています。

## 画面から実装をたどる

| パス | ページ | 関連する実装 |
| --- | --- | --- |
| `/` | [トップ / Manager](pages/index.vue) | [ヒーロー](components/landing/LandingHero.vue) · [資料一覧](components/browser/AssetFileBrowser.vue) · [プレビュー](components/browser/QuickLookModal.vue) |
| `/view` | [View](pages/view.vue) | [pixiv連携](composables/usePixiv.ts) · [ページ送り](components/ui/PixivPager.vue) |
| `/canvas` | [Canvas 入口](pages/canvas.vue) | [現在のボードと遷移先](composables/useWorkspaceNav.ts) |
| `/board/:id` | [ボードとタブ](pages/board/%5Bid%5D.vue) | [キャンバス](components/canvas/InfiniteCanvas.vue) · [画像単位の操作](components/canvas/ReferenceItem.vue) |
| `/account` | [アカウント設定](pages/account.vue) | [認証状態](stores/authStore.ts) |

未ログインで `/` を開くとトップ画面、`/?demo=1` ではデモのManagerを表示します。ログイン後の `/` は自分のManagerです。`/?top=1` でトップ画面に戻れます。

## 開発と検証

以下は[利用許諾](../LICENSE.md)のある開発者向けです。CI と同じ Node.js 22 を使用し、リポジトリのルートから実行します。

```sh
cd frontend
npm ci
npm run dev
```

開発画面は <http://localhost:3000/> です。保存やログインの確認には別途 FastAPI が必要です。既定の接続先は `http://localhost:8080/api/v1` です。

| コマンド | 確認する内容 |
| --- | --- |
| `npm test` | [Node.js のテスト](tests) |
| `npm run typecheck` | Vue コンポーネントと TypeScript の型 |
| `npm run build` | 本番ビルド |
| `npm run preview` | ビルド後の表示 |

## サブパス配信

[Nuxt設定](nuxt.config.ts)でアプリのパスと接続先を分け、[URL組み立て処理](composables/useBackendUrl.ts)で参照します。CI では次の値を使います。

```dotenv
NUXT_APP_BASE_URL=/RefLens.io/
NUXT_PUBLIC_API_BASE=/api/v1
NUXT_PUBLIC_MEDIA_BASE=/
```

画像だけが表示されないときは、リクエストURLに `/RefLens.io/` が二重に入っていないか確認してください。APIと画像の設定値にはアプリのベースパスを含めません。
