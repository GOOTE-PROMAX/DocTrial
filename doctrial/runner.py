import difflib
import os
import signal
import subprocess
import sys
import tempfile
from typing import Optional

from .markdown import Example


def run(example: Example, timeout: float) -> str:
    with tempfile.TemporaryDirectory(prefix="doctrial-") as directory:
        return execute(example, timeout, directory)[0]


def execute(example: Example, timeout: float, directory: str, container=None) -> tuple[str, Optional[str]]:
    """Return diagnostic and actual stdout for output mismatches."""
    commands = {
        "python": ["python" if container else sys.executable, "-c"],
        "sh": ["sh", "-e", "-c"],
        "bash": ["bash", "-e", "-o", "pipefail", "-c"],
    }
    command = commands[example.language] + [example.code]
    if container:
        command = ["docker", "exec", container] + command
    try:
        proc = subprocess.Popen(
            command,
            cwd=directory, stdin=subprocess.DEVNULL,
            stdout=subprocess.PIPE, stderr=subprocess.PIPE,
            text=True, encoding="utf-8", errors="replace",
            start_new_session=True,
        )
    except (OSError, ValueError) as error:
        return f"cannot start example: {error}", None
    try:
        out, err = proc.communicate(timeout=timeout)
    except subprocess.TimeoutExpired:
        # A shell can have children that still hold the output pipes.
        if os.name == "posix":
            try:
                os.killpg(proc.pid, signal.SIGKILL)
            except ProcessLookupError:
                pass
        else:
            proc.kill()
        proc.wait()
        proc.stdout.close()
        proc.stderr.close()
        return f"timed out after {timeout:g}s", None

    if proc.returncode:
        return f"exit {proc.returncode}\n{err or out}".rstrip(), None
    actual = out.removesuffix("\n")
    if example.expected is not None and actual != example.expected:
        diff = difflib.unified_diff(
            example.expected.split("\n"), actual.split("\n"),
            fromfile="expected", tofile="actual", lineterm="",
        )
        return "stdout mismatch\n" + "\n".join(diff), actual
    return "", None
