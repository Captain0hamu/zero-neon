# Zero Neon / Cosmic Groove

Arch Linux・KDE Plasma 6.8.4・Wayland のカスタム一式。2026-12-17 時点の `arch@100.79.116.25` で動いている設定と、制作に使ったコードです。

![UFO、爆発、VHS、速報の実機スクリーンショット](screenshots/overview.jpg)

## mpv のウィンドウでライブ表示

```bash
~/random/zero-neon/view --mpv
```

向こうの KDE がロック解除済みなら、**「共有」を押さずに表示**できます。
標準は Spectacle の連続スクリーンショット（1280×720・上限 2 fps）。`--mpv --snap` も同じ動作です。
**F** で全画面、**D** で向こうのデモを開始、**Q** / **Esc** で終了します。向こうの画面がロックされると接続が終了します。

```bash
cd ~/random/zero-neon
./view --mpv --demo                   # 最初の映像が出たらデモを再生
./view --mpv --width 1920             # フル HD で表示
./view --mpv --width 960 --fps 1      # 通信量を抑える
./view --mpv --check                  # ウィンドウを開かずに受信とデコードを確認
./view --mpv --smooth                 # KDE で共有する画面を選択。標準 720p・上限 30 fps
./view --mpv --smooth --width 1920 --fps 60  # 共有時にフル HD・上限 60 fps
```

`--smooth` を付けた場合だけ、向こうの KDE でモニターを選び「共有」を押します。こちらは PipeWire を使います。
どちらのモードも、向こうで FFmpeg の NVIDIA NVENC を使って H.264 に変換し、SSH で送信します。
`--cpu` を付けるとソフトウェアエンコード（libx264）に切り替えられます。映像のみで、音声やマウス操作は転送しません。
指定した fps は上限で、元の GIF は 20 fps です。

ローカルでは `.mpv-runtime/bin/mpv` を優先し、なければ PATH 上の `mpv` を使います。
Nix でこのディレクトリに mpv を用意するコマンドは `nix-build '<nixpkgs>' -A mpv -o .mpv-runtime` です。

## こっちの Kitty で見る

```bash
cd ~/random/zero-neon
./view                # 今の Kitty に表示
./view --window       # 別ウィンドウに表示
./view --demo         # 表示開始と同時に向こうでデモ
./view --smooth       # 向こうの KDE で共有する画面を選択。上限 12 fps
./view --check        # 3 フレームを受信・デコードして終了
```

**D** でデモ、**Q** / **Esc** / **Ctrl+C** で終了。表示専用で、画面がロックされると終了します。
通常モードは Spectacle の静止画を順次更新します。通信量を下げたいときは `./view --width 800 --fps 1`。
高速モードは Qt Multimedia / PipeWire を使います。指定する fps は上限で、実際の更新速度は回線や画面サイズによります。

どちらの表示方法も設定済みの SSH を使います。接続先が変わったら、同じ端末なら `ZERO_HOST=arch@新しいIP ./view --mpv`。
`ZERO_HOST_KEY_ALIAS` は known_hosts 上の登録名で、現在は `172.16.69.71` です。
送信側は `~/.local/share/zero-fx/kitty-view`。SSH 接続中だけ起動し、受け取った JPEG は Kitty で直接表示します。

## スクショの場所

[UFO](screenshots/ufo.png) · [爆発](screenshots/boom.png) · [VHS](screenshots/vhs.png) ·
[チャンネル表示](screenshots/channel.png) · [速報](screenshots/news.png) ·
[速報の別フレーム](screenshots/news-2.png)

上の6枚はログイン中の KDE に一時デスクトップを作って撮影した 1920×1080 の PNG。
[同時演出](screenshots/combined.png) は同じリモート機の一時 KWin 仮想画面で、速報中に UFO・爆発・虹の軌跡を同時に発動したものです。
`tools/capture-demo.py` は実機での再撮影用で、Arch 側の Plasma セッションで `/usr/bin/python3 capture-demo.py 新しい保存先` と実行します。撮影後、一時デスクトップを削除します。

## 向こうの Kitty で使う

| コマンド | 動作 |
| --- | --- |
| `zero-fx demo` | UFO → BOOM! → VHS → テレビ速報 |
| `zero-fx mute` / `zero-fx unmute` | 速報の読み上げを消音 / 再開 |
| `zero-fx status` | KWin、パネル、通知、ロック状態とイベント回数 |
| `zero-fx off` / `zero-fx on` | 演出を止めて以前の設定に戻す / 再適用 |
| `rice off` / `rice on` | 壁紙の動きと CPU 連動を停止 / 再開 |
| `rice neon` / `rice list` | ネオンテーマを適用 / テーマ一覧 |
| `nx-stress` | 全論理 CPU に 40% → 75% → 100% の負荷を各10秒 |

速報は Plasma の通知を受け取り、Open JTalk でローカル音声合成します。`zero-fx on` 中は `kwrited`（Local System Message Service）の自動起動と専用ポップアップを停止します。`wall` / `write` の KDE への転送も停止します。`off` は導入前の状態を復元します。

## ファイル案内

| ここ | 対応する場所・内容 |
| --- | --- |
| `config/` | `~/.config/` の抜粋。KWin、パネル、通知、配色、キー設定、kitty、fastfetch、oh-my-posh、Nix、systemd ユニット |
| `bashrc`、`share/zero-shell/` | `~/.bashrc` と Bash 起動処理・ロゴ |
| `config/nix/` | ユーザー用 flake、lock、`activate.sh`、`interactive.bash` 内の `nx-stress` |
| `share/zero-fx/` | `overlay.cpp`（Wayland・通知）、`visuals.h`（演出描画）、`speak.py`、素材、CLI、`kitty-view.cpp`（画面転送）、`mpv-stream.h`（H.264） |
| `share/kwin/` | `zeroneon_tractor` がウィンドウを動かし、`zeroneon_relay` が位置や切替イベントを送信 |
| `share/plasma/plasmoids/` | CPU ネオン、GPU、時計、ワークスペース |
| `share/zero-kde/`、`share/color-schemes/` | HUD 作成コードと配色。旧版の README と復元処理も参考用に収録 |
| `share/overdrive-rice/source/` | カスタム版の flake、`main.qml`、`rice.py`、Bash 連携 |
| `share/overdrive-rice/zero-neon.patch` | [上流 c623015](https://github.com/Captain0hamu/overdrive-rice/commit/c6230154307e775533862384642e10322f1b55ee) からの差分。`source/` には適用済み |
| `rice-state/` | `~/.local/state/overdrive-rice/` の生成済みパレットと現在のテーマ |
| `wallpaper/assets/`、`wallpaper/gif/` | 元画像・服素材と、中央の踊りを控えめにした実機版 GIF 3種 |
| `tools/probe-wallpaper.py` | KDE 上で CPU 値の変化、切替のしきい値、停止、再生を確認するオフスクリーン試験 |
| `tools/build-arzi-logo.py` | ARZI の ANSI/Unicode ブロックロゴ再生成・一致検査 |
| `system/` | root 用 SSH watchdog、Wi-Fi/Tailscale watchdog の旧版・適用待ち拡張版・検証記録 |
| `records/zero-session/` | 今回整理したファイルの一覧・SHA-256・検証結果 |

`share/` はリモートの `~/.local/share/` に対応します。パネル ID、アクティビティ ID、`/home/arch` などは実機の値です。
`config/kitty/zero-neon.conf` はアーカイブ内で `kitty.conf` の include を解決するために同梱の `.bak` を参照しています。
配色の実行時切替は `share/overdrive-rice/source/init.bash` にあります。

2026-12-18 に system watchdog 関連とロゴ再生成ツールを追加。
Wi-Fi/Tailscale watchdog v2 は最後の確認では **sudo 適用待ち**であり、
アーカイブへの収録は実機への適用を意味しません。整理時の SSH 接続は timeout したため、
既存のデスクトップ設定を過去のコピーで上書きしていません。

## 壁紙を作り直す

```bash
cd ~/random/zero-neon/wallpaper
nix-shell --run './build --preview'   # 短い GIF と負荷別のポーズ
nix-shell --run './build'             # 3 種類を build-output/ に出力
```

Python 3.14、NumPy、SciPy、OpenCV、libimagequant 有効の Pillow、C コンパイラ、FFmpeg を使います。
`scene.py` が背景、`television.py` が画面内の顔、`groove.py` の `easy_step` が振付、`pressure.py` が負荷別の表情・ポーズです。
`render.py`、`encode.py`、`dither.c` が GIF を生成します。転送した原本は `gif/` に保存しています。

通常は10秒、Rush と Overdrive は各4秒、全て 1920×1080・20 fps。CPU 上昇時は 25%・65% で切替、下降時は 54%・18% で戻ります。94% 以上はグリッチも追加されます。

## リモート側でコードを編集したとき

```bash
cd ~/.local/share/zero-fx
./build             # Qt 6 Gui / DBus、LayerShellQt
./build-view        # 画面転送用。Qt 6.12 Multimedia、mpv 転送時は /usr/bin/ffmpeg も必要
systemctl --user restart zero-fx.service
```

音声用の `voice/` は `nixpkgs` の `python3.withPackages (p: [p.pyopenjtalk])` ビルドへのリンクです。
`~/.local/share/overdrive-rice/` では `nix build ./source -o current` がビルド手順です。
`~/.local/bin/rice` は `current/bin/rice`、`~/.local/bin/zero-fx` は `~/.local/share/zero-fx/zero-fx` にリンクしています。
ビルド済みの Nix ストア、セッションデータ、個人の通知履歴は含みません。
