# SPDX-License-Identifier: Apache-2.0
"""Offline gate/collector unit tests only. No protocol model or simulator evidence."""
import argparse
import contextlib
import io
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "shared/scripts"))
import vip_common as vc
import vip_proof as proof
import vip_state as state


class ProofTest(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.run_dir = run = Path(tmp.name).resolve()
        for name in state.SUBDIRS:
            (run / name).mkdir()
        shutil.copyfile(ROOT / "examples/apb/APB_VIP_Specification.md", run / "01_spec/apb_vip_spec.md")
        (run / "04_vip/test.fixture").write_text("unit test", encoding="utf-8")
        proof.init_research(run, "apb")
        vc.write_json(run / proof.R0, dict(tag="apb", standard="APB", search="fixture",
                                          candidates=[dict.fromkeys(proof.VIP_FIELDS.split(), "test")]))
        self.dut = dict.fromkeys(proof.DUT_FIELDS.split(), "fixture")
        self.dut.update(id="ref", revision="ab" * 20, rtl="path/top.sv", roles=["ROLE-01", "ROLE-02", "ROLE-03"],
                        ai_generated=False, kind="independent_rtl", independent=True)
        self.research = dict(tag="apb", search="test", purpose="verification_only", duts=[self.dut])
        vc.write_json(run / proof.R1, self.research)
        self.st = dict(tag="apb", layout="external", mode="feature", settings=dict(author="developer"),
                       gates={g: dict(status="PENDING", artifacts={}) for g in state.GATES}, history=[])
        state.save(run, self.st)
        with contextlib.redirect_stdout(io.StringIO()):
            proof.init_proof(run, "apb")
        self.data = proof.read(run / proof.PROOF)
        self.data.update(reviewer="reviewer", oracle="independent clause review")
        for i, row in enumerate(self.data["runs"]):
            kind = row["kind"]
            parts = ["VLSIT_PROOF", kind]
            if kind in ("baseline", "rtl"):
                parts.extend(["ref", self.dut["revision"], "fixture"])
                if kind == "baseline":
                    row["checkout"] = "unit-test-only"
                else:
                    row["variant"] = "VAR-01"
                    parts.append(row["role"])
            if kind != "baseline":
                parts.extend([row["variant"], self.data["build"]])
            rel = f"05_qual/unit-{i}.log"
            (run / rel).write_text("UNIT TEST ONLY\n" + " ".join(parts + ["PASS"]) + "\n", encoding="utf-8")
            row.update(log=rel, simulator="unit-test-only", command="unit-test-only",
                       exit_code=0, sha256=vc.sha256_file(run / rel))
        vc.write_json(run / proof.PROOF, self.data)
        (run / "05_qual/regression_report.md").write_text("test only", encoding="utf-8")

    def approve(self, name):
        args = argparse.Namespace(gate=name, decision="APPROVED", artifact=[], by="unit",
                                  note="fixture", allow_unverified=False)
        with contextlib.redirect_stdout(io.StringIO()):
            return state.cmd_gate(self.run_dir, args)

    def test_block_substitute(self):
        for key, value in (("kind", "behavioral"), ("ai_generated", True), ("independent", False),
                           ("revision", "main"), ("rtl", "model.py"), ("license", "")):
            with self.subTest(key=key):
                bad = dict(self.dut, **{key: value})
                vc.write_json(self.run_dir / proof.R1, dict(self.research, duts=[bad]))
                with self.assertRaises(SystemExit):
                    self.approve("G0")

    def test_no_checkout(self):
        with self.assertRaises((ValueError, OSError)):
            proof.verify(self.run_dir, self.st)

    @patch.object(proof, "check_checkout")
    def test_all_methods_required(self, _):
        self.assertEqual(len(proof.verify(self.run_dir, self.st)), 11)
        for kind in ("standard", "selftest", "baseline", "rtl"):
            with self.subTest(kind=kind):
                rows = [r for r in self.data["runs"] if r["kind"] != kind]
                vc.write_json(self.run_dir / proof.PROOF, dict(self.data, runs=rows))
                with self.assertRaises(ValueError):
                    proof.verify(self.run_dir, self.st)

    @patch.object(proof, "check_checkout")
    def test_tampering_and_failed_runs(self, _):
        row = self.data["runs"][-1]
        for k, val in (("sha256", "bad"), ("exit_code", 1), ("simulator", "synthetic"), ("variant", "VAR-99")):
            old, row[k] = row[k], val
            vc.write_json(self.run_dir / proof.PROOF, self.data)
            with self.assertRaises(ValueError):
                proof.verify(self.run_dir, self.st)
            row[k] = old
        path = self.run_dir / row["log"]
        path.write_text("UVM_ERROR : 1\n" + path.read_text(), encoding="utf-8")
        row["sha256"] = vc.sha256_file(path)
        vc.write_json(self.run_dir / proof.PROOF, self.data)
        with self.assertRaises(ValueError):
            proof.verify(self.run_dir, self.st)

    @patch.object(proof, "check_checkout")
    def test_generated_layout_still_requires_trace_lint(self, _):
        self.st["layout"] = "flow"
        state.save(self.run_dir, self.st)
        self.approve("G0")
        self.approve("G1")
        for rel in state.default_artifacts("G2", self.st):
            (self.run_dir / rel).write_text("test", encoding="utf-8")
        self.approve("G2")
        with patch("trace_lint.lint", return_value=argparse.Namespace(errors=1, print_text=lambda: None)) as lint:
            with self.assertRaisesRegex(SystemExit, "lint failed"):
                self.approve("G3")
            lint.assert_called_once()

    @patch.object(proof, "check_checkout")
    def test_drift(self, _):
        for g in ("G0", "G1", "G3"):
            self.approve(g)
        st = state.load(self.run_dir)
        self.assertFalse(state.drift(self.run_dir, st))
        (self.run_dir / "04_vip/test.fixture").write_text("different", encoding="utf-8")
        self.assertTrue(state.blockers(self.run_dir, st, "S6"))
        self.assertEqual(st["gates"]["G3"]["status"], "PENDING")
        (self.run_dir / proof.R1).write_text("{}", encoding="utf-8")
        self.assertTrue(state.blockers(self.run_dir, st, "S4"))
        self.assertEqual(st["gates"]["G1"]["status"], "PENDING")


if __name__ == "__main__":
    unittest.main()
