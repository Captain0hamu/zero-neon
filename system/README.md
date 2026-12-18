# System scope の管理設定

このディレクトリはホーム用の `config/` と分離してある。**コピーしただけでは適用しない。**
ユーザー用 systemd unit ではなく、root が管理する system service / timer。

## Network / Tailscale watchdog

- `network-watchdog/installed-v1/`: 2026-12-17 に稼働確認した旧版。
  内部の `etc/` と `usr/` はリモート機の絶対パスに対応する。
- `network-watchdog/v2/`: Wi-Fi 復旧範囲と tailscaled 対応を増やした版。
  最後の確認時は **sudo 適用待ち**。収録されていることは実機適用済みを意味しない。
- `network-watchdog/verification/`: 当時の実機の読み取り検査と模擬テスト記録。

v2 の対応先は Arch / NetworkManager 1.58.1-3、`wlp0s20f3` と保存済みの
connection UUID。別環境では `config-v2.json` だけでなく、自己完結型 installer に
埋め込まれた設定も一致させる必要がある。無確認で他機種に流用しないこと。
詳細は `network-watchdog/v2/README.md`。

```bash
cd system/network-watchdog/v2
python3 -m unittest -v test_recovery
```

`upgrade-v2-once.py` はリモートの **専用 staging directory** で実行するための原本。
成功すると自分自身と同居する指定 staging ファイルを削除するため、
**このアーカイブ内では実行しない**。元ファイルを保持したまま、リモートへコピーする。
現在の設定を読み取るだけなら `recovery.py --config config-v2.json --check`。

watchdog の保守停止（リモート上、root 権限）:

```bash
sudo systemctl stop zero-network-watchdog.timer zero-network-watchdog.service
```

root が正規の方法で止められる可視の復旧機構であり、停止不能な driver ではない。
物理的な Wi-Fi 遮断、driver 消失、認証情報の失効などは復旧しない。

## SSH watchdog

`sshd-watchdog/` は以前に導入した root timer のソースと単独 installer。
`sshd -t` 成功後に停止中の sshd を起動し、稼働中の listener は restart しない。
同梱 README は導入当時の観測で、今回の遠隔再確認ではない。

## 収録範囲と記録

2026-12-18 の整理時には既知の LAN / tailnet 接続先への SSH が timeout したため、
現地の最新状態は再取得していない。既存の KDE / rice / Nix 設定は上書きしない。
今回のファイル一覧、hash、検証結果は `records/zero-session/`。

SSH private key、authorized_keys、パスワード／hash、NetworkManager の接続秘密、
Tailscale state/auth key、個人 tailnet の登録状態は収録しない。
