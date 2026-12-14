#!/usr/bin/env python3
"""
Tests for labelled page references in user-facing messages.
File: tests/test_page_labels.py

A bare "Pages not selected: 28" reads as a count of 28 pages when it means
page 28. These tests pin the labelled form: every number carries a "p", and
the count is stated separately.

Runnable standalone or with pytest. Each test prints what it checked,
returns True/False, and main() accumulates the final score.
"""

import sys

from pathlib import Path

# Make project root importable when run directly from anywhere
sys.path.insert(0, str(Path(__file__).parent.parent))

from pdf_manipulator.page_labels import (
    page_label,
    format_page_labels,
    format_page_sequence,
    describe_unselected_pages,
)


def test_format_page_labels():
    """Every page number, including both ends of a range, carries the p prefix."""
    print("=== format_page_labels ===")
    cases = [
        ({28}, "p28"),
        ({1, 2, 3, 5, 7, 8, 9}, "p1-p3, p5, p7-p9"),
        ({4, 9}, "p4, p9"),
        (set(), "none"),
    ]
    ok = True
    for pages, expected in cases:
        result = format_page_labels(pages)
        passed = result == expected
        ok = ok and passed
        print(f"{'✓' if passed else '✗'} {sorted(pages)} -> {result!r}")
    return ok


def test_describe_unselected_pages():
    """The line states the count apart from the page numbers."""
    print("=== describe_unselected_pages ===")
    cases = [
        ({28}, 48, "Pages not selected (1 of 48): p28"),
        ({1, 2, 3, 40}, 48, "Pages not selected (4 of 48): p1-p3, p40"),
    ]
    ok = True
    for pages, total, expected in cases:
        result = describe_unselected_pages(pages, total)
        passed = result == expected
        ok = ok and passed
        print(f"{'✓' if passed else '✗'} {result}")
    return ok


def test_format_page_sequence():
    """Order is kept; only neighbours that already run consecutively are folded."""
    print("=== format_page_sequence / page_label ===")
    cases = [
        ([11, 28, 12, 1, 2, 3], "p11, p28, p12, p1-p3"),
        ([11, 12, 28], "p11-p12, p28"),
        ([5, 4, 3, 9], "p5-p3, p9"),
        ([1, 2, 1, 2], "p1-p2, p1-p2"),
        ([7, 3, 9], "p7, p3, p9"),
        ([], "none"),
    ]
    ok = page_label(28) == "p28"
    print(f"{'✓' if ok else '✗'} page_label(28) -> {page_label(28)!r}")
    for pages, expected in cases:
        result = format_page_sequence(pages)
        passed = result == expected
        ok = ok and passed
        print(f"{'✓' if passed else '✗'} {pages} -> {result!r}")
    return ok


def main():
    tests = [test_format_page_labels, test_format_page_sequence, test_describe_unselected_pages]
    passed = 0
    for test in tests:
        if test():
            passed += 1
        print()
    print(f"{passed}/{len(tests)} tests passed")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    sys.exit(main())

# End of file #
