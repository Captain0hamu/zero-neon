#!/usr/bin/python3
"""Visible root systemd recovery. Never unmask, conceal, or prevent administrator stops."""
import datetime,hashlib,json,os
from pathlib import Path
import shutil,subprocess,tempfile

FILES={'/usr/local/libexec/zero-network-watchdog': ('#!/usr/bin/python3\n"""Bounded, visible systemd recovery; never hides or prevents administrator stops."""\nimport argparse\nimport json\nimport os\nfrom pathlib import Path\nimport re\nimport subprocess\nimport sys\nimport time\nimport uuid\n\nDEFAULT_CONFIG = "/etc/zero-network-watchdog.json"\n\n\ndef load_config(path):\n    data = json.loads(Path(path).read_text())\n    if set(data) != {"version", "interface", "connection_uuid"} or data["version"] != 2:\n        raise ValueError("Expected version 2 with interface and connection_uuid.")\n    if not isinstance(data["interface"], str) or not re.fullmatch(r"[A-Za-z0-9_.-]{1,15}", data["interface"]):\n        raise ValueError("Invalid interface name.")\n    if str(uuid.UUID(data["connection_uuid"])) != data["connection_uuid"]:\n        raise ValueError("Invalid connection UUID.")\n    return data\n\n\nclass Recovery:\n    def __init__(self, config, check=False, runner=None, interface_exists=None):\n        self.config = config\n        self.check = check\n        self.runner = runner or self.execute\n        self.interface_exists = interface_exists or (lambda name: Path("/sys/class/net", name).exists())\n        self.deadline = time.monotonic() + 48\n        self.actions = []\n        self.errors = []\n\n    def execute(self, argv, timeout):\n        env = os.environ.copy()\n        env.update(LC_ALL="C", LANG="C")\n        result = subprocess.run(argv, capture_output=True, text=True, timeout=timeout, check=True, env=env)\n        return result.stdout.strip()\n\n    def run(self, program, *args, timeout=4, change=False):\n        argv = ["/usr/bin/" + program, *args]\n        remaining = self.deadline - time.monotonic()\n        if remaining <= 0:\n            raise TimeoutError("48-second recovery budget exhausted")\n        if change:\n            self.actions.append(argv)\n            print(("Would run: " if self.check else "Recover: ") + " ".join(argv), flush=True)\n            if self.check:\n                return ""\n        return self.runner(argv, min(timeout, remaining)).strip()\n\n    def nm(self, *args, change=False, timeout=5):\n        wait = "12" if timeout > 10 else "3"\n        return self.run("nmcli", "--wait", wait, "--colors", "no",\n                        *args, timeout=timeout, change=change)\n\n    def service(self, name):\n        state = self.run("systemctl", "show", "-p", "ActiveState", "--value", name)\n        if state in ("active", "reloading"):\n            return True\n        if state in ("activating", "deactivating"):\n            print(name + ": transitioning; deferred to the next tick.", flush=True)\n            return False\n        if state not in ("inactive", "failed"):\n            raise RuntimeError(name + ": unexpected ActiveState " + repr(state))\n        load = self.run("systemctl", "show", "-p", "LoadState", "--value", name)\n        if load != "loaded":\n            raise RuntimeError(name + ": LoadState=" + load + "; no unmask attempted")\n        self.run("systemctl", "start", name, timeout=10, change=True)\n        if self.check:\n            return False\n        state = self.run("systemctl", "show", "-p", "ActiveState", "--value", name)\n        if state != "active":\n            raise RuntimeError(name + ": start did not reach active: " + state)\n        return True\n\n    def wifi(self):\n        if not self.service("NetworkManager.service"):\n            return\n        # Only WLAN software blocks are cleared. Bluetooth is deliberately untouched.\n        radios = json.loads(self.run("rfkill", "--json", "--output", "ID,TYPE,SOFT,HARD"))["rfkilldevices"]\n        wlans = [radio for radio in radios if radio["type"] == "wlan"]\n        if not wlans:\n            raise RuntimeError("No WLAN rfkill device; driver/hardware recovery is not attempted")\n        for radio in wlans:\n            if radio["hard"] not in ("blocked", "unblocked") or radio["soft"] not in ("blocked", "unblocked"):\n                raise RuntimeError("Unknown rfkill state")\n            if radio["hard"] == "blocked":\n                raise RuntimeError("WLAN hardware block: requires physical/firmware intervention")\n            if radio["soft"] == "blocked":\n                index = str(int(radio["id"]))\n                self.run("rfkill", "unblock", index, change=True)\n\n        for args in (("networking",), ("radio", "wifi")):\n            state = self.nm(*args)\n            if state == "disabled":\n                self.nm(*args, "on", change=True)\n            elif state != "enabled":\n                raise RuntimeError("Unexpected NM " + " ".join(args) + ": " + repr(state))\n\n        iface = self.config["interface"]\n        if not self.interface_exists(iface):\n            raise RuntimeError(iface + ": absent; no driver reload attempted")\n        kind = self.nm("-g", "GENERAL.TYPE", "device", "show", iface)\n        if kind != "wifi":\n            raise RuntimeError(iface + ": expected wifi, found " + repr(kind))\n        managed = self.nm("-g", "GENERAL.NM-MANAGED", "device", "show", iface)\n        if managed == "no":\n            self.nm("device", "set", iface, "managed", "yes", change=True)\n            if not self.check:\n                managed = self.nm("-g", "GENERAL.NM-MANAGED", "device", "show", iface)\n                if managed != "yes":\n                    raise RuntimeError(iface + ": remains unmanaged; inspect persistent NM/udev policy")\n        elif managed != "yes":\n            raise RuntimeError("Unknown NM managed state: " + repr(managed))\n\n        links = json.loads(self.run("ip", "-j", "link", "show", "dev", iface))\n        if len(links) != 1:\n            raise RuntimeError(iface + ": ambiguous link response")\n        if "UP" not in links[0]["flags"]:\n            self.run("ip", "link", "set", "dev", iface, "up", change=True)\n\n        raw = self.nm("-g", "GENERAL.STATE", "device", "show", iface)\n        match = re.fullmatch(r"(\\d+)(?:\\s+\\(.*\\))?", raw)\n        if not match:\n            raise RuntimeError("Unknown NM device state: " + repr(raw))\n        state = int(match[1])\n        if state == 100:\n            return  # Never replace or bounce an already connected AP.\n        if state in (10, 40, 50, 60, 70, 80, 90, 110):\n            print(iface + ": NM state " + str(state) + "; deferred, no connection interruption.", flush=True)\n            return\n        if state not in (20, 30, 120):\n            raise RuntimeError("Unsupported NM device state: " + str(state))\n        profile = self.config["connection_uuid"]\n        kind = self.nm("-g", "connection.type", "connection", "show", profile)\n        binding = self.nm("-g", "connection.interface-name", "connection", "show", profile)\n        if kind != "802-11-wireless" or binding not in ("", iface):\n            raise RuntimeError("Configured saved profile has the wrong type/interface")\n        self.nm("device", "set", iface, "autoconnect", "yes", change=True)\n        self.nm("connection", "up", "uuid", profile, "ifname", iface, timeout=15, change=True)\n        if not self.check:\n            final = self.nm("-g", "GENERAL.STATE", "device", "show", iface)\n            if not final.startswith("100 "):\n                raise RuntimeError(iface + ": connection did not reach connected: " + final)\n\n    def tick(self):\n        # Independent recovery sections: a failed network operation cannot skip Tailscale.\n        for label, operation in (\n                ("tailscaled", lambda: self.service("tailscaled.service")),\n                ("wifi", self.wifi)):\n            try:\n                operation()\n            except (OSError, ValueError, KeyError, TypeError, RuntimeError,\n                    TimeoutError, subprocess.SubprocessError) as error:\n                # Do not echo command output: NM/Tailscale output may contain user data.\n                message = label + ": " + str(error)\n                self.errors.append(message)\n                print(message, file=sys.stderr, flush=True)\n        print("Recovery tick: actions=%d errors=%d check_only=%s" %\n              (len(self.actions), len(self.errors), self.check), flush=True)\n        return int(bool(self.errors))\n\n\ndef main():\n    parser = argparse.ArgumentParser(description=__doc__)\n    parser.add_argument("--config", default=DEFAULT_CONFIG)\n    parser.add_argument("--check", action="store_true", help="Read-only inspection; report intended changes")\n    args = parser.parse_args()\n    if not args.check and os.geteuid() != 0:\n        parser.error("System recovery requires root; use --check for read-only inspection.")\n    return Recovery(load_config(args.config), check=args.check).tick()\n\n\nif __name__ == "__main__":\n    sys.exit(main())\n', 493), '/etc/zero-network-watchdog.json': ('{\n  "version": 2,\n  "interface": "wlp0s20f3",\n  "connection_uuid": "fd494762-cf86-4e22-8865-cd830e2d326d"\n}\n', 420), '/etc/systemd/system/zero-network-watchdog.service': ('[Unit]\nDescription=Zero: recover Wi-Fi and tailscaled availability\nAfter=dbus.service\n\n[Service]\nType=oneshot\nUser=root\nExecStart=/usr/local/libexec/zero-network-watchdog\nTimeoutStartSec=55s\nNoNewPrivileges=yes\nPrivateTmp=yes\nProtectSystem=strict\nProtectHome=yes\nProtectKernelTunables=yes\nProtectKernelModules=yes\nProtectControlGroups=yes\nRestrictAddressFamilies=AF_UNIX AF_NETLINK\nRestrictNamespaces=yes\nLockPersonality=yes\nUMask=0077\n', 420), '/etc/systemd/system/zero-network-watchdog.timer': ('[Unit]\nDescription=Zero: check Wi-Fi and tailscaled once per minute\n\n[Timer]\nOnBootSec=60s\nOnUnitActiveSec=60s\nAccuracySec=1s\nUnit=zero-network-watchdog.service\n\n[Install]\nWantedBy=timers.target\n', 420), '/etc/systemd/system/tailscaled.service.d/50-zero-recovery.conf': ('[Service]\nRestart=always\nRestartSec=5s\n', 420)}
ROLLBACK='#!/usr/bin/python3\nimport json,os\nfrom pathlib import Path\nimport subprocess,tempfile\n\ndef run(*args):\n    return subprocess.run(args,check=True,capture_output=True,text=True,timeout=30).stdout.strip()\n\ndef restore(folder):\n    folder=Path(folder)\n    state=json.loads((folder/"manifest.json").read_text())\n    run("/usr/bin/systemctl","stop","zero-network-watchdog.timer","zero-network-watchdog.service")\n    for entry in state["files"]:\n        path=Path(entry["path"])\n        if entry["saved"] is None:\n            path.unlink(missing_ok=True)\n        else:\n            data=(folder/entry["saved"]).read_bytes()\n            fd,name=tempfile.mkstemp(prefix=".zero-rollback-",dir=path.parent)\n            try:\n                with os.fdopen(fd,"wb") as output: output.write(data)\n                os.chmod(name,entry["mode"])\n                os.chown(name,entry["uid"],entry["gid"])\n                os.replace(name,path)\n            finally: Path(name).unlink(missing_ok=True)\n    run("/usr/bin/systemctl","daemon-reload")\n    for unit,enabled in state["enabled"].items():\n        if enabled in ("enabled","enabled-runtime"):\n            args=["/usr/bin/systemctl","enable"]\n            if enabled=="enabled-runtime": args.append("--runtime")\n            run(*args,unit)\n        elif enabled=="disabled":\n            run("/usr/bin/systemctl","disable",unit)\n    if state["timer_active"]:\n        run("/usr/bin/systemctl","start","zero-network-watchdog.timer")\n    print("Restored files and enable states. Existing network daemons were not restarted.")\n\nif __name__=="__main__":\n    if os.geteuid()!=0: raise SystemExit("Run this rollback with sudo.")\n    restore(Path(__file__).resolve().parent)\n'
UNITS=("NetworkManager.service","tailscaled.service","zero-network-watchdog.timer")

def run(*args,timeout=35):
    result=subprocess.run(args,check=True,capture_output=True,text=True,timeout=timeout)
    if result.stdout.strip(): print(result.stdout.strip(),flush=True)
    return result.stdout.strip()

def query(*args):
    return subprocess.run(args,capture_output=True,text=True,timeout=10).stdout.strip()

def atomic(path,text,mode):
    path=Path(path)
    path.parent.mkdir(parents=True,exist_ok=True)
    fd,name=tempfile.mkstemp(prefix=".zero-recovery-",dir=path.parent)
    try:
        with os.fdopen(fd,"w") as output: output.write(text)
        os.chmod(name,mode);os.chown(name,0,0)
        os.replace(name,path)
    finally: Path(name).unlink(missing_ok=True)

def main():
    if os.geteuid()!=0:
        raise SystemExit("Run sudo /usr/bin/python3 " + str(Path(__file__).resolve()))
    os.environ.update(PATH="/usr/local/sbin:/usr/local/bin:/usr/bin",LC_ALL="C")
    for tool in ("python3","nmcli","rfkill","ip","systemctl","systemd-analyze"):
        if not Path("/usr/bin",tool).is_file(): raise SystemExit("Missing /usr/bin/"+tool)
    for unit in ("NetworkManager.service","tailscaled.service"):
        load=query("/usr/bin/systemctl","show",unit,"-p","LoadState","--value")
        if load!="loaded": raise SystemExit(unit+": LoadState="+load+"; resolve explicitly before installing.")
    config=json.loads(FILES["/etc/zero-network-watchdog.json"][0])
    iface=config["interface"];profile=config["connection_uuid"]
    if not Path("/sys/class/net",iface).exists(): raise SystemExit("Configured interface is absent: "+iface)
    if query("/usr/bin/nmcli","-g","connection.type","connection","show",profile)!="802-11-wireless":
        raise SystemExit("Configured saved Wi-Fi profile is missing/wrong type; no install performed.")
    binding=query("/usr/bin/nmcli","-g","connection.interface-name","connection","show",profile)
    if binding not in ("",iface): raise SystemExit("Configured profile belongs to a different interface.")
    compile(FILES["/usr/local/libexec/zero-network-watchdog"][0],"runtime","exec")
    backup=Path("/var/lib/zero-network-watchdog")/("v2-"+datetime.datetime.now().strftime("%Y%m%d-%H%M%S-%f"))
    backup.mkdir(parents=True,mode=0o700)
    manifest={"files":[],"enabled":{},
              "timer_active":query("/usr/bin/systemctl","is-active","zero-network-watchdog.timer")=="active"}
    for unit in UNITS:
        manifest["enabled"][unit]=query("/usr/bin/systemctl","is-enabled",unit)
    for index,filename in enumerate(FILES):
        path=Path(filename)
        entry={"path":filename,"saved":None}
        if path.is_symlink(): raise SystemExit("Unexpected symlink: "+filename)
        if path.exists():
            stat=path.stat();name="original-"+str(index)
            shutil.copy2(path,backup/name)
            entry.update(saved=name,mode=stat.st_mode&0o777,uid=stat.st_uid,gid=stat.st_gid)
        manifest["files"].append(entry)
    (backup/"manifest.json").write_text(json.dumps(manifest,indent=2)+"\n")
    atomic(backup/"rollback.py",ROLLBACK,0o700)
    try:
        # Stop only the recovery units during replacement, never the live network daemons.
        run("/usr/bin/systemctl","stop","zero-network-watchdog.timer","zero-network-watchdog.service")
        for filename,(text,mode) in FILES.items(): atomic(filename,text,mode)
        run("/usr/bin/systemd-analyze","verify",
            "/etc/systemd/system/zero-network-watchdog.service",
            "/etc/systemd/system/zero-network-watchdog.timer")
        run("/usr/bin/systemctl","daemon-reload")
        run("/usr/bin/systemctl","enable","NetworkManager.service","tailscaled.service")
        run("/usr/bin/systemctl","enable","--now","zero-network-watchdog.timer")
        run("/usr/bin/systemctl","start","zero-network-watchdog.service",timeout=60)
        if query("/usr/bin/systemctl","show","zero-network-watchdog.service","-p","Result","--value")!="success":
            raise RuntimeError("Recovery service smoke test failed")
        for unit in UNITS:
            if query("/usr/bin/systemctl","is-enabled",unit)!="enabled":
                raise RuntimeError(unit+" is not enabled")
        if query("/usr/bin/systemctl","is-active","zero-network-watchdog.timer")!="active":
            raise RuntimeError("Recovery timer is inactive")
        if query("/usr/bin/systemctl","show","tailscaled.service","-p","Restart","--value")!="always":
            raise RuntimeError("tailscaled restart policy not loaded")
        result={"version":2,"installed":datetime.datetime.now().isoformat(),"backup":str(backup),
                "files":{name:hashlib.sha256(Path(name).read_bytes()).hexdigest() for name in FILES},
                "healthy_state_smoke":"passed","disruption_test":"not performed"}
        (backup/"installed.json").write_text(json.dumps(result,indent=2)+"\n")
    except BaseException:
        print("Upgrade failed; restoring previous watchdog files and enable states.",flush=True)
        subprocess.run(["/usr/bin/python3",str(backup/"rollback.py")],check=True,timeout=60)
        raise
    print("Recovery v2 enabled. No active NetworkManager/tailscaled restart was requested.")
    print("Rollback: sudo /usr/bin/python3 "+str(backup/"rollback.py"))
    stage=Path(__file__).resolve().parent
    # This is a dedicated staging folder, containing only the three uploaded public files.
    for name in ("recovery.py","config-v2.json","zero-network-watchdog.service","zero-network-watchdog.timer"):
        (stage/name).unlink(missing_ok=True)
    Path(__file__).unlink()
    print("One-time installer and inspection staging files removed; root runtime/backups retained.")

if __name__=="__main__": main()
