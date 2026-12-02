"""Tests for wfctl.py. Run: python3 tools/workflows/test_wfctl.py"""
import json, os, shutil, sys, tempfile, unittest
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import wfctl

DOC = {"workflow": "demo", "version": 1, "nodes": {
    "D-01": {"required": True, "enabled": True, "settings": {}},
    "D-02": {"enabled": True, "settings": {
        "floor": {"type": "number", "value": 0.8, "min": 0.5, "max": 0.99},
        "days": {"type": "number", "integer": True, "value": 30, "min": 1, "max": 90},
        "model": {"type": "choice", "value": "a", "options": ["a", "b"]},
        "note": {"type": "text", "value": "x", "max": 10},
        "secret": {"type": "text", "value": "keep", "locked": True},
        "routes": {"type": "routes", "targets": ["t1", "t2"], "fields": ["label", "score"],
                   "value": {"rules": [{"if": {"field": "label", "op": "equals", "value": "x"}, "to": "t1"},
                                       {"if": [{"field": "score", "op": "gte", "value": 5}, {"field": "label", "op": "in", "value": ["y", "z"]}], "to": "t1"}],
                             "default": "t2"}}}}}}


class T(unittest.TestCase):
    def setUp(self):
        self.d = tempfile.mkdtemp(); self.f = os.path.join(self.d, "demo.json")
        json.dump(DOC, open(self.f, "w"))

    def tearDown(self):
        shutil.rmtree(self.d)

    def apply(self, *ch):
        return wfctl.apply_changes(self.f, list(ch))

    def test_runtime_reads(self):
        wf = wfctl.Workflow.load(self.f)
        self.assertTrue(wf.on("D-02")); self.assertEqual(wf.get("D-02", "floor"), 0.8)
        self.assertEqual(wf.route("D-02", {"label": "X"}), ("t1", "rule 1"))
        self.assertEqual(wf.route("D-02", {"label": "z", "score": "7"}), ("t1", "rule 2"))
        self.assertEqual(wf.route("D-02", {"label": "z", "score": 2}), ("t2", "default"))

    def test_good_change_bumps_version_and_logs(self):
        r = self.apply({"id": "1", "node": "D-02", "key": "floor", "from": 0.8, "to": 0.9})
        self.assertEqual(r["results"][0]["state"], "applied"); self.assertEqual(r["version"], 2)
        self.assertEqual(wfctl.Workflow.load(self.f).get("D-02", "floor"), 0.9)
        self.assertEqual(len(open(os.path.join(self.d, "demo.log.jsonl")).readlines()), 1)

    def test_refusals(self):
        cases = [({"node": "D-01", "key": "enabled", "to": False}, "required"),
                 ({"node": "D-02", "key": "floor", "to": 2}, "at most"),
                 ({"node": "D-02", "key": "days", "to": 3.5}, "whole"),
                 ({"node": "D-02", "key": "model", "to": "c"}, "one of"),
                 ({"node": "D-02", "key": "note", "to": "x" * 11}, "longer"),
                 ({"node": "D-02", "key": "secret", "to": "y"}, "locked"),
                 ({"node": "D-02", "key": "floor", "from": 0.7, "to": 0.9}, "conflict"),
                 ({"node": "D-09", "key": "floor", "to": 0.9}, "no node"),
                 ({"node": "D-02", "key": "nope", "to": 1}, "no setting"),
                 ({"node": "D-02", "key": "routes", "to": {"rules": [{"if": {"field": "label", "op": "regex", "value": "."}, "to": "t1"}], "default": "t2"}}, "op must"),
                 ({"node": "D-02", "key": "routes", "to": {"rules": [], "default": "nowhere"}}, "default target")]
        for ch, why in cases:
            r = self.apply(ch)["results"][0]
            self.assertEqual(r["state"], "rejected", ch); self.assertIn(why, r["reason"], ch)
        self.assertEqual(json.load(open(self.f))["version"], 1)  # nothing written

    def test_switch_off_and_report(self):
        self.apply({"node": "D-02", "key": "enabled", "to": False})
        wf = wfctl.Workflow.load(self.f); self.assertFalse(wf.on("D-02"))
        rep = wf.report(by="test").write(os.path.join(self.d, "run.json"))
        self.assertEqual(rep["config"]["version"], 2); self.assertEqual(rep["nodes"]["D-02"]["state"], "idle")
        w = wfctl.run_writes(rep)["writes"]; self.assertEqual(w[0]["collection"], "runs")

    def test_invalid_file_refused_at_load(self):
        bad = json.loads(json.dumps(DOC)); bad["nodes"]["D-02"]["settings"]["floor"]["value"] = 5
        with self.assertRaises(ValueError):
            wfctl.Workflow(bad)


    def test_non_finite_numbers_refused(self):
        for bad in (float("nan"), float("inf"), float("-inf")):
            r = self.apply({"id": "n", "node": "D-02", "key": "floor", "to": bad})
            self.assertEqual(r["results"][0]["state"], "rejected"); self.assertIn("finite", r["results"][0]["reason"])
        # from the command line "NaN" must not parse to a float NaN
        self.assertEqual(wfctl.main(["set", self.f, "D-02", "floor", "NaN", "--force"]), 2)
        self.assertEqual(json.load(open(self.f))["version"], 1)

    def run_cli(self, *args):
        import contextlib, io
        out, err = io.StringIO(), io.StringIO()
        with contextlib.redirect_stdout(out), contextlib.redirect_stderr(err):
            code = wfctl.main(list(args))
        return code, out.getvalue(), err.getvalue()

    def test_chat_set_needs_from_and_checks_conflict(self):
        code, _, err = self.run_cli("set", self.f, "D-02", "model", '"b"')
        self.assertEqual(code, 2); self.assertIn("--from", err)
        # a board change lands first; the chat edit made against the old value is refused
        self.apply({"id": "board-1", "node": "D-02", "key": "model", "from": "a", "to": "b"})
        code, out, _ = self.run_cli("set", self.f, "D-02", "model", '"a"', "--from", '"a"')
        self.assertEqual(code, 2); self.assertIn("conflict", json.loads(out)["results"][0]["reason"])
        # with the value it actually saw, the edit applies, reports what it replaced, and emits a changes doc
        code, out, err = self.run_cli("set", self.f, "D-02", "model", '"a"', "--from", '"b"')
        self.assertEqual(code, 0); self.assertIn('replaced D-02.model: "b" -> "a"', err)
        w = json.loads(out)["changes_writes"]
        self.assertEqual(len(w), 1); self.assertEqual(w[0]["op"], "set")
        self.assertEqual(w[0]["data"]["state"], "applied"); self.assertEqual(w[0]["data"]["version"], 3)
        self.assertEqual(w[0]["data"]["via"], "chat")

    def test_changes_writes_from_apply(self):
        out = self.apply({"id": "c1", "node": "D-02", "key": "floor", "from": 0.8, "to": 0.9},
                         {"id": "c2", "node": "D-02", "key": "floor", "from": 0.5, "to": 0.6})
        w = {x["doc_id"]: x for x in wfctl.changes_writes(out, by="agent")["writes"]}
        self.assertEqual(w["c1"]["data"]["state"], "applied"); self.assertEqual(w["c1"]["data"]["version"], 2)
        self.assertEqual(w["c2"]["data"]["state"], "rejected"); self.assertIn("conflict", w["c2"]["data"]["reason"])
        self.assertTrue(all(x["op"] == "update" and x["collection"] == "changes" for x in w.values()))

if __name__ == "__main__":
    unittest.main()
