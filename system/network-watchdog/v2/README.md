# System networking and Tailscale recovery, v2

Observed target: Arch Linux, NetworkManager 1.58.1-3, `arch@172.16.50.45`.
The server host key was verified against the existing `172.16.69.71` identity.
The original v1 watchdog was observed enabled, active, and successful.
v2 is staged for explicit administrator activation, not yet installed.

Runtime files (after administrator activation):

- `/usr/local/libexec/zero-network-watchdog`
- `/etc/systemd/system/zero-network-watchdog.service`
- `/etc/systemd/system/zero-network-watchdog.timer`
- `/etc/zero-network-watchdog.json`
- `/etc/systemd/system/tailscaled.service.d/50-zero-recovery.conf`

Python 3 from the Arch host is the only runtime language dependency.
Native commands: `systemctl`, `nmcli`, `rfkill`, `ip`; no new packages or driver.
The system timer starts one minute after boot and checks once per minute,
independent of user sessions. The root-owned oneshot runtime has a 48-second
command budget and systemd enforces a 55-second service timeout.

Recovery:

- Start inactive/failed NetworkManager and tailscaled; never unmask.
- Clear WLAN software rfkill blocks by WLAN ID, leaving Bluetooth untouched.
- Enable global NM networking and Wi-Fi if disabled.
- Request NM management of configured `wlp0s20f3` if unmanaged.
- Raise the configured interface's administrative UP flag if down.
- For unavailable/disconnected/failed states, enable device autoconnect and
  activate only saved UUID `fd494762-cf86-4e22-8865-cd830e2d326d`.
- Never switch an already connected AP, disconnect a live connection, or
  interrupt an activating/deactivating connection.
- Enable tailscaled at boot, change its restart policy to always/5 seconds,
  and recover explicit service stops at the next timer tick.
- Do not reset Tailscale identity, invoke login/up, or change routes/ACLs.

No actual network interface or daemon was deliberately disabled in testing.
24 isolated v2 tests passed, including locale pinning. Target Python syntax, systemd unit verification,
and a read-only healthy-state runtime tick passed (zero actions/errors).
Root-owned v2 execution, timer scheduling, and real failure recovery are not
verified until activation and a separately arranged safe disruption test.

Physical rfkill, missing drivers/interfaces, unavailable APs, authentication
failures, permanent NM/udev unmanaged policies, masked units, Tailscale
logout/down, and privileged stopping of the watchdog are not overridden.
This is transparent availability recovery, not an unstoppable process.
Anyone authorized by systemd/Polkit to administer system units can stop it.

Activate on the **remote Arch host**:

```sh
sudo /usr/bin/python3 /home/arch/.local/share/zero-network-watchdog/v2-stage/upgrade-v2-once.py
```

The upgrade does not restart active NetworkManager or tailscaled. It stops
only the recovery units while replacing their files, then tests a healthy
recovery tick. Failed upgrades restore previous files and enable states.

Inspect / pause:

```sh
systemctl list-timers zero-network-watchdog.timer
journalctl -u zero-network-watchdog.service
sudo systemctl stop zero-network-watchdog.timer zero-network-watchdog.service
# Recovery is now paused; a subsequent deliberate tailscaled stop stays stopped:
sudo systemctl stop tailscaled.service
```

To resume, start the timer and the oneshot service. For a pause surviving
reboot, disable the timer explicitly.

The installer deletes its dedicated staging files after successful activation.
Installed runtime/configuration remain root-owned. Backups and an executable
rollback helper are retained under `/var/lib/zero-network-watchdog/v2-*/`;
the installer prints the exact `sudo /usr/bin/python3 .../rollback.py` command.
Rollback restores original files and unit enable states without restarting
live network daemons.
