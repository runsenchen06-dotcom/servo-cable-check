import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from servo_cable_check import check_cable_model, check_selection  # noqa: E402
from servo_cable_check.mcp_server import handle  # noqa: E402


def models(result):
    return [item["model"] for item in result.items]


class SelectionTests(unittest.TestCase):
    def test_kr_short_run(self):
        r = check_selection("HG-KR43BJK", "MR-J4-40B", 8, brake=True)
        self.assertTrue(r.ok, r.errors)
        self.assertIn("MR-J3ENSCBL10M-H", models(r))
        self.assertIn("MR-J3JSCBL03M-A1-L", models(r))
        self.assertIn("MR-PWS1CBL10M-A1-H", models(r))
        self.assertIn("MR-BKS1CBL10M-A1-H", models(r))

    def test_kr_long_run_power_self_fabricated(self):
        r = check_selection("HG-KR73BJK", "MR-J4-70B", 48, brake=True)
        self.assertTrue(r.ok, r.errors)
        self.assertIn("MR-J3ENSCBL50M-H", models(r))
        self.assertTrue(any("only go up to 10 m" in w for w in r.warnings))

    def test_over_50m_rejected(self):
        r = check_selection("HG-SR1024B", "MR-J4-100B4", 55)
        self.assertFalse(r.ok)
        self.assertTrue(any("50 m" in e for e in r.errors))

    def test_sr_50m_ok(self):
        r = check_selection("HG-SR1524B", "MR-J4-200B4", 50, brake=True)
        self.assertTrue(r.ok, r.errors)
        self.assertIn("MR-J3ENSCBL50M-H", models(r))
        self.assertTrue(any("MR-PWCNS4" in m for m in models(r)))

    def test_wrong_amplifier(self):
        r = check_selection("HG-KR43BJK", "MR-J4-70B", 5)
        self.assertFalse(r.ok)

    def test_standard_flex_stops_at_30(self):
        r = check_selection("HG-KR73BJK", None, 40, flex="L")
        self.assertFalse(r.ok)

    def test_ekcbl_4wire_warning(self):
        r = check_selection("HG-KR73BJK", None, 40, encoder_route="ekcbl")
        self.assertTrue(r.ok, r.errors)
        self.assertIn("MR-EKCBL40M-H", models(r))
        self.assertIn("MR-J3JCBL03M-A1-L", models(r))
        self.assertTrue(any("AL.16" in w for w in r.warnings))

    def test_unknown_motor_refused(self):
        r = check_selection("HG-KN23BJ-S100", None, 5)
        self.assertFalse(r.ok)


class ModelTests(unittest.TestCase):
    def test_valid_models(self):
        for model in ["MR-J3ENSCBL50M-H", "MR-J3ENSCBL30M-L",
                      "MR-PWS1CBL10M-A1-H", "MR-BKS1CBL2M-A2-L",
                      "MR-J3JSCBL03M-A1-L", "MR-PWCNS4"]:
            self.assertTrue(check_cable_model(model).ok, model)

    def test_fictitious_lengths(self):
        for model in ["MR-J3ENSCBL55M-H", "MR-J3ENSCBL65M-H",
                      "MR-J3ENSCBL40M-L", "MR-PWS1CBL20M-A1-H",
                      "MR-BKS1CBL50M-A1-H"]:
            r = check_cable_model(model)
            self.assertFalse(r.ok, model)
            self.assertIn("does not exist", r.errors[0])

    def test_unknown_model_unverified(self):
        r = check_cable_model("MR-PWC4CBL10M-H")
        self.assertFalse(r.ok)
        self.assertIn("cannot be confirmed", r.errors[0])


class McpTests(unittest.TestCase):
    def test_initialize_and_tools(self):
        resp = handle({"jsonrpc": "2.0", "id": 1, "method": "initialize",
                       "params": {"protocolVersion": "2024-11-05"}})
        self.assertEqual(resp["result"]["serverInfo"]["name"], "servo-cable-check")
        resp = handle({"jsonrpc": "2.0", "id": 2, "method": "tools/list"})
        names = [t["name"] for t in resp["result"]["tools"]]
        self.assertEqual(names, ["check_servo_cable_selection", "check_cable_model"])

    def test_tool_call(self):
        resp = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                       "params": {"name": "check_cable_model",
                                  "arguments": {"model": "MR-J3ENSCBL55M-H"}}})
        self.assertTrue(resp["result"]["isError"])
        self.assertIn("does not exist", resp["result"]["content"][0]["text"])


if __name__ == "__main__":
    unittest.main()
