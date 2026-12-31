"""Check inline Markdown paths against the exact names on disk."""

import argparse
import json
import re
import sys
from pathlib import Path
from urllib.parse import unquote

FENCE = re.compile(r"^ {0,3}(`{3,}|~{3,})")
INLINE = re.compile(
    r"(?P<ticks>`+).*?(?P=ticks)"
    r'|(?<!\\)\[[^\[\]]*\]\(\s*'
    r'(?P<dest><[^>]+>|(?:[^\s()<>]|\([^()\s]*\))+)'
    r"""(?:\s+(?:"[^"]*"|'[^']*'))?\s*\)"""
)
SKIP = {".git", ".venv", "node_modules", "__pycache__"}


def links(content):
    fence = None
    for number, line in enumerate(content.splitlines(), 1):
        if fence:
            if re.fullmatch(r" {0,3}" + fence[0] + "{%d,}[ \t]*" % len(fence), line):
                fence = None
            continue
        opening = FENCE.match(line)
        if opening:
            fence = opening[1]
            continue
        if line.startswith(("    ", "\t")):
            continue
        for match in INLINE.finditer(line):
            if match["dest"]:
                yield number, match["dest"].strip("<>")


def check(root, source, target):
    if re.match(r"^(?:[a-zA-Z][\w+.-]*:|/)", target):
        return None
    path = unquote(re.split(r"[?#]", target, 1)[0])
    if not path:
        return None
    if any(c in path for c in ("\\", ":", "\x00")) or path.startswith("/"):
        return "invalid path"
    current = source.parent
    for name in path.split("/"):
        if not current.is_dir():
            return "expected directory"
        if name in ("", "."):
            continue
        if name == "..":
            if current == root:
                return "outside root"
            current = current.parent
            continue
        names = [entry.name for entry in current.iterdir()]
        if name not in names:
            similar = sorted(n for n in names if n.casefold() == name.casefold())
            return "case mismatch, found " + ", ".join(similar) if similar else "missing"
        current = current / name
        if not current.resolve().is_relative_to(root):
            return "outside root"
        if not current.exists():
            return "missing"
    return None


def scan(root):
    for item in sorted(root.iterdir()):
        if item.name in SKIP or item.is_symlink() or item.is_junction():
            continue
        if item.is_dir():
            yield from scan(item)
        elif item.suffix.lower() == ".md" and item.is_file():
            yield item


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("root", nargs="?", type=Path, default=Path.cwd())
    parser.add_argument("--json", action="store_true", help="print a JSON report")
    args = parser.parse_args(argv)
    issues = []
    files = 0
    try:
        root = args.root.resolve(strict=True)
        for source in scan(root):
            files += 1
            for line, target in links(source.read_text(encoding="utf-8-sig")):
                error = check(root, source, target)
                if error:
                    issues.append(dict(file=source.relative_to(root).as_posix(),
                                       line=line, target=target, error=error))
    except (OSError, UnicodeError, RuntimeError) as exc:
        print(f"mdpathcheck: {exc}", file=sys.stderr)
        return 2
    if args.json:
        print(json.dumps(dict(files=files, issues=issues)))
    else:
        for issue in issues:
            print("{file}:{line}: {error}: {target}".format(**issue))
        print(f"Markdown files: {files}, issues: {len(issues)}")
    return int(bool(issues))


if __name__ == "__main__":
    sys.exit(main())
