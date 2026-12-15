import io
import os
import subprocess
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch

from doctrial.cli import main
from doctrial.container import container
from doctrial.markdown import Example
from doctrial.runner import execute


class ContainerTests(unittest.TestCase):
    def setUp(self):
        for stream in ("stdout", "stderr"):
            capture = patch("sys." + stream, new_callable=io.StringIO)
            capture.start()
            self.addCleanup(capture.stop)

    @patch("doctrial.container.subprocess.run")
    def test_limits_and_cleanup(self, call):
        call.return_value.returncode = 0
        with self.assertRaises(KeyboardInterrupt):
            with container() as name:
                raise KeyboardInterrupt
        command = call.call_args_list[0].args[0]
        for option in ("--network=none", "--read-only", "--cap-drop=ALL",
                       "--user=65534:65534", "--pids-limit=64", "--pull=never"):
            self.assertIn(option, command)
        self.assertEqual(call.call_args.args[0], ["docker", "rm", "-f", name])

    @patch("doctrial.container.subprocess.run")
    def test_docker_failure_never_runs_locally(self, call):
        call.side_effect = [subprocess.CompletedProcess([], 1, stderr="missing image"),
                            subprocess.CompletedProcess([], 0)]
        with tempfile.TemporaryDirectory() as tmp:
            marker = Path(tmp) / "ran"
            path = Path(tmp) / "test.md"
            path.write_text(f'```sh doctrial\ntouch "{marker}"\n```')
            self.assertEqual(main(["check", "--sandbox", "docker", "--run", str(path)]), 2)
            self.assertFalse(marker.exists())

    @patch("doctrial.runner.subprocess.Popen")
    def test_docker_command(self, popen):
        proc = popen.return_value
        proc.returncode = 0
        proc.communicate.return_value = ("1\n", "")
        example = Example(1, "python", "print(1)", "1")
        self.assertEqual(execute(example, 5, ".", "box"), ("", None))
        self.assertEqual(popen.call_args.args[0],
                         ["docker", "exec", "box", "python", "-c", "print(1)"])

    @patch("doctrial.cli.execute", return_value=("timed out after 1s", None))
    @patch("doctrial.container.subprocess.run")
    def test_timeout_closes_session(self, call, execute_mock):
        call.return_value.returncode = 0
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / "test.md"
            path.write_text("```sh doctrial session=a\nsleep 10\n```\n" * 2)
            self.assertEqual(main(["check", "--sandbox", "docker", "--run", str(path)]), 1)
            execute_mock.assert_called_once()
            self.assertEqual(call.call_args.args[0][:3], ["docker", "rm", "-f"])


@unittest.skipUnless(os.getenv("DOCTRIAL_LIVE") == "1", "requires Docker and Python image")
class LiveTests(unittest.TestCase):
    def test_isolated_session(self):
        with container() as name:
            first = Example(1, "sh", "test $(id -u) = 65534 && echo hello > message")
            second = Example(2, "python", "print(open('message').read().strip())", "hello")
            for case in (first, second):
                self.assertEqual(execute(case, 10, ".", name), ("", None))
        with container() as other:
            self.assertEqual(execute(Example(1, "sh", "test ! -e message"), 10, ".", other),
                             ("", None))
