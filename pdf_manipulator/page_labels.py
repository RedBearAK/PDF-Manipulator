"""
Labelled page references for messages a human reads.
File: pdf_manipulator/page_labels.py

A bare number in a log line is ambiguous: "Pages not selected: 28" reads as a
count of 28 pages when it means page 28. Every literal page number shown to
the user therefore carries a "p" prefix (p28), which sets it apart from counts
of pages and from every other number on the line. Counts stay bare.

This module has no imports from the rest of the package, so any module can use
it without creating an import cycle. Machine-read output (the --dump-text
"--- PAGE N ---" markers, page specs, filenames) is not labelled.
"""


def page_label(page: int) -> str:
    """One page number as a labelled reference: 28 -> 'p28'."""
    return f"p{page}"


def format_page_sequence(pages) -> str:
    """
    Pages in the order given, each labelled, with consecutive runs folded.

    For lists where the order is the information (extraction order). The
    order is never changed: only neighbours that already count up by one
    (or down by one) are joined into a range, so every page is still shown.

    Examples:
        >>> format_page_sequence([11, 28, 12, 1, 2, 3, 4, 13, 14])
        'p11, p28, p12, p1-p4, p13-p14'
        >>> format_page_sequence([5, 4, 3, 9])
        'p5-p3, p9'
        >>> format_page_sequence([])
        'none'
    """
    ordered = list(pages)
    if not ordered:
        return "none"

    runs = []
    start = ordered[0]
    end = start
    step = 0
    for page in ordered[1:]:
        delta = page - end
        if delta in (1, -1) and step in (0, delta):
            end = page
            step = delta
            continue
        runs.append((start, end))
        start = page
        end = page
        step = 0
    runs.append((start, end))

    parts = []
    for first, last in runs:
        if first == last:
            parts.append(page_label(first))
        else:
            parts.append(f"{page_label(first)}-{page_label(last)}")
    return ", ".join(parts)


def format_page_labels(pages) -> str:
    """
    Pages sorted and folded into ranges, both ends of each range labelled.

    Examples:
        >>> format_page_labels({28})
        'p28'
        >>> format_page_labels({1, 2, 3, 5, 7, 8, 9})
        'p1-p3, p5, p7-p9'
        >>> format_page_labels(set())
        'none'
    """
    sorted_pages = sorted(set(pages))
    if not sorted_pages:
        return "none"

    ranges = []
    start = sorted_pages[0]
    end = start
    for page in sorted_pages[1:]:
        if page == end + 1:
            end = page
            continue
        ranges.append((start, end))
        start = page
        end = page
    ranges.append((start, end))

    parts = []
    for first, last in ranges:
        if first == last:
            parts.append(page_label(first))
        else:
            parts.append(f"{page_label(first)}-{page_label(last)}")
    return ", ".join(parts)


def describe_unselected_pages(unmatched_pages, total_pages: int) -> str:
    """
    One line naming the pages left out: the count first, then labelled pages.

    Example: 'Pages not selected (1 of 48): p28'
    """
    return (f"Pages not selected ({len(unmatched_pages)} of {total_pages}): "
            f"{format_page_labels(unmatched_pages)}")


# End of file #
