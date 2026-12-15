"""One ephemeral Docker container per independent example or named session."""
import subprocess
import sys
import uuid
from contextlib import contextmanager

IMAGE = "python:3.12-slim"


@contextmanager
def container():
    name = "doctrial-" + uuid.uuid4().hex
    command = [
        "docker", "run", "--detach", "--pull=never", "--name", name,
        "--network=none", "--read-only", "--cap-drop=ALL",
        "--security-opt=no-new-privileges", "--user=65534:65534",
        "--cpus=1", "--memory=256m", "--pids-limit=64",
        "--tmpfs=/tmp:rw,nosuid,nodev,size=64m,mode=1777",
        "--workdir=/tmp", IMAGE, "sleep", "infinity",
    ]
    try:
        result = subprocess.run(command, capture_output=True, text=True, timeout=30)
        if result.returncode:
            raise ValueError(f"Docker startup failed: {result.stderr.strip()} "
                             f"Check the daemon and run docker pull {IMAGE}")
        yield name
    except subprocess.TimeoutExpired as exc:
        raise ValueError("Docker startup timed out") from exc
    finally:
        failed = sys.exc_info()[0] is not None
        try:
            cleanup = subprocess.run(["docker", "rm", "-f", name], capture_output=True,
                                     text=True, timeout=15)
            if cleanup.returncode and "No such container" not in cleanup.stderr:
                if not failed:
                    raise ValueError(f"Check Docker cleanup for {name}: {cleanup.stderr.strip()}")
                print(f"Could not verify cleanup of {name}", file=sys.stderr)
        except (OSError, subprocess.TimeoutExpired) as exc:
            if not failed:
                raise ValueError(f"Docker cleanup failed for {name}: {exc}") from exc
            print(f"Could not verify cleanup of {name}", file=sys.stderr)
