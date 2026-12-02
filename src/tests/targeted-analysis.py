#!/usr/bin/env python3
"""Regression tests for the -P command-line selector."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


FSPCC = Path(sys.argv.pop(1) if len(sys.argv) > 1 else "./fspcc").resolve()


class TargetedAnalysis(unittest.TestCase):
    def setUp(self):
        directory = tempfile.TemporaryDirectory(prefix="fspc-target-")
        self.addCleanup(directory.cleanup)
        self.work = Path(directory.name)
        (self.work / "model.fsp").write_text(
            "GOOD = (tick -> GOOD).\n"
            "BAD = (halt -> STOP).\n"
            "progress TICKS = {tick}\n"
        )

    def fspcc(self, *args, status=0):
        result = subprocess.run(
            [str(FSPCC), *args], cwd=self.work, capture_output=True,
            text=True, timeout=15,
        )
        self.assertEqual(result.returncode, status, result.stdout + result.stderr)
        return result

    def test_safety_and_progress_on_saved_model(self):
        self.fspcc("-i", "model.fsp", "-o", "model.ltsc")
        for flag, diagnostic in [("-d", "Deadlock"), ("-p", "Progress violation")]:
            with self.subTest(flag=flag):
                options = ("-l", "model.ltsc", flag)
                self.assertEqual(self.fspcc(*options, "-P", "GOOD").stdout, "")
                targeted = self.fspcc(*options, "-P", "BAD").stdout
                self.assertIn(diagnostic, targeted)
                self.assertIn("BAD", targeted)
                self.assertEqual(self.fspcc(*options).stdout, targeted)

    def test_all_operations_on_source_keep_full_saved_model(self):
        result = self.fspcc("-a", "-P", "GOOD", "-i", "model.fsp", "-o", "model.ltsc")
        self.assertEqual(result.stdout, "")
        self.assertEqual({p.name for p in self.work.glob("*.gv")}, {"GOOD.gv"})
        self.assertIn('label = "tick"', (self.work / "GOOD.gv").read_text())
        result = self.fspcc("-d", "-P", "BAD", "-l", "model.ltsc")
        self.assertIn("Deadlock", result.stdout)

    def test_graph_for_exact_parameterized_instance(self):
        (self.work / "parameter.fsp").write_text("WORKER(N=3) = (tick[N] -> WORKER).\n")
        self.fspcc("-g", "-P", "WORKER(3)", "-i", "parameter.fsp")
        self.assertEqual({p.name for p in self.work.glob("*.gv")}, {"WORKER(3).gv"})

    def test_unknown_process_leaves_no_output(self):
        result = self.fspcc(
            "-a", "-P", "MISSING", "-i", "model.fsp", "-o", "model.ltsc", status=1,
        )
        self.assertIn("Compiled process 'MISSING' not found", result.stderr)
        self.assertFalse((self.work / "model.ltsc").exists())
        self.assertEqual(list(self.work.glob("*.gv")), [])

    def test_selector_requires_an_operation_and_one_name(self):
        for args in [("-P", "GOOD"), ("-g", "-P", ""), ("-a", "-P", "GOOD", "-P", "BAD")]:
            with self.subTest(args=args):
                self.assertIn("-P requires", self.fspcc("-i", "model.fsp", *args, status=1).stderr)


if __name__ == "__main__":
    unittest.main()
