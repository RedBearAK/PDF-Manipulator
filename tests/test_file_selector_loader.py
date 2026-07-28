#!/usr/bin/env python3
"""
Loader defect regression tests for the file selector.
File: tests/test_file_selector_loader.py

Covers the three loader defects observed 2026-07-18:
1. Trailing inline comments on spec lines must be stripped (quote-aware).
2. Regex specs must pass through the loader byte-for-byte (no '*' loss).
3. Echoing specs through rich must never raise MarkupError on [/...] classes.

Runnable standalone or with pytest. Each test prints what it checked,
returns True/False, and main() accumulates the final score.
"""

import io
import sys
import tempfile

from pathlib import Path
from rich.console import Console

# Make project root importable when run directly from anywhere
sys.path.insert(0, str(Path(__file__).parent.parent))

from pdf_manipulator.core.page_range.file_selector import FileSelector


KOD_DAL_SPEC = r"regex/i:'K\s*O\s*D\s*[1lI|\\/]\s*D\s*A\s*L'"
SLASH_CLASS_SPEC = r"regex/i:'K\s*O\s*D\s*[/1lI|\\]\s*D\s*A\s*L'"
LOWER_CLASS_SPEC = r"regex/i:'A\s*N\s*C\s*[l1I|\\/]\s*S\s*E\s*A'"


def _load_specs(file_text: str) -> list:
    """Write file_text to a temp patterns file and load it through FileSelector."""
    with tempfile.TemporaryDirectory() as tmp_dir:
        patterns_path = Path(tmp_dir) / "patterns.txt"
        patterns_path.write_text(file_text, encoding='utf-8')
        selector = FileSelector(base_path=Path(tmp_dir))
        return selector.parse_file_selector("file:patterns.txt")


def test_inline_comment_stripped():
    """Trailing comments after a quoted pattern must not reach the parser."""
    print("=== Inline comment stripping ===")
    specs = _load_specs(
        "# full-line comment\n"
        f"{KOD_DAL_SPEC}        # KOD/DAL  Kodiak -> Dalian\n"
    )
    ok = specs == [KOD_DAL_SPEC]
    print(f"{'✓' if ok else '✗'} loaded spec: {specs[0] if specs else '(none)'}")
    if not ok:
        print(f"  expected: {KOD_DAL_SPEC}")
    return ok


def test_hash_inside_quotes_preserved():
    """A '#' inside a quoted pattern value is pattern content, not a comment."""
    print("=== '#' inside quotes preserved ===")
    spec = "contains:'Invoice #42'"
    specs = _load_specs(f"{spec}   # find the invoice page\n")
    ok = specs == [spec]
    print(f"{'✓' if ok else '✗'} loaded spec: {specs[0] if specs else '(none)'}")
    return ok


def test_specs_load_verbatim():
    """Regex metacharacters like '\\s*[' must survive loading byte-for-byte."""
    print("=== Verbatim pass-through (no '*' loss before '[') ===")
    specs = _load_specs(f"{KOD_DAL_SPEC}\n{LOWER_CLASS_SPEC}\n")
    ok = specs == [KOD_DAL_SPEC, LOWER_CLASS_SPEC]
    for spec in specs:
        print(f"{'✓' if ok else '✗'} {spec}")
    return ok


def test_expansion_echo_survives_rich_markup():
    """Echoing specs with [/...] classes must not raise rich MarkupError."""
    print("=== Expansion echo with markup-hostile specs ===")
    import pdf_manipulator.core.page_range.file_selector as fs_module

    with tempfile.TemporaryDirectory() as tmp_dir:
        patterns_path = Path(tmp_dir) / "patterns.txt"
        patterns_path.write_text(
            f"{SLASH_CLASS_SPEC}\n{LOWER_CLASS_SPEC}\n", encoding='utf-8')
        selector = FileSelector(base_path=Path(tmp_dir))

        # Capture console output so we can verify the echo is verbatim
        capture = io.StringIO()
        saved_console = fs_module.console
        fs_module.console = Console(file=capture, force_terminal=False, width=500)
        try:
            expanded = selector.expand_file_selectors("file:patterns.txt")
        except Exception as e:
            print(f"✗ expansion raised {type(e).__name__}: {e}")
            return False
        finally:
            fs_module.console = saved_console

    echoed = capture.getvalue()
    ok = True
    for spec in [SLASH_CLASS_SPEC, LOWER_CLASS_SPEC]:
        if spec not in expanded:
            print(f"✗ expanded string mangled spec: {spec}")
            ok = False
        if spec not in echoed:
            print(f"✗ echo did not show spec verbatim: {spec}")
            ok = False
    if ok:
        print("✓ no MarkupError; expansion and echo both verbatim")
    return ok


def test_cwd_fallback_resolution():
    """Relative file: paths try the PDF's directory, then the cwd."""
    print("=== Testing cwd Fallback Resolution ===")

    import os
    import tempfile

    from pdf_manipulator.core.page_range.file_selector import FileSelector

    checks = []
    original_cwd = os.getcwd()
    try:
        with tempfile.TemporaryDirectory() as tmpdir:
            pdf_dir = Path(tmpdir) / "pdfs"
            work_dir = Path(tmpdir) / "work"
            pdf_dir.mkdir()
            work_dir.mkdir()
            os.chdir(work_dir)

            selector = FileSelector(base_path=pdf_dir)

            # 1. Only in cwd -> found via fallback
            (work_dir / "only_cwd.txt").write_text("1-3\n", encoding='utf-8')
            expanded = selector.expand_file_selectors("file:only_cwd.txt")
            checks.append((expanded == "1-3", "cwd-only file found via fallback"))

            # 2. In BOTH -> the PDF directory copy wins (historical behavior)
            (pdf_dir / "both.txt").write_text("5\n", encoding='utf-8')
            (work_dir / "both.txt").write_text("99\n", encoding='utf-8')
            expanded = selector.expand_file_selectors("file:both.txt")
            checks.append((expanded == "5", "PDF-directory copy wins when both exist"))

            # 3. In neither -> error names BOTH attempted locations
            try:
                selector.expand_file_selectors("file:nowhere.txt")
                checks.append((False, "missing file should have raised"))
            except ValueError as e:
                message = str(e)
                both_named = str(pdf_dir) in message and str(work_dir) in message
                checks.append((both_named, "error names both attempted locations"))

            # 4. Absolute paths bypass the fallback entirely
            absolute = pdf_dir / "abs.txt"
            absolute.write_text("7\n", encoding='utf-8')
            expanded = selector.expand_file_selectors(f"file:{absolute}")
            checks.append((expanded == "7", "absolute path used as-is"))
    finally:
        os.chdir(original_cwd)

    passed = 0
    for ok, description in checks:
        marker = "✓" if ok else "✗"
        print(f"  {marker} {description}")
        if ok:
            passed += 1

    print(f"cwd fallback: {passed}/{len(checks)} passed\n")
    return passed == len(checks)


def test_paths_with_spaces():
    """file: selector paths may contain spaces; commas need quoting."""
    print("=== Testing Paths with Spaces ===")

    import tempfile

    from pdf_manipulator.core.page_range.file_selector import FileSelector

    checks = []
    with tempfile.TemporaryDirectory() as tmpdir:
        # Spaces at every directory level, like macOS/Dropbox reality
        spaced_dir = Path(tmpdir) / "2026 Freight and Cold" / "01 Extracting"
        spaced_dir.mkdir(parents=True)

        spec_file = spaced_dir / "city patterns.txt"
        spec_file.write_text("1-3\n7\n", encoding='utf-8')

        selector = FileSelector(base_path=spaced_dir)

        # Absolute spaced path
        expanded = selector.expand_file_selectors(f"file:{spec_file}")
        checks.append((expanded == "1-3,7", "absolute path with spaces"))

        # Spaced path mixed with other specs in one range string
        expanded = selector.expand_file_selectors(f"5,file:{spec_file},9")
        checks.append((expanded == "5,1-3,7,9", "spaced path amid comma specs"))

        # Relative spaced filename (resolves via base_path)
        expanded = selector.expand_file_selectors("file:city patterns.txt")
        checks.append((expanded == "1-3,7", "relative filename with a space"))

        # A path CONTAINING a comma requires quoting
        comma_file = spaced_dir / "weird, name.txt"
        comma_file.write_text("42\n", encoding='utf-8')
        expanded = selector.expand_file_selectors(f"file:'{comma_file}'")
        checks.append((expanded == "42", "quoted path containing a comma"))

    passed = 0
    for ok, description in checks:
        marker = "✓" if ok else "✗"
        print(f"  {marker} {description}")
        if ok:
            passed += 1

    print(f"paths with spaces: {passed}/{len(checks)} passed\n")
    return passed == len(checks)


def main():
    tests = [
        test_inline_comment_stripped,
        test_hash_inside_quotes_preserved,
        test_specs_load_verbatim,
        test_expansion_echo_survives_rich_markup,
        test_cwd_fallback_resolution,
        test_paths_with_spaces,
    ]

    passed = 0
    for test in tests:
        if test():
            passed += 1
        print()

    print(f"Score: {passed}/{len(tests)} tests passed")
    return passed == len(tests)


if __name__ == '__main__':
    sys.exit(0 if main() else 1)

# End of file #
