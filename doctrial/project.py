import math
import os
from fnmatch import fnmatchcase
from pathlib import Path

from .markdown import parse


def settings(root, timeout):
    config = root / "doctrial.toml"
    options = {}
    if config.is_file():
        try:
            import tomllib
        except ImportError:
            import tomli as tomllib
        options = tomllib.loads(config.read_text(encoding="utf-8"))
        unknown = options.keys() - {"timeout", "exclude"}
        if unknown:
            raise ValueError(f"unknown settings: {sorted(unknown)}")
    if timeout is None:
        timeout = options.get("timeout", 10)
    if type(timeout) not in (int, float) or not math.isfinite(timeout) or timeout <= 0:
        raise ValueError("timeout must be finite and positive")
    patterns = options.get("exclude", [])
    if not isinstance(patterns, list) or not all(isinstance(x, str) for x in patterns):
        raise ValueError("exclude must be an array of strings")
    ignore = root / ".doctrialignore"
    if ignore.is_file():
        for line in ignore.read_text(encoding="utf-8").splitlines():
            line = line.strip()
            if line and not line.startswith("#"):
                patterns.append(line)
    return timeout, patterns


def files(inputs, patterns):
    def ignored(path):
        if path.is_symlink() or path.name in {".git", ".venv", "node_modules", "__pycache__"}:
            return True
        relative = os.path.relpath(path).replace(os.sep, "/")
        return any(fnmatchcase(relative if "/" in p.rstrip("/") else path.name,
                               p.rstrip("/")) for p in patterns)

    def walk(path):
        if not path.is_dir():
            yield path
            return
        for item in sorted(path.iterdir()):
            if ignored(item):
                continue
            if item.is_dir():
                yield from walk(item)
            elif item.is_file() and item.suffix.lower() in {".md", ".markdown"}:
                yield item

    seen = set()
    for base in inputs:
        for path in walk(base):
            key = path.resolve()
            if key not in seen:
                seen.add(key)
                yield path


def collect(inputs, discover, timeout):
    timeout, patterns = settings(Path.cwd(), timeout)
    sources, cases = {}, []
    for path in files(inputs, patterns):
        source = path.read_bytes().decode("utf-8")
        try:
            examples = parse(source, discover)
        except ValueError as error:
            raise ValueError(f"{path}:{error}") from error
        if examples:
            sources[path] = source
            cases.extend((path, example) for example in examples)
    return timeout, sources, cases
