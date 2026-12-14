# DocTrial

[中文说明](README.zh-CN.md) · [CI](https://github.com/GOOTE-PROMAX/DocTrial/actions)

Catch stale commands and incorrect output in Markdown before your readers do.
Mark the snippets you want to check, then run one command. Python 3.9+ on
macOS or Linux. No runtime dependencies.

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

The first check lists examples. The second runs the three examples below.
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
- Only run trusted files. Each example gets a fresh temporary working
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

## Development

Run `python3 -m unittest discover -v` from the checkout. The project also
checks its own documentation on every push to main.
