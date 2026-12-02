"""Tests for design_handoff. No network. Uses the neutral worked example in examples/.

Run: python3 test_design_handoff.py   or   python3 -m pytest skills/usable-by-design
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
import design_handoff as dh  # noqa: E402

EX = os.path.join(HERE, "examples")
SPEC = os.path.join(EX, "product-spec.json")
UI = os.path.join(EX, "05-ui-spec.md")
MOCK = os.path.join(EX, "mockup")


def brief():
    return dh.load(os.path.join(EX, "design-brief.json"))


def rules(rep, severity=None):
    return {f["rule"] for f in rep["findings"] if severity is None or f["severity"] == severity}


class TestBrief(unittest.TestCase):
    def test_draft_from_spec_alone(self):
        b = dh.draft_brief(dh.load(SPEC), dh.parse_ui_spec(UI), SPEC, UI)
        self.assertEqual([s["id"] for s in b["screens"]], ["S1", "S2"])
        s1, s2 = b["screens"]
        self.assertEqual([x["key"] for x in s1["states"]], ["normal", "error", "done"])  # a form gets form states
        self.assertEqual(s2["serves"], ["F1", "F2", "F3"])
        exact = [x["exact_text"] for x in s2["states"] if x["exact_text"]]
        self.assertEqual(exact, ["summary unavailable, showing owner's words"])
        self.assertNotIn("needs-a-person", [x["key"] for x in s2["states"]])  # the spec hands nothing to a person
        self.assertEqual(b["words"][0], {"on_screen": "Job", "replaces": "Request"})
        self.assertTrue(b["ten_second_moment"].startswith("Today's jobs"))
        self.assertIn("Volunteer sign-in and job claiming", b["not_in_scope"])
        self.assertEqual(s2["runs_on"], "own phone, weak wifi")  # the screen's user, from the spec
        self.assertFalse(dh.lint_brief(b, dh.load(SPEC), SPEC)["ok"])  # TODOs left to fill

    def test_spec_without_screens_gets_one_screen_to_fix(self):
        spec = dh.load(SPEC); spec["screens"] = []
        b = dh.draft_brief(spec)
        self.assertEqual(len(b["screens"]), 1)
        self.assertIn("add them to the spec", b["screens"][0]["merge_note"])

    def test_needs_a_person_state_when_model_hands_off(self):
        spec = dh.load(SPEC)
        spec["decisions"][1]["handoff_rule"] = "unsure summaries go to the organiser's review list"
        b = dh.draft_brief(spec)
        self.assertIn("needs-a-person", [x["key"] for x in b["screens"][1]["states"]])

    def test_filled_example_lints_clean(self):
        r = dh.lint_brief(brief(), dh.load(SPEC), SPEC)
        self.assertTrue(r["ok"], r["findings"])
        self.assertEqual(r["findings"], [])
        self.assertEqual(r["required_artboards"], 8)

    def test_lint_catches_jargon_unused_screen_and_missing_feature(self):
        b = brief()
        b["screens"][0]["name"] = "Request form"
        b["screens"].append({"id": "S3", "name": "Settings", "kind": "ui", "runs_on": "browser", "purpose": "x",
                             "serves": [], "must_show": [], "actions": [], "states": []})
        b["screens"][1]["serves"] = ["F1", "F2"]
        r = dh.lint_brief(b, dh.load(SPEC), SPEC)
        self.assertTrue({"B11", "B4", "B8"} <= rules(r, "major"), r["findings"])

    def test_render_is_a_usable_prompt(self):
        md = dh.render_brief(brief())
        for part in ("## Screens and states", "`S2-badge-summary-unavailable-showing`",
                     'Exact text: "summary unavailable, showing owner\'s words"', "## Do not design",
                     "never an invented number", "| Job | Request |"):
            self.assertIn(part, md)


class TestMockupCheck(unittest.TestCase):
    def test_worked_mockup_passes(self):
        r = dh.check_mockup(brief(), MOCK)
        self.assertTrue(r["ok"], r["findings"])
        self.assertEqual((r["required"], r["covered"]), (8, 8))
        self.assertEqual(rules(r), {"K11"})  # the one placeholder the brief's sample left open

    def _copy(self):
        tmp = tempfile.mkdtemp()
        shutil.copytree(MOCK, os.path.join(tmp, "m"))
        return tmp, os.path.join(tmp, "m")

    def test_missing_state_and_exact_text(self):
        tmp, m = self._copy()
        try:
            os.remove(os.path.join(m, "project", "S2-error.dc.html"))
            p = os.path.join(m, "project", "S2-badge-summary-unavailable-showing.dc.html")
            src = open(p, encoding="utf-8").read().replace("summary unavailable, showing owner's words", "AI summary offline")
            open(p, "w").write(src)
            r = dh.check_mockup(brief(), m)
            self.assertFalse(r["ok"])
            where = {(f["rule"], f["where"]) for f in r["findings"]}
            self.assertIn(("K1", "S2-error"), where)
            self.assertIn(("K2", "S2-badge-summary-unavailable-showing"), where)
        finally:
            shutil.rmtree(tmp)

    def test_extra_screen_jargon_filler_and_missing_label(self):
        tmp, m = self._copy()
        try:
            p = os.path.join(m, "project", "S1-normal.dc.html")
            src = open(p, encoding="utf-8").read().replace(">Add job<", ">Submit request<").replace("Copy one slip.", "Lorem ipsum.")
            open(p, "w").write(src)
            shutil.copy(p, os.path.join(m, "project", "Settings.dc.html"))
            r = dh.check_mockup(brief(), m)
            self.assertTrue({"K4", "K6", "K7", "K8"} <= rules(r, "major"), r["findings"])
        finally:
            shutil.rmtree(tmp)

    def test_plain_html_export_folder(self):
        tmp = tempfile.mkdtemp()
        try:
            for name in ("S2-normal", "S2-empty"):
                with open(os.path.join(tmp, name + ".html"), "w") as f:
                    f.write("<html><body><h1>Today's jobs</h1><p>Beginner Some experience Expert Owner's words</p>"
                            "<p>summary unavailable, showing owner's words</p></body></html>")
            r = dh.check_mockup(brief(), tmp)
            covered = {(c["screen"], c["state"]) for c in r["coverage"] if c["artboards"]}
            self.assertEqual(covered, {("S2", "normal"), ("S2", "empty")})
        finally:
            shutil.rmtree(tmp)

    def test_cli(self):
        py, tool = sys.executable, os.path.join(HERE, "design_handoff.py")
        self.assertEqual(subprocess.run([py, tool, "check", os.path.join(EX, "design-brief.json"), "--mockup", MOCK],
                                        capture_output=True).returncode, 0)
        self.assertEqual(subprocess.run([py, tool, "check", os.path.join(EX, "design-brief.json"), "--mockup",
                                         os.path.join(EX, "nope")], capture_output=True).returncode, 2)
        self.assertEqual(subprocess.run([py, tool, "lint", os.path.join(EX, "design-brief.json"), "--spec", SPEC],
                                        capture_output=True).returncode, 0)


if __name__ == "__main__":
    unittest.main()
