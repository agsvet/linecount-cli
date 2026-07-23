import contextlib
import io
import json
import sys
import tempfile
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / 'src'))

from linecount.cli import (  # noqa: E402
    count_lines,
    format_text,
    iter_files,
    main,
    normalize_extensions,
    parse_args,
    summarize,
)


class NormalizeExtensionsTest(unittest.TestCase):
    def test_dots_commas_and_duplicates(self):
        self.assertEqual(
            normalize_extensions(['py, .sh', 'PY', 'bash']),
            ('.py', '.sh', '.bash'),
        )

    def test_blank_values_are_ignored(self):
        self.assertEqual(normalize_extensions(['', ' , ']), ())


class CountLinesTest(unittest.TestCase):
    def test_counts_code_comments_and_blanks(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'sample.py'
            path.write_text('# comment\n\nvalue = 1  # inline\n', encoding='utf-8')
            self.assertEqual(
                count_lines(path),
                {'code': 1, 'comment': 1, 'blank': 1, 'total': 3},
            )

    def test_shebang_is_a_shell_comment(self):
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'run.sh'
            path.write_text('#!/bin/sh\necho hi\n', encoding='utf-8')
            self.assertEqual(
                count_lines(path),
                {'code': 1, 'comment': 1, 'blank': 0, 'total': 2},
            )


class IterFilesTest(unittest.TestCase):
    def test_filters_extensions_recursively(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'nested').mkdir()
            (root / 'a.py').write_text('print(1)\n', encoding='utf-8')
            (root / 'nested' / 'b.sh').write_text('echo hi\n', encoding='utf-8')
            (root / 'nested' / 'c.txt').write_text('no\n', encoding='utf-8')
            found = [path.name for path in iter_files(root, ('.py', '.sh'))]
            self.assertEqual(found, ['a.py', 'b.sh'])


class SummarizeTest(unittest.TestCase):
    def test_totals_and_by_file(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            one = root / 'one.py'
            two = root / 'two.py'
            one.write_text('# a\nprint(1)\n', encoding='utf-8')
            two.write_text('\nprint(2)\n', encoding='utf-8')
            summary = summarize([one, two])
            self.assertEqual(summary['files'], 2)
            self.assertEqual(
                summary['totals'],
                {'code': 2, 'comment': 1, 'blank': 1, 'total': 4},
            )
            self.assertIn(str(one), summary['by_file'])


class FormatTextTest(unittest.TestCase):
    def test_plain_text_summary(self):
        summary = {
            'files': 1,
            'totals': {'code': 2, 'comment': 1, 'blank': 3, 'total': 6},
            'by_file': {},
        }
        text = format_text(summary)
        self.assertIn('1 files', text)
        self.assertIn('code:    2', text)


class ParseArgsTest(unittest.TestCase):
    def test_defaults_keep_ext_empty(self):
        args = parse_args(['src'])
        self.assertEqual(args.root, Path('src'))
        self.assertEqual(args.ext, [])


class MainTest(unittest.TestCase):
    def test_json_output_and_missing_path(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / 'x.py').write_text('# c\nprint(1)\n', encoding='utf-8')
            out = io.StringIO()
            with contextlib.redirect_stdout(out):
                code = main([str(root), '--ext', 'py', '--json'])
            self.assertEqual(code, 0)
            data = json.loads(out.getvalue())
            self.assertEqual(data['files'], 1)
            self.assertEqual(data['totals']['code'], 1)

            err = io.StringIO()
            with contextlib.redirect_stderr(err):
                missing = main([str(root / 'missing'), '--ext', 'py'])
            self.assertEqual(missing, 2)
            self.assertIn('path not found', err.getvalue())
