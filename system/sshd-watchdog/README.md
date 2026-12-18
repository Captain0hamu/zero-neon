# SSH system watchdog

2026-12-17 までの導入作業で作成したソース。system timer の定期実行成功を当時確認。
2026-12-18 のアーカイブ整理時には SSH に接続できず、最新の実機状態は未確認。

| ファイル | 実機の配置先 |
| --- | --- |
| `zero-sshd-watchdog` | `/usr/local/libexec/zero-sshd-watchdog` |
| `zero-sshd-watchdog.service` | `/etc/systemd/system/zero-sshd-watchdog.service` |
| `zero-sshd-watchdog.timer` | `/etc/systemd/system/zero-sshd-watchdog.timer` |

起動1分後から毎分確認。`sshd.service` が inactive / failed の場合だけ、
`sshd -t` で設定検証後に起動する。稼働中・遷移中は変更せず、masked unit は解除しない。
実際に SSH listener を止める破壊的な試験は行っていない。

`install-sshd-watchdog.sh` はこの3ファイルと**一緒にリモートへコピー**して使う。
リモート Arch 側で `sudo /usr/bin/bash install-sshd-watchdog.sh`。
ローカル NixOS やこのアーカイブの配置先に適用するための installer ではない。
置き換え前のファイルは `/var/lib/zero-sshd-watchdog/` に退避する。

```bash
systemctl list-timers zero-sshd-watchdog.timer
journalctl -u zero-sshd-watchdog.service
sudo systemctl disable --now zero-sshd-watchdog.timer
```

SSH のユーザー鍵・パスワード設定・panda の接続元制限は含めていない。
