"""Self-test for slop_check.py: debug leftovers and bare TODOs fire, real output passes."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).parent))
import slop_check  # noqa: E402


def codes(name, text, todo=False):
    """The set of slop codes for a named source string."""
    return {c for _, c in slop_check.check_text(name, text, todo)}


class Slop(unittest.TestCase):

    def test_real_output_passes(self):
        self.assertEqual(codes("a.py", '"""Tidy."""\nprint("a real result ✓")\n'), set())

    def test_breakpoint_and_pdb(self):
        self.assertIn("breakpoint", codes("a.py", "breakpoint()\n"))  # noqa: fixture
        self.assertIn("pdb-set-trace", codes("a.py", "import x\npdb.set_trace()\n"))  # noqa: fixture
        self.assertIn("pdb-import", codes("a.py", "import pdb\n"))

    def test_debugger_js_only(self):
        self.assertIn("debugger", codes("a.js", "function f() {\n  debugger;\n}\n"))
        self.assertEqual(codes("a.py", "x = 'debugger reads fine in prose'\n"), set())

    def test_bare_todo_opt_in(self):
        self.assertEqual(codes("a.py", "# TODO clean this up\n"), set())          # off by default
        self.assertIn("bare-todo", codes("a.py", "# TODO clean this up\n", todo=True))
        self.assertEqual(codes("a.py", "# TODO(#42) clean this up\n", todo=True), set())

    def test_noqa_suppresses(self):
        self.assertEqual(codes("a.py", "breakpoint()  # noqa\n"), set())

    def test_non_code_file_ignored(self):
        self.assertEqual(slop_check.check_text("notes.md", "# TODO write more\n", todo=True), [])


if __name__ == "__main__":
    unittest.main()
