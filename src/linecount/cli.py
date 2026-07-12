'''Count code, comment, and blank lines in source files.'''

from __future__ import annotations

import argparse
import json
import sys
from pathlib import Path
from typing import Iterable, Iterator, Sequence

COMMENT_PREFIXES: dict[str, tuple[str, ...]] = {
    '.py': ('#',),
    '.pyw': ('#',),
    '.sh': ('#',),
    '.bash': ('#',),
    '.zsh': ('#',),
    '.rb': ('#',),
    '.pl': ('#',),
    '.yaml': ('#',),
    '.yml': ('#',),
    '.toml': ('#',),
    '.js': ('//',),
    '.jsx': ('//',),
    '.ts': ('//',),
    '.tsx': ('//',),
    '.go': ('//',),
    '.rs': ('//',),
    '.c': ('//',),
    '.h': ('//',),
    '.java': ('//',),
    '.css': ('/*',),
}


def normalize_extensions(values: Sequence[str]) -> tuple[str, ...]:
    '''Return dot-prefixed extensions in first-seen order.'''
    seen: list[str] = []
    for value in values:
        for raw in value.split(','):
            ext = raw.strip().lower()
            if not ext:
                continue
            if not ext.startswith('.'):
                ext = f'.{ext}'
            if ext not in seen:
                seen.append(ext)
    return tuple(seen)


def comment_prefixes(path: Path) -> tuple[str, ...]:
    '''Return line-leading comment markers for a path.'''
    return COMMENT_PREFIXES.get(path.suffix.lower(), ())


def is_comment(line: str, prefixes: tuple[str, ...]) -> bool:
    '''Return True when a non-blank line starts with a comment marker.'''
    stripped = line.lstrip()
    return bool(stripped) and any(stripped.startswith(prefix) for prefix in prefixes)


def count_lines(path: Path) -> dict[str, int]:
    '''Count code, comment, blank, and total lines in one file.'''
    text = path.read_text(encoding='utf-8', errors='replace')
    prefixes = comment_prefixes(path)
    counts = {'code': 0, 'comment': 0, 'blank': 0, 'total': 0}
    for line in text.splitlines():
        counts['total'] += 1
        if not line.strip():
            counts['blank'] += 1
        elif is_comment(line, prefixes):
            counts['comment'] += 1
        else:
            counts['code'] += 1
    return counts


def iter_files(root: Path, extensions: tuple[str, ...]) -> Iterator[Path]:
    '''Yield files under root matching the requested extensions.'''
    if root.is_file():
        if root.suffix.lower() in extensions:
            yield root
        return
    for path in sorted(root.rglob('*')):
        if path.is_file() and path.suffix.lower() in extensions:
            yield path


def summarize(files: Iterable[Path]) -> dict[str, object]:
    '''Aggregate counts for an iterable of files.'''
    totals = {'code': 0, 'comment': 0, 'blank': 0, 'total': 0}
    by_file: dict[str, dict[str, int]] = {}
    for path in files:
        counts = count_lines(path)
        by_file[str(path)] = counts
        for key, value in counts.items():
            totals[key] += value
    return {'files': len(by_file), 'totals': totals, 'by_file': by_file}


def format_text(summary: dict[str, object]) -> str:
    '''Render a summary as a compact terminal report.'''
    totals = summary['totals']
    lines = [str(summary['files']) + ' files']
    for key in ('code', 'comment', 'blank', 'total'):
        lines.append(key + ':' + ' ' * (9 - len(key) - 1) + str(totals[key]))
    return '\n'.join(lines)


def parse_args(argv: Sequence[str] | None = None) -> argparse.Namespace:
    '''Parse command line arguments.'''
    parser = argparse.ArgumentParser(
        prog='linecount',
        description='Count code, comment, and blank lines.',
    )
    parser.add_argument('root', type=Path, help='file or directory to scan')
    parser.add_argument(
        '--ext',
        action='append',
        default=[],
        metavar='LIST',
        help='comma-separated extensions, e.g. py,sh',
    )
    parser.add_argument('--json', action='store_true', help='emit JSON instead of text')
    return parser.parse_args(argv)


def main(argv: Sequence[str] | None = None) -> int:
    '''Run the CLI and return a process exit code.'''
    args = parse_args(argv)
    extensions = normalize_extensions(args.ext) if args.ext else ('.py', '.sh')
    if not args.root.exists():
        print(f'path not found: {args.root}', file=sys.stderr)
        return 2
    summary = summarize(iter_files(args.root, extensions))
    if args.json:
        print(json.dumps(summary, indent=2, sort_keys=True))
    else:
        print(format_text(summary))
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
