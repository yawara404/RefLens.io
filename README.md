# RefLens.io（レフレンズ）

[![RefLens.io のトップ画面。イラスト資料を、ひとつの場所に。](.github/assets/reflens.png)](https://art.wawa-app.me/RefLens.io/)

<p align="center">
  <a href="https://art.wawa-app.me/RefLens.io/?demo=1"><strong>デモを体験する</strong></a>　·　
  <a href="https://art.wawa-app.me/RefLens.io/help">操作ガイド</a>　·　
  <a href="#architecture">実装を読む</a>　·　
  <a href="#analysis">画像解析と送信先</a>
</p>

手元の画像、Webで見つけた配色、pixivで気になったポーズ。RefLens.io は、イラストの参考資料を集めて、無限キャンバスで見比べられるWebアプリです。

デモはログインせずに閲覧できます。自分の資料を保存するにはログインが必要です。公開サーバーの停止中はデモを利用できません。

## 夕暮れの人物画を描くなら

1. **View で光を探す**　pixivと連携して「逆光」「夕焼け」を検索。髪や肩に光が当たる作品を選び、資料庫に保存します。
2. **Manager で候補を絞る**　手元のポーズ写真や背景のURLも追加。「夕暮れ」のフォルダにまとめて、構図を参考にするものには「シルエット」とタグを付けます。
3. **Canvas で明暗を比べる**　候補を横に並べ、画像を選んで `G` を押すとグレースケールに切り替わります。色を抜いても人物が背景から浮かび上がるかを比べられます。

### 資料を残す場所と、並べて試す場所

| 画面 | できること |
| --- | --- |
| [Manager](https://art.wawa-app.me/RefLens.io/?demo=1) | フォルダとタグで検索、拡大プレビュー、複数選択での一括整理 |
| [View (pixiv)](https://art.wawa-app.me/RefLens.io/view) | おすすめ、ランキング、検索、フォロー、ブックマークの閲覧。資料庫への保存とキャンバスへの追加 |
| [Canvas](https://art.wawa-app.me/RefLens.io/canvas) | ボードをタブで切り替え、画像を移動・回転・整列。タブを削除する前に資料をまとめて保存 |

<details>
<summary>Canvas の基本操作</summary>

| 操作 | キー |
| --- | --- |
| キャンバスを移動 | `Space` ＋ ドラッグ |
| 左右反転 / 上下反転 | `H` / `V` |
| グレースケールの切り替え | `G` |
| 元に戻す | `Ctrl` または `Cmd` ＋ `Z` |
| 選択した資料を削除 | `Delete` / `Backspace` |

</details>

<a id="architecture"></a>

## 実装を読む

ブラウザ側で画像の座標と表示倍率を計算し、FastAPI がボードの配置や資料の情報を保存します。画像ファイルの保存先はローカルと Cloudflare R2 に対応しています。

| 処理 | コードの入口 |
| --- | --- |
| 画面遷移と状態管理 · Nuxt 3 / Vue 3 / Pinia | [共通ナビゲーション](frontend/composables/useWorkspaceNav.ts) · [ボードと資料](frontend/stores/boardStore.ts) |
| 画像の配置と操作 | [無限キャンバス](frontend/components/canvas/InfiniteCanvas.vue) · [座標変換](frontend/composables/useCanvasTransform.ts) |
| データの読み書き · FastAPI / SQLAlchemy | [ボード](backend/app/routers/boards.py) · [ブックマーク](backend/app/routers/bookmarks.py) · [画像](backend/app/routers/media.py) |
| 画像解析とタグ付け | [解析先の選択](backend/app/services/llm_analyzer.py) · [解析結果の表示](frontend/components/panel/AIInsightDrawer.vue) |

[フロントエンドの構成と動作確認](frontend/README.md) · [自動テストの設定](.github/workflows/ci.yml) · [pixiv連携](PIXIV_SETUP.md) · [公開環境の確認事項](PIXIV_PUBLIC.md)

<a id="analysis"></a>

## 画像解析と送信先

構図・光・ポーズ・衣装・配色の解析結果を、タグやカラーパレットとして参照できます。結果には誤りが含まれることがあります。自動タグ付けはアカウント設定で停止できます。

| サーバー設定 `LLM_PROVIDER` | 画像の送信先 |
| --- | --- |
| `ollama`（既定） | 指定したOllamaホスト。既定は同じマシン |
| `gemini` | Google の Gemini API |
| `heuristic` | サーバー内で画像の特徴量を計算。外部AIへの送信なし |
| 空欄 | Ollama、設定済みのGemini、特徴量解析の順で選択。Googleに送信される場合あり |

RefLens.io に画像生成や取り込んだ資料でモデルを追加学習する機能はありません。pixiv作品の説明文などにある[AI利用に関する表記](backend/app/services/pixiv_ai_policy.py)で解析は自動停止しません。取り込む前に作者の意向と取得元の利用条件をご確認ください。

[利用上の注意](frontend/pages/terms.vue) · [プライバシーポリシー](frontend/pages/privacy.vue) · [脆弱性の報告](SECURITY.md)

---

本リポジトリはポートフォリオとして閲覧用に公開しています。複製・改変・再利用には[ライセンス規約](LICENSE.md)に基づく事前の許諾が必要です。

© 2026 yawara404. All Rights Reserved.
