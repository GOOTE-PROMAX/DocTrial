import io
import os
import tempfile
import unittest
from contextlib import redirect_stderr, redirect_stdout
from pathlib import Path

from doctrial.cli import main

STALE = """```sh doctrial
echo '<b>new</b>'
```
```text expect
old
```
"""


class ProjectTests(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.addCleanup(os.chdir, os.getcwd())
        os.chdir(tmp.name)
        self.doc = Path("docs/test.md")
        self.doc.parent.mkdir()

    def invoke(self, *args, status=0):
        stream = io.StringIO()
        with redirect_stderr(stream), redirect_stdout(stream):
            result = main(args)
        self.assertEqual(result, status, stream.getvalue())
        return stream.getvalue()

    def test_discovery(self):
        self.doc.write_text("```sh\nexit 7\n```\n```sh doctrial\ntrue\n```")
        Path("doctrial.toml").write_text('exclude = ["docs/temp*"]')
        Path(".doctrialignore").write_text("# skip\nvendor/\n")
        for filename in ["docs/temp.md", "vendor/test.md", ".venv/skip.md"]:
            path = Path(filename)
            path.parent.mkdir(exist_ok=True)
            path.write_text(STALE)
        self.assertIn("CANDIDATE", self.invoke("scan"))
        self.assertIn("1 passed", self.invoke("check", ".", str(self.doc), "--run"))

    def test_config(self):
        self.doc.write_text("```sh doctrial\nsleep 0.1\n```")
        config = Path("doctrial.toml")
        config.write_text("timeout = 0.01")
        self.assertIn("timed out", self.invoke("check", "--run", status=1))
        self.invoke("check", "--run", "--timeout", "5")
        config.write_text("run = true")
        self.invoke("check", status=2)

    def test_sessions_per_document(self):
        self.doc.write_text("""```sh doctrial session=sample
echo yes > flag
```
```python doctrial session=sample
from pathlib import Path
assert Path('flag').is_file()
```
""")
        Path("other.md").write_text("```sh doctrial session=sample\ntest ! -e flag\n```")
        self.assertIn("3 passed", self.invoke("check", "--run"))

    def test_report(self):
        self.doc.write_text(STALE)
        self.invoke("check", "--run", "--report", "test.html", status=1)
        html = Path("test.html").read_text()
        self.assertIn("&lt;b&gt;new", html)
        self.assertIn("0 passed · 1 failed", html)

    def test_repair(self):
        original = (STALE * 2).replace("\n", "\r\n").encode()
        self.doc.write_bytes(original)
        self.assertIn("-old", self.invoke("fix", "--preview", status=1))
        self.assertEqual(original, self.doc.read_bytes())
        self.invoke("fix", "--apply")
        self.assertEqual(original.replace(b"old", b"<b>new</b>"), self.doc.read_bytes())
        self.invoke("check", "--run")

    def test_no_write_on_error(self):
        self.doc.write_text(STALE)
        Path("other.md").write_text("```sh doctrial\nfalse\n```")
        self.invoke("fix", "--apply", status=1)
        self.assertEqual(self.doc.read_text(), STALE)

    def test_no_fence_injection(self):
        original = STALE.replace("<b>new</b>", "```")
        self.doc.write_text(original)
        self.invoke("fix", "--apply", status=2)
        self.assertEqual(self.doc.read_text(), original)
