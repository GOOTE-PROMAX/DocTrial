import difflib
import re
from html import escape
from dataclasses import replace

from .markdown import parse


def report(path, rows):
    failed = sum(bool(error) for _, error, _ in rows)
    cards = []
    for name, error, elapsed in rows:
        status = "FAIL" if error else "PASS"
        cards.append(f'<details class="{status}" {"open" if error else ""}>'
                     f'<summary><b>{status}</b> {escape(name)} '
                     f'<small>{elapsed:.3f}s</small></summary>'
                     f'<pre>{escape(error or "Passed")}</pre></details>')
    page = """<!doctype html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>DocTrial | Test report</title><style>
body{max-width:880px;margin:6vh auto;padding:1rem;background:#f4f6fa;color:#182941;
font:16px/1.6 system-ui}header{letter-spacing:.15em;color:#3658a3}
details{background:white;border:1px solid #dbe2eb;border-radius:10px;margin:10px 0;padding:16px}
summary{cursor:pointer;overflow-wrap:anywhere}b{color:#087457;margin-right:12px}
.FAIL b{color:#b32635}small{float:right;color:#516172}pre{overflow:auto;background:#f4f6fa;padding:14px}
body:has(input:checked) .PASS{display:none}</style><header>DOCTRIAL / TEST REPORT</header>"""
    page += f"<h1>{len(rows)-failed} passed · {failed} failed</h1>"
    page += '<label><input type="checkbox"> Show failures only</label>'
    with path.open("x", encoding="utf-8") as stream:
        stream.write(page + "".join(cards) + "</html>")


def fix(changes, sources, apply):
    updates = {}
    for path, edits in changes.items():
        source = sources[path]
        lines = source.splitlines(keepends=True)
        for example, actual in reversed(edits):
            start, end, indent = example.span
            if re.search(r"(?m)^ {0,3}(`{3,}|~{3,})[ \t]*$", actual):
                raise ValueError(f"{path}: output contains a closing fence")
            newline = "\r\n" if lines[start-1].endswith("\r\n") else "\n"
            lines[start:end] = [" " * indent + line + newline for line in actual.split("\n")]
        if path.is_symlink() or path.read_bytes() != source.encode():
            raise ValueError(f"{path}: symlink or file changed during execution")
        updates[path] = "".join(lines)
        expected = {example.line: actual for example, actual in edits}
        desired = [replace(item, expected=expected.get(item.line, item.expected), line=0)
                   for item in parse(source)]
        if [replace(item, line=0) for item in parse(updates[path])] != desired:
            raise ValueError(f"{path}: unsafe Markdown rewrite")
        print("\n".join(difflib.unified_diff(
            source.splitlines(), updates[path].splitlines(),
            fromfile=f"a/{path}", tofile=f"b/{path}", lineterm="")))
    if apply:
        for path, content in updates.items():
            path.write_bytes(content.encode())
            print(f"Updated {path}. Run check again to verify.")
