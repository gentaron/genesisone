# Genesis Vault → Buffer 自動配信

既存のサイトには手を加えず、GitHub Actionsで過去のnote記事を再発掘し、記事への直接リンクと日本語の紹介文をThreads・Bluesky・Mastodonへ配信するサブシステムです。SNSへの直接接続は一切行わず、Buffer公式GraphQL APIだけを使います。

## 起動（必須の設定は1個）

1. [BufferのAPI設定](https://publish.buffer.com/settings/api) で自身のAPIキーを作成。
2. リポジトリの [Actions secrets](https://github.com/gentaron/genesisone/settings/secrets/actions) に **BUFFER_API_KEY** というRepository secretを追加。値をREADME、Git、チャット、Actionsのログに記録しないでください。
3. [Actions](https://github.com/gentaron/genesisone/actions/workflows/buffer-publisher.yml) の Run workflow（publish未チェック）で実記事と予約計画を確認。チェックして実行すると実際に予約します。
4. 次の定時実行から自動で動作します。GitHub Actionsの実行許可とリポジトリへの書き込み権限が必要です。

毎日00:17 MYT（01:17 JST）に1回実行し、08:00～11:59と17:00～20:59 MYT（JSTは+1時間）からランダムな1分をそれぞれ選び、同じ2記事を3チャネルへ予約します。最大2記事／日、最大6予約。既に当日にnote記事が予約・投稿されていれば枠を減らします。手動実行がMYT07:00以降なら翌日分を計画。公開時刻はBufferが管理し、Actions内で待機しません。

## 文章生成と消費上限

- **標準：CPUのみ**。Python標準ライブラリで日本語の文字bi-gramを用いた重要度・タイトル関連度の抽出型NLP（TF-IDF風）を行い、実在記事の見出し・本文に基づきコメントを組み立てる。LLMの生成ではないが、外部推論API、トークン、モデルのダウンロードは不要。
- **任意：Groq**。現在利用可能な無料枠のモデルを自分で選択し、Repository variable `GROQ_ENABLED=true`、`GROQ_MODEL` と secret `GROQ_API_KEY` を設定すると、1記事あたり最大1回・出力最大160トークンだけ生成し、3SNSで再利用。既定は無効。失敗・制限時はCPU抽出へ戻す。Groqの課金設定は自身で確認し、有料プランは使用しないこと。OpenAIのAPIやアカウントは使用しない。
- 日次処理は最大10分。noteの一覧取得は最大6ページ、記事詳細は最大12件。実際には2記事確保で終了。
- noteの公開一覧APIを既存のMina Auto-Scribeと同様に使用。非公式のため将来変更する可能性があり、不足時はRSSへフォールバック。過去ページを日次状態に保存されたカーソルから探索する。65%は近傍を移動、15%は大きく移動、20%は全域へランダムジャンプする。記事はCPUのテーマ分類・文字bi-gram重要度・直近14日のテーマ多様性を重みに使い、25%の均一探索と75%の重み付き抽選を混合する。全候補に非ゼロの選択確率を残し、決定論的な上位選択は行わない。既出キーは除外する。最大ページ番号はRepository variable `NOTE_ARCHIVE_MAX_PAGE`（標準300）。

## 安全装置

- 1つのBuffer organization、各目的SNSに1つのチャネルだけと認識できたときに予約。曖昧なら停止。
- Buffer内の最近の投稿・全予約、日次履歴、初回手動共有4記事を照合。URLはGenesis Vaultのnote記事に限定。
- 日次予約の前に専用ブランチ `buffer-publisher-state` に対象日・記事キーを保存。主サイトのmainは日次書き換えしない。予約の不明確な応答を自動再試行しないため、途中失敗した日は2件未満になる場合がある。再投稿はBuffer確認後に手動判断。
- APIキーはSecretsから環境変数として渡すだけ。ログ・状態ファイルに保存しない。日次履歴には公開記事キー、テーマ分類、予約ステータス、探索カーソルのみ。
- 予約停止：Repository variable `BUFFER_PAUSED=true`。すでにBufferに入った予約はBuffer側で削除するか下書きへ移す。
- Bufferのプラン上限、レート制限、GitHub Actionsの遅延、noteやBuffer側の障害によって予約できない場合は安全停止。

## テスト

```sh
python -m unittest social_publisher.test_publisher -v
python social_publisher/publisher.py --fixture social_publisher/fixtures.json
python social_publisher/publisher.py  # 実記事を取得してプレビューのみ
```

Bufferの実予約には別途有効なAPIキーが必要。fixtureはテスト専用で実配信不可。

公式API: https://developers.buffer.com/examples/create-scheduled-post.html
