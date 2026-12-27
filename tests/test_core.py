import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "src"))

from servo_cable_check import (  # noqa: E402
    MOTORS, amplifier_variant, check_cable_model, check_selection,
    select_motor, select_sscnet_fiber)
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
        self.assertEqual(names, ["check_servo_cable_selection",
                                 "check_cable_model", "select_servo_motor"])

    def test_tool_annotations(self):
        resp = handle({"jsonrpc": "2.0", "id": 7, "method": "tools/list"})
        expected = {"readOnlyHint": True, "destructiveHint": False,
                    "idempotentHint": True, "openWorldHint": False}
        self.assertEqual(len(resp["result"]["tools"]), 3)
        for tool in resp["result"]["tools"]:
            self.assertEqual(tool["annotations"], expected)
            for value in tool["annotations"].values():
                self.assertIsInstance(value, bool)

    def test_tool_call(self):
        resp = handle({"jsonrpc": "2.0", "id": 3, "method": "tools/call",
                       "params": {"name": "check_cable_model",
                                  "arguments": {"model": "MR-J3ENSCBL55M-H"}}})
        self.assertTrue(resp["result"]["isError"])
        self.assertIn("does not exist", resp["result"]["content"][0]["text"])


class ExpandedDataTests(unittest.TestCase):
    def test_coverage_counts(self):
        from collections import Counter
        counts = Counter(m["series"] for m in MOTORS.values())
        self.assertEqual(counts, {"HG-MR": 5, "HG-KR": 5,
                                  "HG-SR": 20, "HG-JR": 48})

    def test_spot_check_ratings(self):
        # (output W, rated torque, rated speed, amplifier) per manual
        cases = {
            "HG-MR053": (50, 0.16, 3000, "MR-J4-10B"),
            "HG-KR13": (100, 0.32, 3000, "MR-J4-10B"),
            "HG-SR51": (500, 4.8, 1000, "MR-J4-60B"),
            "HG-SR7024": (7000, 33.4, 2000, "MR-J4-700B4"),
            "HG-JR103": (1000, 3.2, 3000, "MR-J4-100B"),
            "HG-JR353": (3300, 10.5, 3000, "MR-J4-350B"),
            "HG-JR701M4": (7000, 44.6, 1500, "MR-J4-700B4"),
            "HG-JR37K14": (37000, 353, 1000, "MR-J4-DU37KB4"),
        }
        for base, (w, tq, rpm, amp) in cases.items():
            m = MOTORS[base]
            self.assertEqual(
                (m["output_w"], m["rated_torque_nm"],
                 m["rated_speed_rpm"], m["amplifier"]), (w, tq, rpm, amp), base)

    def test_every_motor_has_complete_cable_set(self):
        for base, m in MOTORS.items():
            r = check_selection(base, m["amplifier"], 8,
                                brake=m["brake_available"])
            self.assertTrue(r.ok, (base, r.errors))
            roles = " ".join(i["role"] for i in r.items)
            self.assertIn("encoder cable", roles, base)
            self.assertIn("motor power cable", roles, base)
            if m["brake_available"]:
                self.assertIn("brake cable", roles, base)

    def test_sr_brake_is_separate_kit(self):
        r = check_selection("HG-SR1524B", "MR-J4-200B4", 50, brake=True)
        self.assertTrue(any("MR-BKCNS1" in m for m in models(r)))

    def test_power_kit_groups(self):
        cases = {"HG-SR51": "MR-PWCNS4", "HG-JR353": "MR-PWCNS5",
                 "HG-JR3534": "MR-PWCNS4", "HG-SR421": "MR-PWCNS3",
                 "HG-JR12K1": "MR-PWCNS3"}
        for base, kit in cases.items():
            r = check_selection(base, None, 5)
            self.assertTrue(any(kit in m for m in models(r)), base)

    def test_large_jr_enecbl_and_terminal_box(self):
        r = check_selection("HG-JR22K1M", "MR-J4-22KB", 20)
        self.assertTrue(r.ok, r.errors)
        self.assertIn("MR-ENECBL20M-H-MTH", models(r))
        self.assertTrue(any("terminal box" in m for m in models(r)))
        self.assertIn("MR-PWCNF", models(r))

    def test_no_brake_variant_refused(self):
        r = check_selection("HG-JR22K1M", None, 5, brake=True)
        self.assertFalse(r.ok)
        self.assertIn("no electromagnetic-brake variant", r.errors[0])

    def test_direct_encoder_route(self):
        r = check_selection("HG-KR23", None, 8, encoder_route="direct")
        self.assertIn("MR-J3ENCBL10M-A1-H", models(r))
        r = check_selection("HG-KR23", None, 20, encoder_route="direct")
        self.assertFalse(r.ok)

    def test_accessory_models_valid(self):
        for model in ["MR-PWCNS3", "MR-PWCNS5", "MR-BKCNS1A", "MR-BKCN",
                      "MR-PWCNF", "MR-ENECNS", "MR-BAT6V1BJ",
                      "MR-BT6VCBL03M", "MR-ENECBL50M-H-MTH",
                      "MR-J3ENCBL10M-A2-L"]:
            self.assertTrue(check_cable_model(model).ok, model)
        self.assertFalse(check_cable_model("MR-ENECBL55M-H-MTH").ok)
        self.assertFalse(check_cable_model("MR-BAT6V1SET").ok)


class SelectMotorTests(unittest.TestCase):
    def test_ranking_and_utilization(self):
        r = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                         voltage_class="200V", brake=True)
        self.assertTrue(r.ok, r.errors)
        first = r.candidates[0]
        self.assertEqual(first["rated_output_w"], 750)
        self.assertAlmostEqual(first["torque_utilization_pct"], 83.3)
        outputs = [c["rated_output_w"] for c in r.candidates]
        self.assertEqual(outputs, sorted(outputs))

    def test_margin_pushes_size_up(self):
        r = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                         voltage_class="200V", torque_margin=1.5)
        self.assertTrue(all(c["rated_torque_nm"] >= 3.0
                            for c in r.candidates))

    def test_power_input(self):
        r = select_motor(power_kw=0.75, required_speed_rpm=3000,
                         voltage_class="200V", series="HG-KR")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.candidates[0]["motor"], "HG-KR73")

    def test_inertia_ratio_flag(self):
        r = select_motor(load_torque_nm=0.1, required_speed_rpm=3000,
                         series="HG-KR", load_inertia_kgm2=0.01)
        self.assertTrue(r.ok, r.errors)
        self.assertTrue(any("inertia ratio" in w
                            for c in r.candidates for w in c["warnings"]))

    def test_cables_included(self):
        r = select_motor(load_torque_nm=7.0, required_speed_rpm=2000,
                         voltage_class="400V", brake=True, distance_m=30)
        self.assertTrue(r.ok, r.errors)
        cand = r.candidates[0]
        self.assertEqual(cand["motor"], "HG-SR1524B")
        cable_models = [i["model"] for i in cand["cables"]["items"]]
        self.assertIn("MR-J3ENSCBL30M-H", cable_models)
        self.assertTrue(any("MR-PWCNS4" in m for m in cable_models))
        self.assertTrue(any("MR-BKCNS1" in m for m in cable_models))

    def test_no_candidate_torque(self):
        r = select_motor(load_torque_nm=9999, required_speed_rpm=1000)
        self.assertFalse(r.ok)
        self.assertIn("exceeds the largest rated torque", r.errors[0])

    def test_no_candidate_speed(self):
        r = select_motor(load_torque_nm=30, required_speed_rpm=6000)
        self.assertFalse(r.ok)
        self.assertIn("below the required", r.errors[0])

    def test_mcp_select_tool(self):
        resp = handle({"jsonrpc": "2.0", "id": 4, "method": "tools/call",
                       "params": {"name": "select_servo_motor",
                                  "arguments": {"load_torque_nm": 2.0,
                                                "required_speed_rpm": 3000,
                                                "voltage_class": "200V",
                                                "distance_m": 8}}})
        self.assertFalse(resp["result"]["isError"])
        self.assertIn("candidates", resp["result"]["content"][0]["text"])


class SscnetFiberTests(unittest.TestCase):
    def test_chain_segments_and_quantities(self):
        r = select_sscnet_fiber(30, axes=3, amp_spacing_m=0.5)
        self.assertTrue(r.ok, r.errors)
        self.assertEqual([s["model"] for s in r.fiber["segments"]],
                         ["MR-J3BUS30M-B", "MR-J3BUS05M", "MR-J3BUS05M"])
        self.assertEqual(r.fiber["quantities"],
                         {"MR-J3BUS30M-B": 1, "MR-J3BUS05M": 2})

    def test_length_options(self):
        cases = [(0.1, "MR-J3BUS015M"), (0.3, "MR-J3BUS03M"),
                 (2, "MR-J3BUS3M"), (4, "MR-J3BUS5M-A"),
                 (15, "MR-J3BUS20M-A"), (21, "MR-J3BUS30M-B"),
                 (50, "MR-J3BUS50M-B")]
        for dist, model in cases:
            r = select_sscnet_fiber(dist)
            self.assertTrue(r.ok, (dist, r.errors))
            self.assertEqual(r.fiber["segments"][0]["model"], model)

    def test_over_50m_error(self):
        r = select_sscnet_fiber(60, axes=2, amp_spacing_m=0.5)
        self.assertFalse(r.ok)
        self.assertIn("over the 50 m maximum", r.errors[0])
        self.assertIn("SC-J3BUS", r.errors[0])

    def test_in_check_selection_and_select_motor(self):
        r = check_selection("HG-KR73BJK", "MR-J4-70B", 8, brake=True,
                            sscnet_distance_m=30, axes=3, amp_spacing_m=0.5)
        self.assertTrue(r.ok, r.errors)
        self.assertIn("MR-J3BUS30M-B", models(r))
        self.assertEqual(r.to_dict()["fiber"]["quantities"]["MR-J3BUS05M"], 2)
        r2 = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                          voltage_class="200V", distance_m=8,
                          sscnet_distance_m=10, axes=2)
        self.assertTrue(r2.ok, r2.errors)
        cable_models = [i["model"] for i in
                        r2.candidates[0]["cables"]["items"]]
        self.assertIn("MR-J3BUS10M-A", cable_models)

    def test_check_model_fiber(self):
        for model in ("MR-J3BUS015M", "MR-J3BUS3M", "MR-J3BUS20M-A",
                      "MR-J3BUS50M-B", "SC-J3BUS60M-C"):
            self.assertTrue(check_cable_model(model).ok, model)
        for model in ("MR-J3BUS25M-A", "MR-J3BUS5M", "MR-J3BUS30M-A",
                      "MR-J3BUS60M-B", "SC-J3BUS101M-C"):
            r = check_cable_model(model)
            self.assertFalse(r.ok, model)
            self.assertIn("does not exist", r.errors[0])

    def test_mcp_fiber(self):
        resp = handle({"jsonrpc": "2.0", "id": 5, "method": "tools/call",
                       "params": {"name": "check_servo_cable_selection",
                                  "arguments": {"motor": "HG-KR73BJK",
                                                "distance_m": 8,
                                                "sscnet_distance_m": 30,
                                                "axes": 3,
                                                "amp_spacing_m": 0.5}}})
        self.assertFalse(resp["result"]["isError"])
        self.assertIn("MR-J3BUS30M-B", resp["result"]["content"][0]["text"])


class AuditRegressionTests(unittest.TestCase):
    """v0.4.1: PWCNF spec, amplifier variants, motor suffixes."""

    def test_pwcnf_spec(self):
        r = check_selection("HG-JR30K1M", distance_m=5)
        self.assertTrue(r.ok, r.errors)
        fan = [i for i in r.items if i["model"] == "MR-PWCNF"]
        self.assertEqual(len(fan), 1)
        self.assertIn("8.3-11.3 mm", fan[0]["note"])
        self.assertIn("IP67", fan[0]["note"])
        self.assertIn("0.3-1.25 mm2", fan[0]["note"])
        self.assertIn("8.3-11.3 mm",
                      check_cable_model("MR-PWCNF").items[0]["note"])

    def test_nonexistent_amplifier_variants_rejected(self):
        cases = [("HG-MR73", "MR-J4-70A1"), ("HG-MR73", "MR-J4-70B1"),
                 ("HG-KR73", "MR-J4-70A1"), ("HG-KR73", "MR-J4-70B1"),
                 ("HG-KR73", "MR-J4-70GF1"), ("HG-KR43", "MR-J4-40GF1"),
                 ("HG-JR30K1M", "MR-J4-DU30KGF"),
                 ("HG-JR30K1M4", "MR-J4-DU30KGF4"),
                 ("HG-JR734", "MR-J4-70B4"), ("HG-JR734", "MR-J4-70GF4")]
        for motor, amp in cases:
            r = check_selection(motor, amp, distance_m=5)
            self.assertFalse(r.ok, (motor, amp))
            self.assertIn("does not exist as a combination", r.errors[0])

    def test_valid_amplifier_variants_still_pass(self):
        cases = [("HG-KR73BJK", "MR-J4-70B"), ("HG-KR73", "MR-J4-70A"),
                 ("HG-KR73", "MR-J4-70GF"), ("HG-KR43", "MR-J4-40B1"),
                 ("HG-KR43", "MR-J4-40A1"), ("HG-MR053", "MR-J4-10B1"),
                 ("HG-SR1524B", "MR-J4-200B4"),
                 ("HG-SR1524B", "MR-J4-200GF4"),
                 ("HG-JR734", "MR-J4-100B4"), ("HG-JR734", "MR-J4-100GF4"),
                 ("HG-JR30K1M", "MR-J4-DU30KB"),
                 ("HG-JR30K1M", "MR-J4-DU30KA"),
                 ("HG-JR45K1M4", "MR-J4-DU45KB4"),
                 ("HG-KR73", "MR-J4-70B-RJ010")]
        for motor, amp in cases:
            r = check_selection(motor, amp, distance_m=5)
            self.assertTrue(r.ok, (motor, amp, r.errors))

    def test_motor_suffix_whitelist(self):
        for motor in ("HG-KR430", "HG-JR9034XYZ", "HG-KR73X",
                      "HG-SR1524BG9", "HG-JR30K1MB", "HG-KR053K",
                      "HG-KR73D", "HG-JR73J"):
            r = check_selection(motor, distance_m=5)
            self.assertFalse(r.ok, motor)
            self.assertEqual(r.items, [], motor)
            self.assertFalse(check_cable_model(motor).ok, motor)
        for motor in ("HG-KR73BJK", "HG-KR43", "HG-KR053BD",
                      "HG-SR1524B", "HG-SR1524BJG1K", "HG-JR9034B",
                      "HG-JR12K14B", "HG-JR30K1MW0C"):
            r = check_selection(motor, distance_m=5)
            self.assertTrue(r.ok, (motor, r.errors))
            self.assertTrue(check_cable_model(motor).ok, motor)


class AmplifierTypeTests(unittest.TestCase):
    """v0.5.0: A (pulse) / B (SSCNET) / GF selection, never invented."""

    def test_a_variant_every_motor_exists_and_validates(self):
        # A and B exist at every capacity/voltage in scope; every
        # produced model must pass the manual-combination validation.
        for base in MOTORS:
            for amp_type in ("A", "B"):
                model = amplifier_variant(base, amp_type)
                self.assertIsNotNone(model, (base, amp_type))
                r = check_selection(base, model, distance_m=5)
                self.assertTrue(r.ok, (base, model, r.errors))

    def test_select_motor_a_type(self):
        r = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                         voltage_class="200V", brake=True, distance_m=8,
                         amplifier_type="A")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.candidates[0]["amplifier"], "MR-J4-70A")
        self.assertEqual(r.candidates[0]["amplifier_type"], "A")
        cable_models = [i["model"] for i in
                        r.candidates[0]["cables"]["items"]]
        self.assertIn("MR-J4-70A", cable_models)

    def test_select_motor_default_stays_b(self):
        r = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                         voltage_class="200V", brake=True)
        self.assertEqual(r.candidates[0]["amplifier"], "MR-J4-70B")

    def test_a_type_400v(self):
        r = select_motor(load_torque_nm=7.0, required_speed_rpm=2000,
                         voltage_class="400V", brake=True,
                         amplifier_type="A")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.candidates[0]["motor"], "HG-SR1524B")
        self.assertEqual(r.candidates[0]["amplifier"], "MR-J4-200A4")
        # JR734 capacity is 100 (no 70B4/70A4 exists)
        self.assertEqual(amplifier_variant("HG-JR734", "A"),
                         "MR-J4-100A4")

    def test_a_type_drive_unit(self):
        r = select_motor(load_torque_nm=180, required_speed_rpm=1500,
                         voltage_class="200V", series="HG-JR",
                         amplifier_type="A")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.candidates[0]["motor"], "HG-JR30K1M")
        self.assertEqual(r.candidates[0]["amplifier"], "MR-J4-DU30KA")
        r4 = select_motor(load_torque_nm=270, required_speed_rpm=1500,
                          voltage_class="400V", series="HG-JR",
                          amplifier_type="A")
        self.assertEqual(r4.candidates[0]["amplifier"], "MR-J4-DU45KA4")

    def test_gf_type_and_gf_missing_for_du(self):
        r = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                         voltage_class="200V", brake=True,
                         amplifier_type="GF")
        self.assertEqual(r.candidates[0]["amplifier"], "MR-J4-70GF")
        # GF has no drive-unit variant: never invent MR-J4-DU30KGF;
        # B type is shown with an explicit warning instead.
        self.assertIsNone(amplifier_variant("HG-JR30K1M", "GF"))
        r2 = select_motor(load_torque_nm=180, required_speed_rpm=1500,
                          voltage_class="200V", series="HG-JR",
                          amplifier_type="GF")
        cand = r2.candidates[0]
        self.assertEqual(cand["amplifier"], "MR-J4-DU30KB")
        self.assertTrue(any("No GF-type amplifier exists" in w
                            for w in cand["warnings"]))

    def test_check_selection_a_type_item_and_fiber_conflict(self):
        r = check_selection("HG-KR73BJK", distance_m=8, brake=True,
                            amplifier_type="A")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.items[0]["role"], "amplifier")
        self.assertEqual(r.items[0]["model"], "MR-J4-70A")
        # SSCNET fibre with A type is an error, not silently included
        r2 = check_selection("HG-KR73BJK", distance_m=8,
                             amplifier_type="A", sscnet_distance_m=10,
                             axes=2)
        self.assertFalse(r2.ok)
        self.assertIn("B-type amplifiers only", r2.errors[0])
        self.assertNotIn("MR-J3BUS10M-A", models(r2))
        r3 = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                          amplifier_type="A", sscnet_distance_m=10)
        self.assertFalse(r3.ok)

    def test_check_selection_gf_missing_and_bad_type(self):
        r = check_selection("HG-JR30K1M", distance_m=5,
                            amplifier_type="GF")
        self.assertFalse(r.ok)
        self.assertIn("No GF-type amplifier exists", r.errors[0])
        r2 = check_selection("HG-KR73", distance_m=5,
                             amplifier_type="JE")
        self.assertFalse(r2.ok)
        r3 = select_motor(load_torque_nm=2.0, required_speed_rpm=3000,
                          amplifier_type="J5")
        self.assertFalse(r3.ok)

    def test_explicit_amplifier_overrides_type_with_warning(self):
        r = check_selection("HG-KR73", "MR-J4-70A", distance_m=5,
                            amplifier_type="B")
        self.assertTrue(r.ok, r.errors)
        self.assertEqual(r.items[0]["model"], "MR-J4-70A")
        self.assertTrue(any("overrides" in w for w in r.warnings))

    def test_mcp_and_cli_a_type(self):
        resp = handle({"jsonrpc": "2.0", "id": 6, "method": "tools/call",
                       "params": {"name": "select_servo_motor",
                                  "arguments": {"load_torque_nm": 2.0,
                                                "required_speed_rpm": 3000,
                                                "voltage_class": "200V",
                                                "amplifier_type": "A"}}})
        self.assertFalse(resp["result"]["isError"])
        self.assertIn("MR-J4-70A", resp["result"]["content"][0]["text"])
        import contextlib
        import io
        from servo_cable_check.cli import main as cli_main
        buf = io.StringIO()
        with contextlib.redirect_stdout(buf):
            code = cli_main(["select-motor", "--torque", "2",
                             "--speed", "3000", "--voltage", "200V",
                             "--amplifier-type", "A", "--json"])
        self.assertEqual(code, 0)
        self.assertIn('"MR-J4-70A"', buf.getvalue())


if __name__ == "__main__":
    unittest.main()
