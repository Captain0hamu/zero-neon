#!/usr/bin/python3
"""Bounded, visible systemd recovery; never hides or prevents administrator stops."""
import argparse
import json
import os
from pathlib import Path
import re
import subprocess
import sys
import time
import uuid

DEFAULT_CONFIG = "/etc/zero-network-watchdog.json"


def load_config(path):
    data = json.loads(Path(path).read_text())
    if set(data) != {"version", "interface", "connection_uuid"} or data["version"] != 2:
        raise ValueError("Expected version 2 with interface and connection_uuid.")
    if not isinstance(data["interface"], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", data["interface"]):
        raise ValueError("Invalid interface name.")
    if str(uuid.UUID(data["connection_uuid"])) != data["connection_uuid"]:
        raise ValueError("Invalid connection UUID.")
    return data


class Recovery:
    def __init__(self, config, check=False, runner=None, interface_exists=None):
        self.config = config
        self.check = check
        self.runner = runner or self.execute
        self.interface_exists = interface_exists or (lambda name: Path("/sys/class/net", name).exists())
        self.deadline = time.monotonic() + 48
        self.actions = []
        self.errors = []

    def execute(self, argv, timeout):
        env = os.environ.copy()
        env.update(LC_ALL="C", LANG="C")
        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=True, env=env)
        return result.stdout.strip()

    def run(self, program, *args, timeout=4, change=False):
        argv = ["/usr/bin/" + program, *args]
        remaining = self.deadline - time.monotonic()
        if remaining <= 0:
            raise TimeoutError("48-second recovery budget exhausted")
        if change:
            self.actions.append(argv)
            print(("Would run: " if self.check else "Recover: ") + " ".join(argv), flush=True)
            if self.check:
                return ""
        return self.runner(argv, min(timeout, remaining)).strip()

    def nm(self, *args, change=False, timeout=5):
        wait = "12" if timeout > 10 else "3"
        return self.run("nmcli", "--wait", wait, "--colors", "no",
                        *args, timeout=timeout, change=change)

    def service(self, name):
        state = self.run("systemctl", "show", "-p", "ActiveState", "--value", name)
        if state in ("active", "reloading"):
            return True
        if state in ("activating", "deactivating"):
            print(name + ": transitioning; deferred to the next tick.", flush=True)
            return False
        if state not in ("inactive", "failed"):
            raise RuntimeError(name + ": unexpected ActiveState " + repr(state))
        load = self.run("systemctl", "show", "-p", "LoadState", "--value", name)
        if load != "loaded":
            raise RuntimeError(name + ": LoadState=" + load + "; no unmask attempted")
        self.run("systemctl", "start", name, timeout=10, change=True)
        if self.check:
            return False
        state = self.run("systemctl", "show", "-p", "ActiveState", "--value", name)
        if state != "active":
            raise RuntimeError(name + ": start did not reach active: " + state)
        return True

    def wifi(self):
        if not self.service("NetworkManager.service"):
            return
        # Only WLAN software blocks are cleared. Bluetooth is deliberately untouched.
        radios = json.loads(self.run("rfkill", "--json", "--output", "ID,TYPE,SOFT,HARD"))["rfkilldevices"]
        wlans = [radio for radio in radios if radio["type"] == "wlan"]
        if not wlans:
            raise RuntimeError("No WLAN rfkill device; driver/hardware recovery is not attempted")
        for radio in wlans:
            if radio["hard"] not in ("blocked", "unblocked") or radio["soft"] not in ("blocked", "unblocked"):
                raise RuntimeError("Unknown rfkill state")
            if radio["hard"] == "blocked":
                raise RuntimeError("WLAN hardware block: requires physical/firmware intervention")
            if radio["soft"] == "blocked":
                index = str(int(radio["id"]))
                self.run("rfkill", "unblock", index, change=True)

        for args in (("networking",), ("radio", "wifi")):
            state = self.nm(*args)
            if state == "disabled":
                self.nm(*args, "on", change=True)
            elif state != "enabled":
                raise RuntimeError("Unexpected NM " + " ".join(args) + ": " + repr(state))

        iface = self.config["interface"]
        if not self.interface_exists(iface):
            raise RuntimeError(iface + ": absent; no driver reload attempted")
        kind = self.nm("-g", "GENERAL.TYPE", "device", "show", iface)
        if kind != "wifi":
            raise RuntimeError(iface + ": expected wifi, found " + repr(kind))
        managed = self.nm("-g", "GENERAL.NM-MANAGED", "device", "show", iface)
        if managed == "no":
            self.nm("device", "set", iface, "managed", "yes", change=True)
            if not self.check:
                managed = self.nm("-g", "GENERAL.NM-MANAGED", "device", "show", iface)
                if managed != "yes":
                    raise RuntimeError(iface + ": remains unmanaged; inspect persistent NM/udev policy")
        elif managed != "yes":
            raise RuntimeError("Unknown NM managed state: " + repr(managed))

        links = json.loads(self.run("ip", "-j", "link", "show", "dev", iface))
        if len(links) != 1:
            raise RuntimeError(iface + ": ambiguous link response")
        if "UP" not in links[0]["flags"]:
            self.run("ip", "link", "set", "dev", iface, "up", change=True)

        raw = self.nm("-g", "GENERAL.STATE", "device", "show", iface)
        match = re.fullmatch(r"(\d+)(?:\s+\(.*\))?", raw)
        if not match:
            raise RuntimeError("Unknown NM device state: " + repr(raw))
        state = int(match[1])
        if state == 100:
            return  # Never replace or bounce an already connected AP.
        if state in (10, 40, 50, 60, 70, 80, 90, 110):
            print(iface + ": NM state " + str(state) + "; deferred, no connection interruption.", flush=True)
            return
        if state not in (20, 30, 120):
            raise RuntimeError("Unsupported NM device state: " + str(state))
        profile = self.config["connection_uuid"]
        kind = self.nm("-g", "connection.type", "connection", "show", profile)
        binding = self.nm("-g", "connection.interface-name", "connection", "show", profile)
        if kind != "802-11-wireless" or binding not in ("", iface):
            raise RuntimeError("Configured saved profile has the wrong type/interface")
        self.nm("device", "set", iface, "autoconnect", "yes", change=True)
        self.nm("connection", "up", "uuid", profile, "ifname", iface, timeout=15, change=True)
        if not self.check:
            final = self.nm("-g", "GENERAL.STATE", "device", "show", iface)
            if not final.startswith("100 "):
                raise RuntimeError(iface + ": connection did not reach connected: " + final)

    def tick(self):
        # Independent recovery sections: a failed network operation cannot skip Tailscale.
        for label, operation in (
                ("tailscaled", lambda: self.service("tailscaled.service")),
                ("wifi", self.wifi)):
            try:
                operation()
            except (OSError, ValueError, KeyError, TypeError, RuntimeError,
                    TimeoutError, subprocess.SubprocessError) as error:
                # Do not echo command output: NM/Tailscale output may contain user data.
                message = label + ": " + str(error)
                self.errors.append(message)
                print(message, file=sys.stderr, flush=True)
        print("Recovery tick: actions=%d errors=%d check_only=%s" %
              (len(self.actions), len(self.errors), self.check), flush=True)
        return int(bool(self.errors))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", default=DEFAULT_CONFIG)
    parser.add_argument("--check", action="store_true", help="Read-only inspection; report intended changes")
    args = parser.parse_args()
    if not args.check and os.geteuid() != 0:
        parser.error("System recovery requires root; use --check for read-only inspection.")
    return Recovery(load_config(args.config), check=args.check).tick()


if __name__ == "__main__":
    sys.exit(main())
