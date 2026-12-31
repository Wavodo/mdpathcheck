import io
import json
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from mdpathcheck import main


class Project(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.docs = self.root / "Docs"
        self.docs.mkdir()
        (self.root / "Logo (1).png").touch()

    def report(self, content, status=0):
        (self.docs / "guide.md").write_text(content, encoding="utf-8")
        with redirect_stdout(io.StringIO()) as out:
            self.assertEqual(main([str(self.root), "--json"]), status)
        result = json.loads(out.getvalue())
        self.assertEqual(result["files"], 1)
        return result["issues"]

    def test_existing(self):
        self.report('![logo](../Logo%20(1).png?raw=1#x "title") [home](../)')

    def test_unicode(self):
        (self.docs / "Мой файл.txt").touch()
        self.report("[file](<Мой файл.txt>)")

    def test_case(self):
        issues = self.report("[guide](../docs/guide.md)", 1)
        self.assertEqual(issues[0]["error"], "case mismatch, found Docs")

    def test_missing(self):
        self.assertEqual(self.report("# Hello\n![image](bad.png)", 1),
                         [dict(file="Docs/guide.md", line=2, target="bad.png", error="missing")])

    def test_code(self):
        self.report("````md\n```\n[x](bad)\n````\n~~~\n[x](bad)\n~~~\n"
                    "    [x](bad)\n`[x](bad)`")

    def test_ignored(self):
        self.report("[web](https://example.org) [x](#x) [mail](mailto:a@b) [root](/x)")

    def test_boundaries(self):
        issues = self.report("[a](../%2e%2e/x) [b](guide.md/) [c](%00)", 1)
        self.assertEqual([x["error"] for x in issues],
                         ["outside root", "expected directory", "invalid path"])

    def test_skip(self):
        (self.root / ".venv").mkdir()
        (self.root / ".venv/bad.md").write_text("[bad](x)")
        self.report("")

    def test_bad_input(self):
        with redirect_stderr(io.StringIO()):
            self.assertEqual(main([str(self.root / "absent")]), 2)
