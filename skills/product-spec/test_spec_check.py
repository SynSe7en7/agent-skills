"""Tests for spec_check. No network. Uses the neutral worked example in examples/.

Run: python3 test_spec_check.py   or   python3 -m pytest skills/product-spec
"""
import copy
import json
import os
import shutil
import subprocess
import sys
import tempfile
import unittest

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import spec_check as sc  # noqa: E402

EX = os.path.join(HERE, "examples")
BRIEF_PATH = os.path.join(EX, "problem-brief.json")


def good():
    return sc.load(os.path.join(EX, "product-spec.json"))


def brief():
    return sc.load(BRIEF_PATH)


def rules(rep, severity=None):
    return {f["rule"] for f in rep["findings"] if severity is None or f["severity"] == severity}


class TestExample(unittest.TestCase):
    def test_worked_example_passes_clean(self):
        rep = sc.check_spec(good(), brief(), BRIEF_PATH)
        self.assertTrue(rep["ok"], rep["findings"])
        self.assertEqual((rep["blockers"], rep["majors"], rep["minors"]), (0, 0, 0), rep["findings"])
        self.assertEqual(rep["counts"]["decisions_by"], {"code": 1, "model": 1, "person": 1})

    def test_init_from_problem_brief_carries_everything_and_blocks_on_todo(self):
        s = sc.init_spec("x", brief(), BRIEF_PATH)
        self.assertEqual(len(s["features"]), 4)
        self.assertEqual([c for f in s["features"] for c in f["capabilities"]], ["N1", "N2", "N3", "N4"])
        self.assertEqual(len(s["why_this_shape"]), 3)
        self.assertEqual(s["non_goals"][0]["item"], "Volunteer sign-in and job claiming")
        self.assertIn("Enter the five sample slips", s["releases"][0]["acceptance"])
        self.assertTrue(s["builds_on"]["problem_brief"]["sha256"])
        self.assertEqual([u["role"] for u in s["users"]], ["Volunteer fixer", "Organiser"])
        self.assertEqual(s["requirements"][0]["requirement"], "Works on the venue's weak wifi")
        rep = sc.check_spec(s, brief(), BRIEF_PATH)
        self.assertFalse(rep["ok"])
        self.assertIn("S2", rules(rep, "blocker"))
        self.assertNotIn("T1", rules(rep))  # every need already has a stub

    def test_blank_init_without_brief(self):
        s = sc.init_spec("x")
        rep = sc.check_spec(s)
        self.assertFalse(rep["ok"])


class TestRules(unittest.TestCase):
    def check(self, s):
        return sc.check_spec(s, brief(), BRIEF_PATH)

    def test_feature_without_acceptance(self):
        s = good(); s["features"][0]["acceptance"] = []
        self.assertIn("A1", rules(self.check(s), "blocker"))

    def test_automated_test_needs_command_manual_needs_steps(self):
        s = good(); s["features"][0]["acceptance"][0]["check"] = ""
        s["features"][3]["acceptance"][0]["steps"] = []
        r = self.check(s)
        self.assertEqual(sum(1 for f in r["findings"] if f["rule"] == "A2"), 2)

    def test_vague_wording_without_number(self):
        s = good(); s["features"][1]["acceptance"][0]["then"] = "tags are shown quickly and correctly"
        self.assertIn("A3", rules(self.check(s), "major"))

    def test_vague_word_with_number_is_fine(self):
        s = good(); s["features"][1]["acceptance"][0]["then"] = "tags show fast, within 2 seconds"
        self.assertNotIn("A3", rules(self.check(s)))

    def test_model_decision_needs_fallback_and_handoff(self):
        s = good(); d = s["decisions"][1]; d["fallback"] = ""; d["handoff_rule"] = ""
        self.assertEqual(sum(1 for f in self.check(s)["findings"] if f["rule"] == "D2"), 2)

    def test_model_asked_to_count(self):
        s = good(); s["decisions"][1]["decision"] = "Count how many jobs are older than 3 days"
        self.assertIn("D3", rules(self.check(s), "major"))

    def test_feature_must_trace_to_a_need(self):
        s = good(); s["features"][0]["capabilities"] = []; s["features"][0]["need"] = ""
        r = self.check(s)
        self.assertIn("F3", rules(r, "blocker"))
        self.assertIn("T1", rules(r, "blocker"))  # N1 now has no feature

    def test_if_cut_nothing_means_cut_it(self):
        s = good(); s["features"][1]["if_cut"] = "nothing really"
        self.assertIn("F4", rules(self.check(s), "major"))
        s["features"][1]["if_cut"] = "nothing reaches the list"
        self.assertNotIn("F4", rules(self.check(s)))

    def test_could_feature_in_release_one(self):
        s = good(); s["features"][1]["priority"] = "could"
        self.assertIn("F5", rules(self.check(s), "major"))

    def test_feature_that_brings_back_a_cut_item(self):
        s = good(); f = copy.deepcopy(s["features"][0]); f["id"] = "F9"
        f["title"] = "Volunteer sign-in and claiming a job"; f["release"] = 2; f["priority"] = "should"
        f["acceptance"][0]["id"] = "F9-A1"; s["features"].append(f)
        self.assertIn("C3", rules(self.check(s), "major"))

    def test_dropped_non_goal_constraint_and_shape(self):
        s = good(); s["non_goals"] = [{"item": "something else", "why": "x", "revisit_when": "y"}]
        s["requirements"] = s["requirements"][1:]
        s["why_this_shape"] = s["why_this_shape"][:1]
        r = self.check(s)
        self.assertTrue({"T2", "T6", "T9"} <= rules(r, "major"), r["findings"])

    def test_need_moved_to_cut_list_is_fine(self):
        s = good(); s["features"] = [f for f in s["features"] if f["id"] != "F3"]
        s["screens"][1]["serves"] = ["F1", "F2"]; s["releases"][0]["features"] = ["F1", "F2", "F4"]
        s["decisions"] = [d for d in s["decisions"] if d.get("feature") != "F3"]
        self.assertIn("T1", rules(self.check(s), "blocker"))
        s["non_goals"].append({"item": "Read a one-line plain summary of the fault", "why": "slips are short", "revisit_when": "x"})
        self.assertNotIn("T1", rules(self.check(s)))

    def test_screens(self):
        s = good(); s["screens"] = []
        self.assertIn("SC1", rules(self.check(s), "major"))
        s = good(); s["screens"][1]["serves"] = ["F1", "F2"]
        self.assertIn("SC4", rules(self.check(s), "major"))
        s = good(); s["screens"][0]["serves"] = ["F9"]; s["screens"][0]["kind"] = "page"
        r = self.check(s)
        self.assertIn("S3", rules(r, "blocker")); self.assertIn("SC2", rules(r, "major"))

    def test_stale_brief_is_caught(self):
        tmp = tempfile.mkdtemp()
        try:
            p = os.path.join(tmp, "b.json")
            shutil.copy(BRIEF_PATH, p)
            s = good(); s["builds_on"]["problem_brief"] = {"path": p, "sha256": sc.sha256_file(p)}
            self.assertNotIn("T5", rules(sc.check_spec(s, sc.load(p), p)))
            with open(p, "a") as f:
                f.write(" ")
            self.assertIn("T5", rules(sc.check_spec(s, sc.load(p), p), "blocker"))
        finally:
            shutil.rmtree(tmp)

    def test_personal_data_needs_handling(self):
        s = good(); s["data"][0]["handling"] = ""
        self.assertIn("DA2", rules(self.check(s), "blocker"))

    def test_target_needs_source(self):
        s = good(); s["success_measures"][0]["source"] = "we think"
        self.assertIn("M2", rules(self.check(s), "major"))

    def test_dangling_ids(self):
        s = good(); s["decisions"][0]["feature"] = "F99"; s["releases"][0]["features"].append("F42")
        self.assertIn("S3", rules(self.check(s), "blocker"))

    def test_signed_needs_person_and_link(self):
        s = good(); s["status"] = "signed"
        self.assertIn("SO1", rules(self.check(s), "blocker"))
        s["sign_off"] = {"by": "owner", "where": "https://example.com/yes", "at": "2026-01-01"}
        self.assertNotIn("SO1", rules(self.check(s)))


class TestOutputs(unittest.TestCase):
    def test_render_has_every_section(self):
        md = sc.render_markdown(good(), sc.check_spec(good(), brief(), BRIEF_PATH))
        for h in ("## Problem", "## Why this shape", "## Who it is for", "## Features", "## Cut list",
                  "## Who does what", "## Data it reads", "## Failure and edge cases", "## Releases", "## Open questions",
                  "## Screens"):
            self.assertIn(h, md)
        self.assertIn("`python3 -m pytest tests/test_list.py -q`", md)

    def test_tickets(self):
        t = sc.draft_tickets(good())["tickets"]
        self.assertEqual([x["id"] for x in t], ["B-F1", "B-F2", "B-F3", "B-F4"])
        risk = {x["spec_feature"]: x["risk"] for x in t}
        self.assertEqual(risk, {"F1": "low", "F2": "low", "F3": "high", "F4": "high"})
        self.assertIn("&&", t[2]["done_test"])
        self.assertTrue(t[3]["manual_checks"])

    def test_cli_exit_codes(self):
        py = sys.executable
        tool = os.path.join(HERE, "spec_check.py")
        ok = subprocess.run([py, tool, "check", os.path.join(EX, "product-spec.json"), "--brief", BRIEF_PATH,
                             "--quiet"], cwd=EX)
        self.assertEqual(ok.returncode, 0)
        tmp = tempfile.mkdtemp()
        try:
            out = os.path.join(tmp, "s.json")
            subprocess.run([py, tool, "init", "--brief", BRIEF_PATH, "--out", out], check=True, capture_output=True)
            bad = subprocess.run([py, tool, "check", out, "--quiet"], capture_output=True)
            self.assertEqual(bad.returncode, 1)
            with open(os.path.join(tmp, "broken.json"), "w") as f:
                f.write("{not json")
            self.assertEqual(subprocess.run([py, tool, "check", os.path.join(tmp, "broken.json")],
                                            capture_output=True).returncode, 2)
        finally:
            shutil.rmtree(tmp)


if __name__ == "__main__":
    os.chdir(EX)
    unittest.main()
