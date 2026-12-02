#!/usr/bin/env python3
"""Black-box regression tests for standalone bracketed action labels."""

import re
import subprocess
import sys
import tempfile
import unittest
from pathlib import Path


FSPCC = Path(sys.argv.pop(1) if len(sys.argv) > 1 else "./fspcc").resolve()


class NumericLabels(unittest.TestCase):
    def compile(self, source, process="P", valid=True):
        with tempfile.TemporaryDirectory(prefix="fspc-numeric-") as directory:
            work = Path(directory)
            (work / "input.fsp").write_text(source)
            # Inspect individual labels; the default graph output can merge
            # parallel numeric edges into display ranges such as [0..1].
            (work / "graph.fsh").write_text(
                "option label-compression n\ngraphviz " + process + " graph.gv\n"
            )
            result = subprocess.run(
                [str(FSPCC), "-i", "input.fsp", "-o", "output.lts", "-S", "graph.fsh"],
                cwd=work, capture_output=True, text=True, timeout=15,
            )
            if not valid:
                self.assertGreater(result.returncode, 0, result.stderr)
                return
            self.assertEqual(result.returncode, 0, result.stdout + result.stderr)
            graph = (work / "graph.gv").read_text()
            # Loading a saved model must preserve its transitions and labels.
            (work / "graph.gv").unlink()
            loaded = subprocess.run(
                [str(FSPCC), "-l", "output.lts", "-S", "graph.fsh"],
                cwd=work, capture_output=True, text=True, timeout=15,
            )
            self.assertEqual(loaded.returncode, 0, loaded.stdout + loaded.stderr)
            self.assertEqual(graph, (work / "graph.gv").read_text())
            return [(int(a), label, int(b)) for a, b, label in re.findall(
                r'(\d+) -> (\d+) \[label = "([^"]*)"\];', graph
            )]

    def assert_labels(self, source, expected, process="P"):
        edges = self.compile(source, process)
        self.assertEqual({label for _, label, _ in edges}, set(expected))
        return edges

    def test_bistable_cycle(self):
        edges = self.compile(
            "BISTABLE = (trigger -> [1] -> trigger -> [0] -> BISTABLE).",
            "BISTABLE",
        )
        self.assertEqual(len(edges), 4)
        state = 0
        for expected in ["trigger", "1", "trigger", "0"]:
            outgoing = [(label, target) for start, label, target in edges if start == state]
            self.assertEqual(len(outgoing), 1)
            label, state = outgoing[0]
            self.assertEqual(label, expected)
        self.assertEqual(state, 0)

    def test_expressions_and_parameters(self):
        self.assert_labels("const N = 2\nP(K=3) = ([N+K] -> [-1] -> [0] -> P).",
                           ["5", "-1", "0"], "P(3)")

    def test_ranges_and_dependent_indices(self):
        self.assert_labels("range R = 0..2\nP = ([i:R][i+1].done -> P).",
                           ["0.1.done", "1.2.done", "2.3.done"])

    def test_binding_survives_action_prefix(self):
        edges = self.assert_labels("P = ([i:0..1] -> [i+2] -> P).", ["0", "1", "2", "3"])
        for start, label, target in edges:
            if start == 0:
                self.assertEqual({value for node, value, _ in edges if node == target},
                                 {str(int(label) + 2)})

    def test_numeric_sets(self):
        self.assert_labels("set S = {[0], [1..2]}\nP = (S -> P).", ["0", "1", "2"])

    def test_bound_range_in_set(self):
        self.assert_labels("set S = {[i:0..2][i+1]}\nP = (S -> P).",
                           ["0.1", "1.2", "2.3"])

    def test_relabeling_both_directions(self):
        self.assert_labels("P = (a -> [0] -> P) / {[1]/a, b/[0]}.", ["1", "b"])

    def test_numeric_hiding(self):
        self.assert_labels("P = ([0] -> [1] -> P) \\ {[0]}.", ["tau", "1"])

    def test_numeric_synchronization(self):
        edges = self.assert_labels(
            "A = ([0] -> a -> A).\nB = ([0] -> b -> B).\n||P = (A || B).",
            ["0", "a", "b"],
        )
        self.assertEqual([(label, target) for start, label, target in edges if start == 0],
                         [("0", 1)])
        self.assertEqual(len({n for a, _, b in edges for n in (a, b)}), 4)

    def test_numeric_process_labeling(self):
        self.assert_labels("A = (a -> A).\n||P = [0]:A.", ["0.a"])

    def test_replication_with_numeric_labeling(self):
        self.assert_labels("A = (a -> A).\n||P = forall[i:0..1] [i]:A.",
                           ["0.a", "1.a"])

    def test_replication_with_multiple_numeric_indices(self):
        self.assert_labels("A = (a -> A).\n||P = forall[i:0..1][j:0..1] ([i][j]:A).",
                           ["0.0.a", "0.1.a", "1.0.a", "1.1.a"])

    def test_numeric_label_in_local_process(self):
        self.assert_labels("P = ([i:0..1] -> Q[i]), Q[i:0..1] = ([i+2] -> P).",
                           ["0", "1", "2", "3"])

    def test_trailing_bound_range(self):
        self.assert_labels("set S = {[1][i:0..1][i+2]}\nP = (S -> P).",
                           ["1.0.2", "1.1.3"])

    def test_undefined_variable_does_not_leak_from_set(self):
        self.compile("set S = {[i:0..1][i+1]}\nP = ([i] -> P).", valid=False)

    def test_bound_range_scope_is_restored(self):
        self.assert_labels("set S = {[i:0..1][i+1], [i:2..3][i+1]}\nP = (S -> P).",
                           ["0.1", "1.2", "2.3", "3.4"])

    def test_invalid_labels(self):
        for source in ["P = ([] -> P).", "P = ([unknown] -> P).",
                       "P = ([1 -> P)."]:
            with self.subTest(source=source):
                self.compile(source, valid=False)


if __name__ == "__main__":
    unittest.main()
