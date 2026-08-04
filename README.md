# linecount-cli

Small stdlib-only line counter for source trees. Point it at a file or directory and tell it which extensions matter. It separates code, comments, and blank lines so a quick scan is readable in a terminal.

## What it does
- Walks directories recursively and filters by extension.
- Accepts comma-separated `--ext py,sh` or repeated flags.
- Recognizes `#` comments for Python, shell, TOML, YAML, and similar files.
- Recognizes `//` comments for JavaScript, TypeScript, Go, Rust, C, and Java.
- Treats a line with leading whitespace and a comment marker as a comment.
- Leaves trailing comments on a code line counted as code.
- Emits plain text by default and JSON with `--json`.
- Skips missing paths with exit code 2 instead of a traceback.

## Usage
```sh
python -m linecount src/ --ext py,sh
```
Sample output:
```text
3 files
code:    142
comment: 18
blank:   27
total:   187
```
JSON:
```sh
python -m linecount src/ --ext py --json
```

## Notes and limits
- Line endings are read as UTF-8 with replacement, so odd bytes do not crash the scan.
- Block comments spanning several lines are not parsed; only line-leading markers count.
- There is no ignore file yet. Use a narrower root or extension list.
- The package is stdlib only; no install step is required for local use.

## Tests
```sh
python -m unittest discover -s tests
```
