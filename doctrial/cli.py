import argparse
import sys
import tempfile
import time
from contextlib import ExitStack
from pathlib import Path

from .container import container

from .output import fix, report
from .project import collect
from .runner import execute


def arguments(argv):
    parser = argparse.ArgumentParser(prog="doctrial")
    commands = parser.add_subparsers(dest="action", required=True)
    scan = commands.add_parser("scan", help="discover candidates without running them")
    check = commands.add_parser("check", help="list or run marked examples")
    repair = commands.add_parser("fix", help="run trusted examples to refresh expected output")
    for command in (scan, check, repair):
        command.add_argument("files", nargs="*", default=[Path(".")], type=Path)
    for command in (check, repair):
        command.add_argument("--sandbox", choices=["local", "docker"], default="local")
        command.add_argument("--timeout", type=float, help="seconds per example")
    check.add_argument("--run", action="store_true", help="execute trusted examples")
    check.add_argument("--report", type=Path, help="write a new HTML file (requires --run)")
    mode = repair.add_mutually_exclusive_group(required=True)
    mode.add_argument("--preview", action="store_true", help="execute and display changes")
    mode.add_argument("--apply", action="store_true", help="execute and update expectations")
    args = parser.parse_args(argv)
    if args.action == "check" and args.report:
        if not args.run or args.report.suffix.lower() != ".html" or args.report.exists():
            parser.error("--report requires --run and a new .html path")
    return args


def process(args):
    scan = args.action == "scan"
    repair = args.action == "fix"
    timeout, sources, cases = collect(args.files, scan, getattr(args, "timeout", None))
    if not cases:
        raise ValueError("No examples found" if scan else "No marked examples found")

    rows, changes, sessions = [], {}, {}
    containers = {}
    with ExitStack() as stack, tempfile.TemporaryDirectory(prefix="doctrial-") as root:
        for index, (path, example) in enumerate(cases):
            location = f"{path}:{example.line} [{example.language}]"
            if scan or (not repair and not args.run):
                label = "LIST" if example.marked else "CANDIDATE"
                print(f"{label} {location} {example.code.splitlines()[0]}")
                continue

            directory = Path(root) / str(index)
            if example.session:
                directory = sessions.setdefault((path, example.session), directory)
            directory.mkdir(exist_ok=True)
            start = time.monotonic()
            with ExitStack() as block:
                name = None
                if args.sandbox == "docker":
                    if example.session:
                        if directory not in containers:
                            containers[directory] = stack.enter_context(container())
                        name = containers[directory]
                    else:
                        name = block.enter_context(container())
                error, actual = execute(example, timeout, str(directory), name)
            rows.append((location, error, time.monotonic() - start))
            if repair and actual is not None:
                changes.setdefault(path, []).append((example, actual))
            if error:
                print(f"FAIL {location}\n{error}")
                if name and error.startswith("timed out"):
                    # Exiting the stack removes the session and any surviving processes.
                    print("Docker run stopped after timeout.", file=sys.stderr)
                    break
            else:
                print(f"PASS {location}")

    if not rows:
        print(f"{len(cases)} listed. Only marked examples can run.")
        return 0
    failed = sum(bool(error) for _, error, _ in rows)
    print(f"{len(rows)-failed} passed, {failed} failed")
    if repair:
        if args.apply and failed > sum(map(len, changes.values())):
            print("Execution failed. No files updated.", file=sys.stderr)
            return 1
        fix(changes, sources, args.apply)
        if args.apply:
            return 0
    elif args.report:
        report(args.report, rows)
    return int(bool(failed))


def main(argv=None):
    try:
        return process(arguments(argv))
    except (OSError, ValueError) as error:
        print(error, file=sys.stderr)
        return 2
