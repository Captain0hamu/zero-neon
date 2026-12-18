#!/usr/bin/env bash
set -euo pipefail
export PATH=/usr/local/sbin:/usr/local/bin:/usr/bin
export LANG=C.UTF-8
if [[ $(id -u) -ne 0 ]]; then
    printf >&2 'Run this installer as root, not as panda.\n'
    exit 20
fi
base=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
backup="/var/lib/zero-sshd-watchdog/$(date +%Y%m%d-%H%M%S)"
install -d -o root -g root -m 0700 "$backup"
for path in /usr/local/libexec/zero-sshd-watchdog \
    /etc/systemd/system/zero-sshd-watchdog.service \
    /etc/systemd/system/zero-sshd-watchdog.timer; do
    if [[ -e $path ]]; then cp -a "$path" "$backup/"; fi
done
install -D -o root -g root -m 0755 "$base/zero-sshd-watchdog" /usr/local/libexec/zero-sshd-watchdog
install -o root -g root -m 0644 "$base/zero-sshd-watchdog.service" /etc/systemd/system/
install -o root -g root -m 0644 "$base/zero-sshd-watchdog.timer" /etc/systemd/system/
systemd-analyze verify /etc/systemd/system/zero-sshd-watchdog.service \
    /etc/systemd/system/zero-sshd-watchdog.timer
systemctl daemon-reload
systemctl enable --now zero-sshd-watchdog.timer
systemctl start zero-sshd-watchdog.service
systemctl is-active --quiet zero-sshd-watchdog.timer
systemctl list-timers zero-sshd-watchdog.timer --no-pager
printf 'System sshd watchdog enabled; user login is not required. Existing SSH sessions were not restarted.\n'
