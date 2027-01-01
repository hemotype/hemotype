import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))
import gen_feature_matrix as g  # noqa: E402

CSV = (
    "feature,area,priority,original,hemotype,notes,doc_url,since_version,source,test\n"
    'Alpha | one,routing,must,yes,yes,"Orig | Hemotype: Does a|b",,,x,pkg/a::t1 | pkg/a::t2\n'
    "Beta,cli,should,yes,partial,Only half,,,x,\n"
    "Gamma,other,could,yes,skip,Not here,,,x,\n"
)


class MatrixTest(unittest.TestCase):
    def test_status_mapping(self):
        self.assertEqual(g.status_of("yes"), "Done")
        self.assertEqual(g.status_of("partial"), "Partial")
        self.assertEqual(g.status_of("skip"), "Out of scope")
        with self.assertRaises(ValueError):
            g.status_of("maybe")

    def test_render_counts_and_escaping(self):
        with tempfile.TemporaryDirectory() as d:
            p = Path(d) / "f.csv"
            p.write_text(CSV)
            out = g.render(p)
        self.assertIn("Done: 1", out)
        self.assertIn("Partial: 1", out)
        self.assertIn("Out of scope: 1", out)
        self.assertIn("Alpha \\| one", out)
        self.assertIn("Does a\\|b", out)
        self.assertEqual(out, g.render_text(CSV))

    def test_intro_wording_is_neutral(self):
        out = g.render_text(CSV)
        self.assertIn(
            "Out of scope: a Python-specific or vendor-specific feature that Hemotype does not copy; "
            "the reason is in Notes.", out)
        self.assertNotIn("owner", out)

    def test_intro_names_no_internal_path(self):
        out = g.render_text(CSV)
        self.assertIn("from the project's feature inventory", out)
        self.assertNotIn("research", out)

    def test_note_without_hemotype_text_is_kept(self):
        self.assertEqual(g.note_of("Only half"), "Only half")
        out = g.render_text(CSV)
        self.assertIn("| Only half |", out)

    def test_pipe_in_cell_is_escaped(self):
        self.assertEqual(g.cell("a|b"), "a\\|b")
        self.assertEqual(g.cell("a  b\nc"), "a b c")

    def test_check_exits_one_when_stale(self):
        with tempfile.TemporaryDirectory() as d:
            csv_p, out_p = Path(d) / "f.csv", Path(d) / "m.md"
            csv_p.write_text(CSV)
            script = str(Path(g.__file__))
            run = lambda *a: subprocess.run(
                [sys.executable, script, "--csv", str(csv_p), "--out", str(out_p), *a],
                capture_output=True,
            ).returncode
            self.assertEqual(run("--check"), 1)
            self.assertEqual(run(), 0)
            self.assertEqual(run("--check"), 0)
            out_p.write_text(out_p.read_text() + "x")
            self.assertEqual(run("--check"), 1)


if __name__ == "__main__":
    unittest.main()
