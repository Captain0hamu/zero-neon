#!/usr/bin/env python3
"""Read-only post-activation verification; never toggles the remote network."""
import hashlib
import json
from pathlib import Path
import subprocess
import sys

root=Path(__file__).resolve().parent
pairs={
    "/usr/local/libexec/zero-network-watchdog":"recovery.py",
    "/etc/zero-network-watchdog.json":"config-v2.json",
    "/etc/systemd/system/zero-network-watchdog.service":"zero-network-watchdog.service",
    "/etc/systemd/system/zero-network-watchdog.timer":"zero-network-watchdog.timer",
    "/etc/systemd/system/tailscaled.service.d/50-zero-recovery.conf":"tailscaled-recovery.conf",
}
expected={target:hashlib.sha256((root/source).read_bytes()).hexdigest() for target,source in pairs.items()}
remote=r'''
import hashlib,json,subprocess
from pathlib import Path
def query(*args):
    p=subprocess.run(args,text=True,capture_output=True,timeout=10)
    return p.stdout.strip()
paths=__PATHS__
units=("NetworkManager.service","tailscaled.service","zero-network-watchdog.timer")
result={"files":{},"units":{}}
for filename in paths:
    path=Path(filename)
    result["files"][filename]=None if not path.exists() else {
        "sha256":hashlib.sha256(path.read_bytes()).hexdigest(),
        "uid":path.stat().st_uid,"mode":oct(path.stat().st_mode&0o777)}
for unit in units:
    result["units"][unit]={
        "active":query("/usr/bin/systemctl","is-active",unit),
        "enabled":query("/usr/bin/systemctl","is-enabled",unit)}
result["restart"]=query("/usr/bin/systemctl","show","tailscaled.service","-p","Restart","--value")
result["smoke"]=query("/usr/bin/systemctl","show","zero-network-watchdog.service",
                     "-p","Result","-p","ExecMainStatus","-p","ExecMainStartTimestamp")
result["installer_removed"]=not (Path.home()/".local/share/zero-network-watchdog/v2-stage/upgrade-v2-once.py").exists()
print(json.dumps(result))
'''
result=subprocess.run(["ssh","-o","BatchMode=yes","-o","ConnectTimeout=8",
    "-o","StrictHostKeyChecking=yes","-o","HostKeyAlias=172.16.69.71",
    "arch@172.16.50.45","/usr/bin/python3 -"],
    input=remote.replace("__PATHS__",repr(list(pairs)),1),
    text=True,capture_output=True,timeout=30)
if result.returncode: raise SystemExit(result.stderr)
state=json.loads(result.stdout)
print(json.dumps(state,indent=2))
complete=all(
    state["files"][name] and state["files"][name]["sha256"]==digest and
    state["files"][name]["uid"]==0 and
    not int(state["files"][name]["mode"],8)&0o022
    for name,digest in expected.items())
complete=complete and all(s=={"active":"active","enabled":"enabled"} for s in state["units"].values())
complete=complete and state["restart"]=="always" and state["installer_removed"]
complete=complete and "Result=success" in state["smoke"] and "ExecMainStatus=0" in state["smoke"]
(root/"v2-target-check.json").write_text(json.dumps(state,indent=2)+"\n")
print("V2 activation verified." if complete else "V2 activation not verified; old watchdog may still be active.")
sys.exit(0 if complete else 20)
