"""Read top-level Markdown fences without interpreting their contents."""
import re
from dataclasses import dataclass, field
from typing import Optional

OPEN = re.compile(r" {0,3}(`{3,}|~{3,})(.*)")
LANGUAGES = {"sh", "bash", "python"}


@dataclass
class Example:
    line: int
    language: str
    code: str
    expected: Optional[str] = None
    marked: bool = True
    session: Optional[str] = None
    span: Optional[tuple] = field(default=None, compare=False)


def parse(source: str, discover=False) -> list[Example]:
    lines = source.splitlines()
    examples = []
    pending = None
    i = 0
    while i < len(lines):
        match = OPEN.fullmatch(lines[i])
        i += 1
        if not match:
            if lines[i - 1].strip():
                pending = None
            continue

        fence, info = match.groups()
        start = i
        indent = match.start(1)
        closing = re.compile(r" {0,3}" + fence[0] + "{%d,}[ \t]*" % len(fence))
        while i < len(lines) and not closing.fullmatch(lines[i]):
            i += 1
        label = info.split()
        marked = "doctrial" in label
        candidate = len(label) == 1 and label[0] in LANGUAGES
        expect = label == ["text", "expect"]
        if not (marked or expect or (candidate and discover)):
            pending = None
            i += 1
            continue
        if i == len(lines):
            raise ValueError(f"{start}: missing closing fence")
        body = "\n".join(re.sub(r"^ {0,%d}" % indent, "", s) for s in lines[start:i])
        i += 1
        if expect:
            if pending is None:
                raise ValueError(f"{start}: expected output needs a preceding example")
            pending.expected = body
            pending.span = (start, i - 1, indent)
            pending = None
        else:
            session = None
            if marked and len(label) == 3 and re.fullmatch(r"session=[a-zA-Z0-9_-]+", label[2]):
                session = label.pop().split("=")[1]
            if marked and (label[1:] != ["doctrial"] or label[0] not in LANGUAGES):
                raise ValueError(f"{start}: use sh, bash or python before doctrial")
            if not body.strip():
                raise ValueError(f"{start}: empty example")
            pending = Example(start + 1, label[0], body, marked=marked, session=session)
            examples.append(pending)
    return examples
