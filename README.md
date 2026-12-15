# DocTrial

[中文说明](README.zh-CN.md) · [CI](https://github.com/GOOTE-PROMAX/DocTrial/actions)

Catch stale commands and incorrect output in Markdown before your readers do.
Mark the snippets you want to check, then run one command. Python 3.9+ on
macOS or Linux. Python 3.9–3.10 use tomli for project configuration.

## Try it

```sh
git clone https://github.com/GOOTE-PROMAX/DocTrial.git
cd DocTrial
python3 -m venv .venv
. .venv/bin/activate
python -m pip install .
doctrial check README.md
doctrial check README.md --run
```

The first check lists examples. The second runs the five examples below.
To see a failing check, run `doctrial check examples/stale.md --run`.

```console
FAIL examples/stale.md:4 [python]
stdout mismatch
--- expected
+++ actual
@@ -1 +1 @@
-3 items
+2 items
0 passed, 1 failed
```

## Write a check

Add `doctrial` after the language on a top-level fence. An optional
`text expect` fence immediately afterwards checks standard output.
Here is the raw Markdown for the first example.

````markdown
```sh doctrial
printf 'hello\n'
```

```text expect
hello
```
````

## Live examples

```sh doctrial
printf 'hello\n'
```

```text expect
hello
```

```python doctrial
from pathlib import Path
Path("sample.txt").write_text("one two three")
print(len(Path("sample.txt").read_text().split()))
```

```text expect
3
```

```bash doctrial
printf '%s\n' red blue | grep -q blue
```

## Execution contract

- Use `doctrial check FILE [FILE ...] [--run] [--timeout SECONDS]`.
  The default timeout is 10 seconds per example. Exit codes are 0 for
  success, 1 for failed examples and 2 for invalid input or no examples.
- Only run trusted files. By default each example gets a fresh temporary working
  directory and closed input, **with your permissions, environment and
  network access**. It can modify files outside that directory. Avoid
  running unreviewed documentation in privileged CI jobs.
- Python uses the current interpreter. Shells use `sh -e` or
  `bash -e -o pipefail`. Include all setup in the same block.
- Output comparison normalizes line endings and removes one final newline.
  Other whitespace matters. Without an expectation, only exit status matters.
- Use UTF-8, top-level backtick or tilde fences and plain commands without
  prompt characters. This is a line-based scanner. It does not interpret
  Markdown containers or HTML comments. Use a longer outer fence to quote
  examples. Keep output small as it is captured in memory.

## Project workflow

Run from your project root. Directory inputs recurse through .md and .markdown
files. With no paths, the current directory is used.

```sh
doctrial scan .
doctrial check . --run --report results.html
doctrial fix docs/ --preview
doctrial fix docs/ --apply
doctrial check docs/ --run
```

- **scan** lists unmarked sh, bash and python fences as CANDIDATE. Only LIST
  examples marked with doctrial are eligible for execution.
- **check** can write a new, standalone HTML report with durations, diffs and
  a failures-only filter. Existing files are never overwritten.
- **fix** runs marked examples even in preview mode. Use only on trusted
  files. Preview returns 1 on differences. Apply reruns the commands, updates
  existing text expect blocks and returns 0 on successful writes. A command
  failure or timeout blocks all edits. Review the diff for unintended output
  or private data and rerun check before committing.

Optional `doctrial.toml` in the current directory (CLI timeout wins):

```toml
timeout = 15
exclude = ["vendor", "docs/archive/*"]
```

The root .doctrialignore also accepts one glob per line and # comments.
Patterns with a slash match paths relative to the current directory, others
match names. Directory scans skip symlinks, .git, .venv, node_modules and
__pycache__. Explicit file inputs bypass exclusions.

## Share files across blocks

Give blocks the same session name in one document. Each process starts at the
session root. Files persist for the run, but cd, variables and imports do not.

```sh doctrial session=demo
echo hello > message.txt
```

```python doctrial session=demo
from pathlib import Path
print(Path("message.txt").read_text().strip())
```

```text expect
hello
```

## Development

Run `python3 -m unittest discover -v` from the checkout. The project also
checks its own documentation on every push to main.

## Docker and GitHub Actions

Local execution is the default. To run trusted examples in containers, start a
Linux Docker engine and fetch the image first. No host project files are mounted.

```sh
docker pull python:3.12-slim
doctrial check . --run --sandbox docker --report container-results.html
doctrial fix examples/stale.md --preview --sandbox docker
```

Each independent example gets a container. Named sessions share one container
per document until the run ends. Commands run as UID 65534 in a writable
64 MiB /tmp, with a read-only root, no external network, one CPU, 256 MiB
memory and up to 64 processes. The image supplies Python, sh and Bash.
Project dependencies from your virtual environment are unavailable inside.
A timeout ends the Docker run early, so reports may be partial. Startup
failure never falls back to local execution. Only use trusted inputs.
Output is buffered on the host and containers do not guarantee complete isolation.

After publishing this revision, use the following steps in an Ubuntu job with
contents: read permissions. Pin the action to a reviewed commit for production.

```yaml
- uses: actions/checkout@v4
  with:
    persist-credentials: false
- uses: GOOTE-PROMAX/DocTrial@main
  with:
    path: README.md
    timeout: "10"
    report: results.html
- uses: actions/upload-artifact@v4
  if: always()
  with:
    name: documentation-report
    path: results.html
```

The action pulls the image automatically. The report input is optional.
For local integration tests after pulling the image, run
`DOCTRIAL_LIVE=1 python -m unittest tests.test_container.LiveTests`.
