# ARZI terminal logo

- `config.jsonc`: fastfetch 2.72.0 用。色付き情報枠と実機のシステム情報。
- `arzi-blocks.ansi`: 36桁×14行の ANSI truecolor + Unicode `▀`。画像 protocol は使わない。
- `arzi.png`: ロゴ再生成用の PNG。元の `~/Downloads/arzi.png` から変換したもの。
- `arch-neon.png`: 以前の画像ロゴ。現行 config は参照しない。

`share/zero-shell/active.bash` の `ff` から使用する。`ffa` は Arch の標準文字ロゴ。
`rice-state/fetch.jsonc` が存在する場合、rice の Bash 関数はそちらを優先する。
rice のテーマを再生成すると `config.jsonc` の設定を取り込む。

再生成の確認（アーカイブのルートから）:

```bash
python3 tools/build-arzi-logo.py --check
```

`--check` を外すと保存先の ANSI ロゴを再生成する。Python 3 と ImageMagick 7 の
`magick` が必要。元の描画時に使用した ImageMagick は 7.1.2-36。

2026-12-17 に実機の Kitty 表示と SSH の `ff` 出力を確認。
`screenshots/fastfetch-arzi-text.png` はそのときの画面で、現在の画面ではない。
