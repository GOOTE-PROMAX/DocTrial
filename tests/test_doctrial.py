import io
import tempfile
import unittest
from contextlib import redirect_stdout, redirect_stderr
from pathlib import Path

from doctrial.cli import main
from doctrial.markdown import Example, parse
from doctrial.runner import run


class MarkdownTests(unittest.TestCase):
    def test_skip_unmarked_and_nested(self):
        self.assertEqual(parse("""```bash
false
```
````markdown
```sh doctrial
false
```
````"""), [])

    def test_indent_and_line(self):
        self.assertEqual(parse("\n  ~~~python doctrial\n  print(1)\n  ~~~~\n\n```text expect\n1\n```"),
                         [Example(3, "python", "print(1)", "1")])

    def test_invalid(self):
        for text in ["sh doctrial\ntrue", "ruby doctrial\n1\n```",
                     "text expect\n1\n```", "bash doctrial\n```"]:
            with self.subTest(text=text), self.assertRaises(ValueError):
                parse("```" + text)


class ExecutionTests(unittest.TestCase):
    def test_success(self):
        for lang in ["sh", "bash"]:
            self.assertEqual(run(Example(1, lang, "echo hello", "hello"), 5), "")

    def test_nonzero(self):
        self.assertIn("exit 7", run(Example(1, "sh", "exit 7"), 5))

    def test_pipeline(self):
        self.assertIn("exit 1", run(Example(1, "bash", "false | true"), 5))

    def test_diff(self):
        result = run(Example(1, "python", "print(123)", "456"), 5)
        self.assertIn("-456\n+123", result)

    def test_timeout(self):
        self.assertIn("timed out", run(Example(1, "sh", "sleep 5"), 0.1))

    def test_independent_directories(self):
        self.assertEqual(run(Example(1, "sh", "touch marker"), 5), "")
        self.assertEqual(run(Example(1, "sh", "test ! -e marker"), 5), "")


class CliTests(unittest.TestCase):
    def invoke(self, *args):
        output = io.StringIO()
        with redirect_stdout(output), redirect_stderr(output):
            status = main(["check", *args])
        return status, output.getvalue()

    def test_preview_and_validation_do_not_execute(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "example.md"
            marker = Path(root) / "marker"
            path.write_text(f'```sh doctrial\ntouch "{marker}"\n```')
            self.assertEqual(self.invoke(str(path))[0], 0)
            self.assertEqual(self.invoke(str(path), str(marker), "--run")[0], 2)
            self.assertFalse(marker.exists())
            self.assertEqual(self.invoke(str(path), "--run")[0], 0)
            self.assertTrue(marker.exists())

    def test_continue_after_failure(self):
        with tempfile.TemporaryDirectory() as root:
            path = Path(root) / "test.md"
            path.write_text("```sh doctrial\nfalse\n```\n```sh doctrial\ntrue\n```")
            status, output = self.invoke(str(path), "--run")
            self.assertEqual(status, 1)
            self.assertIn("test.md:2", output)
            self.assertIn("1 passed, 1 failed", output)

    def test_no_examples(self):
        self.assertEqual(self.invoke(__file__)[0], 2)
