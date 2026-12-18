import importlib.util
import json
from pathlib import Path
import subprocess
import unittest
from unittest.mock import patch

ROOT = Path(__file__).resolve().parent
spec = importlib.util.spec_from_file_location("recovery", ROOT / "recovery.py")
module = importlib.util.module_from_spec(spec)
spec.loader.exec_module(module)
CONFIG = json.loads((ROOT / "config-v2.json").read_text())


class FakeHost:
    def __init__(self, **overrides):
        self.state = dict(tail="active", nm="active", soft="unblocked", hard="unblocked",
                          networking="enabled", radio="enabled", managed="yes",
                          up=True, device=100, profile_type="802-11-wireless",
                          binding=CONFIG["interface"], fail_start="", load="loaded",
                          exists=True, refuse_managed=False, reconnect_fails=False)
        self.state.update(overrides)
        self.calls = []

    def run(self, argv, timeout):
        self.calls.append(argv)
        self.assert_timeout(timeout)
        program = Path(argv[0]).name
        a = argv[1:]
        s = self.state
        if program == "systemctl":
            name = "tail" if a[-1] == "tailscaled.service" else "nm"
            if a[0] == "show":
                return s[name] if a[2] == "ActiveState" else s["load"]
            if a[0] == "start":
                if s["fail_start"] == name:
                    raise subprocess.CalledProcessError(1, argv)
                s[name] = "active"
                return ""
        if program == "rfkill":
            if a[0] == "--json":
                return json.dumps({"rfkilldevices": [
                    {"id": 0, "type": "bluetooth", "soft": "blocked", "hard": "unblocked"},
                    {"id": 1, "type": "wlan", "soft": s["soft"], "hard": s["hard"]}]})
            if a == ["unblock", "1"]:
                s["soft"] = "unblocked"
                return ""
        if program == "ip":
            if a[:2] == ["-j", "link"]:
                return json.dumps([{"flags": ["UP"] if s["up"] else []}])
            if a == ["link", "set", "dev", CONFIG["interface"], "up"]:
                s["up"] = True
                return ""
        if program == "nmcli":
            a = a[4:]
            for query, key in ((["networking"], "networking"), (["radio", "wifi"], "radio")):
                if a == query:
                    return s[key]
                if a == query + ["on"]:
                    s[key] = "enabled"
                    return ""
            if a[0] == "-g":
                field = a[1]
                return {"GENERAL.TYPE": "wifi", "GENERAL.NM-MANAGED": s["managed"],
                        "GENERAL.STATE": str(s["device"]) + " (state)",
                        "connection.type": s["profile_type"],
                        "connection.interface-name": s["binding"]}[field]
            if a[:2] == ["device", "set"]:
                if a[-2:] == ["managed", "yes"] and not s["refuse_managed"]:
                    s["managed"] = "yes"
                return ""
            if a[:3] == ["connection", "up", "uuid"]:
                if s["reconnect_fails"]:
                    raise subprocess.CalledProcessError(10, argv)
                s["device"] = 100
                return ""
        raise AssertionError("Unexpected command: " + repr(argv))

    @staticmethod
    def assert_timeout(timeout):
        assert 0 < timeout <= 15


class RecoveryTests(unittest.TestCase):
    def run_case(self, check=False, **state):
        host = FakeHost(**state)
        recovery = module.Recovery(CONFIG, check=check, runner=host.run,
                                   interface_exists=lambda name: host.state["exists"])
        code = recovery.tick()
        return code, host, recovery

    def test_healthy_no_writes(self):
        code, host, r = self.run_case()
        self.assertEqual(code, 0)
        self.assertEqual(r.actions, [])

    def test_tailscaled_stop(self):
        code, host, r = self.run_case(tail="inactive")
        self.assertEqual(code, 0)
        self.assertEqual(host.state["tail"], "active")

    def test_both_daemons_failed(self):
        code, host, r = self.run_case(tail="failed", nm="failed")
        self.assertEqual(code, 0)
        self.assertEqual((host.state["tail"], host.state["nm"]), ("active", "active"))

    def test_tail_failure_does_not_skip_wifi(self):
        code, host, r = self.run_case(tail="inactive", fail_start="tail", radio="disabled")
        self.assertEqual(code, 1)
        self.assertEqual(host.state["radio"], "enabled")

    def test_nm_failure_does_not_skip_tail(self):
        code, host, r = self.run_case(tail="inactive", nm="failed", fail_start="nm")
        self.assertEqual(code, 1)
        self.assertEqual(host.state["tail"], "active")

    def test_mask_is_not_removed(self):
        code, host, r = self.run_case(tail="inactive", load="masked")
        self.assertEqual(code, 1)
        self.assertFalse(any("unmask" in c for c in host.calls))

    def test_soft_block_wlan_only(self):
        code, host, r = self.run_case(soft="blocked")
        self.assertEqual(code, 0)
        self.assertEqual(host.state["soft"], "unblocked")
        self.assertEqual([c for c in r.actions if c[0].endswith("rfkill")],
                         [["/usr/bin/rfkill", "unblock", "1"]])

    def test_hardware_block_reported_tail_still_started(self):
        code, host, r = self.run_case(hard="blocked", tail="inactive")
        self.assertEqual(code, 1)
        self.assertEqual(host.state["tail"], "active")
        self.assertFalse(any(c[0].endswith("rfkill") for c in r.actions))

    def test_networking_and_radio_off(self):
        code, host, r = self.run_case(networking="disabled", radio="disabled")
        self.assertEqual(code, 0)
        self.assertEqual((host.state["networking"], host.state["radio"]), ("enabled", "enabled"))

    def test_unmanaged(self):
        code, host, r = self.run_case(managed="no")
        self.assertEqual(code, 0)
        self.assertEqual(host.state["managed"], "yes")

    def test_persistent_unmanaged_reports_failure(self):
        code, host, r = self.run_case(managed="no", refuse_managed=True)
        self.assertEqual(code, 1)
        self.assertTrue(any("persistent" in e for e in r.errors))

    def test_link_down(self):
        code, host, r = self.run_case(up=False)
        self.assertEqual(code, 0)
        self.assertTrue(host.state["up"])

    def test_disconnected_reuses_exact_profile(self):
        code, host, r = self.run_case(device=30)
        self.assertEqual(code, 0)
        commands = [c for c in r.actions if "uuid" in c]
        self.assertEqual(commands[0][-3:], [CONFIG["connection_uuid"], "ifname", CONFIG["interface"]])
        self.assertEqual(host.state["device"], 100)

    def test_combined_outage(self):
        code, host, r = self.run_case(soft="blocked", networking="disabled", radio="disabled",
                                     managed="no", up=False, device=30, tail="inactive")
        self.assertEqual(code, 0)
        self.assertEqual(host.state["device"], 100)

    def test_connecting_is_not_interrupted(self):
        code, host, r = self.run_case(device=70)
        self.assertEqual(code, 0)
        self.assertEqual(r.actions, [])

    def test_existing_other_ap_is_not_replaced(self):
        code, host, r = self.run_case(device=100, profile_type="invalid")
        self.assertEqual(code, 0)
        self.assertEqual(r.actions, [])

    def test_wrong_profile_rejected(self):
        code, host, r = self.run_case(device=30, profile_type="802-3-ethernet")
        self.assertEqual(code, 1)
        self.assertFalse(any("uuid" in c for c in r.actions))

    def test_wrong_profile_binding_rejected(self):
        code, host, r = self.run_case(device=30, binding="wlan-other")
        self.assertEqual(code, 1)

    def test_reconnect_failure_reported(self):
        code, host, r = self.run_case(device=30, reconnect_fails=True)
        self.assertEqual(code, 1)

    def test_interface_missing(self):
        code, host, r = self.run_case(exists=False)
        self.assertEqual(code, 1)
        self.assertFalse(any("modprobe" in c for c in host.calls))

    def test_check_only_never_writes(self):
        code, host, r = self.run_case(check=True, soft="blocked", networking="disabled",
                                     managed="no", up=False, device=30, tail="inactive")
        self.assertEqual(code, 0)
        self.assertTrue(r.actions)
        self.assertEqual(host.state["tail"], "inactive")
        self.assertEqual(host.state["device"], 30)
        self.assertTrue(all(c not in host.calls for c in r.actions))

    def test_budget_expiry(self):
        host = FakeHost()
        r = module.Recovery(CONFIG, runner=host.run)
        r.deadline = 0
        self.assertEqual(r.tick(), 1)
        self.assertEqual(host.calls, [])

    def test_config_validation(self):
        self.assertEqual(module.load_config(ROOT/"config-v2.json"), CONFIG)

    def test_subprocess_locale_is_pinned(self):
        r = module.Recovery(CONFIG)
        with patch.object(module.subprocess, "run") as run:
            run.return_value.stdout = "enabled\n"
            self.assertEqual(r.execute(["/usr/bin/nmcli", "networking"], 4), "enabled")
            self.assertEqual(run.call_args.kwargs["env"]["LC_ALL"], "C")
            self.assertEqual(run.call_args.kwargs["env"]["LANG"], "C")


if __name__ == "__main__":
    unittest.main()
