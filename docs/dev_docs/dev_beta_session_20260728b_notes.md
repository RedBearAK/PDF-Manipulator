# dev_beta session notes — 2026-07-28b (file: selector cwd fallback)

Applies on top of `dev_beta` at `8544399`. Tarball extracts into the repo
root: 5 files. All 45 test modules pass after applying (fresh-clone
verified).

## file: selectors: layered relative-path resolution

Relative paths in `file:` selectors previously resolved ONLY against the
PDF's directory. That is a good first guess (pattern files travel with
their documents) but forced absolute paths on any script whose pattern
files live elsewhere — e.g. running with --output-dir from a working
directory holding the pattern copies.

Resolution is now layered, in `FileSelector._resolve_file_path`:

1. Absolute paths: used as-is (unchanged).
2. Relative: the PDF's directory first — when the file exists there, it
   wins, exactly preserving historical behavior even when a same-named
   file also exists in the cwd.
3. Relative fallback: the current working directory, announced with a dim
   "resolved from current directory" note for transparency.
4. Neither: the error names BOTH attempted locations.

Pinned in test_file_selector_loader (5/5): cwd-only fallback, PDF-dir
priority with a conflicting cwd copy, both-locations error message, and
absolute-path bypass.

## Ergonomic effect

The sort_invoice_batch helper script (outside the repo) can now use plain
`file:used_city_patterns.txt` specs while reading the source PDF in place
with --output-dir — the absolute-path requirement noted in the previous
session's field note is gone. Verified end-to-end on the 84-page sample.

## To apply

```bash
cd PDF-Manipulator && git checkout dev_beta
tar xzf pdf_manipulator_dev_beta_20260728b.tgz
git add -A
git commit -m "Layered cwd fallback for relative file: selector paths"
```

# End of file #
