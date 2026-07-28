# dev_beta session notes — 2026-07-28 (--output-dir)

Applies on top of `dev_beta` at `8377be3`. Tarball extracts into the repo
root: 10 files. All 45 test modules pass after applying (fresh-clone
verified).

## New feature: --output-dir DIR

Extraction outputs previously always landed beside the source PDF
(`pdf_path.parent / filename` in both naming stacks) with no way to
redirect them — scripts had to copy or symlink the source into the target
directory to steer outputs there. That workaround is now unnecessary:

    pdf-manipulator batch.pdf --extract-pages=all --separate-files \
        --output-dir=sorted/

Behavior:
- Applies to all three extraction modes (single, --separate-files,
  --respect-groups) and to both naming paths (simple extraction names and
  pattern/template smart names).
- The directory is created if missing (parents included); an existing
  non-directory path at that location is rejected up front.
- Conflict resolution happens AT THE DESTINATION: a same-named file beside
  the source is ignored, a same-named file in the output dir triggers the
  normal conflict strategy. Pinned with a decoy/occupied test.
- Default unchanged: no flag, outputs beside the source as always.

Implementation: `output_dir` on OpCtx (from args, like custom_prefix);
`generate_extraction_filename(..., output_dir=None)`; FilenameGenerator
takes `output_dir` in its constructor with a single `_output_base()` helper
replacing all eight `original_path.parent` rooting sites (including its
internal conflict resolution, which is why destination-side conflicts work).
A verification pass asserts every `generate_extraction_filename` call site
carries the parameter — one call site (separate mode) initially escaped a
patch due to an indentation mismatch and was caught exactly this way.

Out of scope, unchanged: --optimize and --gs-fix outputs (still beside the
source), and --output for scrape/dump (a file path, different concept).

## Also in this tarball

- **requirements.txt**: adds the missing `pdfplumber>=0.10.0` — it has been
  load-bearing since the unified text provider landed but was never listed.
  This was the one pre-main-merge blocker previously flagged. (reportlab
  noted as a commented test-only dependency.)
- README command reference and tutorial (Output Modes + quick reference)
  document the new flag.
- New `tests/test_output_dir.py` (3/3): all three modes land in the target,
  smart naming + destination-side conflicts (decoy/occupied), CLI nested
  directory auto-creation and non-directory rejection.

## Field note (why this feature exists)

The sort_invoice_batch helper script (kept outside the repo) previously
symlinked the source PDF into its output directory purely to exploit the
outputs-beside-input rule. With --output-dir the script reads the original
in place and the workaround is deleted. Discovered in the process: `file:`
selectors resolve relative paths against the PDF's directory (reasonable —
pattern files travel with documents), which the symlink had been masking;
scripts using --output-dir with `file:` selectors should pass absolute
paths.

## To apply

```bash
cd PDF-Manipulator && git checkout dev_beta
tar xzf pdf_manipulator_dev_beta_20260728.tgz
git add -A
git commit -m "Add --output-dir for extraction outputs; list pdfplumber dependency"
```

# End of file #
