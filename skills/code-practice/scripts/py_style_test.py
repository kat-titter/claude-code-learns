"""Self-test for py_style.py: each house rule fires, and clean code stays clean."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import py_style  # noqa: E402


def codes(src):
    """The set of finding codes py_style raises on a source string."""
    return {f.code for f in py_style.check_source("x.py", src)}


class HouseStyle(unittest.TestCase):

    def test_clean_passes(self):
        src = ('"""A tidy module."""\nimport os\n\n\n'
               'def read_it(path):\n    with open(path) as fh:\n'
               '        return fh.read() + os.sep\n')
        self.assertEqual(codes(src), set())

    def test_density_is_allowed(self):
        # semicolons, a one-line if and a grouped import must not fire
        src = '"""Dense but fine."""\nimport os, sys\nlo, hi = 0, len(sys.argv)\nif lo < hi: os.getcwd()\n'
        self.assertEqual(codes(src), set())

    def test_missing_docstring(self):
        self.assertIn("docstring", codes("x = 1\n"))

    def test_long_line(self):
        src = '"""d."""\nx = "' + "a" * 130 + '"\n'
        self.assertIn("line", codes(src))

    def test_bare_and_swallow_except(self):
        got = codes('"""d."""\ntry:\n    f()\nexcept:\n    pass\n')
        self.assertIn("bare-except", got)
        self.assertIn("swallow", got)

    def test_open_without_with(self):
        self.assertIn("open-with", codes('"""d."""\nfh = open("a")\n'))
        self.assertNotIn("open-with", codes('"""d."""\nwith open("a") as fh:\n    fh.read()\n'))

    def test_unused_import(self):
        self.assertIn("unused-import", codes('"""d."""\nimport os\n'))
        self.assertNotIn("unused-import", codes('"""d."""\nimport os\nos.getcwd()\n'))

    def test_names(self):
        self.assertIn("func-name", codes('"""d."""\ndef BadName():\n    return 1\n'))
        self.assertIn("class-name", codes('"""d."""\nclass lower:\n    pass\n'))
        self.assertIn("ambiguous", codes('"""d."""\nl = 1\n'))

    def test_noqa_suppresses(self):
        src = '"""d."""\nimport os  # noqa\n'
        found = [f for f in py_style.check_source("x.py", src) if f.line not in py_style.noqa_lines(src)]
        self.assertEqual(found, [])


if __name__ == "__main__":
    unittest.main()
