#!/usr/bin/env python3
"""
Extraction-mode regression tests for the text-run interleave defect.
File: tests/test_text_mode_interleave.py

Covers the Aug 2026 --dump-text corruption: when two text runs overlap
horizontally on the same baseline (as in smart-pdf-ocr text layers with
oversized Helvetica runs), x-coordinate character sorting riffle-shuffles
them ("Forwarding" + "TOTAL" -> "ForwardTinOgTAL"). Content-stream order
('flow' mode, the default) reads the runs intact.

Tests:
1. 'flow' mode extracts both overlapping runs clean and unshuffled.
2. 'visual' mode reproduces the interleave (pins that the flag switches).
3. Changing the mode clears the extraction cache (no stale text).
4. Registered sidecar text survives a mode change (registry re-load).
5. Unknown modes are rejected with ValueError.

Runnable standalone or with pytest. Each test prints what it checked,
returns True/False, and main() accumulates the final score.
"""

import sys
import tempfile

from pathlib import Path
from reportlab.pdfgen import canvas

# Make project root importable when run directly from anywhere
sys.path.insert(0, str(Path(__file__).parent.parent))

from pdf_manipulator.core.text_extraction import (
    get_text_mode,
    set_text_mode,
    get_page_texts,
    clear_text_cache,
    register_text_file,
)


LEFT_RUN = "Please Wire payment to: GalaxSea Freight Forwarding"
RIGHT_RUN = "TOTAL: Door to Port $356.00"

# Real-world corruption signatures from the Aug 23 2026 batch dump; none may
# ever appear in flow-mode output (documented here even though the synthetic
# fixture shuffles differently -- the intact-string asserts are load-bearing).
KNOWN_INTERLEAVE_SIGNATURES = (
    "TinOg", "TdOinTg", "TOinTg", "TgOTAL", "ForwTaOrTd", "am$2o5u6", "PØase",
)


def build_overlap_pdf(target_dir: Path) -> Path:
    """
    Build a one-page PDF with two invisible same-baseline text runs whose
    Helvetica widths overlap in x, mimicking the smart-pdf-ocr text layer
    that exposed the defect.
    """
    pdf_path = target_dir / "overlap_fixture.pdf"
    page_canvas = canvas.Canvas(str(pdf_path), pagesize=(850, 200))
    for x_origin, run_text in ((100, LEFT_RUN), (330, RIGHT_RUN)):
        text_obj = page_canvas.beginText()
        text_obj.setTextRenderMode(3)
        text_obj.setFont("Helvetica", 18)
        text_obj.setTextOrigin(x_origin, 100)
        text_obj.textLine(run_text)
        page_canvas.drawText(text_obj)
    page_canvas.save()
    return pdf_path


def test_flow_mode_extracts_clean():
    """'flow' mode must yield both overlapping runs intact and unshuffled."""
    print("=== Flow mode: overlapping runs extract clean ===")
    clear_text_cache()
    with tempfile.TemporaryDirectory() as tmp_dir:
        pdf_path = build_overlap_pdf(Path(tmp_dir))
        page_text = get_page_texts(pdf_path)[0]

    intact = LEFT_RUN in page_text and RIGHT_RUN in page_text
    print(f"{'✓' if intact else '✗'} both runs intact in: {page_text!r}")

    sigs_found = [sig for sig in KNOWN_INTERLEAVE_SIGNATURES if sig in page_text]
    sigs_clear = not sigs_found
    print(f"{'✓' if sigs_clear else '✗'} known interleave signatures absent"
          f"{'' if sigs_clear else f': {sigs_found}'}")

    clear_text_cache()
    return intact and sigs_clear


def test_visual_mode_reproduces_interleave():
    """'visual' mode must shuffle the overlapping runs (flag really switches)."""
    print("=== Visual mode: overlapping runs interleave ===")
    clear_text_cache()
    set_text_mode('visual')
    with tempfile.TemporaryDirectory() as tmp_dir:
        pdf_path = build_overlap_pdf(Path(tmp_dir))
        page_text = get_page_texts(pdf_path)[0]

    mode_ok = get_text_mode() == 'visual'
    print(f"{'✓' if mode_ok else '✗'} mode round-trips as 'visual'")

    shuffled = LEFT_RUN not in page_text
    print(f"{'✓' if shuffled else '✗'} left run shuffled in: {page_text!r}")

    clear_text_cache()
    return mode_ok and shuffled


def test_mode_change_clears_cache():
    """Text cached under one mode must not be served after a mode change."""
    print("=== Mode change clears the extraction cache ===")
    clear_text_cache()
    with tempfile.TemporaryDirectory() as tmp_dir:
        pdf_path = build_overlap_pdf(Path(tmp_dir))
        set_text_mode('visual')
        visual_text = get_page_texts(pdf_path)[0]
        set_text_mode('flow')
        flow_text = get_page_texts(pdf_path)[0]

    differs = visual_text != flow_text
    print(f"{'✓' if differs else '✗'} re-extraction happened after mode change")

    clean_after = LEFT_RUN in flow_text and RIGHT_RUN in flow_text
    print(f"{'✓' if clean_after else '✗'} post-change text is clean flow output")

    clear_text_cache()
    return differs and clean_after


def test_sidecar_survives_mode_change():
    """Registered sidecar text must still be served after a mode change."""
    print("=== Sidecar registration survives a mode change ===")
    clear_text_cache()
    sidecar_line = "Hand-corrected sidecar text, page one."
    with tempfile.TemporaryDirectory() as tmp_dir:
        pdf_path = build_overlap_pdf(Path(tmp_dir))
        sidecar_path = Path(tmp_dir) / "corrected.txt"
        sidecar_path.write_text(f"=== page 1 ===\n{sidecar_line}\n", encoding='utf-8')
        register_text_file(pdf_path, sidecar_path)

        set_text_mode('visual')
        page_text = get_page_texts(pdf_path)[0]

    served = page_text == sidecar_line
    print(f"{'✓' if served else '✗'} sidecar text served after mode change: {page_text!r}")

    clear_text_cache()
    return served


def test_invalid_mode_rejected():
    """Unknown mode names must raise ValueError and leave the mode unchanged."""
    print("=== Invalid mode rejected ===")
    clear_text_cache()
    try:
        set_text_mode('shuffled')
        raised = False
    except ValueError as e:
        raised = True
        print(f"✓ raised ValueError: {e}")
    if not raised:
        print("✗ no ValueError raised")

    unchanged = get_text_mode() == 'flow'
    print(f"{'✓' if unchanged else '✗'} mode unchanged after rejection")

    clear_text_cache()
    return raised and unchanged


def main():
    tests = [
        test_flow_mode_extracts_clean,
        test_visual_mode_reproduces_interleave,
        test_mode_change_clears_cache,
        test_sidecar_survives_mode_change,
        test_invalid_mode_rejected,
    ]

    passed = 0
    for test_func in tests:
        if test_func():
            passed += 1
        print()

    total = len(tests)
    print(f"Score: {passed}/{total} tests passed")
    return 0 if passed == total else 1


if __name__ == "__main__":
    sys.exit(main())

# End of file #
