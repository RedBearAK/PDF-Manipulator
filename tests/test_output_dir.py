"""
Output Directory Test Module
File: tests/test_output_dir.py

Tests --output-dir: extraction outputs land in the requested directory
instead of beside the source PDF, across all three extraction modes, with
simple and smart naming, directory auto-creation, and conflict resolution
happening at the destination.

Run: python tests/test_output_dir.py   (or pytest)
"""

import sys
import tempfile
import subprocess

from pathlib import Path

# Add the project root and tests dir to Python path for imports
sys.path.insert(0, str(Path(__file__).parent.parent))
sys.path.insert(0, str(Path(__file__).parent))

from rich.console import Console

from opctx_test_helpers import setup_context


console = Console()

PROJECT_ROOT = Path(__file__).parent.parent

REPORTLAB_AVAILABLE = True
try:
    from reportlab.lib.pagesizes import letter
    from reportlab.pdfgen import canvas
except ImportError:
    REPORTLAB_AVAILABLE = False


def _make_pdf(path: Path, page_lines: list[list[str]]):
    """Create a simple multi-page PDF with the given lines per page."""
    c = canvas.Canvas(str(path), pagesize=letter)
    for lines in page_lines:
        y = 700
        for line in lines:
            c.drawString(72, y, line)
            y -= 20
        c.showPage()
    c.save()


def test_three_modes_land_in_output_dir():
    """Single, separate, and grouped outputs all land in --output-dir."""
    console.print("\n[cyan]Testing all three modes with output_dir...[/cyan]")

    if not REPORTLAB_AVAILABLE:
        console.print("  [yellow]skipped: reportlab not available[/yellow]")
        return True

    from pdf_manipulator.core.operations import (
        extract_pages, extract_pages_separate, extract_pages_grouped)
    from pdf_manipulator.core.text_extraction import clear_text_cache

    clear_text_cache()
    with tempfile.TemporaryDirectory() as tmpdir:
        source_dir = Path(tmpdir) / "source"
        dest_dir = Path(tmpdir) / "dest"
        source_dir.mkdir()
        dest_dir.mkdir()
        pdf_path = source_dir / "doc.pdf"
        _make_pdf(pdf_path, [["Alpha page"], ["Beta page"], ["Gamma page"]])

        checks = []

        # Single document mode
        setup_context("1-2", 3, pdf_path, conflicts='rename', batch=True,
                        output_dir=str(dest_dir))
        result = extract_pages()
        checks.append((result[0] is not None and result[0].parent == dest_dir,
                        "single mode output in dest dir"))

        # Separate mode
        setup_context("1-3", 3, pdf_path, conflicts='rename', batch=True,
                        output_dir=str(dest_dir))
        results = extract_pages_separate()
        checks.append((len(results) == 3 and
                        all(path.parent == dest_dir for path, _size in results),
                        "separate mode: all three files in dest dir"))

        # Grouped mode
        setup_context("1-2,3", 3, pdf_path, conflicts='rename', batch=True,
                        dedup='groups', output_dir=str(dest_dir))
        results = extract_pages_grouped()
        checks.append((len(results) == 2 and
                        all(path.parent == dest_dir for path, _size in results),
                        "grouped mode: both group files in dest dir"))

        # And the crucial inverse: NOTHING extraction-shaped beside the source
        stray = [f.name for f in source_dir.iterdir() if f.name != "doc.pdf"]
        checks.append((stray == [], f"source dir stays clean (stray: {stray})"))

    clear_text_cache()

    passed = 0
    for ok, description in checks:
        marker = "✓" if ok else "[red]✗[/red]"
        console.print(f"  {marker} {description}")
        if ok:
            passed += 1

    return passed == len(checks)


def test_smart_naming_and_conflicts_at_destination():
    """Smart-named outputs root in output_dir; conflicts resolve THERE."""
    console.print("\n[cyan]Testing smart naming and conflicts at destination...[/cyan]")

    if not REPORTLAB_AVAILABLE:
        console.print("  [yellow]skipped: reportlab not available[/yellow]")
        return True

    from pdf_manipulator.core.operations import extract_pages_separate
    from pdf_manipulator.core.text_extraction import clear_text_cache

    clear_text_cache()
    with tempfile.TemporaryDirectory() as tmpdir:
        source_dir = Path(tmpdir) / "source"
        dest_dir = Path(tmpdir) / "dest"
        source_dir.mkdir()
        dest_dir.mkdir()
        pdf_path = source_dir / "batch.pdf"
        _make_pdf(pdf_path, [["Invoice Number: INV-1"], ["Invoice Number: INV-2"]])

        # A decoy in the SOURCE dir with a colliding name: it must be ignored,
        # because conflict checks happen at the destination now
        (source_dir / "INV-1.pdf").write_bytes(b"decoy")
        # A real collision at the DESTINATION: must trigger rename
        (dest_dir / "INV-2.pdf").write_bytes(b"occupied")

        setup_context("1-2", 2, pdf_path, conflicts='rename', batch=True,
                        output_dir=str(dest_dir),
                        scrape_pattern=["inv=Invoice Number:wd1"],
                        filename_template="{inv}.pdf")
        results = extract_pages_separate()

        names = sorted(path.name for path, _size in results)
        ok_dest = all(path.parent == dest_dir for path, _size in results)
        # INV-1 free at destination (decoy in source ignored); INV-2 occupied
        ok_inv1 = "INV-1.pdf" in names
        ok_inv2 = any(name.startswith("INV-2") and name != "INV-2.pdf"
                        for name in names)
        ok_decoy = (source_dir / "INV-1.pdf").read_bytes() == b"decoy"
        ok_occupied = (dest_dir / "INV-2.pdf").read_bytes() == b"occupied"

    clear_text_cache()

    checks = [
        (ok_dest, "smart-named outputs in dest dir"),
        (ok_inv1, "source-dir decoy did not force a rename"),
        (ok_inv2, "destination collision resolved by rename"),
        (ok_decoy, "source decoy untouched"),
        (ok_occupied, "pre-existing destination file untouched"),
    ]

    passed = 0
    for ok, description in checks:
        marker = "✓" if ok else "[red]✗[/red]"
        console.print(f"  {marker} {description}")
        if ok:
            passed += 1

    return passed == len(checks)


def test_cli_creates_missing_directory():
    """The CLI creates a missing --output-dir (with parents) and uses it."""
    console.print("\n[cyan]Testing CLI directory auto-creation...[/cyan]")

    if not REPORTLAB_AVAILABLE:
        console.print("  [yellow]skipped: reportlab not available[/yellow]")
        return True

    with tempfile.TemporaryDirectory() as tmpdir:
        workdir = Path(tmpdir)
        pdf_path = workdir / "doc.pdf"
        _make_pdf(pdf_path, [["Only page"]])
        nested_dest = workdir / "deep" / "nested" / "out"

        result = subprocess.run(
            [sys.executable, '-m', 'pdf_manipulator', str(pdf_path),
                '--extract-pages=1', '--batch',
                '--output-dir', str(nested_dest)],
            capture_output=True, text=True, timeout=120, cwd=str(workdir),
            env={'PYTHONPATH': str(PROJECT_ROOT), 'PATH': '/usr/bin:/bin:/usr/local/bin'},
        )

        created = list(nested_dest.glob("*.pdf")) if nested_dest.exists() else []
        ok_exit = result.returncode == 0
        ok_created = len(created) == 1

        # A file where the directory should be must be rejected
        blocker = workdir / "blocker"
        blocker.write_text("not a directory")
        result2 = subprocess.run(
            [sys.executable, '-m', 'pdf_manipulator', str(pdf_path),
                '--extract-pages=1', '--batch',
                '--output-dir', str(blocker)],
            capture_output=True, text=True, timeout=120, cwd=str(workdir),
            env={'PYTHONPATH': str(PROJECT_ROOT), 'PATH': '/usr/bin:/bin:/usr/local/bin'},
        )
        ok_rejected = result2.returncode != 0 and 'not a directory' in \
            (result2.stdout + result2.stderr)

    checks = [
        (ok_exit, "exit code 0 with nested missing directory"),
        (ok_created, "directory auto-created, output inside"),
        (ok_rejected, "existing non-directory path rejected"),
    ]

    passed = 0
    for ok, description in checks:
        marker = "✓" if ok else "[red]✗[/red]"
        console.print(f"  {marker} {description}")
        if ok:
            passed += 1

    return passed == len(checks)


def main():
    """Run all output-dir tests and report the score."""
    console.print("[bold blue]Output Directory Tests[/bold blue]")

    tests = [
        ("Three Modes Land in Output Dir", test_three_modes_land_in_output_dir),
        ("Smart Naming and Conflicts at Destination",
            test_smart_naming_and_conflicts_at_destination),
        ("CLI Creates Missing Directory", test_cli_creates_missing_directory),
    ]

    passed = 0
    for test_name, test_func in tests:
        try:
            if test_func():
                passed += 1
            else:
                console.print(f"[red]✗ {test_name} failed[/red]")
        except Exception as e:
            console.print(f"[red]✗ {test_name} crashed: {e}[/red]")

    console.print(f"\nScore: {passed}/{len(tests)} tests passed")
    return 0 if passed == len(tests) else 1


if __name__ == "__main__":
    exit(main())


# End of file #
