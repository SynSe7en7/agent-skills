"""Tests for arch_check. No network, standard library only.

Run: python3 skills/system-architecture/test_arch_check.py   or   python3 -m pytest skills/system-architecture
"""
import copy
import json
import os
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import arch_check as ac  # noqa: E402

with open(os.path.join(HERE, "example-architecture.json"), encoding="utf-8") as fh:
    EXAMPLE = json.load(fh)


def ex():
    return copy.deepcopy(EXAMPLE)


def errs(arch):
    return ac.check(arch)["errors"]


def has(arch, text):
    return any(text in e for e in errs(arch))


class TestExample(unittest.TestCase):
    def test_example_passes(self):
        r = ac.check(ex())
        self.assertTrue(r["ok"], r["errors"])

    def test_blank_fails_on_every_section(self):
        e = errs(ac.blank("x"))
        for key in ("goal", "components", "flows", "needs", "alternatives", "decisions", "thin_path", "inputs.problem"):
            self.assertTrue(any(key in m for m in e), key)


class TestSecrets(unittest.TestCase):
    def test_key_value_in_file_is_caught_and_not_printed(self):
        a = ex()
        fake = "sk-" + "A1b2C3d4E5f6G7h8J9k0L1m2"
        a["secrets"][0]["if_leaked"] = fake
        e = errs(a)
        self.assertTrue(any("looks like a real credential" in m for m in e))
        self.assertFalse(any(fake in m for m in e))

    def test_long_opaque_token_caught(self):
        a = ex()
        a["open_questions"].append("abc123def456ghi789jkl012mno345pqr678stu901vwx")
        self.assertTrue(has(a, "looks like a real credential"))

    def test_plain_long_words_not_flagged(self):
        a = ex()
        a["open_questions"].append("https://docs.example.com/functions/runtimes/python-limits-and-quotas-reference")
        self.assertFalse(has(a, "looks like a real credential"))

    def test_secret_used_in_browser_is_error(self):
        a = ex()
        a["secrets"][0]["used_by"] = ["web"]
        self.assertTrue(has(a, "runs in the browser"))

    def test_secret_home_and_never_in(self):
        a = ex()
        a["secrets"][0]["lives_in"] = "repo"
        a["secrets"][0]["never_in"] = ["browser"]
        self.assertTrue(has(a, "lives_in must be"))
        self.assertTrue(has(a, "never_in must include 'repo'"))

    def test_outside_services_need_secrets_listed(self):
        a = ex()
        a["secrets"] = []
        self.assertTrue(has(a, "secrets: empty"))


class TestStructure(unittest.TestCase):
    def test_orphan_component(self):
        a = ex()
        a["components"].append({"id": "extra", "name": "Extra", "kind": "code", "runs_on": "server", "does": "x"})
        self.assertTrue(has(a, "orphan"))

    def test_flow_to_unknown(self):
        a = ex()
        a["flows"].append({"from": "app", "to": "ghost", "carries": "x"})
        self.assertTrue(has(a, "unknown component 'ghost'"))

    def test_browser_component_needs_boundary(self):
        a = ex()
        a["trust_boundaries"] = [t for t in a["trust_boundaries"] if "web" not in t["between"]]
        self.assertTrue(has(a, "component web: crosses a trust line"))

    def test_state_single_source(self):
        a = ex()
        a["state"].append(copy.deepcopy(a["state"][0]))
        self.assertTrue(has(a, "listed twice"))
        a = ex()
        a["state"][0]["source_of_truth"] = ["db", "upload"]
        self.assertTrue(has(a, "pick one"))

    def test_hosting_checks_required(self):
        a = ex()
        a["hosting"]["checks"] = [h for h in a["hosting"]["checks"] if h["limit"] != "sleep"]
        self.assertTrue(has(a, "no check for sleep"))
        a = ex()
        a["hosting"]["checks"][0].update(fits="no", mitigation="")
        self.assertTrue(has(a, "has no mitigation"))

    def test_outside_dependency_needs_fallback(self):
        a = ex()
        a["dependencies"] = [d for d in a["dependencies"] if d["component"] != "notes"]
        self.assertTrue(has(a, "component notes (model): outside dependency with no fallback"))
        a = ex()
        a["dependencies"][0]["fallback"] = "none"
        self.assertTrue(has(a, "fallback missing"))

    def test_decision_needs_why_and_change(self):
        a = ex()
        a["decisions"][0]["would_change_if"] = ""
        self.assertTrue(has(a, "would_change_if missing"))

    def test_thin_path_must_follow_flows(self):
        a = ex()
        a["thin_path"]["steps"] = ["upload", "today"]
        self.assertTrue(has(a, "no flow from upload to today"))

    def test_no_time_box_needed(self):
        a = ex()
        a.pop("time_box_minutes", None)
        self.assertTrue(ac.check(a)["ok"])


class TestOverEngineering(unittest.TestCase):
    def test_scale_word_without_decision(self):
        a = ex()
        a["components"][2]["does"] += " behind a load balancer"
        self.assertTrue(has(a, "over-engineering: 'load balancer'"))

    def test_scale_word_with_decision_ok(self):
        a = ex()
        a["components"][2]["does"] += " behind a load balancer"
        a["decisions"].append({"id": "D9", "choice": "Load balancer in front of the app", "why": "host requires it",
                               "would_change_if": "host changes", "reversal_cost": "low"})
        self.assertFalse(has(a, "over-engineering"))

    def test_scale_must_be_stated(self):
        a = ex()
        a["scale"] = {"stated_by": "assumed"}
        self.assertTrue(has(a, "scale: state expected"))


class TestNeedsAndStack(unittest.TestCase):
    def test_need_without_component(self):
        a = ex()
        a["needs"][0]["met_by"] = []
        self.assertTrue(has(a, "met_by is empty"))

    def test_component_without_stack_row(self):
        a = ex()
        a["stack_fit"] = [r for r in a["stack_fit"] if r["component"] != "rules"]
        self.assertTrue(has(a, "component rules: no stack_fit row"))

    def test_stack_gap_needs_decision(self):
        a = ex()
        row = next(r for r in a["stack_fit"] if r["component"] == "rules")
        row.update(fits="no", uses="spreadsheet formulas", note="cannot run on the host")
        self.assertTrue(has(a, "needs a decision naming 'rules'"))
        a["decisions"].append({"id": "D9", "choice": "Keep rules in Python", "why": "x", "would_change_if": "y",
                               "reversal_cost": "low", "components": ["rules"]})
        self.assertFalse(has(a, "needs a decision naming"))

    def test_problem_and_solution_required(self):
        a = ex()
        a["inputs"]["problem"]["summary"] = ""
        self.assertTrue(has(a, "inputs.problem.summary"))


class TestOutputs(unittest.TestCase):
    def test_render_has_every_section(self):
        md = ac.render(ex())
        for h in ("What this answers", "Components and data flow", "Fit with the preferred stack",
                  "Thinnest end-to-end path", "Trust boundaries", "Secrets", "State", "Hosting fit",
                  "Fallbacks", "Decisions", "```mermaid"):
            self.assertIn(h, md)

    def test_mermaid_ids_are_safe(self):
        a = ex()
        a["components"][0]["id"] = "end"
        self.assertIn("c_end", ac._mermaid(a))

    def test_board_seed_shapes(self):
        seed = ac.board_seed(ex(), prefix="GWB")
        w = seed["writes"]
        meta = w[0]
        self.assertEqual((meta["collection"], meta["doc_id"]), ("meta", "architecture"))
        nodes = [x for x in w if x["collection"] == "nodes"]
        edges = [x for x in w if x["collection"] == "edges"]
        self.assertEqual(len(nodes), len(EXAMPLE["components"]))
        self.assertEqual(len(edges), len(EXAMPLE["flows"]))
        self.assertEqual(len({n["doc_id"] for n in nodes}), len(nodes))
        self.assertEqual(meta["data"]["last_n"][meta["data"]["systems"][0]["id"]], len(nodes))
        self.assertEqual(seed["codes"]["upload"], "GWB-01")  # thin path first
        kinds = {n["data"]["kind"] for n in nodes}
        self.assertTrue(kinds <= {"source", "agent", "code", "check", "human", "output", "store"})
        ids = {n["doc_id"] for n in nodes}
        for e in edges:
            self.assertIn(e["data"]["from"], ids)
            self.assertIn(e["data"]["to"], ids)
            self.assertIsNone(nodes[0]["data"]["status"])

    def test_handoff_sections(self):
        h = ac.handoff(ex())
        self.assertEqual(h["schema"], "system-architecture-handoff/1")
        s, d = h["spec_step"], h["design_step"]
        self.assertEqual(len(s["capabilities"]), sum(1 for n in EXAMPLE["needs"] if n.get("user_facing")))
        self.assertTrue(s["first_release"]["acceptance"])
        self.assertTrue(any(x.startswith("degraded:") for x in d["states"]))
        self.assertIn("upload", {x["id"] for x in d["surfaces"]})
        md = ac.handoff_md(h)
        self.assertIn("## For the spec", md)
        self.assertIn("## For design", md)

    def test_cli_round_trip(self):
        with tempfile.TemporaryDirectory() as t:
            src = os.path.join(t, "a.json")
            with open(src, "w") as fh:
                json.dump(EXAMPLE, fh)
            self.assertEqual(ac.main(["check", src]), 0)
            self.assertEqual(ac.main(["render", src, "-o", os.path.join(t, "a.md")]), 0)
            self.assertEqual(ac.main(["handoff", src, "-o", os.path.join(t, "h")]), 0)
            self.assertTrue(os.path.exists(os.path.join(t, "h.json")))
            blank = os.path.join(t, "b.json")
            self.assertEqual(ac.main(["new", blank, "--project", "x"]), 0)
            self.assertEqual(ac.main(["check", blank]), 1)


class TestFirstPrinciples(unittest.TestCase):
    def test_lower_rungs_must_be_weighed(self):
        a = ex()
        a["alternatives"] = [x for x in a["alternatives"] if x["rung"] != "no-new-system"]
        self.assertTrue(has(a, "'no-new-system' option was not weighed"))

    def test_rejection_needs_reason_and_one_choice(self):
        a = ex()
        a["alternatives"][0]["rejected_because"] = ""
        self.assertTrue(has(a, "rejected_because missing"))
        a = ex()
        a["alternatives"][0]["chosen"] = True
        self.assertTrue(has(a, "exactly one option chosen"))

    def test_component_must_earn_its_place(self):
        a = ex()
        a["components"][0]["without_it"] = ""
        self.assertTrue(has(a, "without_it missing"))
        a = ex()
        a["components"].append({"id": "cache", "name": "Cache", "kind": "code", "runs_on": "server",
                                "does": "keeps pages", "without_it": "slower pages"})
        a["flows"].append({"from": "app", "to": "cache", "carries": "pages"})
        a["stack_fit"].append({"component": "cache", "uses": "Python", "fits": "yes"})
        self.assertTrue(has(a, "component cache: serves no listed need"))

    def test_handoff_explains_shape(self):
        w = ac.handoff(ex())["spec_step"]["why_this_shape"]
        self.assertEqual(sum(1 for x in w if x["chosen"]), 1)
        self.assertTrue(all(x["reason"] for x in w))


if __name__ == "__main__":
    unittest.main(verbosity=1)
