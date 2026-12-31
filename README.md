# mdpathcheck

Catch broken relative links and image paths in Markdown before pushing to GitHub.
A link to `Guide.md` may open on Windows even though the file is named
`guide.md`. mdpathcheck compares each component with the names on disk,
so it can flag the mismatch on Windows too.

## Quick start

Use Python 3.12 or newer. No packages, network access or Git checkout required.
From the directory containing the script, run

```sh
python mdpathcheck.py examples
python mdpathcheck.py .
python mdpathcheck.py /path/to/repository --json
```

The default root is the current directory. Choose the repository root so
links from nested documentation to sibling folders stay within scope.
The [example](examples/guide.md) should report one Markdown file and zero issues.

To try a failure, change `note.txt` to `Note.txt` in the example link.
The report will include

```text
guide.md:3: case mismatch, found note.txt: Note.txt
```

Restore the original spelling after the experiment.

## Automation

Run `python mdpathcheck.py .` as a CI step. Exit codes are 0 for a clean
scan (including zero files), 1 for path issues and 2 for usage or read
errors. With `--json`, completed scans write a single object to stdout.
Errors that prevent a scan go to stderr.

```json
{"files": 1, "issues": [{"file": "guide.md", "line": 3, "target": "Note.txt", "error": "case mismatch, found note.txt"}]}
```

## Scope

- Recursively reads UTF-8 .md files. Skips .git, .venv, node_modules,
  __pycache__ and symlink or junction entries during discovery.
- Checks common single-line inline links and images relative to the document.
  Supports angle-bracket paths with spaces, percent encoding, one level of
  parentheses and optional quoted titles. Paths outside the root are flagged.
- Ignores URL schemes, leading slashes, query strings and fragments.
  Heading anchors and external URLs are unchecked. Local untracked files count.
- Uses a lightweight scanner. Simple code spans, top-level fenced blocks
  and indented code are skipped. Nested lists, block quotes, HTML comments,
  escapes and complex Markdown can produce missed links or false positives.
  Reference-style links and HTML attributes are unsupported.

## Development

From the project directory run

```sh
python -m unittest discover -s tests -v
```

For a parser change, include a small Markdown example and a regression test.

Released under the [MIT License](LICENSE).
