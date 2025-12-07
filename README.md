# TikTok自動返信Bot

TikTokにログインして、コメントやDMを自動返信するPythonツールです。bot検知を回避するための様々な機能を実装しています。

## 機能

- Cookie/セッション認証によるログイン
- コメント自動返信
- DM自動返信
- Bot検知回避機能（人間らしい行動のシミュレーション）
- ログイン後の自然な行動パターン

## セットアップ

### 1. 依存パッケージのインストール

```bash
pip install -r requirements.txt
```

### 2. Playwrightブラウザのインストール

```bash
playwright install chromium
```

### 3. 設定ファイルの作成

`.env`ファイルを作成し、以下の設定を追加してください：

```env
# TikTok Cookie（JSON形式）
TIKTOK_COOKIES=[{"name":"cookie_name","value":"cookie_value","domain":".tiktok.com","path":"/"}]

# 自動返信を有効にするか
AUTO_REPLY_ENABLED=true

# 返信テンプレート（JSON配列形式）
REPLY_TEMPLATES=["ありがとうございます！", "ご返信ありがとうございます！"]
```

### 4. Cookieの取得方法

1. ブラウザでTikTokにログイン
2. 開発者ツール（F12）を開く
3. Applicationタブ > Cookies > https://www.tiktok.com を選択
4. すべてのCookieをJSON形式でコピーして`.env`ファイルに設定

または、`cookies.json`ファイルに直接保存することもできます：

```json
{
  "cookies": [
    {
      "name": "cookie_name",
      "value": "cookie_value",
      "domain": ".tiktok.com",
      "path": "/"
    }
  ]
}
```

## 使用方法

### 継続監視モード（デフォルト）

```bash
python main.py
```

または

```bash
python main.py --mode monitor
```

### 一度だけ実行モード

```bash
python main.py --mode once
```

## Bot検知回避機能

このツールには以下のbot検知回避機能が実装されています：

1. **人間らしい待機時間**: 指数分布を使用したランダムな待機時間
2. **マウス移動**: ベジェ曲線を使用した自然なマウス移動
3. **スクロール**: ランダムな速度と距離でのスクロール
4. **タイピング**: 速度の変動と誤入力のシミュレーション
5. **User-Agentローテーション**: 複数のUser-Agentからランダムに選択
6. **ビューポートサイズのランダム化**: 一般的な画面サイズからランダムに選択
7. **ログイン後の行動**: 動画視聴、スクロール、一時停止などの自然な行動
8. **WebDriver検知回避**: JavaScriptによる検知回避

## 設定

`config.json`ファイルで動作設定を変更できます：

```json
{
  "wait_time_min": 2,
  "wait_time_max": 8,
  "scroll_delay_min": 1,
  "scroll_delay_max": 3,
  "video_watch_min": 30,
  "video_watch_max": 120,
  "comment_check_interval": 30,
  "dm_check_interval": 30,
  "max_retries": 3,
  "retry_delay": 5
}
```

## 注意事項

- このツールは教育目的で作成されています
- TikTokの利用規約に違反する可能性があります。使用は自己責任でお願いします
- 過度な使用はアカウントの制限や停止につながる可能性があります
- Cookieは定期的に更新する必要があります
- レート制限に注意してください

## トラブルシューティング

### Cookieが無効な場合

1. ブラウザで再度ログインしてCookieを更新してください
2. `cookies.json`ファイルを削除して再設定してください

### セッションが切れた場合

Botが自動的にセッションをチェックし、無効な場合はエラーメッセージを表示します。Cookieを更新して再実行してください。

### コメントやDMが検出されない場合

TikTokのUIが変更された可能性があります。セレクタを更新する必要があるかもしれません。

## ライセンス

このプロジェクトは教育目的で作成されています。

